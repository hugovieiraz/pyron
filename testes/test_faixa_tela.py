"""Faixa de cores da tela: ancorada no equipamento identificado, sem mexer na faixa de entrada dos modelos."""

import numpy as np
import pytest

from nucleo import render


def _cena(defeito: float | None = None):
    """Céu a -30 °C, estrutura fria a 0 °C e um para-raio de 20 a 28 °C (mais quente em cima)."""
    t = np.full((120, 160), -30.0)
    t[90:, :] = 0.0  # estrutura e chão frios
    corpo = np.linspace(28.0, 20.0, 70)[:, None] * np.ones((70, 20))
    t[20:90, 70:90] = corpo
    if defeito is not None:
        t[30, 80] = defeito
    para_raio = {"id": "r1", "classe": "para_raio", "caixa": [66, 16, 94, 92]}
    return t, [para_raio]


def test_para_raio_sai_do_topo_da_paleta():
    t, regioes = _cena()
    antes = render.faixa_exibicao(t)
    lo, hi = render.faixa_tela(t, regioes)
    corpo = t[20:90, 70:90]
    no_topo = lambda a, b: (((corpo - a) / (b - a)) > 0.8).mean()
    assert hi == antes[1] == 28.0  # o ponto mais quente continua no topo
    assert lo > antes[0]
    assert no_topo(*antes) > 0.5
    assert no_topo(lo, hi) < no_topo(*antes)
    # a base sobe só até a metade do caminho: a estrutura fria em volta continua acima da base (visível)
    ancora = hi - (hi - np.median(corpo)) / (1 - render.CORPO_NA_PALETA)
    assert lo == pytest.approx(antes[0] + render.PESO_DA_ANCORA * (ancora - antes[0]), abs=0.5)
    assert lo < ancora


def test_defeito_muito_quente_mantem_a_faixa_de_antes():
    t, regioes = _cena(defeito=90.0)
    assert render.faixa_tela(t, regioes) == render.faixa_exibicao(t)


def test_sem_regiao_usa_a_parte_quente_do_equipamento():
    t, _ = _cena()
    lo, hi = render.faixa_tela(t, [])
    assert render.faixa_exibicao(t)[0] < lo < hi


def test_cena_uniforme_nao_ganha_contraste_de_ruido():
    # a faixa mínima de 5 °C impede a base de subir até o ruído; a base fica onde já estava
    t = np.full((60, 80), 25.0) + np.random.default_rng(0).normal(0, 0.1, (60, 80))
    assert render.faixa_tela(t, [{"classe": "para_raio", "caixa": [10, 10, 70, 50]}]) == render.faixa_exibicao(t)


def test_entrada_dos_modelos_nao_muda():
    from nucleo.detectores import preparo

    t, _ = _cena()
    assert preparo.faixa(t) == render.faixa_exibicao(t)
