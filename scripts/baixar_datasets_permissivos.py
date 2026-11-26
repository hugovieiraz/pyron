"""Baixa e descompacta os datasets públicos permissivos (Apache-2.0 / MIT / CC-BY-4.0) para o Pyron.

Todos os datasets baixados aqui foram auditados quanto à licença a partir da base do
*Artigo de Revisão - VC aplicada a Sistemas Elétricos*, excluindo qualquer base com cláusula
NonCommercial (como InsPLAD CC BY-NC 3.0, CableInspect-AD CC BY-NC-SA 4.0 e ScienceDB 10185 CC BY-NC-SA 4.0).

Destino local (fora do git por ``.gitignore``): ``dados/datasets_permissivos/``
"""

from __future__ import annotations

import json
import time
import urllib.request
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download, snapshot_download

RAIZ = Path(__file__).resolve().parents[1]
DESTINO_RAIZ = RAIZ / "dados" / "datasets_permissivos"


def descompactar(zip_path: Path, pasta_destino: Path) -> int:
    pasta_destino.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        membros = zf.namelist()
        zf.extractall(pasta_destino)
    return len(membros)


def contar_imagens(pasta: Path) -> int:
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    return sum(1 for p in pasta.rglob("*") if p.is_file() and p.suffix.lower() in exts)


def main() -> None:
    DESTINO_RAIZ.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    manifesto: dict[str, dict] = {}

    # 1. Substation 15-Class (Gomes et al., 2023 / AndrzejDD mirror — Apache-2.0 / CC-BY-4.0)
    p_sub = DESTINO_RAIZ / "substation_15class_apache2"
    p_sub.mkdir(parents=True, exist_ok=True)
    if contar_imagens(p_sub) < 2000:
        print("[1/5] Baixando 15-Class Substation Equipment (Apache-2.0) — val.zip + test.zip...", flush=True)
        for arq in ("README.md", "dataset.yaml", "val.zip", "test.zip"):
            caminho = Path(
                hf_hub_download(
                    repo_id="AndrzejDD/15-class-Substation-Equipment",
                    repo_type="dataset",
                    filename=arq,
                    local_dir=p_sub,
                )
            )
            if arq.endswith(".zip"):
                sub_nome = arq[:-4]
                alvo_ext = p_sub / sub_nome
                if not alvo_ext.exists() or contar_imagens(alvo_ext) == 0:
                    print(f"      Descompactando {arq}...", flush=True)
                    descompactar(caminho, p_sub)
    n_sub = contar_imagens(p_sub)
    print(f"[1/5] 15-Class Substation: {n_sub} imagens prontas.", flush=True)
    manifesto["substation_15class_apache2"] = {
        "origem": "https://huggingface.co/datasets/AndrzejDD/15-class-Substation-Equipment",
        "artigo_doi": "https://doi.org/10.3390/data8070118",
        "licenca": "Apache-2.0 / CC-BY-4.0",
        "imagens_locais": n_sub,
        "modalidade": "RGB Subestação (15 classes)",
    }

    # 2. CPLID InsulatorDataSet (Tao et al., 2018 / introvoyz043 — MIT)
    p_cplid = DESTINO_RAIZ / "cplid_insulators_mit"
    if contar_imagens(p_cplid) < 800:
        print("[2/5] Baixando CPLID InsulatorDataSet (MIT)...", flush=True)
        snapshot_download(
            repo_id="introvoyz043/InsulatorDataSet",
            repo_type="dataset",
            local_dir=p_cplid,
            max_workers=12,
        )
        for zp in list(p_cplid.rglob("*.zip")):
            descompactar(zp, zp.parent / zp.stem)
    n_cplid = contar_imagens(p_cplid)
    print(f"[2/5] CPLID Insulators (MIT): {n_cplid} imagens prontas.", flush=True)
    manifesto["cplid_insulators_mit"] = {
        "origem": "https://huggingface.co/datasets/introvoyz043/InsulatorDataSet",
        "artigo_doi": "https://doi.org/10.1109/tsmc.2018.2871750",
        "licenca": "MIT",
        "imagens_locais": n_cplid,
        "modalidade": "RGB UAV Isoladores + VOC XML",
    }

    # 3. Powerlines-detection (ToXiN0 — Apache-2.0, sincroniza labels das imagens baixadas)
    print("[3/5] Sincronizando metadados e labels de Powerlines-detection (Apache-2.0)...", flush=True)
    p_pl = DESTINO_RAIZ / "powerlines_detection_apache2"
    p_pl.mkdir(parents=True, exist_ok=True)
    for arq_meta in ("README.md", "dataset.yaml"):
        if not (p_pl / arq_meta).is_file():
            hf_hub_download(repo_id="ToXiN0/Powerlines-detection", repo_type="dataset", filename=arq_meta, local_dir=p_pl)
    imgs_pl = sorted((p_pl / "images" / "val").glob("*")) if (p_pl / "images" / "val").is_dir() else []
    padroes_lbl = [f"labels/val/{im.stem}.txt" for im in imgs_pl if not (p_pl / "labels" / "val" / f"{im.stem}.txt").is_file()]
    if padroes_lbl:
        snapshot_download(
            repo_id="ToXiN0/Powerlines-detection",
            repo_type="dataset",
            local_dir=p_pl,
            allow_patterns=padroes_lbl,
            max_workers=12,
        )
    n_pl = contar_imagens(p_pl)
    print(f"      -> Concluído: {n_pl} imagens + labels em {p_pl.name}", flush=True)
    manifesto["powerlines_detection_apache2"] = {
        "origem": "https://huggingface.co/datasets/ToXiN0/Powerlines-detection",
        "licenca": "Apache-2.0",
        "imagens_locais": n_pl,
        "modalidade": "RGB UAV Isoladores Poliméricos/Vidro, Cruzetas e Amortecedores",
    }

    # 4. TTPLA Oficial (Abdelfattah et al., 2021 — R3ab/ttpla_dataset — Apache-2.0)
    print("[4/5] Baixando repositório oficial TTPLA (Apache-2.0)...", flush=True)
    p_ttpla = DESTINO_RAIZ / "ttpla_apache2"
    p_ttpla.mkdir(parents=True, exist_ok=True)
    zip_ttpla = p_ttpla / "ttpla_master.zip"
    if not zip_ttpla.is_file():
        req = urllib.request.Request(
            "https://codeload.github.com/R3ab/ttpla_dataset/zip/refs/heads/master",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp, open(zip_ttpla, "wb") as out:
            out.write(resp.read())
        descompactar(zip_ttpla, p_ttpla)
    n_ttpla = contar_imagens(p_ttpla)
    print(f"      -> Concluído: {n_ttpla} imagens de amostra/scripts em {p_ttpla.name}", flush=True)
    manifesto["ttpla_apache2"] = {
        "origem": "https://github.com/R3ab/ttpla_dataset",
        "artigo_doi": "https://doi.org/10.1007/978-3-030-69544-6_36",
        "licenca": "Apache-2.0",
        "imagens_locais": n_ttpla,
        "modalidade": "RGB Aéreo Torres e Cabos Condutores",
    }

    # 5. Broken Insulators Detection (Silera — CC-BY-4.0)
    print("[5/5] Baixando Broken Insulators Detection (CC-BY-4.0)...", flush=True)
    p_sil = DESTINO_RAIZ / "broken_insulators_ccby4"
    p_sil.mkdir(parents=True, exist_ok=True)
    z_sil = Path(
        hf_hub_download(
            repo_id="silera/broken-insulators-synthetic-detection",
            repo_type="dataset",
            filename="broken_insulators_dataset.zip",
            local_dir=p_sil,
        )
    )
    if contar_imagens(p_sil) == 0:
        descompactar(z_sil, p_sil / "extraido")
    n_sil = contar_imagens(p_sil)
    print(f"      -> Concluído: {n_sil} imagens em {p_sil.name}", flush=True)
    manifesto["broken_insulators_ccby4"] = {
        "origem": "https://huggingface.co/datasets/silera/broken-insulators-synthetic-detection",
        "licenca": "CC-BY-4.0",
        "imagens_locais": n_sil,
        "modalidade": "RGB Isoladores e Defeitos",
    }

    resumo = {
        "tempo_download_s": round(time.perf_counter() - t0, 2),
        "total_imagens_baixadas": sum(v["imagens_locais"] for v in manifesto.values()),
        "datasets_permissivos": manifesto,
        "excluidos_por_licenca_restritiva": {
            "InsPLAD": "CC BY-NC 3.0 (NonCommercial — vedado pelo CLAUDE.md)",
            "CableInspect-AD": "CC BY-NC-SA 4.0 (NonCommercial — vedado pelo CLAUDE.md)",
            "ScienceDB_10185": "CC BY-NC-SA 4.0 (NonCommercial — mantido isolado fora de modelos/)",
        },
    }
    arq_man = DESTINO_RAIZ / "MANIFESTO_LICENCAS.json"
    arq_man.write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== DOWNLOAD CONCLUÍDO ===", flush=True)
    print(json.dumps(resumo, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
