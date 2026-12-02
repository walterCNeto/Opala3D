"""Tuchos (12) — Fig. 325-A item 6.

Origem no ponto do ressalto com a válvula fechada; o eixo segue a vareta, do comando ao balancim.
"""
from _comum import cil, cone, principal, tubo
from _motor import EIXO_TUCHO

# ---------------------------------------------------------------- parâmetros (mm)
RAIO, ALTURA = 11.0, 36.0


def ponto(d):
    return 0, EIXO_TUCHO[0] * d, EIXO_TUCHO[1] * d


def construir():
    peca = cone(5, RAIO, ponto(0), ponto(5))
    peca += cil(RAIO, ponto(4.9), ponto(ALTURA))
    peca -= cil(7.5, ponto(ALTURA - 14), ponto(ALTURA + 1))
    peca -= tubo(RAIO + 1, RAIO - 1.5, ponto(14), ponto(18))
    return peca


if __name__ == "__main__":
    principal("tuchos", construir)
