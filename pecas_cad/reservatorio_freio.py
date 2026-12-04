"""Reservatório duplo do cilindro-mestre — fig. 355A itens 5 (reservatório) e 2 (tampa serrilhada).

Referencial local = o do carro, centrado em geo.pos (o do cilindro-mestre).
"""
import math

from _comum import cil, cone, principal
from cilindro_mestre import RESERVATORIOS

VARIOS_SOLIDOS = True
# ---------------------------------------------------------------- parâmetros (mm)
COPO_R, COPO_Y, TAMPA_Y = 29.0, (42.0, 92.0), 108.0


def construir():
    peca = None
    for x in RESERVATORIOS:
        copo = cil(17, (x, 30.2, 0), (x, 36, 0)) + cil(21, (x, 34, 0), (x, COPO_Y[0] + 3, 0))
        copo += cone(23, COPO_R, (x, COPO_Y[0] + 2, 0), (x, COPO_Y[0] + 12, 0))
        copo += cil(COPO_R, (x, COPO_Y[0] + 11, 0), (x, COPO_Y[1], 0))
        copo += cil(COPO_R + 1.6, (x, 70, 0), (x, 74, 0))  # marca de nível
        copo += cil(31.5, (x, COPO_Y[1] - 1, 0), (x, TAMPA_Y - 3, 0)) + cil(20, (x, TAMPA_Y - 4, 0), (x, TAMPA_Y, 0))
        for k in range(18):  # serrilha da tampa
            t = 2 * math.pi * k / 18
            q = (x + 31.5 * math.cos(t), 31.5 * math.sin(t))
            copo += cil(2.4, (q[0], COPO_Y[1], q[1]), (q[0], TAMPA_Y - 4, q[1]))
        peca = copo if peca is None else peca + copo
    return peca


if __name__ == "__main__":
    principal("reservatorio_freio", construir, VARIOS_SOLIDOS)
