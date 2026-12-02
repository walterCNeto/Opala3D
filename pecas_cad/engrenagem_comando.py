"""Engrenagem do comando — Fig. 325-A item 20, com o parafuso (21).

Dobro dos dentes da do virabrequim, engrenada nela.

Referencial local = o do carro, centrado em geo.pos, no eixo do comando.
"""
import math

from _comum import cil, geo_de, principal, sextavado
from _distribuicao import LINHA, RAIOS, engrenagem
from _motor import DENTES, ENGRENAGEM_X

_DX = geo_de("bloco")["pos"][0] - geo_de("engrenagem_comando")["pos"][0]
X0, X1 = ENGRENAGEM_X[0] + _DX, ENGRENAGEM_X[1] + _DX


def construir():
    # um vão virado para o virabrequim, onde entra o dente dele
    peca = engrenagem(RAIOS[1], DENTES[1], LINHA + math.pi + math.pi / DENTES[1], X0, X1)
    peca -= cil(RAIOS[1] - 15, (X1 - 3, 0, 0), (X1 + 1, 0, 0))
    peca += cil(27, (X0, 0, 0), (X1 + 1, 0, 0))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        y, z = 46 * math.cos(a), 46 * math.sin(a)
        peca -= cil(13, (X0 - 1, y, z), (X1 + 2, y, z))
    peca += cil(14, (X1 + 0.5, 0, 0), (X1 + 2.5, 0, 0)) + sextavado((X1 + 2, 0, 0), (1, 0, 0), 17, 6)
    return peca


if __name__ == "__main__":
    principal("engrenagem_comando", construir)
