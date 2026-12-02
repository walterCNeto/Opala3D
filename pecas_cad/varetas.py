"""Varetas (12) — Fig. 325-B item 17: do fundo do tucho ao balancim.

Origem na ponta de baixo, com a válvula fechada.
"""
from _comum import cil, esfera, principal
from _motor import COMANDO_BASE, COMPRIMENTO_TUCHO, EIXO_TUCHO

# ---------------------------------------------------------------- parâmetros (mm)
RAIO, PONTA = 4.0, 4.6
INICIO = COMANDO_BASE + 34  # distância do centro do comando


def ponto(d):
    return 0, EIXO_TUCHO[0] * d, EIXO_TUCHO[1] * d


def construir():
    fim = COMPRIMENTO_TUCHO - INICIO - PONTA
    return cil(RAIO, ponto(0), ponto(fim)) + esfera(PONTA, ponto(0)) + esfera(PONTA, ponto(fim))


if __name__ == "__main__":
    principal("varetas", construir)
