"""Gera uma pasta de dados fictícia e cheia para demonstrar o Pyron (apresentação, marketing, telas de exemplo).

Usa termogramas reais como molde (as inspeções de ``--moldes``, com matriz e imagem original) e monta subestações
da Paraíba com equipamentos, histórico de 2 anos por equipamento (alguns esquentando, outros estáveis), condições
de carga e ambiente e pendências em todas as situações (aberta, programada, aguarda reinspeção, verificada,
descartada). Cada inspeção é recalculada pelo próprio Pyron (``servidor._calcular``): severidade, % da MTA e ΔT
saem da regra de verdade, não são inventados.

Nunca escreve nos dados reais: a pasta de destino precisa ser nova (ou vazia).

Uso:
    python -m ferramentas.gerar_demo --destino saida/dados_marketing
    python -m ferramentas.gerar_demo --destino saida/dados_marketing --moldes saida/dados_demo app/dados_app --total 110
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import random
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

# subestação: equipamentos (nome que aparece na tela)
SUBESTACOES = {
    "SE Campina Grande II": ["TR-01 230/69 kV", "TR-02 230/69 kV", "Para-raios 69 kV · Bay 02", "Chave seccionadora 89-4"],
    "SE Bodocongó": ["Chave seccionadora CS-12", "Disjuntor 52-3 69 kV", "Para-raios 13,8 kV · Bay 05"],
    "SE Patos": ["TR-03 138/69 kV", "Bucha TR-03 · fase B", "Para-raios 138 kV · Bay 01", "Barramento 69 kV · conexão C2"],
    "SE Sousa": ["TR-01 69/13,8 kV", "Religador 21L4", "Chave fusível 13,8 kV · Alimentador 03"],
    "SE Cajazeiras": ["Disjuntor 52-1 138 kV", "Para-raios 138 kV · Bay 03", "TC 138 kV · fase A"],
    "SE Guarabira": ["TR-02 69/13,8 kV", "Chave seccionadora 29-7", "Conector de barra 13,8 kV"],
    "SE Monteiro": ["TR-01 69/13,8 kV", "Para-raios 69 kV · Bay 01"],
    "SE Mussuré (João Pessoa)": ["Autotransformador AT-01 230/138 kV", "Disjuntor 52-7 230 kV", "Bucha AT-01 · fase A"],
}
RESPONSAVEIS = ["Eng. Marina Duarte", "Téc. Rafael Lima", "Téc. Joana Ferreira", "Eng. Paulo Henrique", "Téc. Diego Souza"]
NOTAS = {
    "programada": "Reaperto da conexão programado para a próxima parada.",
    "corrigida": "Conexão limpa e reapertada; falta a reinspeção com carga.",
    "verificada": "Reinspeção feita com carga: temperatura normal.",
    "descartada": "Reflexo do sol na carcaça, confirmado em campo.",
    "aberta": "",
}


def _moldes(pastas: list[Path]):
    """Inspeções com matriz e original nas pastas de molde (uma por arquivo de imagem)."""
    from app.armazenamento import Armazenamento

    vistos, saida = set(), []
    for pasta in pastas:
        arm = Armazenamento(pasta)
        for it in arm.listar():
            a, m, orig = arm.obter(it["id"]), arm.matriz(it["id"]), arm.original(it["id"])
            if a is None or m is None or not orig or a["arquivo"] in vistos or not np.isfinite(m).any():
                continue
            vistos.add(a["arquivo"])
            saida.append((a, m, orig))
    return saida


def _aquecer(m: np.ndarray, graus: float) -> np.ndarray:
    """Soma ``graus`` só onde já é quente (o ponto quente cresce, o fundo fica): o ΔT entre fases aumenta."""
    validos = m[np.isfinite(m)]
    base, topo = np.percentile(validos, 60), validos.max()
    peso = np.clip((m - base) / max(topo - base, 1e-3), 0, 1) ** 2
    return (m + graus * peso).astype(np.float32)


def gerar(destino: Path, pastas_molde: list[Path], total: int, semente: int = 7) -> None:
    random.seed(semente)
    np.random.seed(semente)
    destino = destino.resolve()
    if destino.exists() and any(destino.iterdir()):
        raise SystemExit(f"{destino} já tem arquivos: escolha uma pasta nova (os dados reais nunca são tocados).")
    destino.mkdir(parents=True, exist_ok=True)
    moldes = _moldes([p.resolve() for p in pastas_molde])
    if not moldes:
        raise SystemExit("Nenhum termograma com matriz nas pastas de molde.")
    config = pastas_molde[0] / "config.json"
    if config.exists():
        dados = json.loads(config.read_text(encoding="utf-8"))
        dados["empresa"] = {"nome": "Concessionária Exemplo (fictícia)", "subtitulo": "Manutenção preditiva de subestações"}
        (destino / "config.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    os.environ["PYRON_DADOS"] = str(destino)  # o servidor importado aponta para a pasta nova, nunca para a real
    from app import pendencias, servidor
    from app.armazenamento import Armazenamento

    arm = Armazenamento(destino)
    servidor.armazenamento = arm
    hoje = datetime.now().replace(microsecond=0)
    equipamentos = [(inst, eq) for inst, lista in SUBESTACOES.items() for eq in lista]
    por_equip = total / len(equipamentos)
    # para-raios com foto de para-raio; o resto começa pelas fotos só com pontos quentes (conexões, buchas)
    com_pr = [x for x in moldes if any(r["classe"] == "para_raio" for r in x[0]["regioes"])]
    sem_pr = [x for x in moldes if x not in com_pr] + com_pr
    usados = {"pr": 0, "outro": 0}
    feitas = 0
    for inst, nome in equipamentos:
        tipo = "pr" if nome.lower().startswith("para-raios") else "outro"
        lista = com_pr or moldes if tipo == "pr" else sem_pr
        a0, m0, orig = lista[usados[tipo] % len(lista)]
        usados[tipo] += 1
        ritmo = random.choice([0.0, 0.0, 0.0, 0.0, 0.1, 0.2, 0.4, 0.7, 1.1])  # °C por mês no ponto quente
        qtd = max(2, min(8, round(por_equip + random.uniform(-2, 2))))
        inicio = hoje - timedelta(days=random.randint(540, 760))
        fim = hoje - timedelta(days=random.randint(2, 75))
        datas = sorted(inicio + (fim - inicio) * (i / max(qtd - 1, 1)) + timedelta(days=random.randint(-12, 12)) for i in range(qtd))
        for i, quando in enumerate(datas):
            meses = (quando - datas[0]).days / 30.4
            m = _aquecer(m0, ritmo * meses + random.uniform(-0.8, 0.8))
            a = copy.deepcopy(a0)
            a["id"] = uuid.uuid4().hex
            hora = quando.replace(hour=random.randint(8, 16), minute=random.randint(0, 59), second=0)
            a["data_captura"] = a["criado_em"] = hora.isoformat()
            a.setdefault("metadados", {})["data_hora"] = hora.isoformat()
            a["identificacao"] = {"instalacao": inst, "equipamento": nome, "responsavel": random.choice(RESPONSAVEIS)}
            a["condicoes"] = {"ambiente_c": round(random.uniform(24, 34), 1), "carga_pct": round(random.uniform(72, 96))}
            a.pop("acompanhamento", None)
            a["fonte"] = random.choice(["manual", "manual", "celular", "monitoramento"])
            servidor._calcular(a, m)
            ultima = i == len(datas) - 1
            if a["resumo"]["severidade"] not in ("normal", "sem_medida", "nao_avaliado"):
                if ultima:
                    situacao = random.choice(["aberta", "aberta", "programada", "programada", "corrigida", "verificada", "descartada"])
                else:
                    situacao = random.choice(["verificada", "verificada", "descartada", "corrigida"])
                prazo = (hora + timedelta(days=random.randint(10, 90))).date()
                if situacao == "aberta" and random.random() < 0.3:
                    prazo = (hoje - timedelta(days=random.randint(2, 20))).date()  # algumas vencidas, poucas
                corpo = {"status": situacao, "prazo": prazo.isoformat(), "responsavel": random.choice(RESPONSAVEIS),
                         "nota": NOTAS[situacao]}
                if situacao != "aberta":
                    corpo["ordem_servico"] = f"OS-{hora:%y}{random.randint(1000, 9999)}"
                pendencias.atualizar(a, corpo, agora=hora + timedelta(days=random.randint(1, 8)), autor=corpo["responsavel"])
            arm.salvar(a, original=orig, matriz=m)
            feitas += 1
    print(f"{feitas} inspeções em {len(equipamentos)} equipamentos de {len(SUBESTACOES)} subestações, em {destino}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--destino", type=Path, default=Path("saida/dados_marketing"))
    ap.add_argument("--moldes", type=Path, nargs="+", default=[Path("saida/dados_demo"), Path("app/dados_app")])
    ap.add_argument("--total", type=int, default=110)
    ap.add_argument("--semente", type=int, default=7)
    a = ap.parse_args()
    gerar(a.destino, a.moldes, a.total, a.semente)


if __name__ == "__main__":
    main()
