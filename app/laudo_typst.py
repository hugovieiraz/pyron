"""Relatório de inspeção termográfica em PDF pelo Typst (0.9, F3): o mesmo conteúdo de ``app.laudo``.

O conteúdo vem de ``app.laudo_dados.montar_dados`` (o mesmo que o reportlab desenha); aqui só se compila.

Mesmas assinaturas de ``laudo.gerar()`` e ``laudo.gerar_relatorio()``; a escolha entre os dois motores é a
configuração ``laudo.motor`` ("typst", o padrão desde 30/10/2026, ou "reportlab").

- **Motor:** o pacote ``typst`` do PyPI (Apache 2.0), com o compilador Typst em Rust embutido; não precisa de
  Rust instalado. Sem pacotes do Typst Universe: tudo é primitiva nativa (o servidor pode estar sem internet).
- **Segurança:** os dados entram só como JSON (``dados.json``, lido no modelo com ``json()``). Nenhum texto do
  usuário é colado no código Typst; no modelo, uma string do JSON vira texto literal, então ``#``, ``$``, ``@``,
  ``<``, ``]``, ``\\`` e crases não executam nada (``testes/test_laudo_typst.py``).
- **Fontes:** Noto Sans e, só para ≥, Noto Sans Math (SIL OFL 1.1, ``app/laudo/fontes/``), carregadas só da pasta do
  projeto, sem as fontes do sistema nem as embutidas no Typst: o PDF sai igual no Windows e no Linux.
- **Arquivos:** modelo, dados e imagens vão para uma pasta temporária por laudo, apagada no fim.
- **Código de conferência:** SHA-256 dos dados avaliados (inspeções, regiões, medidas, classificação e quem
  assina), impresso no laudo; quem tiver o banco refaz a conta e confere que o laudo descreve aqueles dados.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app import laudo_dados
from app.laudo_dados import CORES, COR_SEV, codigo_conferencia, montar_dados  # noqa: F401 (usados pelos testes)

PASTA = Path(__file__).resolve().parent / "laudo"
FONTES = PASTA / "fontes"
MODELO = "modelo.typ"

_trava = threading.Lock()
_compilador = None


def disponivel() -> str | None:
    """None se o Typst carrega; senão o motivo (pacote ausente ou DLL barrada pelo Windows)."""
    try:
        import typst  # noqa: F401
    except Exception as erro:  # noqa: BLE001 — ImportError, OSError (Controle Inteligente de Aplicativos)
        return f"{type(erro).__name__}: {erro}"[:300]
    return None


def _compilador_typst():
    """Um compilador só por processo (as fontes são lidas uma vez), só com as fontes do projeto."""
    global _compilador
    if _compilador is None:
        import typst

        fontes = typst.Fonts(include_system_fonts=False, include_embedded_fonts=False, font_paths=[str(FONTES)])
        _compilador = typst.Compiler(font_paths=fontes, ignore_system_fonts=True)
    return _compilador


# ---------------------------------------------------------------- compilação


def gerar(analise: dict, matriz: np.ndarray, foto: bytes | None, versao: str, empresa: dict | None = None,
          responsavel: dict | None = None, art: str | None = None, criterios: dict | None = None, logo: bytes | None = None) -> bytes:
    """Relatório de uma imagem (mesma assinatura de ``laudo.gerar``)."""
    return gerar_relatorio([(analise, matriz, foto)], versao, empresa, responsavel, art, criterios, logo)


def gerar_relatorio(itens: list[tuple[dict, np.ndarray, bytes | None]], versao: str, empresa: dict | None = None,
                    responsavel: dict | None = None, art: str | None = None, criterios: dict | None = None,
                    logo: bytes | None = None) -> bytes:
    """Relatório de uma ou várias imagens (mesma assinatura de ``laudo.gerar_relatorio``)."""
    agora = datetime.now()
    with tempfile.TemporaryDirectory(prefix="pyron-laudo-") as tmp:
        pasta = Path(tmp)
        shutil.copy2(PASTA / MODELO, pasta / MODELO)
        shutil.copytree(PASTA / "partes", pasta / "partes")
        dados = laudo_dados.montar_dados(itens, versao, empresa, responsavel, art, criterios, logo, pasta, agora)
        (pasta / "dados.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        with _trava:  # um compilador por processo: uma compilação por vez
            return _compilador_typst().compile(input=str(pasta / MODELO), root=str(pasta), format="pdf",
                                               timestamp=int(agora.astimezone(timezone.utc).timestamp()))
