"""Cabo positivo, da bateria ao motor de partida — forma estimada: o manual não tem figura numerada.

Braçadeira no polo +, o cabo descendo por dentro do para-lama direito, passando ao lado do radiador e
do bloco, até o olhal no borne de entrada do solenoide.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _bateria import POLO_POS_X, POLO_Z, TERMINAL_Y
from _cabo import CABO_R, olhal, terminal_polo
from _comum import cil, geo_de, principal, sextavado, varrido

# ---------------------------------------------------------------- parâmetros (mm)
P = Vector(*geo_de("cabo_bateria")["pos"])
B = Vector(*geo_de("bateria")["pos"])
M = Vector(*geo_de("motor_partida")["pos"])
BORNE = M + Vector(111, 66 + 9, -10)  # borne grosso do solenoide (motor_partida.py)
POLO = B + Vector(POLO_POS_X, TERMINAL_Y, POLO_Z)


def L(p):
    return tuple(Vector(*p) - P)


def construir():
    saida = Vector(-0.65, 0, -0.76)
    caminho = [tuple(POLO + saida * 26), (1722, 735, 455), (1668, 690, 412), (1604, 590, 385), (1520, 492, 360),
               (1380, 448, 322), (1200, 432, 298), (1050, 448, 288), (965, 458, 258), (936, 452, 205),
               tuple(BORNE + Vector(9, 1, 0))]
    peca = varrido([L(p) for p in caminho], CABO_R)
    peca += terminal_polo(L, tuple(POLO), tuple(saida))
    peca += olhal(L, tuple(BORNE), (1, 0, 0))
    peca += cil(CABO_R + 3, L(tuple(BORNE + Vector(1, 0, 0))), L(tuple(BORNE + Vector(15, 1, 0))))
    return peca + sextavado(L(tuple(BORNE - Vector(2, 0, 0))), (-1, 0, 0), 15, 5)


if __name__ == "__main__":
    principal("cabo_bateria", construir)
