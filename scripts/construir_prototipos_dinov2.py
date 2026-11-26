"""Constrói ``modelos/dinov2/prototipos_subestacao.npz`` a partir de recortes reais mascarados pelo SAM 2.

Executa split estratificado treino/validação (70%/30%) sobre as regiões reais validadas em
``app/dados_app/inspecoes.sqlite``, extrai embeddings ``[CLS]`` e ``patches`` do DINOv2 sobre
máscaras SAM 2.1, registra os protótipos de treino em ``modelos/dinov2/prototipos_subestacao.npz``
e mede o ganho de acurácia out-of-sample na validação.
"""

from __future__ import annotations

import json
import random
import sqlite3
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from nucleo.classificacao.dinov2_engine import (
    CLASSES_PYRON,
    PASTA_PROTOTIPOS_PADRAO,
    DINOv2Classifier,
)
from nucleo.detectores.sam2_dinov2 import fundir_scores_dnoctis
from nucleo.segmentacao.sam2_engine import SAM2Segmentor, para_rgb_uint8

PASTA_DADOS = RAIZ / "app" / "dados_app"
DB_PATH = PASTA_DADOS / "inspecoes.sqlite"
SEED = 42
FRACAO_TREINO = 0.70


def carregar_imagem(analise_id: str) -> np.ndarray | None:
    npy_path = PASTA_DADOS / "matrizes" / f"{analise_id}.npy"
    jpg_path = PASTA_DADOS / "imagens" / f"{analise_id}.jpg"
    if npy_path.is_file():
        temp = np.load(npy_path).astype(np.float32)
        if np.isfinite(temp).any():
            return para_rgb_uint8(temp)
    if jpg_path.is_file():
        bgr = cv2.imread(str(jpg_path))
        if bgr is not None:
            return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return None


def split_estratificado(
    registros: list[dict],
    fracao_treino: float = FRACAO_TREINO,
    seed: int = SEED,
) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    por_classe: dict[str, list[dict]] = {}
    for r in registros:
        por_classe.setdefault(r["classe"], []).append(r)

    treino: list[dict] = []
    validacao: list[dict] = []
    for classe, itens in sorted(por_classe.items()):
        copia = list(itens)
        rng.shuffle(copia)
        if len(copia) < 2:
            treino.extend(copia)
            continue
        n_treino = max(1, min(len(copia) - 1, int(round(len(copia) * fracao_treino))))
        treino.extend(copia[:n_treino])
        validacao.extend(copia[n_treino:])
    return treino, validacao


def avaliar_split(
    clf: DINOv2Classifier,
    amostras: list[dict],
    usar_mascara: bool = True,
) -> dict:
    acertos = 0
    acertos_dnoctis = 0
    jevs: list[float] = []
    rotas = {"auto": 0, "review": 0}
    por_classe: dict[str, dict[str, int]] = {}

    for item in amostras:
        gt = item["classe"]
        mascara = item["mascara"] if usar_mascara else None
        res = clf.classificar(item["rgb"], bbox=item["caixa"], mascara=mascara, usar_laya=True)
        pred = res.get("classe", "desconhecido")
        laya = res.get("laya") or {}
        jev = float(laya.get("jev_confidence", res.get("confianca", 0.0)))
        rota = laya.get("route", "review")
        jevs.append(jev)
        rotas[rota] = rotas.get(rota, 0) + 1

        caixa = item["caixa"]
        bw = max(1.0, caixa[2] - caixa[0])
        bh = max(1.0, caixa[3] - caixa[1])
        razao = max(bw, bh) / max(min(bw, bh), 1.0)
        probs = res.get("probabilidades") or {pred: float(res.get("confianca", 0.5))}
        dnoctis = fundir_scores_dnoctis(
            scores_visuais=probs,
            razao_aspecto=razao,
            estatisticas_termicas={"t_max": item["t_max"], "t_med": item["t_med"]},
            usar_laya=True,
        )
        pred_dn = dnoctis.get("classe", pred)

        acertos += int(pred == gt)
        acertos_dnoctis += int(pred_dn == gt)
        st = por_classe.setdefault(gt, {"total": 0, "acertos": 0, "acertos_dnoctis": 0})
        st["total"] += 1
        st["acertos"] += int(pred == gt)
        st["acertos_dnoctis"] += int(pred_dn == gt)

    n = max(len(amostras), 1)
    return {
        "total": len(amostras),
        "acuracia": round(acertos / n, 4),
        "acuracia_dnoctis": round(acertos_dnoctis / n, 4),
        "jev_confidence_media": round(float(np.mean(jevs)), 4) if jevs else 0.0,
        "rotas": rotas,
        "por_classe": por_classe,
    }


def main() -> None:
    t_inicio = time.perf_counter()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT r.analise_id, r.classe, r.x0, r.y0, r.x1, r.y1, r.t_max, r.t_med "
        "FROM regioes r "
        "WHERE r.classe IN ('bucha', 'cabo', 'conexao', 'transformador', 'isolador', 'tanque', 'estrutura', 'para_raio', 'radiador')"
    ).fetchall()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt_sam2 = RAIZ / "modelos" / "sam2" / "sam2.1_hiera_small.pt"
    segmentador = SAM2Segmentor(checkpoint=ckpt_sam2, device=device)

    # Agrupa por imagem para reutilizar set_frame(rgb)
    por_imagem: dict[str, list[dict]] = {}
    for r in rows:
        if r["classe"] not in CLASSES_PYRON:
            continue
        if float(r["x1"]) <= float(r["x0"]) + 2 or float(r["y1"]) <= float(r["y0"]) + 2:
            continue
        por_imagem.setdefault(r["analise_id"], []).append(dict(r))

    amostras: list[dict] = []
    for aid, regs in por_imagem.items():
        rgb = carregar_imagem(aid)
        if rgb is None:
            continue
        segmentador.set_frame(rgb)
        for r in regs:
            caixa = [float(r["x0"]), float(r["y0"]), float(r["x1"]), float(r["y1"])]
            seg = segmentador.segmentar(caixa)
            amostras.append({
                "analise_id": aid,
                "classe": r["classe"],
                "rgb": rgb,
                "caixa": caixa,
                "mascara": seg.mascara,
                "t_max": float(r["t_max"] or 35.0),
                "t_med": float(r["t_med"] or 30.0),
            })

    treino, validacao = split_estratificado(amostras)
    print(f"Amostras totais: {len(amostras)} | Treino: {len(treino)} | Validação: {len(validacao)}")

    # 1. Baseline antes dos protótipos reais (forçando sem carregar arquivo salvo)
    clf_antes = DINOv2Classifier(dispositivo=device)
    antes_val = avaliar_split(clf_antes, validacao, usar_mascara=True)

    # 2. Novo classificador populado apenas com o split de treino mascarado pelo SAM 2
    clf_novo = DINOv2Classifier(dispositivo=device)
    clf_novo._garantir_modelo()
    # Limpa protótipos sintéticos para as classes presentes no treino real, mantendo fallback para ausentes
    classes_treino = {it["classe"] for it in treino}
    for c in classes_treino:
        clf_novo._prototipos.pop(c, None)
        clf_novo._prototipos_patches.pop(c, None)

    for it in treino:
        feats = clf_novo.extrair_features_completas(it["rgb"], bbox=it["caixa"], mascara=it["mascara"])
        clf_novo.registrar_prototipo(classe=it["classe"], embedding=feats["cls"], patches=feats["patches"])

    destino = clf_novo.salvar_galeria(PASTA_PROTOTIPOS_PADRAO)

    # 3. Validação out-of-sample recarregando o .npz salvo
    clf_validado = DINOv2Classifier(dispositivo=device)
    carregou = clf_validado.carregar_galeria(destino)
    depois_val_sam2 = avaliar_split(clf_validado, validacao, usar_mascara=True)
    depois_val_caixa = avaliar_split(clf_validado, validacao, usar_mascara=False)

    relatorio = {
        "arquivo_prototipos": str(destino),
        "carregou_galeria": carregou,
        "tamanho_kb": round(destino.stat().st_size / 1024.0, 1),
        "classes_no_arquivo": sorted(clf_validado.prototipos.keys()),
        "amostras_treino": len(treino),
        "amostras_validacao": len(validacao),
        "antes_baseline_validacao_sam2": antes_val,
        "depois_prototipos_validacao_sam2": depois_val_sam2,
        "depois_prototipos_validacao_caixa": depois_val_caixa,
        "tempo_total_s": round(time.perf_counter() - t_inicio, 2),
    }

    out_json = Path(r"C:\Users\gabri\.gemini\antigravity\brain\83d52553-789f-4a73-82c5-94f036c3e9b2\scratch\prototipos_dinov2_validacao.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(relatorio, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
