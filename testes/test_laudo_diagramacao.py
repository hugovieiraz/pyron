"""Diagramação do laudo nos dois motores: nada abaixo de 9 pt, as seções de um laudo termográfico e o mesmo texto."""

from __future__ import annotations

import re

import pytest

from app import laudo, laudo_typst

pdfium = pytest.importorskip("pypdfium2")
import pypdfium2.raw as pdfium_raw  # noqa: E402

RESPONSAVEL = {"nome": "Maria Souza", "funcao": "Engenheira eletricista", "registro": "CREA-PB 123456"}
SECOES = ["1. Identificação", "Resultado geral", "2. Resumo dos resultados", "3. Condições e critério de avaliação",
          "Normas aplicadas", "Critério de classificação", "Classificação, recomendação e prazo",
          "4. Registros termográficos", "4.1", "4.2", "Condições de medição", "Emissividade", "T. refletida",
          "Umidade relativa", "Pontos avaliados", "Prazo", "5. Conclusão e recomendações", "6. Responsável técnico",
          "Maria Souza", "CREA-PB 123456", "PB2026001", "Código de conferência"]


@pytest.fixture()
def itens(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app import servidor
    from app.armazenamento import Armazenamento
    from testes.test_servidor import _termograma_flir

    monkeypatch.setattr(servidor, "armazenamento", Armazenamento(tmp_path / "dados_app"))
    monkeypatch.setattr(servidor, "PASTA_DADOS", tmp_path / "dados_app")
    monkeypatch.setattr(servidor, "PASTA_MODELOS", tmp_path / "modelos")
    cliente = TestClient(servidor.app)
    saida = []
    for i in range(2):
        a = cliente.post("/api/analises", files={"arquivo": (f"FLIR{i}.jpg", _termograma_flir(), "image/jpeg")}).json()
        saida.append((servidor.armazenamento.obter(a["id"]), servidor.armazenamento.matriz(a["id"]), None))
    return saida


def _ler(pdf: bytes) -> tuple[str, set[float]]:
    doc = pdfium.PdfDocument(pdf)
    texto, tamanhos = [], set()
    for pagina in doc:
        tp = pagina.get_textpage()
        for k in range(tp.count_chars()):
            if not tp.get_text_range(k, 1).isspace():
                tamanhos.add(round(pdfium_raw.FPDFText_GetFontSize(tp, k), 1))
        texto.append(tp.get_text_range())
    return re.sub(r"\s+", " ", " ".join(texto)), tamanhos


def _motores():
    motores = [laudo]
    if laudo_typst.disponivel() is None:
        motores.append(laudo_typst)
    return motores


@pytest.mark.parametrize("motor", _motores(), ids=lambda m: m.__name__.split(".")[-1])
def test_nada_abaixo_de_9pt_e_secoes_de_um_laudo(itens, motor) -> None:
    pdf = motor.gerar_relatorio(itens, "0.0", empresa={"nome": "Termo Engenharia"}, responsavel=RESPONSAVEL, art="PB2026001")
    texto, tamanhos = _ler(pdf)
    assert min(tamanhos) >= 9.0, sorted(tamanhos)
    assert max(tamanhos) >= 18.0  # título
    for esperado in SECOES:
        assert esperado in texto, esperado


def test_os_dois_motores_dizem_o_mesmo(itens) -> None:
    if laudo_typst.disponivel() is not None:
        pytest.skip("Typst indisponível")
    textos = [_ler(m.gerar_relatorio(itens, "0.0", responsavel=RESPONSAVEL, art="PB2026001"))[0] for m in (laudo, laudo_typst)]
    palavras = [set(re.findall(r"[\wÀ-ú]+", t)) for t in textos]
    assert palavras[0] ^ palavras[1] <= {"Página"}, palavras[0] ^ palavras[1]
