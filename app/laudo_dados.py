"""Conteúdo do relatório de inspeção termográfica, igual para os dois motores (Typst e reportlab).

``montar_dados()`` devolve o laudo inteiro como dados prontos (textos, números já formatados, cores em #rrggbb
e imagens gravadas numa pasta). ``app/laudo_typst.py`` grava isso em ``dados.json`` para o modelo Typst;
``app/laudo.py`` desenha o mesmo dicionário com o reportlab. Mudou o conteúdo? Muda aqui, e os dois saem iguais.

Ordem do relatório (o resultado vem antes do método, como nos relatórios do FLIR Thermal Studio e do Fluke
SmartView): 1. Identificação e resultado geral; 2. Resumo dos resultados; 3. Condições e critério de avaliação;
4. Registros termográficos (um por página); 5. Conclusão e recomendações; 6. Responsável técnico.
"""

from __future__ import annotations

import hashlib
import io
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
from PIL import Image

from app import equipamentos
from nucleo import analise as nucleo_analise
from nucleo import render

# Cores do laudo (tinta, linhas e fundos neutros; a cor forte fica para a severidade e para o termograma).
CORES = {
    "tinta": "#171b33",     # títulos e texto
    "texto": "#262b40",     # corpo
    "cinza": "#555e7a",     # rótulos (contraste 6,2:1 no branco)
    "linha": "#d5dae6",     # linhas finas das tabelas
    "regua": "#171b33",     # régua do cabeçalho e da tabela
    "cabecalho": "#eef0f5", # fundo do cabeçalho das tabelas
    "fundo": "#f6f7fa",     # caixas de destaque
    "acento": "#3f50d6",    # linha do gráfico de histórico
}
COR_SEV = {k: "#{:02x}{:02x}{:02x}".format(*v) for k, v in render.CORES_SEVERIDADE.items()}

NORMAS = [
    ("ABNT NBR 15572:2013", "Ensaios não destrutivos — Termografia — Guia para inspeção de equipamentos elétricos e mecânicos."),
    ("ABNT NBR 15866:2010", "Ensaios não destrutivos — Termografia — Metodologia de avaliação de temperatura de trabalho de equipamentos em sistemas elétricos."),
    ("ABNT NBR 15424", "Ensaios não destrutivos — Termografia — Terminologia."),
]

# Avisos da análise reescritos para o relatório (sem instruções de tela).
OBSERVACOES = [
    ("Sem temperatura ambiente", "Temperatura ambiente não informada: a comparação com a MTA considera a temperatura medida, sem projeção para plena carga."),
    ("Sem a carga do momento", "Carga no momento da medição não informada: a projeção considera medição em plena carga."),
    ("Regiões sem componente semelhante", "Pontos sem componente semelhante para comparação e sem projeção de carga têm classificação indicativa (assinalados com *)."),
    ("O ponto mais quente passa de", "Temperatura acima de 150 °C registrada: verificar se decorre de reflexo ou de radiação solar direta sobre o componente."),
]

METODO = (
    "Cada componente é avaliado pela temperatura máxima medida em sua área. Em partes que conduzem corrente, a "
    "temperatura é comparada com a máxima temperatura admissível (MTA) do componente, após projeção para plena carga: "
    "Tproj = Tamb + (Tmedida − Tamb) × (100 / carga)². Componentes iguais de fases diferentes são comparados entre si "
    "(ΔT para a mediana dos semelhantes). Em para-raios e isoladores, cujo aquecimento é dielétrico, vale o ΔT entre "
    "semelhantes, sem projeção de carga."
)
RESSALVA = "A inspeção termográfica reflete as condições do instante da medição e não substitui outros ensaios."


# ---------------------------------------------------------------- formatação


def num(v, casas: int = 1, sufixo: str = "") -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "–"
    texto = f"{v:.{casas}f}"
    if texto.startswith("-") and float(texto) == 0:  # -0,0 vira 0,0
        texto = texto[1:]
    return texto.replace(".", ",") + sufixo


def data(iso: str | None, com_hora: bool = False) -> str:
    """'2025-06-12T14:03:22' -> '12/06/2025' (ou '12/06/2025 14:03')."""
    if not iso:
        return "–"
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", ""))
    except ValueError:
        return str(iso)
    return d.strftime("%d/%m/%Y %H:%M" if com_hora else "%d/%m/%Y")


def quando(a: dict) -> datetime:
    """Data da captura (ou da análise) de uma inspeção."""
    for valor in ((a.get("metadados") or {}).get("data_hora"), a.get("criado_em")):
        if valor:
            try:
                return datetime.fromisoformat(str(valor).replace(" ", "T")[:19])
            except ValueError:
                continue
    return datetime.now()


def tmax(a: dict) -> float | None:
    p = (a.get("resumo") or {}).get("ponto_mais_quente")
    return p["t_max"] if p else (a.get("resumo") or {}).get("t_max_cena")


def observacoes(avisos: list[str]) -> list[str]:
    saida = []
    for aviso in avisos:
        troca = next((texto for inicio, texto in OBSERVACOES if aviso.startswith(inicio)), None)
        saida.append(troca or aviso)
    return list(dict.fromkeys(saida))


def numero_relatorio(ids: list[str], quando_: datetime) -> str:
    base = hashlib.sha1("".join(sorted(ids)).encode()).hexdigest()[:4].upper()
    return f"RT-{quando_:%Y%m%d}-{base}"


def codigo_conferencia(itens, responsavel: dict | None) -> str:
    """SHA-256 dos dados avaliados: o que muda o laudo muda o código."""
    dados = {
        "inspecoes": [{"id": a["id"], "arquivo": a.get("arquivo"), "resumo": a.get("resumo"),
                       "regioes": [{k: r.get(k) for k in ("id", "nome", "medida", "severidade", "pct_mta", "dt_corrigido")}
                                   for r in a.get("regioes") or []]} for a, _, _ in itens],
        "responsavel": {k: (responsavel or {}).get(k) for k in ("nome", "registro")},
    }
    return hashlib.sha256(json.dumps(dados, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def _sev(chave: str | None) -> str:
    return COR_SEV.get(chave or "", CORES["cinza"])


def _jpeg(pil: Image.Image, destino: Path) -> str:
    destino.parent.mkdir(parents=True, exist_ok=True)
    pil.convert("RGB").save(destino, format="JPEG", quality=88)
    return "/" + destino.relative_to(destino.parents[1]).as_posix()  # "/" = raiz da pasta do laudo


def _barra_cores(paleta: str, destino: Path) -> str:
    """Escala de cores do termograma (frio à esquerda, quente à direita), para a barra embaixo da imagem."""
    cores = render.tabela(paleta)
    img = Image.fromarray(np.repeat(cores[None, :, :], 12, axis=0).astype(np.uint8), "RGB")
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, format="PNG")
    return "/" + destino.relative_to(destino.parents[1]).as_posix()


def curto(nome: str, limite: int = 30) -> str:
    """Nome de arquivo longo (ex.: um identificador de 32 letras) encurtado no meio: não passa da margem."""
    nome = str(nome or "")
    return nome if len(nome) <= limite else nome[: limite // 2 - 1] + "…" + nome[-(limite // 2 - 1):]


def _largura_mm(pil: Image.Image, maxima: float, altura_maxima: float = 92.0) -> float:
    """Largura da imagem no laudo: cabe na coluna e não passa de ``altura_maxima`` (imagem em pé)."""
    return round(min(maxima, altura_maxima * pil.width / pil.height), 1)


def _dias(n: int) -> str:
    return "1 dia" if n == 1 else f"{n} dias"


def _prazo(severidade: str | None, a: dict, pior_da_imagem: str) -> str:
    """Data limite para a correção: a da pendência, se alguém mudou, ou a data da inspeção mais o prazo padrão."""
    if severidade in nucleo_analise.SEM_CLASSIFICACAO or severidade not in equipamentos.PRAZO_DIAS:
        return "–"
    prazo_pendencia = (a.get("acompanhamento") or {}).get("prazo")
    if prazo_pendencia and severidade == pior_da_imagem:
        try:
            return date.fromisoformat(str(prazo_pendencia)[:10]).strftime("%d/%m/%Y")
        except ValueError:
            pass
    return (quando(a) + timedelta(days=equipamentos.PRAZO_DIAS[severidade])).strftime("%d/%m/%Y")


def _historico(itens, rotulo) -> dict | None:
    """Pontos do gráfico (0 a 1 nos dois eixos) e o texto, quando todas as imagens são do mesmo equipamento."""
    chaves = {((a.get("identificacao") or {}).get("instalacao", "").strip().lower(), (a.get("identificacao") or {}).get("equipamento", "").strip().lower())
              for a, _, _ in itens}
    pontos = sorted((quando(a), tmax(a), a["resumo"]["severidade"]) for a, _, _ in itens if tmax(a) is not None)
    if not (len(chaves) == 1 and next(iter(chaves))[1] and len(pontos) >= 2):
        return None
    texto = f"Máxima de cada inspeção de {rotulo(itens[0][0])} entre {pontos[0][0]:%d/%m/%Y} e {pontos[-1][0]:%d/%m/%Y}."
    ts = [p[0].timestamp() for p in pontos]
    vs = [p[1] for p in pontos]
    if len(pontos) >= 3 and (pontos[-1][0] - pontos[0][0]).days >= 30:
        k = np.polyfit(ts, vs, 1)[0] * 86400 * 30
        texto += f" Tendência: {'+' if k > 0 else ''}{num(float(k), 1)} °C por mês (reta tracejada, mínimos quadrados)."
    t0, t1 = min(ts), max(ts)
    if t1 - t0 < 86400:
        t0, t1 = t0 - 86400, t1 + 86400
    folga = max(1.0, (max(vs) - min(vs)) * 0.15)
    lo, hi = float(np.floor(min(vs) - folga)), float(np.ceil(max(vs) + folga))
    nx = lambda t: (t - t0) / (t1 - t0)  # noqa: E731
    ny = lambda v: (v - lo) / (hi - lo)  # noqa: E731
    tendencia = None
    if len(pontos) >= 3:
        k, b = np.polyfit(ts, vs, 1)
        tendencia = {"x0": nx(ts[0]), "y0": ny(k * ts[0] + b), "x1": nx(ts[-1]), "y1": ny(k * ts[-1] + b)}
    return {
        "titulo": "Histórico do equipamento",
        "texto": texto,
        "pontos": [{"x": nx(t), "y": ny(v), "cor": _sev(sev)} for t, v, sev in zip(ts, vs, (p[2] for p in pontos))],
        "eixo_y": [{"y": ny(v), "rotulo": num(float(v), 0) + " °C"} for v in (lo, (lo + hi) / 2, hi)],
        "eixo_x": [{"x": nx(t), "rotulo": datetime.fromtimestamp(t).strftime("%d/%m/%Y"), "ancora": ancora}
                   for t, ancora in ((t0, "inicio"), ((t0 + t1) / 2, "meio"), (t1, "fim"))],
        "tendencia": tendencia,
    }


# ---------------------------------------------------------------- o laudo como dados


def montar_dados(itens, versao: str, empresa: dict | None, responsavel: dict | None, art: str | None,
                 criterios: dict | None, logo: bytes | None, pasta: Path, agora: datetime | None = None) -> dict:
    """O relatório inteiro como dados (só texto, números formatados e caminhos de imagem dentro de ``pasta``)."""
    if not itens:
        raise ValueError("Nenhuma imagem para o relatório.")
    empresa = empresa or {}
    responsavel = responsavel or {}
    crit = {**nucleo_analise.CRITERIOS_PADRAO, **(criterios or {})}
    agora = agora or datetime.now()
    numero = numero_relatorio([a["id"] for a, _, _ in itens], agora)
    n_img = len(itens)
    nome_empresa = (empresa.get("nome") or "").strip()
    NIVEIS = nucleo_analise.NIVEIS

    logo_arquivo = None
    if logo:
        try:
            img = Image.open(io.BytesIO(logo))
            img.load()
            (pasta / "img").mkdir(parents=True, exist_ok=True)
            img.save(pasta / "img" / "logo.png", format="PNG")
            altura = 14.0
            logo_arquivo = {"arquivo": "/img/logo.png", "largura_mm": min(40.0, altura * img.width / img.height)}
            logo_arquivo["altura_mm"] = logo_arquivo["largura_mm"] * img.height / img.width
        except OSError:
            logo_arquivo = None  # logotipo ilegível: o cabeçalho sai só com o nome

    def unicos(valores):
        return list(dict.fromkeys(v for v in valores if v))

    def rotulo(a):
        return (a.get("identificacao") or {}).get("equipamento") or Path(a["arquivo"]).stem

    instalacoes = unicos((a.get("identificacao") or {}).get("instalacao") for a, _, _ in itens)
    equipamentos_ = unicos((a.get("identificacao") or {}).get("equipamento") for a, _, _ in itens)
    termografistas = unicos((a.get("identificacao") or {}).get("responsavel") for a, _, _ in itens)
    datas = sorted(unicos((a.get("metadados") or {}).get("data_hora") for a, _, _ in itens))
    cameras = unicos(c for a, _, _ in itens if (c := (a.get("metadados") or {}).get("camera")) and c != "desconhecida")
    ordens = unicos((a.get("acompanhamento") or {}).get("ordem_servico") for a, _, _ in itens)
    periodo = "–" if not datas else data(datas[0]) if data(datas[0]) == data(datas[-1]) else f"{data(datas[0])} a {data(datas[-1])}"
    resp_texto = (responsavel.get("nome") + (f" — {responsavel['registro']}" if responsavel.get("registro") else "")) if responsavel.get("nome") else "–"

    def lista(valores, limite=4):
        return ", ".join(valores[:limite]) + (f" e mais {len(valores) - limite}" if len(valores) > limite else "") if valores else "–"

    identificacao = [
        ["Instalação", lista(instalacoes)],
        ["Equipamentos", lista(equipamentos_, 6)],
        ["Data da inspeção", periodo],
        ["Imagens avaliadas", str(n_img)],
        ["Termovisor", lista(cameras)],
        ["Termografista", lista(termografistas)],
        ["Responsável técnico", resp_texto],
    ]
    if ordens:
        identificacao.append(["Ordem de serviço", lista(ordens)])

    def faixas_texto(faixas, sufixo):
        return " · ".join(f"{NIVEIS[n]['rotulo']} ≥ {num(v, 1 if v % 1 else 0)}{sufixo}" for v, n in faixas)

    niveis = [k for k in NIVEIS if k not in ("sem_medida", "nao_avaliado")]

    # ---------------------------------------------------------------- registros (um por imagem)
    registros = []
    achados = []
    referencias_usadas: dict[str, dict] = {}
    for k, (a, matriz, foto) in enumerate(itens, start=1):
        meta, cond, ident, res = a.get("metadados") or {}, a.get("condicoes") or {}, a.get("identificacao") or {}, a["resumo"]
        regioes = a["regioes"]
        exib = a.get("exibicao") or {}
        faixa_manual = tuple(exib["faixa"]) if exib.get("faixa") else None
        paleta = exib.get("paleta") or "ferro"
        medicoes = a.get("medicoes") or []
        termo = render.desenhar(matriz, regioes, largura=1100, numerar=True, nome=paleta, medicoes=medicoes, faixa=faixa_manual)
        termograma = _jpeg(termo, pasta / "img" / f"termograma-{k}.jpg")
        visivel = Image.open(io.BytesIO(foto)) if foto else None
        foto_arquivo = _jpeg(visivel, pasta / "img" / f"foto-{k}.jpg") if visivel else None
        coluna = 84.0 if visivel else 118.0  # duas imagens lado a lado, ou só o termograma
        t_lo, t_hi = faixa_manual or render.faixa_tela(matriz, regioes)
        amb, carga = cond.get("ambiente_c"), cond.get("carga_pct")
        pior_img = res["severidade"]
        item = f"4.{k}"

        pontos = []
        for i, r in enumerate(regioes, start=1):
            m, ref = r.get("medida") or {}, r.get("referencia") or {}
            if ref.get("nome"):
                referencias_usadas[ref["nome"]] = ref
            if r.get("ref_tipo") == "semelhantes":
                referencia = {"t": "semelhantes", "sub": "mediana " + num(r["medida"]["t_max"] - r["dt_ref"], 1, " °C")}
                desvio = num(r.get("dt_corrigido"), 1, " °C")
            elif r.get("pct_mta") is not None:
                referencia, desvio = f"MTA {num(ref.get('mta_c'), 0, ' °C')}", num(r.get("pct_mta"), 0, " %")
            elif r.get("dt_entorno") is not None:
                referencia, desvio = "entorno", num(r.get("dt_entorno"), 1, " °C")
            else:
                referencia, desvio = "–", "–"
            sev = r.get("severidade")
            prazo = _prazo(sev, a, pior_img)
            nome = r.get("nome") or r.get("classe", "")
            pontos.append({"n": str(i), "nome": nome,
                           "em": f"em {r['componente']['nome']}" if r.get("componente") else "",
                           "tmax": num(m.get("t_max"), 1, " °C"), "referencia": referencia, "desvio": desvio,
                           "classe": (r.get("severidade_rotulo") or "–") + (" *" if r.get("indicativa") else ""),
                           "prazo": prazo, "cor": _sev(sev)})
            if sev and sev not in nucleo_analise.SEM_CLASSIFICACAO:
                achados.append({"ordem": NIVEIS[sev]["ordem"], "item": item, "equipamento": rotulo(a), "ponto": f"{i}. {nome}",
                                "tmax": num(m.get("t_max"), 1, " °C"), "classe": r.get("severidade_rotulo") or "",
                                "acao": r.get("acao") or NIVEIS[sev]["acao"], "prazo": prazo, "cor": _sev(sev)})

        linhas_med = []
        for med in medicoes:
            v = med.get("valor") or {}
            if med["tipo"] == "ponto":
                linhas_med.append([med["nome"], "Ponto", num(v.get("t"), 1, " °C"), "–", "–"])
            else:
                linhas_med.append([med["nome"], "Linha (perfil)", num(v.get("t_max"), 1, " °C"),
                                   num(v.get("t_min"), 1, " °C"), num(v.get("t_med"), 1, " °C")])

        ponto = res.get("ponto_mais_quente")
        tmax_texto = None
        if ponto:
            onde = f" em {ponto['componente']['nome']}" if ponto.get("componente") else ""
            dentro = ", ".join(c["nome"] for c in ponto.get("dentro_de") or [])
            tmax_texto = f"{num(ponto['t_max'], 1, ' °C')}{onde}" + (f" ({dentro})" if dentro else "") + "."
        comparacao = []
        for g in [g for g in res.get("comparacao_componentes") or [] if len(g["itens"]) >= 2]:
            for j, it in enumerate(g["itens"]):
                sinal = "+" if (it.get("dt") or 0) > 0 else ""
                comparacao.append([g["nome"] if j == 0 else "", it["nome"], num(it["t_max"], 1, " °C"),
                                   sinal + num(it.get("dt"), 1, " °C") if it.get("dt") is not None else "–"])
        obs = observacoes(res.get("avisos", []))
        if ident.get("observacoes"):
            obs.append(ident["observacoes"])

        umidade = meta.get("umidade_relativa")
        registros.append({
            "secao": ("4. Registros termográficos" if n_img > 1 else "4. Registro termográfico") if k == 1 else None,
            "item": item, "titulo": rotulo(a),
            "local": ident.get("instalacao") or "",
            "classe": {"rotulo": res.get("severidade_rotulo") or NIVEIS.get(pior_img, {}).get("rotulo", "–"), "cor": _sev(pior_img)},
            "termograma": termograma, "foto": foto_arquivo,
            "largura_termograma": _largura_mm(termo, coluna), "largura_foto": _largura_mm(visivel, coluna) if visivel else None,
            "escala": {"barra": _barra_cores(paleta, pasta / "img" / f"escala-{k}.png"),
                       "max": num(t_hi, 1, " °C"), "min": num(t_lo, 1, " °C")},
            "legenda": ("Termograma com os pontos numerados (à esquerda) e imagem visível (à direita)." if foto
                        else "Termograma com os pontos numerados. Sem imagem visível registrada."),
            "condicoes": [
                ["Data e hora", data(meta.get("data_hora"), com_hora=True)],
                ["Arquivo", curto(a["arquivo"])],
                ["Termovisor", (meta.get("camera") if meta.get("camera") not in (None, "", "desconhecida") else "–")
                 + (f" · {meta['resolucao_sensor']}" if meta.get("resolucao_sensor") else "")],
                ["Temperatura", "medida (radiométrica)" if a.get("radiometrica") else "estimada pela escala de cores"],
                ["Emissividade", num(meta.get("emissividade"), 2)],
                ["Distância", num(meta.get("distancia_m"), 1, " m")],
                ["T. refletida", num(meta.get("temp_refletida_c"), 1, " °C")],
                ["T. atmosférica", num(meta.get("temp_atmosfera_c"), 1, " °C")],
                ["Umidade relativa", num(umidade * 100 if umidade is not None and umidade <= 1 else umidade, 0, " %")],
                ["T. ambiente", num(amb, 1, " °C") if amb is not None else "não informada"],
                ["Carga no momento", num(carga, 0, " %") if carga is not None else "não informada"],
                ["Termografista", ident.get("responsavel") or "–"],
            ],
            "pontos": pontos, "medicoes": linhas_med, "tmax": tmax_texto, "comparacao": comparacao, "observacoes": obs,
        })

    achados.sort(key=lambda x: -x["ordem"])
    for x in achados:
        del x["ordem"]

    # ---------------------------------------------------------------- resultado geral e resumo
    pior = nucleo_analise.pior(a["resumo"]["severidade"] for a, _, _ in itens)
    contagem = {}
    for a, _, _ in itens:
        for r in a["regioes"]:
            s = r.get("severidade")
            if s in NIVEIS:
                contagem[s] = contagem.get(s, 0) + 1
    contagem_texto = " · ".join(f"{q} {NIVEIS[s]['rotulo'].lower()}" for s, q in sorted(contagem.items(), key=lambda x: -NIVEIS[x[0]]["ordem"]))
    nao_avaliadas = [r.get("nome") for a, _, _ in itens for r in a["regioes"] if r.get("severidade") == "nao_avaliado"]
    if not achados and pior == "nao_avaliado":
        texto = ("Os componentes não puderam ser avaliados: para-raios e isoladores se comparam com a mesma peça das "
                 "outras fases, que não aparece nas imagens. Recomenda-se nova inspeção enquadrando as três fases.")
    elif not achados:
        texto = ("Não foram identificadas anomalias térmicas acima dos limites do critério nos componentes avaliados. "
                 "Recomenda-se manter a periodicidade de inspeção.")
    else:
        quantas = "Foi identificada 1 anomalia térmica que requer ação" if len(achados) == 1 else f"Foram identificadas {len(achados)} anomalias térmicas que requerem ação"
        texto = f"{quantas}, {'em' if len(achados) == 1 else 'a mais severa em'} nível {NIVEIS[pior]['rotulo'].lower()}."
        if achados[0]["prazo"] != "–":
            texto += f" Prazo para a correção da mais severa: {achados[0]['prazo']}."
    resultado = {"rotulo": NIVEIS[pior]["rotulo"], "cor": _sev(pior), "texto": texto,
                 "contagem": f"Pontos avaliados: {contagem_texto}." if contagem_texto else ""}

    imagens = None
    historico = None
    if n_img > 1:
        imagens = []
        for k, (a, _, _) in enumerate(itens, start=1):
            r = a["resumo"]
            p = r.get("ponto_mais_quente")
            imagens.append({"item": f"4.{k}", "equipamento": rotulo(a), "arquivo": curto(a["arquivo"], 40),
                            "tmax": num(p["t_max"], 1, " °C") if p else "–",
                            "onde": p["componente"]["nome"] if p and p.get("componente") else "–",
                            "classe": r["severidade_rotulo"], "cor": _sev(r["severidade"])})
        historico = _historico(itens, rotulo)

    referencias = [[nome, num(ref.get("mta_c"), 0, " °C") if ref.get("mta_c") else "não se aplica (semelhantes)", ref.get("fonte", "")]
                   for nome, ref in referencias_usadas.items()]

    codigo = codigo_conferencia(itens, responsavel)
    return {
        "versao": versao, "numero": numero, "emissao": f"{agora:%d/%m/%Y}", "autor": nome_empresa or "Inspeção termográfica",
        "cores": CORES,
        "empresa": {"nome": nome_empresa, "subtitulo": (empresa.get("subtitulo") or "").strip()}, "logo": logo_arquivo,
        "titulo": "Relatório de inspeção termográfica",
        "subtitulo": f"{lista(instalacoes, 3)} · {periodo} · avaliação conforme ABNT NBR 15866",
        "identificacao": identificacao,
        "resultado": resultado,
        "resumo": {"secao": "2. Resumo dos resultados", "achados": achados, "imagens": imagens, "historico": historico,
                   "sem_achados": "Nenhum ponto acima dos limites do critério." if not achados else None},
        "criterio": {
            "secao": "3. Condições e critério de avaliação",
            "normas": [list(n) for n in NORMAS],
            "metodo": METODO,
            "faixas": [["ΔT entre semelhantes (partes condutoras)", faixas_texto(crit["similares"], " °C")],
                       ["ΔT entre semelhantes (para-raios e isoladores)", faixas_texto(crit["dieletrico"], " °C")],
                       ["Temperatura projetada em relação à MTA", faixas_texto(crit["mta_faixas"], " %")]],
            "acoes": [{"rotulo": NIVEIS[k]["rotulo"], "acao": NIVEIS[k]["acao"], "cor": _sev(k),
                       "prazo": "próxima inspeção periódica" if k == "normal" else _dias(equipamentos.PRAZO_DIAS[k])} for k in niveis],
            "referencias": referencias,
        },
        "registros": registros,
        "conclusao": {
            "secao": "5. Conclusão e recomendações", "rotulo": NIVEIS[pior]["rotulo"], "texto": texto, "cor": _sev(pior),
            "achados": achados,
            "nao_avaliadas": (", ".join(nao_avaliadas[:6]) + ("…" if len(nao_avaliadas) > 6 else "")) if nao_avaliadas and pior != "nao_avaliado" else None,
            "ressalva": RESSALVA,
        },
        "assinatura": {"secao": "6. Responsável técnico", "nome": responsavel.get("nome") or "",
                       "funcao": responsavel.get("funcao") or "", "registro": responsavel.get("registro") or "", "art": art or ""},
        "conferencia": " ".join(codigo[i:i + 4] for i in range(0, 32, 4)),
        "rodape": f"Relatório nº {numero}" + (f" · {nome_empresa}" if nome_empresa else ""),
    }
