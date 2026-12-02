"""Velas de ignição (6) — Fig. 325-B item 1 (Fig. 324 item 3).

Inclinadas pela face direita do cabeçote, com o eletrodo dentro da câmara.
Origem no eletrodo, z para a direita do carro.
"""
from build123d import Vector

from _comum import cil, cone, principal, sextavado
from _motor import VELA_FORA_P, VELA_PONTA_P

D = Vector(0, VELA_FORA_P[0] - VELA_PONTA_P[0], VELA_FORA_P[1] - VELA_PONTA_P[1])
COMPRIMENTO = D.length
U = D.normalized()


def p(d):
    return tuple(U * d)


def construir():
    peca = cil(1.4, p(0), p(7)) + cil(7, p(5), p(26))  # eletrodo e rosca
    peca += cil(8, p(25.5), p(52.5)) + cil(11, p(52), p(58))
    peca += sextavado(p(57.5), tuple(U), 19, 9)
    peca += cone(7.5, 5.5, p(66), p(COMPRIMENTO - 6))
    for d in (70, 75):
        peca += cil(8.5, p(d), p(d + 2.5))
    peca += cil(3.5, p(COMPRIMENTO - 7), p(COMPRIMENTO))
    return peca


if __name__ == "__main__":
    principal("velas", construir)
