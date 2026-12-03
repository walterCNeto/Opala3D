"""Cotas comuns do distribuidor e dos cabos de vela (referencial do carro, mm)."""
import math

from _comum import geo_de
from _motor import CILINDROS, VELA_FORA_P, VELA_PONTA_P

CENTRO = (1050.0, 703.4, 200.0)  # geo.pos do distribuidor
TORRE_PCD, TORRE_R = 27.0, 8.0
TORRE_Y = 66.0  # topo das torres, acima do centro
CENTRAL_Y = 80.0
# torres no sentido de giro do rotor, na ordem de ignição 1-5-3-6-2-4
ANGULOS = {cil: math.radians(a) for cil, a in zip((1, 5, 3, 6, 2, 4), (-30, -90, -150, 150, 90, 30))}
X_VELA = {i + 1: geo_de("bloco")["pos"][0] + x for i, x in enumerate(CILINDROS)}
_D = (VELA_FORA_P[0] - VELA_PONTA_P[0], VELA_FORA_P[1] - VELA_PONTA_P[1])
VELA_U = (0.0, _D[0] / math.hypot(*_D), _D[1] / math.hypot(*_D))  # eixo da vela, para fora


def torre(cil):
    """(x, z) da torre do cilindro, relativos ao centro."""
    a = ANGULOS[cil]
    return TORRE_PCD * math.cos(a), TORRE_PCD * math.sin(a)


def terminal(cil, d=0.0):
    """Ponto do eixo da vela a `d` mm do terminal, para fora."""
    return (X_VELA[cil], VELA_FORA_P[0] + VELA_U[1] * d, VELA_FORA_P[1] + VELA_U[2] * d)
