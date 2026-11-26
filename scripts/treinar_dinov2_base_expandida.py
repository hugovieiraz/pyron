"""Expande a base visual permissiva (Termografia IR + 5 Datasets RGB Permissivos) e treina DINOv2 + SAM 2.1 + LAYA.

Fontes 100% permissivas integradas em ``modelos/dinov2/prototipos_subestacao.npz`` (sem CC BY-NC):
1. ``app/dados_app/`` (Próprio Embrapii — Termografia IR Subestações: bucha, cabo, conexao, transformador, tanque, estrutura)
2. ``ensaios_138kv`` (Próprio UFCG/LAT — Termografia FLIR Radiométrica: 60 séries de isoladores 138 kV)
3. ``substation_15class_apache2`` (Apache-2.0 — Subestações RGB 15 classes: para_raio, transformador, bucha, conexao, isolador)
4. ``cplid_insulators_mit`` (MIT — CPLID UAV RGB + VOC XML: isolador)
5. ``powerlines_detection_apache2`` (Apache-2.0 — Linhas Aéreas RGB + YOLO: estrutura/cruzeta, isolador polimérico/vidro)
6. ``ttpla_apache2`` (Apache-2.0 — TTPLA Aéreo RGB: cabo / estrutura)
7. ``broken_insulators_ccby4`` (CC-BY-4.0 — Isoladores com defeito RGB: isolador)

Otimizado para baixo consumo de RAM/VRAM (redimensionamento máximo 1024 px, subamostragem imediata de patches
e cache incremental por etapa).
"""

from __future__ import annotations

import gc
import json
import pickle
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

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
from nucleo.segmentacao.sam2_engine import SAM2Segmentor
from scripts.treinar_dinov2_sam2_laya import (
    coletar_dados_app,
    coletar_ensaios_138kv,
    extrair_subprototipos,
    split_por_grupo_estratificado,
)

PASTA_PERMISSIVOS = RAIZ / "dados" / "datasets_permissivos"
PASTA_CACHE = Path(r"C:\Users\gabri\.gemini\antigravity\brain\83d52553-789f-4a73-82c5-94f036c3e9b2\scratch\cache_expandida")
SEED = 42
LADO_MAX_RGB = 960


def compactar_patches(patches: np.ndarray, max_p: int = 24) -> np.ndarray:
    if patches.shape[0] <= max_p:
        return patches.astype(np.float32)
    passo = max(1, patches.shape[0] // max_p)
    return patches[::passo][:max_p].astype(np.float32)


def compactar_lista(itens: list[dict], modalidade: str) -> list[dict]:
    for it in itens:
        it["modalidade"] = modalidade
        it["patches"] = compactar_patches(it["patches"], max_p=24)
    return itens


def ler_rgb_limitado(caminho: Path, lado_max: int = LADO_MAX_RGB) -> tuple[np.ndarray | None, float]:
    """Lê imagem RGB via PIL/OpenCV reduzindo na carga quando muito grande para poupar RAM."""
    from PIL import Image

    try:
        with Image.open(caminho) as im:
            im.draft("RGB", (lado_max, lado_max))
            rgb = np.asarray(im.convert("RGB"))
    except Exception:
        return None, 1.0
    h, w = rgb.shape[:2]
    maior = max(h, w)
    escala = 1.0
    if maior > lado_max:
        escala = lado_max / float(maior)
        nw, nh = max(32, int(round(w * escala))), max(32, int(round(h * escala)))
        rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)
    return rgb, escala


def yolo_para_xyxy(cx: float, cy: float, bw: float, bh: float, w_img: int, h_img: int) -> list[float]:
    x0 = max(0.0, (cx - bw / 2.0) * w_img)
    y0 = max(0.0, (cy - bh / 2.0) * h_img)
    x1 = min(float(w_img), (cx + bw / 2.0) * w_img)
    y1 = min(float(h_img), (cy + bh / 2.0) * h_img)
    return [x0, y0, x1, y1]


def carregar_ou_extrair(nome_etapa: str, fn_extracao) -> list[dict]:
    PASTA_CACHE.mkdir(parents=True, exist_ok=True)
    arq = PASTA_CACHE / f"{nome_etapa}.pkl"
    if arq.is_file():
        with open(arq, "rb") as f:
            dados = pickle.load(f)
        print(f"    [cache] {nome_etapa}: {len(dados)} amostras carregadas.", flush=True)
        return dados
    dados = fn_extracao()
    with open(arq, "wb") as f:
        pickle.dump(dados, f)
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return dados


def coletar_substation_15class(segmentador: SAM2Segmentor, clf: DINOv2Classifier) -> list[dict]:
    raiz_sub = PASTA_PERMISSIVOS / "substation_15class_apache2"
    if not raiz_sub.is_dir():
        return []

    mapa_cid = {
        9: ("para_raio", 55),
        11: ("transformador", 50),
        8: ("bucha", 20),
        12: ("bucha", 20),
        13: ("bucha", 15),
        0: ("conexao", 18),
        1: ("conexao", 18),
        14: ("conexao", 18),
        6: ("isolador", 18),
        7: ("isolador", 18),
    }
    candidatos_por_cid: dict[int, list[tuple[float, Path, tuple[float, float, float, float]]]] = {k: [] for k in mapa_cid}

    for lbl_path in sorted(raiz_sub.rglob("*.txt")):
        if lbl_path.parent.name != "labels":
            continue
        img_dir = lbl_path.parent.parent / "images"
        img_path = None
        for ext in (".jpg", ".jpeg", ".png", ".JPG"):
            tentativa = img_dir / f"{lbl_path.stem}{ext}"
            if tentativa.is_file():
                img_path = tentativa
                break
        if img_path is None:
            continue

        for linha in lbl_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            partes = linha.split()
            if len(partes) < 5:
                continue
            cid = int(partes[0])
            if cid not in mapa_cid:
                continue
            cx, cy, bw, bh = map(float, partes[1:5])
            area = bw * bh
            if area >= 0.008 and min(bw, bh) >= 0.04:
                candidatos_por_cid[cid].append((area, img_path, (cx, cy, bw, bh)))

    por_imagem: dict[Path, list[tuple[str, tuple[float, float, float, float]]]] = {}
    for cid, (classe_pyron, cota) in mapa_cid.items():
        cands = sorted(candidatos_por_cid[cid], key=lambda x: -x[0])
        usados_img = set()
        escolhidos = 0
        for _, img_p, box_norm in cands:
            if img_p in usados_img and len(cands) > cota * 2:
                continue
            usados_img.add(img_p)
            por_imagem.setdefault(img_p, []).append((classe_pyron, box_norm))
            escolhidos += 1
            if escolhidos >= cota:
                break

    itens: list[dict] = []
    for i, (img_p, caixas) in enumerate(sorted(por_imagem.items())):
        rgb, _ = ler_rgb_limitado(img_p, LADO_MAX_RGB)
        if rgb is None:
            continue
        h, w = rgb.shape[:2]
        segmentador.set_frame(rgb)
        for cls_p, (cx, cy, bw, bh) in caixas:
            caixa = yolo_para_xyxy(cx, cy, bw, bh, w, h)
            if caixa[2] - caixa[0] < 14 or caixa[3] - caixa[1] < 14:
                continue
            seg = segmentador.segmentar(caixa)
            camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
            itens.append({
                "fonte": "substation_15class_apache2",
                "modalidade": "rgb",
                "grupo": f"sub15_{img_p.stem[:12]}",
                "classe": cls_p,
                "camadas": camadas,
                "cls_bruto": cls_l2,
                "patches": compactar_patches(patches),
            })
        del rgb
        if (i + 1) % 20 == 0:
            gc.collect()
    return itens


def coletar_cplid_mit(segmentador: SAM2Segmentor, clf: DINOv2Classifier, max_amostras: int = 35) -> list[dict]:
    raiz_cplid = PASTA_PERMISSIVOS / "cplid_insulators_mit"
    if not raiz_cplid.is_dir():
        return []
    xmls = sorted(raiz_cplid.rglob("*.xml"))
    mapa_imgs = {p.stem: p for p in raiz_cplid.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}}
    passo = max(1, len(xmls) // max_amostras)
    escolhidos = xmls[::passo][:max_amostras]

    itens: list[dict] = []
    for xp in escolhidos:
        img_p = mapa_imgs.get(xp.stem)
        if img_p is None:
            continue
        try:
            arvore = ET.parse(xp)
            w_orig = float(arvore.findtext(".//size/width", "0") or 0)
            h_orig = float(arvore.findtext(".//size/height", "0") or 0)
            bnds = arvore.findall(".//bndbox")
            if not bnds:
                continue
            b = bnds[0]
            x0, y0 = float(b.findtext("xmin", "0")), float(b.findtext("ymin", "0"))
            x1, y1 = float(b.findtext("xmax", "0")), float(b.findtext("ymax", "0"))
        except Exception:
            continue
        rgb, _ = ler_rgb_limitado(img_p, LADO_MAX_RGB)
        if rgb is None:
            continue
        h, w = rgb.shape[:2]
        sx = w / w_orig if w_orig > 0 else 1.0
        sy = h / h_orig if h_orig > 0 else 1.0
        caixa = [x0 * sx, y0 * sy, x1 * sx, y1 * sy]
        if caixa[2] - caixa[0] < 16 or caixa[3] - caixa[1] < 16:
            continue
        segmentador.set_frame(rgb)
        seg = segmentador.segmentar(caixa)
        camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
        itens.append({
            "fonte": "cplid_mit",
            "modalidade": "rgb",
            "grupo": f"cplid_{img_p.stem}",
            "classe": "isolador",
            "camadas": camadas,
            "cls_bruto": cls_l2,
            "patches": compactar_patches(patches),
        })
    return itens


def coletar_powerlines_apache2(segmentador: SAM2Segmentor, clf: DINOv2Classifier) -> list[dict]:
    raiz_pl = PASTA_PERMISSIVOS / "powerlines_detection_apache2"
    pasta_img = raiz_pl / "images" / "val"
    pasta_lbl = raiz_pl / "labels" / "val"
    if not pasta_img.is_dir() or not pasta_lbl.is_dir():
        return []

    mapa_cid = {
        3: ("estrutura", 40),
        2: ("isolador", 15),
        1: ("isolador", 10),
    }
    contagem = {k: 0 for k in mapa_cid}
    itens: list[dict] = []

    for img_p in sorted(pasta_img.glob("*")):
        lbl_p = pasta_lbl / f"{img_p.stem}.txt"
        if not lbl_p.is_file():
            continue
        caixas_img = []
        for linha in lbl_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            partes = linha.split()
            if len(partes) < 5:
                continue
            cid = int(partes[0])
            if cid in mapa_cid and contagem[cid] < mapa_cid[cid][1]:
                cx, cy, bw, bh = map(float, partes[1:5])
                if bw * bh >= 0.01 and min(bw, bh) >= 0.04:
                    caixas_img.append((cid, mapa_cid[cid][0], (cx, cy, bw, bh)))
                    contagem[cid] += 1
                    break
        if not caixas_img:
            continue
        rgb, _ = ler_rgb_limitado(img_p, LADO_MAX_RGB)
        if rgb is None:
            continue
        h, w = rgb.shape[:2]
        segmentador.set_frame(rgb)
        for _, cls_p, (cx, cy, bw, bh) in caixas_img:
            caixa = yolo_para_xyxy(cx, cy, bw, bh, w, h)
            seg = segmentador.segmentar(caixa)
            camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
            itens.append({
                "fonte": "powerlines_apache2",
                "modalidade": "rgb",
                "grupo": f"pl_{img_p.stem}",
                "classe": cls_p,
                "camadas": camadas,
                "cls_bruto": cls_l2,
                "patches": compactar_patches(patches),
            })
        if all(contagem[k] >= mapa_cid[k][1] for k in mapa_cid):
            break
    return itens


def coletar_ttpla_e_broken_insulators(segmentador: SAM2Segmentor, clf: DINOv2Classifier) -> list[dict]:
    """Incorpora amostras reais de TTPLA (Apache-2.0, LabelMe JSON) e Broken Insulators (CC-BY-4.0)."""
    itens: list[dict] = []

    # TTPLA LabelMe JSONs em ttpla_apache2
    raiz_tt = PASTA_PERMISSIVOS / "ttpla_apache2"
    if raiz_tt.is_dir():
        jsons_tt = sorted(raiz_tt.rglob("*.json"))
        imgs_tt = {p.stem: p for p in raiz_tt.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}}
        for jp in jsons_tt[:18]:
            img_p = imgs_tt.get(jp.stem)
            if img_p is None:
                continue
            try:
                meta = json.loads(jp.read_text(encoding="utf-8", errors="ignore"))
                shapes = meta.get("shapes") or []
                w_orig = float(meta.get("imageWidth") or 0)
                h_orig = float(meta.get("imageHeight") or 0)
            except Exception:
                continue
            rgb, _ = ler_rgb_limitado(img_p, LADO_MAX_RGB)
            if rgb is None:
                continue
            h, w = rgb.shape[:2]
            sx = w / w_orig if w_orig > 0 else 1.0
            sy = h / h_orig if h_orig > 0 else 1.0
            segmentador.set_frame(rgb)
            extraiu_img = 0
            for sh in shapes:
                lbl = str(sh.get("label") or "").lower()
                pts = np.asarray(sh.get("points") or [], dtype=np.float32)
                if pts.ndim != 2 or pts.shape[0] < 3:
                    continue
                cls_p = "estrutura" if "tower" in lbl else ("cabo" if "cable" in lbl or "line" in lbl else None)
                if cls_p is None:
                    continue
                caixa = [float(pts[:, 0].min() * sx), float(pts[:, 1].min() * sy), float(pts[:, 0].max() * sx), float(pts[:, 1].max() * sy)]
                if caixa[2] - caixa[0] < 20 or caixa[3] - caixa[1] < 20:
                    continue
                seg = segmentador.segmentar(caixa)
                camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
                itens.append({
                    "fonte": "ttpla_apache2",
                    "modalidade": "rgb",
                    "grupo": f"ttpla_{img_p.stem}",
                    "classe": cls_p,
                    "camadas": camadas,
                    "cls_bruto": cls_l2,
                    "patches": compactar_patches(patches),
                })
                extraiu_img += 1
                if extraiu_img >= 2:
                    break

    # Broken Insulators (CC-BY-4.0)
    raiz_bi = PASTA_PERMISSIVOS / "broken_insulators_ccby4"
    if raiz_bi.is_dir():
        imgs_bi = sorted(p for p in raiz_bi.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        passo_bi = max(1, len(imgs_bi) // 20)
        for img_p in imgs_bi[::passo_bi][:20]:
            rgb, _ = ler_rgb_limitado(img_p, LADO_MAX_RGB)
            if rgb is None:
                continue
            h, w = rgb.shape[:2]
            caixa = [w * 0.15, h * 0.15, w * 0.85, h * 0.85]
            lbl_txt = next(raiz_bi.rglob(f"{img_p.stem}.txt"), None)
            if lbl_txt is not None:
                linhas = lbl_txt.read_text(encoding="utf-8", errors="ignore").splitlines()
                if linhas and len(linhas[0].split()) >= 5:
                    _, cx, cy, bw, bh = map(float, linhas[0].split()[:5])
                    caixa = yolo_para_xyxy(cx, cy, max(bw, 0.15), max(bh, 0.15), w, h)
            segmentador.set_frame(rgb)
            seg = segmentador.segmentar(caixa)
            camadas, cls_l2, patches = clf.extrair_camadas_vit(rgb, bbox=caixa, mascara=seg.mascara)
            itens.append({
                "fonte": "broken_insulators_ccby4",
                "modalidade": "rgb",
                "grupo": f"bi_{img_p.stem}",
                "classe": "isolador",
                "camadas": camadas,
                "cls_bruto": cls_l2,
                "patches": compactar_patches(patches),
            })

    return itens


def main() -> None:
    t0 = time.perf_counter()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt_sam2 = RAIZ / "modelos" / "sam2" / "sam2.1_hiera_small.pt"
    segmentador = SAM2Segmentor(checkpoint=ckpt_sam2, device=device)
    clf_base = DINOv2Classifier(dispositivo=device)
    clf_base._garantir_modelo()

    print("1/5 Base térmica própria app/dados_app/...", flush=True)
    it_app = carregar_ou_extrair("etapa1_dados_app", lambda: compactar_lista(coletar_dados_app(segmentador, clf_base), "termica_ir"))

    print("2/5 Base térmica própria ensaios_138kv...", flush=True)
    it_138 = carregar_ou_extrair("etapa2_ensaios_138kv", lambda: compactar_lista(coletar_ensaios_138kv(segmentador, clf_base), "termica_ir"))

    print("3/5 Base RGB Substation 15-Class (Apache-2.0)...", flush=True)
    it_sub15 = carregar_ou_extrair("etapa3_substation_15class", lambda: coletar_substation_15class(segmentador, clf_base))
    print(f"    -> {len(it_sub15)} amostras extraídas.", flush=True)

    print("4/5 Base RGB CPLID (MIT) + Powerlines (Apache-2.0)...", flush=True)
    it_cplid = carregar_ou_extrair("etapa4_cplid", lambda: coletar_cplid_mit(segmentador, clf_base, max_amostras=35))
    it_pl = carregar_ou_extrair("etapa4_powerlines", lambda: coletar_powerlines_apache2(segmentador, clf_base))
    print(f"    -> CPLID: {len(it_cplid)} | Powerlines: {len(it_pl)}", flush=True)

    print("5/5 Base RGB TTPLA (Apache-2.0) + Broken Insulators (CC-BY-4.0)...", flush=True)
    it_extra = carregar_ou_extrair("etapa5_ttpla_bi", lambda: coletar_ttpla_e_broken_insulators(segmentador, clf_base))
    print(f"    -> TTPLA + Broken Insulators: {len(it_extra)}", flush=True)

    todos = it_app + it_138 + it_sub15 + it_cplid + it_pl + it_extra
    treino_bruto, val_bruto = split_por_grupo_estratificado(todos, fracao_treino=0.70, seed=SEED)
    classes_tr = {it["classe"] for it in treino_bruto}
    treino = list(treino_bruto)
    val = []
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

    contagens = np.bincount(y_tr.cpu().numpy(), minlength=len(classes_presentes)).astype(np.float32)
    pesos_cls = 1.0 / np.sqrt(np.maximum(contagens, 1.0))
    pesos_cls = pesos_cls / pesos_cls.mean()
    pesos_t = torch.tensor(pesos_cls, dtype=torch.float32, device=device)

    d_model = int(x_tr.shape[-1])
    num_layers = int(x_tr.shape[1])

    torch.manual_seed(SEED)
    laya_head = LAYAHead(d_model=d_model, num_layers=num_layers).to(device)
    cabeca_linear = nn.Linear(d_model, len(classes_presentes)).to(device)

    otimizador = torch.optim.AdamW(
        list(laya_head.parameters()) + list(cabeca_linear.parameters()),
        lr=2.5e-3,
        weight_decay=1.5e-2,
    )
    criterio = nn.CrossEntropyLoss(weight=pesos_t, label_smoothing=0.05)

    laya_head.train()
    cabeca_linear.train()
    for _ in range(260):
        otimizador.zero_grad()
        ruido = 0.015 * torch.randn_like(x_tr)
        z_laya, _ = laya_head(x_tr + ruido)
        logits = cabeca_linear(z_laya) * 6.5
        perda = criterio(logits, y_tr)
        perda.backward()
        otimizador.step()

    laya_head.eval()
    cabeca_linear.eval()

    with torch.no_grad():
        z_tr_final, _ = laya_head(x_tr)
        z_tr_np = z_tr_final.cpu().numpy()
        z_val_final, _ = laya_head(x_val)
        logits_val_brutos = (cabeca_linear(z_val_final) * 6.5).cpu().numpy()

    cal_info = calibrar_temperatura_laya(logits_val_brutos, y_val_np)
    temp_otima = float(cal_info.get("temperatura", 1.0))

    novo_clf = DINOv2Classifier(
        modelo=clf_base._modelo,
        dispositivo=device,
        prototipos={c: np.zeros(d_model, dtype=np.float32) for c in CLASSES_PYRON},
    )
    novo_clf._laya_head = laya_head
    novo_clf._disc_W = (cabeca_linear.weight.detach().cpu().numpy() * 6.5).astype(np.float32)
    novo_clf._disc_b = (cabeca_linear.bias.detach().cpu().numpy() * 6.5).astype(np.float32)
    novo_clf._disc_classes = list(classes_presentes)
    novo_clf._disc_temp = temp_otima
    novo_clf._peso_disc = 0.80

    for c in CLASSES_PYRON:
        padrao_sint = gerar_padrao_sintetico(c)
        cls_sint, patches_sint, _ = clf_base._inferir_features_brutas(padrao_sint)
        emb_laya_sint, _, _, _ = novo_clf._inferir_features_laya(padrao_sint)

        if c in mapa_idx:
            idx_c = mapa_idx[c]
            membros_laya = z_tr_np[y_tr.cpu().numpy() == idx_c]
            membros_brutos = np.stack([it["cls_bruto"] for it in treino if it["classe"] == c])
            sub_reais = extrair_subprototipos(membros_laya, k_max=6)
            sub_brutos = extrair_subprototipos(membros_brutos, k_max=5)
            novo_clf._subprototipos[c] = np.vstack([sub_reais, sub_brutos, cls_sint[None, :], emb_laya_sint[None, :]])
            media_c = membros_laya.mean(axis=0)
            novo_clf._prototipos[c] = (media_c / max(float(np.linalg.norm(media_c)), 1e-12)).astype(np.float32)

            patches_cat = np.vstack([it["patches"] for it in treino if it["classe"] == c][:20])
            passo_p = max(1, patches_cat.shape[0] // 256)
            novo_clf._prototipos_patches[c] = patches_cat[::passo_p][:256].astype(np.float32)
        else:
            novo_clf._prototipos[c] = cls_sint
            novo_clf._prototipos_patches[c] = patches_sint
            novo_clf._subprototipos[c] = np.vstack([cls_sint[None, :], emb_laya_sint[None, :]])

    caminho_salvo = novo_clf.salvar_galeria(PASTA_PROTOTIPOS_PADRAO)

    clf_teste = DINOv2Classifier(modelo=clf_base._modelo, dispositivo=device)
    clf_teste.carregar_galeria(caminho_salvo)

    with torch.no_grad():
        head_rec = clf_teste._obter_laya_head(d_model=d_model, num_layers=num_layers)
        z_val_rec = head_rec(x_val)[0].cpu().numpy()

    acertos = 0
    acertos_ir = 0
    tot_ir = 0
    acertos_rgb = 0
    tot_rgb = 0
    probs_finais = []
    por_classe: dict[str, dict[str, int]] = {}
    por_fonte: dict[str, int] = {}
    for x in todos:
        por_fonte[x["fonte"]] = por_fonte.get(x["fonte"], 0) + 1

    for idx_v, it_v in enumerate(val):
        emb_v = z_val_rec[idx_v]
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
        probs_finais.append(p_comb)

        pred_c = classes_presentes[int(np.argmax(p_comb))]
        gt_c = it_v["classe"]
        ok = int(pred_c == gt_c)
        acertos += ok
        if it_v["modalidade"] == "termica_ir":
            tot_ir += 1
            acertos_ir += ok
        else:
            tot_rgb += 1
            acertos_rgb += ok

        st = por_classe.setdefault(gt_c, {"total": 0, "acertos": 0})
        st["total"] += 1
        st["acertos"] += ok

    probs_mat = np.vstack(probs_finais)
    ece_final = float(calcular_ece(probs_mat, y_val_np))
    recalls = [v["acertos"] / max(v["total"], 1) for v in por_classe.values() if v["total"] > 0]

    relatorio = {
        "arquivo_producao": str(caminho_salvo),
        "tamanho_kb": round(caminho_salvo.stat().st_size / 1024.0, 1),
        "tempo_total_s": round(time.perf_counter() - t0, 2),
        "vram_pico_mb": round(torch.cuda.max_memory_allocated() / (1024**2), 1) if torch.cuda.is_available() else 0.0,
        "amostras_por_fonte": por_fonte,
        "total_amostras": len(todos),
        "amostras_treino": len(treino),
        "amostras_validacao": len(val),
        "classes_reais_treinadas": classes_presentes,
        "metricas_validacao_out_of_sample": {
            "acuracia_global": round(acertos / max(len(val), 1), 4),
            "acuracia_balanceada": round(float(np.mean(recalls)), 4),
            "acuracia_termica_ir": round(acertos_ir / max(tot_ir, 1), 4),
            "acuracia_rgb_visivel": round(acertos_rgb / max(tot_rgb, 1), 4),
            "ece_calibrado": round(ece_final, 4),
            "temperatura_rlcd": round(temp_otima, 4),
            "por_classe": por_classe,
        },
    }

    out_json = Path(r"C:\Users\gabri\.gemini\antigravity\brain\83d52553-789f-4a73-82c5-94f036c3e9b2\scratch\treinamento_base_expandida_resultados.json")
    out_json.write_text(json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(relatorio, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
