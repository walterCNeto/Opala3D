"""Cilindro-mestre duplo (Bendix) — Fig. 355A item 1.

Corpo com a flange de duas orelhas que parafusa no servo, as duas bases com os reservatórios (5) e
tampas serrilhadas (2) em linha, e as saídas dos dois circuitos na lateral.

Referencial local = o do carro, centrado em geo.pos.
"""
import math

from build123d import Plane

from _comum import cil, cone, prisma, principal, sextavado, tubo

# ---------------------------------------------------------------- parâmetros (mm)
FACE = -75.0  # x local da flange contra o servo
CORPO_R, FIM = 24.0, 92.0
RESERVATORIOS = (-24.0, 44.0)  # x de cada um
COPO_R, COPO_Y, TAMPA_Y = 29.0, (42.0, 92.0), 108.0
ABA = [(-48, -10), (-48, 10), (-24, 28), (0, 33), (24, 28), (48, 10), (48, -10), (24, -28), (0, -33), (-24, -28)]  # (z, y)


def construir():
    # no plano da flange u = -z e v = y
    peca = prisma(ABA, 11, Plane(origin=(FACE, 0, 0), x_dir=(0, 0, -1), z_dir=(1, 0, 0)))
    for z in (-37, 37):
        peca -= cil(5.5, (FACE - 1, 0, z), (FACE + 12, 0, z))
        peca += tubo(9.5, 4.5, (FACE + 10, 0, z), (FACE + 14, 0, z)) + sextavado((FACE + 13, 0, z), (1, 0, 0), 13, 8)
    peca += cil(30, (FACE + 8, 0, 0), (FACE + 24, 0, 0)) + cil(CORPO_R, (FACE + 20, 0, 0), (FIM - 8, 0, 0))
    peca += cone(CORPO_R, 19, (FIM - 9, 0, 0), (FIM, 0, 0)) + sextavado((FIM - 1, 0, 0), (1, 0, 0), 22, 7)
    for x in RESERVATORIOS:
        peca += cil(17, (x, 8, 0), (x, 36, 0)) + cil(21, (x, 34, 0), (x, COPO_Y[0] + 3, 0))
        peca += cone(23, COPO_R, (x, COPO_Y[0] + 2, 0), (x, COPO_Y[0] + 12, 0))
        peca += cil(COPO_R, (x, COPO_Y[0] + 11, 0), (x, COPO_Y[1], 0))
        peca += cil(COPO_R + 1.6, (x, 70, 0), (x, 74, 0))  # marca de nível
        peca += cil(31.5, (x, COPO_Y[1] - 1, 0), (x, TAMPA_Y - 3, 0)) + cil(20, (x, TAMPA_Y - 4, 0), (x, TAMPA_Y, 0))
        for k in range(18):  # serrilha da tampa
            t = 2 * math.pi * k / 18
            q = (x + 31.5 * math.cos(t), 31.5 * math.sin(t))
            peca += cil(2.4, (q[0], COPO_Y[1], q[1]), (q[0], TAMPA_Y - 4, q[1]))
    # saídas dos circuitos, para o lado de fora do carro
    for x in (-16, 52):
        peca += cil(13, (x, -4, -10), (x, -4, -32)) + sextavado((x, -4, -31), (0, 0, -1), 14, 9)
        peca -= cil(3.5, (x, -4, -26), (x, -4, -42))
    return peca


if __name__ == "__main__":
    principal("cilindro_mestre", construir)
