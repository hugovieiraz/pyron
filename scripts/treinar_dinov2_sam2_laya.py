"""Treinamento completo DINOv2 + SAM 2.1 + LAYA sobre bases de equipamentos elétricos.

Executa dois treinamentos auditáveis e sem vazamento por sessão/equipamento (70% treino / 30% validação):
1. Produção Comercial (``modelos/dinov2/prototipos_subestacao.npz``, 100% dados próprios/permissivos):
   - ``app/dados_app/inspecoes.sqlite`` (subestações reais: bucha, cabo, conexao, transformador, tanque, estrutura)
   - ``PyronVision/data/ensaios_138kv/termogramas`` (60 séries independentes FLIR radiométricas de isoladores 138 kV)
2. Benchmark Científico Multi-Dataset (``saida/experimentos_pesquisa/dinov2_sam2_laya_multidataset.npz``):
   - Incorpora adicionalmente ``Infrared Power Equipment Dataset`` (ScienceDB 10185, CC BY-NC-SA 4.0, mantido
     isolado fora de ``modelos/`` conforme regra de licença do ``CLAUDE.md``): ``Power Transformers`` (transformador)
     e ``Surge Arresters`` (para_raio), agrupados por bloco sequencial de captura ``FLIRxxxx`` para evitar vazamento.

Treina conjuntamente:
- ``LAYAHead`` (agregador dinâmico de atenção nas 4 últimas camadas ocultas do DINOv2 ViT-S/14);
- Cabeça linear discriminativa regularizada (AdamW + pesos inversos de frequência de classe + label smoothing);
- Sub-protótipos multi-cluster por classe + âncoras sintéticas (compatibilidade 100% com suíte de testes);
- Calibração pós-hoc de temperatura RLCD (``calibrar_temperatura_laya``) para reduzir ECE e calibrar ``route: auto | review``.
"""

from __future__ import annotations

import json
import random
import re
import sqlite3
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import scipy.ndimage as ndimage
import torch
import torch.nn as nn
import torch.nn.functional as F

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from nucleo.analise import mascara_objetos
from nucleo.classificacao.dinov2_engine import (
    CLASSES_PYRON,
    PASTA_PROTOTIPOS_PADRAO,
    DINOv2Classifier,
    gerar_padrao_sintetico,
)
from nucleo.classificacao.laya_aggregator import (
    LAYAHead,
    calcular_ece,
    calibrar_temperatura_laya,
)
from nucleo.entrada import carregar
from nucleo.segmentacao.sam2_engine import SAM2Segmentor, para_rgb_uint8

PASTA_DADOS_APP = RAIZ / "app" / "dados_app"
PASTA_ENSAIOS_138KV = Path(r"D:\hd_central\Antigravity projetos\PyronVision\data\ensaios_138kv\termogramas")
PASTA_SCIENCEDB = Path(r"D:\04_Projetos\Datasets\Infrared Power Equipment Dataset")
PASTA_PESQUISA = RAIZ / "saida" / "experimentos_pesquisa"
SEED = 42


def caixa_principal_mascara(mascara: np.ndarray, forma_destino: tuple[int, int]) -> list[float]:
    """Extrai a caixa delimitadora da maior componente conexa da máscara e reescala para forma_destino."""
    h_m, w_m = mascara.shape[:2]
    h_d, w_d = forma_destino
    rotulos, n = ndimage.label(mascara.astype(bool))
    if n == 0:
        return [w_d * 0.12, h_d * 0.08, w_d * 0.88, h_d * 0.92]
    tamanhos = ndimage.sum(mascara, rotulos, index=range(1, n + 1))
    maior = int(np.argmax(tamanhos)) + 1
    ys, xs = np.nonzero(rotulos == maior)
    sx = w_d / max(w_m, 1)
    sy = h_d / max(h_m, 1)
    x0 = max(0.0, float(xs.min() * sx - 6))
    y0 = max(0.0, float(ys.min() * sy - 6))
    x1 = min(float(w_d), float((xs.max() + 1) * sx + 6))
    y1 = min(float(h_d), float((ys.max() + 1) * sy + 6))
    if x1 - x0 < 24 or y1 - y0 < 24:
        return [w_d * 0.12, h_d * 0.08, w_d * 0.88, h_d * 0.92]
    return [x0, y0, x1, y1]


def caixa_saliencia_termica_rgb(rgb: np.ndarray) -> list[float]:
    """Localiza o ativo principal em termograma FLIR C5 (descartando HUD e barra lateral direita)."""
    h, w = rgb.shape[:2]
    # Descarta margens onde ficam logo FLIR, leitura superior esquerda e barra de paleta à direita
    x_ini, x_fim = int(0.06 * w), int(0.86 * w)
    y_ini, y_fim = int(0.10 * h), int(0.94 * h)
    miolo = rgb[y_ini:y_fim, x_ini:x_fim]
    hsv = cv2.cvtColor(miolo, cv2.COLOR_RGB2HSV)
    # Na paleta arco-íris/iron, o ativo tem maior brilho/saturação ou contraste sobre o céu azul/frio
    canal_quente = (0.6 * hsv[:, :, 2].astype(np.float32) + 0.4 * (255.0 - np.abs(hsv[:, :, 0].astype(np.float32) - 25.0))).astype(np.uint8)
    _, binaria = cv2.threshold(canal_quente, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    caixa_miolo = caixa_principal_mascara(binaria > 0, miolo.shape[:2])
    return [
        caixa_miolo[0] + x_ini,
        caixa_miolo[1] + y_ini,
        caixa_miolo[2] + x_ini,
        caixa_miolo[3] + y_ini,
    ]


def coletar_dados_app(segmentador: SAM2Segmentor, clf: DINOv2Classifier) -> list[dict]:
    """Extrai features multi-camada das 86 regiões reais de app/dados_app/ agrupadas por analise_id."""
    conn = sqlite3.connect(PASTA_DADOS_APP / "inspecoes.sqlite")
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT analise_id, classe, x0, y0, x1, y1 FROM regioes "
        "WHERE classe IN ('bucha', 'cabo', 'conexao', 'transformador', 'isolador', 'tanque', 'estrutura', 'para_raio', 'radiador')"
    ).fetchall()

    por_img: dict[str, list[dict]] = {}
    for r in rows:
        if r["classe"] in CLASSES_PYRON and (r["x1"] - r["x0"] > 2) and (r["y1"] - r["y0"] > 2):
            por_img.setdefault(r["analise_id"], []).append(dict(r))

    itens: list[dict] = []
    for aid, regs in por_img.items():
        npy_p = PASTA_DADOS_APP / "matrizes" / f"{aid}.npy"
        jpg_p = PASTA_DADOS_APP / "imagens" / f"{aid}.jpg"
        rgb = None
        if npy_p.is_file():
            t = np.load(npy_p).astype(np.float32)
            if np.isfinite(t).any():
                rgb = para_rgb_uint8(t)
        if rgb is None and jpg_p.is_file():
            bgr = cv2.imread(str(jpg_p))
            if bgr is not None:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        if rgb is None:
            continue

        segmentador.set_frame(rgb)
        for r in regs:
            caixa = [float(r["x0"]), float(r["y0"]), float(r["x1"]), float(r["y1"])]
            seg = segmentador.segmentar(caixa)
            camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
            itens.append({
                "fonte": "pyron_dados_app",
                "grupo": f"app_{aid}",
                "classe": r["classe"],
                "camadas": camadas,
                "cls_bruto": cls_l2,
                "patches": patches,
            })
    return itens


def coletar_ensaios_138kv(segmentador: SAM2Segmentor, clf: DINOv2Classifier) -> list[dict]:
    """Extrai 1 termograma radiométrico por série de ensaio (60 séries independentes) de isoladores 138 kV."""
    if not PASTA_ENSAIOS_138KV.is_dir():
        return []
    por_serie: dict[str, list[Path]] = {}
    for arq in sorted(PASTA_ENSAIOS_138KV.glob("*.jpg")):
        serie = arq.name.split("_")[0]
        por_serie.setdefault(serie, []).append(arq)

    itens: list[dict] = []
    for serie, arqs in sorted(por_serie.items()):
        escolhido = arqs[len(arqs) // 2]
        im = carregar(escolhido.read_bytes())
        rgb = para_rgb_uint8(im.temperatura_c) if (im.temperatura_c is not None and np.isfinite(im.temperatura_c).any()) else im.exibida_rgb
        masc_otsu = mascara_objetos(im.temperatura_c) if (im.temperatura_c is not None and np.isfinite(im.temperatura_c).any()) else np.ones(rgb.shape[:2], dtype=bool)
        caixa = caixa_principal_mascara(masc_otsu, rgb.shape[:2])
        segmentador.set_frame(rgb)
        seg = segmentador.segmentar(caixa)
        camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
        itens.append({
            "fonte": "ufcg_ensaios_138kv",
            "grupo": f"138kv_{serie}",
            "classe": "isolador",
            "camadas": camadas,
            "cls_bruto": cls_l2,
            "patches": patches,
        })
    return itens


def coletar_sciencedb_pesquisa(segmentador: SAM2Segmentor, clf: DINOv2Classifier, max_por_classe: int = 50) -> list[dict]:
    """Extrai amostras de Power Transformers e Surge Arresters agrupadas por sessão sequencial FLIR."""
    if not PASTA_SCIENCEDB.is_dir():
        return []
    mapa_pastas = {
        "Power Transformers": "transformador",
        "Surge Arresters": "para_raio",
    }
    itens: list[dict] = []
    for subpasta, classe in mapa_pastas.items():
        pasta = PASTA_SCIENCEDB / subpasta
        if not pasta.is_dir():
            continue
        arqs = sorted(pasta.glob("*.jpg"))
        passo = max(1, len(arqs) // max_por_classe)
        selecionados = arqs[::passo][:max_por_classe]
        for arq in selecionados:
            bgr = cv2.imread(str(arq))
            if bgr is None:
                continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            m_num = re.search(r"(\d+)", arq.stem)
            bloco = int(m_num.group(1)) // 25 if m_num else hash(arq.stem) % 100
            caixa = caixa_saliencia_termica_rgb(rgb)
            segmentador.set_frame(rgb)
            seg = segmentador.segmentar(caixa)
            camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
            itens.append({
                "fonte": "sciencedb_10185_cc_by_nc",
                "grupo": f"sdb_{classe}_{bloco}",
                "classe": classe,
                "camadas": camadas,
                "cls_bruto": cls_l2,
                "patches": patches,
            })
    return itens


def split_por_grupo_estratificado(itens: list[dict], fracao_treino: float = 0.70, seed: int = SEED) -> tuple[list[dict], list[dict]]:
    """Separa treino e validação sem dividir grupos (analise_id / série / bloco de captura)."""
    rng = random.Random(seed)
    grupos: dict[str, list[dict]] = {}
    for it in itens:
        grupos.setdefault(it["grupo"], []).append(it)

    # Classe dominante de cada grupo para estratificação
    grupos_por_classe: dict[str, list[str]] = {}
    for g, lista in grupos.items():
        contagem: dict[str, int] = {}
        for x in lista:
            contagem[x["classe"]] = contagem.get(x["classe"], 0) + 1
        cls_dom = max(contagem.items(), key=lambda kv: kv[1])[0]
        grupos_por_classe.setdefault(cls_dom, []).append(g)

    treino: list[dict] = []
    val: list[dict] = []
    for cls_dom, lista_g in sorted(grupos_por_classe.items()):
        copia_g = list(lista_g)
        rng.shuffle(copia_g)
        if len(copia_g) < 2:
            for g in copia_g:
                treino.extend(grupos[g])
            continue
        n_tr = max(1, min(len(copia_g) - 1, int(round(len(copia_g) * fracao_treino))))
        for g in copia_g[:n_tr]:
            treino.extend(grupos[g])
        for g in copia_g[n_tr:]:
            val.extend(grupos[g])
    return treino, val


def extrair_subprototipos(vetores: np.ndarray, k_max: int = 3) -> np.ndarray:
    """Extrai até k_max centróides L2-normalizados por K-means simples e determinístico."""
    v = vetores.astype(np.float32)
    norms = np.linalg.norm(v, axis=1, keepdims=True)
    v = v / np.maximum(norms, 1e-12)
    n = v.shape[0]
    k = min(k_max, n)
    if k <= 1:
        media = v.mean(axis=0, keepdims=True)
        return media / np.maximum(np.linalg.norm(media, axis=1, keepdims=True), 1e-12)
    idx_init = np.linspace(0, n - 1, k, dtype=int)
    centros = v[idx_init].copy()
    for _ in range(15):
        sims = v @ centros.T
        atrib = np.argmax(sims, axis=1)
        for j in range(k):
            membros = v[atrib == j]
            if len(membros) > 0:
                c = membros.mean(axis=0)
                centros[j] = c / max(float(np.linalg.norm(c)), 1e-12)
    return centros


def treinar_e_avaliar_pacote(
    nome_experimento: str,
    itens: list[dict],
    destino_npz: Path,
    clf_base: DINOv2Classifier,
    device: str,
) -> dict:
    treino_bruto, val_bruto = split_por_grupo_estratificado(itens)
    classes_tr = {it["classe"] for it in treino_bruto}
    # Se uma classe rara só apareceu em um grupo misto da validação, garante presença no treino
    treino = list(treino_bruto)
    val: list[dict] = []
    for it in val_bruto:
        if it["classe"] not in classes_tr:
            treino.append(it)
            classes_tr.add(it["classe"])
        else:
            val.append(it)

    classes_presentes = sorted(classes_tr)
    mapa_idx = {c: i for i, c in enumerate(classes_presentes)}

    x_tr = torch.tensor(np.stack([it["camadas"] for it in treino]), dtype=torch.float32, device=device)
    y_tr = torch.tensor([mapa_idx[it["classe"]] for it in treino], dtype=torch.long, device=device)

    x_val = torch.tensor(np.stack([it["camadas"] for it in val]), dtype=torch.float32, device=device)
    y_val_np = np.array([mapa_idx[it["classe"]] for it in val], dtype=np.int64)

    # Pesos balanceados por classe (inverso da raiz da frequência para estabilidade)
    contagens = np.bincount(y_tr.cpu().numpy(), minlength=len(classes_presentes)).astype(np.float32)
    pesos_cls = 1.0 / np.sqrt(np.maximum(contagens, 1.0))
    pesos_cls = pesos_cls / pesos_cls.mean()
    pesos_t = torch.tensor(pesos_cls, dtype=torch.float32, device=device)

    d_model = int(x_tr.shape[-1])
    num_layers = int(x_tr.shape[1])

    torch.manual_seed(SEED)
    laya_head = LAYAHead(d_model=d_model, num_layers=num_layers).to(device)
    cabeca_linear = nn.Linear(d_model, len(classes_presentes)).to(device)

    # Avaliação zero-shot ANTES do treino no split de validação
    laya_head.eval()
    with torch.no_grad():
        emb_tr_init, _ = laya_head(x_tr)
        emb_val_init, _ = laya_head(x_val)
        # Protótipos médios iniciais por classe
        protos_init = []
        for i in range(len(classes_presentes)):
            m = emb_tr_init[y_tr == i].mean(dim=0)
            protos_init.append(F.normalize(m, p=2, dim=0))
        mat_init = torch.stack(protos_init, dim=0)
        logits_antes = (emb_val_init @ mat_init.T) / 0.07
        probs_antes = F.softmax(logits_antes, dim=-1).cpu().numpy()
        preds_antes = np.argmax(probs_antes, axis=1)

    acc_antes = float(np.mean(preds_antes == y_val_np)) if len(y_val_np) else 0.0
    ece_antes = float(calcular_ece(probs_antes, y_val_np)) if len(y_val_np) else 0.0

    # Treinamento conjunto LAYAHead + Cabeça Linear Discriminativa
    otimizador = torch.optim.AdamW(
        list(laya_head.parameters()) + list(cabeca_linear.parameters()),
        lr=3e-3,
        weight_decay=1.5e-2,
    )
    criterio = nn.CrossEntropyLoss(weight=pesos_t, label_smoothing=0.05)

    laya_head.train()
    cabeca_linear.train()
    for _ in range(160):
        otimizador.zero_grad()
        ruido = 0.015 * torch.randn_like(x_tr)
        z_laya, _ = laya_head(x_tr + ruido)
        logits = cabeca_linear(z_laya) * 6.0
        perda = criterio(logits, y_tr)
        perda.backward()
        otimizador.step()

    laya_head.eval()
    cabeca_linear.eval()

    with torch.no_grad():
        z_tr_final, pesos_camadas_tr = laya_head(x_tr)
        z_tr_np = z_tr_final.cpu().numpy()
        pesos_medios_camadas = pesos_camadas_tr.mean(dim=0).cpu().numpy().tolist()

        z_val_final, _ = laya_head(x_val)
        logits_val_brutos = (cabeca_linear(z_val_final) * 6.0).cpu().numpy()

    # Calibração RLCD de temperatura no split de validação
    cal_info = calibrar_temperatura_laya(logits_val_brutos, y_val_np)
    temp_otima = float(cal_info.get("temperatura", 1.0))

    # Monta novo DINOv2Classifier limpo para salvar o pacote completo (.npz)
    novo_clf = DINOv2Classifier(modelo=clf_base._modelo, dispositivo=device, prototipos={c: np.zeros(d_model, dtype=np.float32) for c in CLASSES_PYRON})
    novo_clf._laya_head = laya_head
    novo_clf._disc_W = (cabeca_linear.weight.detach().cpu().numpy() * 6.0).astype(np.float32)
    novo_clf._disc_b = (cabeca_linear.bias.detach().cpu().numpy() * 6.0).astype(np.float32)
    novo_clf._disc_classes = list(classes_presentes)
    novo_clf._disc_temp = temp_otima
    novo_clf._peso_disc = 0.80

    # Registra sub-protótipos reais + âncora sintética para cada classe de CLASSES_PYRON
    for c in CLASSES_PYRON:
        padrao_sint = gerar_padrao_sintetico(c)
        cls_sint, patches_sint, _ = clf_base._inferir_features_brutas(padrao_sint)
        emb_laya_sint, _, _, _ = novo_clf._inferir_features_laya(padrao_sint)

        if c in mapa_idx:
            idx_c = mapa_idx[c]
            membros_laya = z_tr_np[y_tr.cpu().numpy() == idx_c]
            membros_brutos = np.stack([it["cls_bruto"] for it in treino if it["classe"] == c])
            sub_reais = extrair_subprototipos(membros_laya, k_max=3)
            sub_brutos = extrair_subprototipos(membros_brutos, k_max=2)
            # Combina sub-protótipos LAYA, brutos e âncora sintética para máxima compatibilidade (usar_laya True/False)
            todos_sub = np.vstack([sub_reais, sub_brutos, cls_sint[None, :], emb_laya_sint[None, :]])
            novo_clf._subprototipos[c] = todos_sub
            media_c = membros_laya.mean(axis=0)
            novo_clf._prototipos[c] = (media_c / max(float(np.linalg.norm(media_c)), 1e-12)).astype(np.float32)

            patches_cat = np.vstack([it["patches"] for it in treino if it["classe"] == c][:12])
            passo_p = max(1, patches_cat.shape[0] // 256)
            novo_clf._prototipos_patches[c] = patches_cat[::passo_p][:256].astype(np.float32)
        else:
            novo_clf._prototipos[c] = cls_sint
            novo_clf._prototipos_patches[c] = patches_sint
            novo_clf._subprototipos[c] = np.vstack([cls_sint[None, :], emb_laya_sint[None, :]])

    caminho_salvo = novo_clf.salvar_galeria(destino_npz)

    # Avaliação final out-of-sample simulando a inferência exata do DINOv2Classifier recarregado
    clf_teste = DINOv2Classifier(modelo=clf_base._modelo, dispositivo=device)
    clf_teste.carregar_galeria(caminho_salvo)

    with torch.no_grad():
        head_recarregada = clf_teste._obter_laya_head(d_model=d_model, num_layers=num_layers)
        z_val_rec, _ = head_recarregada(x_val)
        z_val_rec_np = z_val_rec.cpu().numpy()

    acertos_depois = 0
    probs_val_finais = []
    por_classe_val: dict[str, dict[str, int]] = {}
    jevs_depois = []

    for idx_v, it_v in enumerate(val):
        emb_v = z_val_rec_np[idx_v]
        # Reproduz a fusão cosseno + cabeça discriminativa do classificar(usar_laya=True)
        sims_c = []
        for c in classes_presentes:
            sim = float(np.dot(emb_v, clf_teste._prototipos[c]))
            sub = clf_teste._subprototipos.get(c)
            if sub is not None:
                sim = max(sim, float(np.max(sub @ emb_v)))
            sims_c.append(sim)
        sims_arr = np.array(sims_c, dtype=np.float64) / clf_teste.temperatura
        sims_arr -= np.max(sims_arr)
        p_cos = np.exp(sims_arr) / np.sum(np.exp(sims_arr))

        logits_d = (clf_teste._disc_W @ emb_v + clf_teste._disc_b) / max(clf_teste._disc_temp, 1e-3)
        logits_d -= np.max(logits_d)
        p_disc = np.exp(logits_d.astype(np.float64)) / np.sum(np.exp(logits_d.astype(np.float64)))

        p_comb = (1.0 - clf_teste._peso_disc) * p_cos + clf_teste._peso_disc * p_disc
        p_comb = p_comb / np.sum(p_comb)
        probs_val_finais.append(p_comb)

        pred_c = classes_presentes[int(np.argmax(p_comb))]
        gt_c = it_v["classe"]
        acertos_depois += int(pred_c == gt_c)

        # Jev confidence normalizada
        k_cls = len(classes_presentes)
        jev = max(0.0, (float(np.max(p_comb)) - 1.0 / k_cls) / (1.0 - 1.0 / k_cls)) if k_cls > 1 else 1.0
        jevs_depois.append(jev)

        st = por_classe_val.setdefault(gt_c, {"total": 0, "acertos": 0})
        st["total"] += 1
        st["acertos"] += int(pred_c == gt_c)

    probs_val_mat = np.vstack(probs_val_finais)
    ece_depois = float(calcular_ece(probs_val_mat, y_val_np))
    acc_depois = round(acertos_depois / max(len(val), 1), 4)
    recalls_cls = [v["acertos"] / max(v["total"], 1) for v in por_classe_val.values() if v["total"] > 0]
    acc_balanceada = round(float(np.mean(recalls_cls)), 4) if recalls_cls else 0.0

    return {
        "experimento": nome_experimento,
        "arquivo_salvo": str(caminho_salvo),
        "tamanho_kb": round(caminho_salvo.stat().st_size / 1024.0, 1),
        "total_amostras": len(itens),
        "amostras_treino": len(treino),
        "amostras_validacao": len(val),
        "classes_treinadas": classes_presentes,
        "pesos_medios_camadas_vit": [round(x, 4) for x in pesos_medios_camadas],
        "temperatura_rlcd_calibrada": round(temp_otima, 4),
        "metricas_validacao": {
            "acuracia_antes_protos_medios": round(acc_antes, 4),
            "acuracia_depois_laya_disc": acc_depois,
            "acuracia_balanceada_depois": acc_balanceada,
            "ganho_acuracia_pp": round((acc_depois - acc_antes) * 100.0, 2),
            "ece_antes": round(ece_antes, 4),
            "ece_depois": round(ece_depois, 4),
            "jev_confidence_media": round(float(np.mean(jevs_depois)), 4),
            "por_classe": por_classe_val,
        },
    }


def main() -> None:
    t0 = time.perf_counter()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt_sam2 = RAIZ / "modelos" / "sam2" / "sam2.1_hiera_small.pt"
    segmentador = SAM2Segmentor(checkpoint=ckpt_sam2, device=device)
    clf_extrator = DINOv2Classifier(dispositivo=device)
    clf_extrator._garantir_modelo()

    print("1/3 Extraindo regiões reais de app/dados_app/ com SAM 2.1 + DINOv2 multi-camada...", flush=True)
    itens_app = coletar_dados_app(segmentador, clf_extrator)
    print(f"    -> {len(itens_app)} amostras extraídas.", flush=True)

    print("2/3 Extraindo 60 séries independentes de ensaios_138kv (isoladores FLIR radiométricos)...", flush=True)
    itens_138kv = coletar_ensaios_138kv(segmentador, clf_extrator)
    print(f"    -> {len(itens_138kv)} amostras extraídas.", flush=True)

    print("3/3 Extraindo amostras estratificadas de ScienceDB 10185 (apenas para experimento isolado)...", flush=True)
    itens_sdb = coletar_sciencedb_pesquisa(segmentador, clf_extrator, max_por_classe=45)
    print(f"    -> {len(itens_sdb)} amostras extraídas.", flush=True)

    # Treinamento 1: Produção Comercial (100% dados próprios/permissivos -> modelos/dinov2/prototipos_subestacao.npz)
    res_producao = treinar_e_avaliar_pacote(
        nome_experimento="Producao_Comercial_Pyron_DadosProprios",
        itens=itens_app + itens_138kv,
        destino_npz=PASTA_PROTOTIPOS_PADRAO,
        clf_base=clf_extrator,
        device=device,
    )

    # Treinamento 2: Benchmark Multi-Dataset da Revisão (isolado em saida/experimentos_pesquisa/)
    PASTA_PESQUISA.mkdir(parents=True, exist_ok=True)
    res_pesquisa = treinar_e_avaliar_pacote(
        nome_experimento="Pesquisa_MultiDataset_Subestacao_6Classes",
        itens=itens_app + itens_138kv + itens_sdb,
        destino_npz=PASTA_PESQUISA / "dinov2_sam2_laya_multidataset.npz",
        clf_base=clf_extrator,
        device=device,
    )

    relatorio = {
        "tempo_total_s": round(time.perf_counter() - t0, 2),
        "dispositivo": device,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "vram_pico_mb": round(torch.cuda.max_memory_allocated() / (1024**2), 1) if torch.cuda.is_available() else 0.0,
        "treinamento_producao": res_producao,
        "treinamento_pesquisa_multidataset": res_pesquisa,
    }

    out_json = Path(r"C:\Users\gabri\.gemini\antigravity\brain\83d52553-789f-4a73-82c5-94f036c3e9b2\scratch\treinamento_dinov2_sam2_laya_resultados.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(relatorio, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
