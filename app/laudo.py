"""Relatório de inspeção termográfica em PDF pelo reportlab (motor de reserva, quando o Typst não carrega).

O conteúdo vem de ``app.laudo_dados.montar_dados``, o mesmo dicionário que o modelo Typst (``app/laudo/``) lê;
este arquivo só desenha. A diagramação segue a do Typst: mesmos tamanhos (título 18 pt, seção 12,5 pt, item
11 pt, corpo 10 pt, tabelas e rótulos 9 pt, nada abaixo de 9 pt), mesma ordem e mesmas tabelas.
Estrutura segundo a ABNT NBR 15572 e avaliação segundo a ABNT NBR 15866.
"""

from __future__ import annotations

import io
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Image as RLImage
from reportlab.platypus import CondPageBreak, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import laudo_dados
from app.laudo_dados import NORMAS, OBSERVACOES, numero_relatorio  # noqa: F401 (nomes antigos deste módulo)

MARGEM = 18 * mm
LARGURA_UTIL = A4[0] - 2 * MARGEM
TAM = {"titulo": 18, "secao": 12.5, "item": 11, "corpo": 10, "tabela": 9, "rotulo": 9}


def _fontes() -> tuple[str, str]:
    """Arial do Windows tem Δ, ≥ e °; sem ela, cai para Helvetica (sem Δ)."""
    candidatas = [("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf")]
    for normal, negrito in candidatas:
        if Path(normal).exists() and Path(negrito).exists():
            if "TV" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("TV", normal))
                pdfmetrics.registerFont(TTFont("TV-B", negrito))
            return "TV", "TV-B"
    return "Helvetica", "Helvetica-Bold"


def _esc(texto) -> str:
    return str(texto or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class _Paginas(rl_canvas.Canvas):
    """Canvas que conhece o total de páginas (para o "Página x de y")."""

    def __init__(self, *args, rodape=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._paginas = []
        self._rodape = rodape

    def showPage(self):
        self._paginas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._paginas)
        for estado in self._paginas:
            self.__dict__.update(estado)
            if self._rodape:
                self._rodape(self, total)
            super().showPage()
        super().save()


def gerar(analise: dict, matriz: np.ndarray, foto: bytes | None, versao: str, empresa: dict | None = None,
          responsavel: dict | None = None, art: str | None = None, criterios: dict | None = None, logo: bytes | None = None) -> bytes:
    """Relatório de uma imagem."""
    return gerar_relatorio([(analise, matriz, foto)], versao, empresa, responsavel, art, criterios, logo)


def gerar_relatorio(itens: list[tuple[dict, np.ndarray, bytes | None]], versao: str, empresa: dict | None = None,
                    responsavel: dict | None = None, art: str | None = None, criterios: dict | None = None,
                    logo: bytes | None = None) -> bytes:
    """Relatório de uma ou várias imagens, na ordem recebida. ``logo``: PNG da empresa para o cabeçalho."""
    if not itens:
        raise ValueError("Nenhuma imagem para o relatório.")
    with tempfile.TemporaryDirectory(prefix="pyron-laudo-") as tmp:
        pasta = Path(tmp)
        d = laudo_dados.montar_dados(itens, versao, empresa, responsavel, art, criterios, logo, pasta, datetime.now())
        return _desenhar(d, pasta)


def _desenhar(d: dict, pasta: Path) -> bytes:
    fonte, negrito = _fontes()
    c = {k: colors.HexColor(v) for k, v in d["cores"].items()}

    def arquivo(caminho: str) -> str:
        return str(pasta / caminho.lstrip("/"))

    def estilo(nome, tam, cor="texto", fonte_=None, **kw):
        return ParagraphStyle(nome, fontName=fonte_ or fonte, fontSize=tam, leading=round(tam * 1.32, 1), textColor=c[cor], **kw)

    est = {
        "titulo": estilo("t", TAM["titulo"], "tinta", negrito, spaceAfter=3),
        "sub": estilo("s", TAM["corpo"], "cinza"),
        "secao": estilo("h", TAM["secao"], "tinta", negrito),
        "item": estilo("i", TAM["item"], "tinta", negrito),
        "subtitulo": estilo("st", TAM["corpo"], "tinta", negrito, spaceBefore=8, spaceAfter=5),
        "p": estilo("p", TAM["corpo"]),
        "rotulo": estilo("r", TAM["rotulo"], "cinza"),
        "cel": estilo("c", TAM["tabela"]),
        "celb": estilo("cb", TAM["tabela"], "tinta", negrito),
        "direita": estilo("dir", TAM["rotulo"], "cinza", alignment=TA_RIGHT),
        "marca": estilo("m", 13, "tinta", negrito),
        "grande": estilo("g", 14, "tinta", negrito),
    }
    cinza_hex = d["cores"]["cinza"]

    def P(texto, nome="p"):
        return Paragraph(_esc(texto), est[nome])

    def cel(v):
        if isinstance(v, dict):
            return Paragraph(f"{_esc(v['t'])}<br/><font color='{cinza_hex}'>{_esc(v['sub'])}</font>", est["cel"])
        return Paragraph(_esc(v), est["cel"])

    def larguras(lista):
        """Larguras em mm; None é o que sobra da linha (o 1fr do Typst)."""
        fixo = sum(v for v in lista if v is not None) * mm
        return [v * mm if v is not None else LARGURA_UTIL - fixo for v in lista]

    def tabela(cabecalho, linhas, cols, faixas=None):
        dados = [[Paragraph(_esc(t), est["celb"]) for t in cabecalho]] + [[cel(v) for v in linha] for linha in linhas]
        n = len(linhas)
        estilo_t = [("BACKGROUND", (0, 0), (-1, 0), c["cabecalho"]), ("LINEABOVE", (0, 0), (-1, 0), 0.8, c["regua"]),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.5, c["regua"]), ("LINEBELOW", (0, 1), (-1, -1), 0.4, c["linha"]),
                    ("LINEBELOW", (0, n), (-1, n), 0.8, c["regua"]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
        for i, cor in enumerate(faixas or [], start=1):
            estilo_t.append(("LINEBEFORE", (0, i), (0, i), 3, colors.HexColor(cor)))
        t = Table(dados, colWidths=larguras(cols), repeatRows=1)
        t.setStyle(TableStyle(estilo_t))
        return t

    def chave_valor(pares, colunas=1, rotulo_mm=38, largura=LARGURA_UTIL):
        linhas = []
        for i in range(0, len(pares), colunas):
            linha = []
            for k, v in pares[i:i + colunas]:
                linha += [P(k, "rotulo"), P(v)]
            linhas.append(linha + [""] * (2 * colunas - len(linha)))
        valor = (largura / mm - colunas * rotulo_mm) / colunas
        t = Table(linhas, colWidths=[v * mm for v in [rotulo_mm, valor] * colunas])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, c["linha"]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                               ("LEFTPADDING", (0, 0), (-1, -1), 4)]))
        return t

    def titulo_secao(texto):
        t = Table([[P(texto, "secao")]], colWidths=[LARGURA_UTIL])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.6, c["regua"]), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 12), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        t.keepWithNext = 1
        return [t, Spacer(1, 5)]

    def subtitulo(texto):
        """Subtítulo que nunca fica sozinho no pé da página, sem prender a tabela inteira (ela quebra de página)."""
        return [CondPageBreak(30 * mm), P(texto, "subtitulo")]

    def destaque(cor, conteudo):
        t = Table([[conteudo]], colWidths=[LARGURA_UTIL])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), c["fundo"]), ("LINEBEFORE", (0, 0), (0, 0), 4, colors.HexColor(cor)),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        return t

    def selo(texto, cor):
        t = Table([[P(texto, "celb")]], hAlign="RIGHT")
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), c["fundo"]), ("LINEBEFORE", (0, 0), (0, 0), 4, colors.HexColor(cor)),
                               ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7)]))
        return t

    def imagem(caminho, largura_mm):
        from PIL import Image

        with Image.open(arquivo(caminho)) as im:
            proporcao = im.height / im.width
        return RLImage(arquivo(caminho), width=largura_mm * mm, height=largura_mm * proporcao * mm)

    def termograma(r):
        w = r["largura_termograma"] * mm
        barra = RLImage(arquivo(r["escala"]["barra"]), width=w - 34 * mm, height=3.2 * mm)
        escala = Table([[P(r["escala"]["min"], "rotulo"), barra, Paragraph(_esc(r["escala"]["max"]), est["direita"])]],
                       colWidths=[17 * mm, w - 34 * mm, 17 * mm])
        escala.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        t = Table([[imagem(r["termograma"], r["largura_termograma"])], [escala]], colWidths=[w])
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        return t

    def grafico(g, altura=56 * mm):
        from reportlab.graphics.shapes import Circle, Drawing, Line, String

        largura = LARGURA_UTIL
        me, md, mt, mb = 40, 10, 8, 20
        px = lambda x: me + x * (largura - me - md)  # noqa: E731
        py = lambda y: mb + y * (altura - mt - mb)  # noqa: E731
        des = Drawing(largura, altura)
        for e in g["eixo_y"]:
            des.add(Line(me, py(e["y"]), largura - md, py(e["y"]), strokeColor=c["linha"], strokeWidth=0.4))
            des.add(String(me - 5, py(e["y"]) - 3, e["rotulo"], fontName=fonte, fontSize=9, fillColor=c["cinza"], textAnchor="end"))
        for e in g["eixo_x"]:
            ancora = {"inicio": "start", "meio": "middle", "fim": "end"}[e["ancora"]]
            des.add(String(px(e["x"]), 3, e["rotulo"], fontName=fonte, fontSize=9, fillColor=c["cinza"], textAnchor=ancora))
        if g["tendencia"]:
            t = g["tendencia"]
            des.add(Line(px(t["x0"]), py(t["y0"]), px(t["x1"]), py(t["y1"]), strokeColor=c["cinza"], strokeWidth=0.8, strokeDashArray=[3, 2]))
        for a, b in zip(g["pontos"], g["pontos"][1:]):
            des.add(Line(px(a["x"]), py(a["y"]), px(b["x"]), py(b["y"]), strokeColor=c["acento"], strokeWidth=1.2))
        for p in g["pontos"]:
            des.add(Circle(px(p["x"]), py(p["y"]), 3, fillColor=colors.HexColor(p["cor"]), strokeColor=colors.white, strokeWidth=0.6))
        return des

    corpo: list = []
    # ---------------------------------------------------------------- cabeçalho da primeira página
    marca = f"<b>{_esc(d['empresa']['nome'] or 'Inspeção termográfica')}</b>"
    if d["empresa"]["subtitulo"]:
        marca += f"<br/><font name='{fonte}' size='9' color='{cinza_hex}'>{_esc(d['empresa']['subtitulo'])}</font>"
    tinta_hex = d["cores"]["tinta"]
    celulas = [Paragraph(marca, est["marca"]),
               Paragraph(f"Relatório nº <font name='{negrito}' color='{tinta_hex}'>{_esc(d['numero'])}</font><br/>Emissão: {_esc(d['emissao'])}", est["direita"])]
    cols = [LARGURA_UTIL - 62 * mm, 62 * mm]
    if d["logo"]:
        lg = d["logo"]
        celulas.insert(0, RLImage(arquivo(lg["arquivo"]), width=lg["largura_mm"] * mm, height=lg["altura_mm"] * mm))
        cols = [lg["largura_mm"] * mm + 5 * mm, LARGURA_UTIL - 62 * mm - lg["largura_mm"] * mm - 5 * mm, 62 * mm]
    cab = Table([celulas], colWidths=cols)
    cab.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 1.2, c["regua"]), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                             ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    corpo += [cab, Spacer(1, 7 * mm), P(d["titulo"], "titulo"), P(d["subtitulo"], "sub")]

    # ---------------------------------------------------------------- 1. identificação e resultado geral
    res = d["resultado"]
    corpo += titulo_secao("1. Identificação")
    corpo += [chave_valor(d["identificacao"], rotulo_mm=42), Spacer(1, 5 * mm)]
    caixa = [P("Resultado geral", "rotulo"), P(res["rotulo"], "grande"), Spacer(1, 2), P(res["texto"])]
    if res["contagem"]:
        caixa.append(P(res["contagem"], "rotulo"))
    corpo.append(destaque(res["cor"], caixa))

    # ---------------------------------------------------------------- 2. resumo dos resultados
    s = d["resumo"]
    corpo += titulo_secao(s["secao"])
    if s["achados"]:
        corpo += subtitulo("Pontos que requerem ação, do mais severo ao menos severo")
        corpo.append(tabela(["Item", "Equipamento", "Ponto", "Tmáx", "Classificação", "Prazo"],
                            [[a["item"], a["equipamento"], a["ponto"], a["tmax"], a["classe"], a["prazo"]] for a in s["achados"]],
                            [12, None, 34, 18, 33, 22], [a["cor"] for a in s["achados"]]))
    else:
        corpo.append(P(s["sem_achados"]))
    if s["imagens"]:
        corpo.append(Spacer(1, 3 * mm))
        corpo += subtitulo("Imagens avaliadas")
        corpo.append(tabela(["Item", "Equipamento / imagem", "Tmáx", "Local da Tmáx", "Classificação"],
                            [[r["item"], {"t": r["equipamento"], "sub": r["arquivo"]}, r["tmax"], r["onde"], r["classe"]] for r in s["imagens"]],
                            [12, None, 18, 40, 33], [r["cor"] for r in s["imagens"]]))
    if s["historico"]:
        h = s["historico"]
        corpo.append(KeepTogether([Spacer(1, 4 * mm), P(h["titulo"], "item"), Spacer(1, 3), P(h["texto"]), Spacer(1, 2 * mm), grafico(h)]))

    # ---------------------------------------------------------------- 3. condições e critério de avaliação
    k = d["criterio"]
    corpo += titulo_secao(k["secao"])
    corpo += subtitulo("Normas aplicadas")
    for codigo, titulo in k["normas"]:
        corpo.append(Paragraph(f"<font name='{negrito}'>{_esc(codigo)}</font> — {_esc(titulo)}", est["p"]))
    corpo.append(Spacer(1, 2 * mm))
    corpo += subtitulo("Método")
    corpo.append(P(k["metodo"]))
    corpo.append(KeepTogether([Spacer(1, 2 * mm), *subtitulo("Critério de classificação"), tabela(["Critério", "Faixas"], k["faixas"], [62, None])]))
    corpo.append(KeepTogether([Spacer(1, 2 * mm), *subtitulo("Classificação, recomendação e prazo a partir da inspeção"),
                               tabela(["Classificação", "Recomendação", "Prazo"], [[a["rotulo"], a["acao"], a["prazo"]] for a in k["acoes"]],
                                      [36, None, 46], [a["cor"] for a in k["acoes"]])]))
    if k["referencias"]:
        corpo.append(KeepTogether([Spacer(1, 2 * mm), *subtitulo("Máxima temperatura admissível (MTA) dos componentes"),
                                   tabela(["Componente", "MTA", "Fonte"], k["referencias"], [40, 40, None])]))

    # ---------------------------------------------------------------- 4. registros termográficos (um por página)
    for r in d["registros"]:
        corpo.append(PageBreak())
        topo = titulo_secao(r["secao"]) if r["secao"] else []
        nome = f"<font name='{negrito}' size='{TAM['item']}' color='{tinta_hex}'>{_esc(r['item'])}&nbsp;&nbsp;{_esc(r['titulo'])}</font>"
        if r["local"]:
            nome += f"<br/>{_esc(r['local'])}"
        linha_titulo = Table([[Paragraph(nome, est["rotulo"]), selo(r["classe"]["rotulo"], r["classe"]["cor"])]],
                             colWidths=[LARGURA_UTIL - 50 * mm, 50 * mm])
        linha_titulo.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        if r["foto"]:
            imgs = Table([[termograma(r), imagem(r["foto"], r["largura_foto"])]], colWidths=[LARGURA_UTIL / 2, LARGURA_UTIL / 2])
        else:
            imgs = Table([[termograma(r)]], colWidths=[LARGURA_UTIL])
        imgs.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        corpo.append(KeepTogether([*topo, linha_titulo, Spacer(1, 4 * mm), imgs, P(r["legenda"], "rotulo")]))
        corpo.append(Spacer(1, 2 * mm))
        corpo += subtitulo("Condições de medição")
        corpo.append(chave_valor(r["condicoes"], colunas=2, rotulo_mm=34))
        corpo.append(Spacer(1, 2 * mm))
        if r["pontos"]:
            linhas = [[p["n"], {"t": p["nome"], "sub": p["em"]} if p["em"] else p["nome"], p["tmax"], p["referencia"], p["desvio"], p["classe"], p["prazo"]]
                      for p in r["pontos"]]
            faixas = [p["cor"] for p in r["pontos"]]
        else:
            linhas, faixas = [["–", "Nenhum ponto avaliado.", "", "", "", "", ""]], None
        corpo += subtitulo("Pontos avaliados")
        corpo.append(tabela(["Nº", "Ponto", "Tmáx", "Referência", "ΔT / % MTA", "Classificação", "Prazo"], linhas,
                            [9, None, 18, 31, 23, 33, 22], faixas))
        if r["tmax"]:
            corpo.append(Spacer(1, 2 * mm))
            corpo.append(Paragraph(f"<font name='{negrito}'>Temperatura máxima nos componentes:</font> {_esc(r['tmax'])}", est["p"]))
        if r["medicoes"]:
            corpo.append(KeepTogether([Spacer(1, 2 * mm), *subtitulo("Pontos e linhas de medição"),
                                       tabela(["Nome", "Tipo", "Máxima", "Mínima", "Média"], r["medicoes"], [None, 40, 28, 28, 28])]))
        if r["comparacao"]:
            corpo.append(KeepTogether([Spacer(1, 2 * mm), *subtitulo("Comparação entre componentes semelhantes"),
                                       tabela(["Componente", "Fase / peça", "Tmáx", "ΔT para a referência"], r["comparacao"], [None, 52, 26, 38])]))
        if r["observacoes"]:
            corpo.append(Spacer(1, 2 * mm))
            corpo += subtitulo("Observações")
            for o in r["observacoes"]:
                corpo.append(Paragraph("• " + _esc(o), estilo("o", TAM["tabela"], spaceBefore=3)))

    # ---------------------------------------------------------------- 5. conclusão e recomendações
    k = d["conclusao"]
    corpo.append(PageBreak())
    corpo += titulo_secao(k["secao"])
    corpo.append(destaque(k["cor"], Paragraph(f"<font name='{negrito}'>{_esc(k['rotulo'])}.</font> {_esc(k['texto'])}", est["p"])))
    if k["achados"]:
        corpo.append(Spacer(1, 3 * mm))
        corpo.append(tabela(["Item", "Equipamento / ponto", "Classificação", "Recomendação", "Prazo"],
                            [[a["item"], {"t": a["equipamento"], "sub": a["ponto"]}, a["classe"], a["acao"], a["prazo"]] for a in k["achados"]],
                            [12, None, 33, 50, 22], [a["cor"] for a in k["achados"]]))
    if k["nao_avaliadas"]:
        corpo.append(Spacer(1, 2 * mm))
        corpo.append(P(f"Não avaliados (sem a mesma peça de outra fase para comparar): {k['nao_avaliadas']}."))
    corpo.append(Spacer(1, 2 * mm))
    corpo.append(P(k["ressalva"], "rotulo"))

    # ---------------------------------------------------------------- 6. responsável técnico
    a = d["assinatura"]
    linhas_nome = [f"<font name='{negrito}' color='{tinta_hex}'>{_esc(a['nome'] or 'Responsável técnico')}</font>"]
    linhas_nome += [_esc(x) for x in (a["funcao"], a["registro"]) if x]
    assinante = Table([[Spacer(1, 16 * mm)], [Paragraph("<br/>".join(linhas_nome), est["p"])]], colWidths=[(LARGURA_UTIL - 12 * mm) / 2])
    assinante.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.6, c["tinta"]), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    campos = chave_valor([["ART nº", a["art"] or " "], ["Local", " "], ["Data", "____/____/______"]], rotulo_mm=20,
                         largura=(LARGURA_UTIL - 12 * mm) / 2)
    bloco = Table([[assinante, "", campos]], colWidths=[(LARGURA_UTIL - 12 * mm) / 2, 12 * mm, (LARGURA_UTIL - 12 * mm) / 2])
    bloco.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    corpo.append(Spacer(1, 6 * mm))
    corpo.append(KeepTogether([*titulo_secao(a["secao"]), bloco, Spacer(1, 5 * mm),
                               P(f"Código de conferência dos dados avaliados (SHA-256): {d['conferencia']}", "rotulo")]))

    def margens(canvas, total):
        canvas.saveState()
        canvas.setFont(fonte, 9)
        canvas.setFillColor(c["cinza"])
        canvas.setStrokeColor(c["linha"])
        canvas.setLineWidth(0.4)
        direita = A4[0] - MARGEM
        if canvas.getPageNumber() > 1:
            canvas.drawString(MARGEM, A4[1] - 14 * mm, f"{d['titulo']} · nº {d['numero']}")
            canvas.drawRightString(direita, A4[1] - 14 * mm, d["empresa"]["nome"])
            canvas.line(MARGEM, A4[1] - 15.5 * mm, direita, A4[1] - 15.5 * mm)
        canvas.line(MARGEM, 14 * mm, direita, 14 * mm)
        canvas.drawString(MARGEM, 10 * mm, d["rodape"])
        canvas.drawRightString(direita, 10 * mm, f"Página {canvas.getPageNumber()} de {total}")
        canvas.restoreState()

    buf = io.BytesIO()
    folga = 6  # o quadro do SimpleDocTemplate tem 6 pt de respiro por dentro: a margem desconta, e o texto fica a 18 mm
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=MARGEM - folga, rightMargin=MARGEM - folga,
                            topMargin=22 * mm - folga, bottomMargin=20 * mm - folga,
                            title=f"{d['titulo']} {d['numero']}", author=d["autor"], creator=f"Pyron {d['versao']}")
    doc.build(corpo, canvasmaker=lambda *a, **k: _Paginas(*a, rodape=margens, **k))
    return buf.getvalue()
