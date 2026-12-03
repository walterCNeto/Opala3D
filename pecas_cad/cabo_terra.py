"""Cabo terra, da bateria ao bloco — Fig. 324 item 24.

Braçadeira no polo −, o cabo voltando por dentro do para-lama até o lado direito do bloco, onde o
olhal é preso por um parafuso. A figura mostra o terminal; o caminho até a bateria é estimado.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _bateria import POLO_NEG_X, POLO_Z, TERMINAL_Y
from _cabo import CABO_R, olhal, terminal_polo
from _comum import cil, geo_de, principal, sextavado, varrido

# ---------------------------------------------------------------- parâmetros (mm)
P = Vector(*geo_de("cabo_terra")["pos"])
B = Vector(*geo_de("bateria")["pos"])
POLO = B + Vector(POLO_NEG_X, TERMINAL_Y, POLO_Z)
BLOCO_Z = 109.5  # parede direita do bloco no ponto do terra (medida na malha)
PONTO = Vector(1300, 478, BLOCO_Z + 2)


def L(p):
    return tuple(Vector(*p) - P)


def construir():
    saida = Vector(-0.55, 0, -0.84)
    caminho = [tuple(POLO + saida * 26), (1880, 738, 436), (1790, 722, 408), (1690, 655, 405), (1590, 565, 405),
               (1480, 505, 365), (1385, 482, 270), (1322, 473, 175), tuple(PONTO + Vector(4, 0, 12))]
    peca = varrido([L(p) for p in caminho], CABO_R)
    peca += terminal_polo(L, tuple(POLO), tuple(saida))
    peca += olhal(L, tuple(PONTO), (0, 0, 1))
    peca += cil(CABO_R + 2, L(tuple(PONTO + Vector(2, 0, 2))), L(tuple(PONTO + Vector(5, -1, 16))))
    return peca + sextavado(L(tuple(PONTO + Vector(-3, 0, 2))), (0, 0, 1), 15, 8)


if __name__ == "__main__":
    principal("cabo_terra", construir)
