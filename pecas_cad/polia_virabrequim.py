"""Compensador harmônico com a polia — Fig. 326 item 7.

Cubo na ponta dianteira do virabrequim, anel de inércia ligado pelo anel de borracha (rebaixo),
polia com o canal em V no plano das outras e os três parafusos da face (dois de 3/8" e um de 5/16").

Desenhado no referencial do carro centrado em geo.pos (x frente, y cima, +z direita) e girado no
fim para o local de geo (rot [0, 0, 90]: y local = -x do carro).
"""
import math

from build123d import Axis

from _comum import cil, geo_de, principal, sextavado, tubo
from _motor import CANAL_LARGURA, PLANO_CORREIA, POLIAS, aro_em_v

# ---------------------------------------------------------------- parâmetros (mm)
_P = geo_de("polia_virabrequim")["pos"]
RAIO = POLIAS["polia_virabrequim"][2]
PLANO = PLANO_CORREIA - _P[0]
INERCIA_R, INERCIA_X = 82.0, (-30.0, -4.0)
CUBO_R, CUBO_X = 34.0, (-32.0, 31.0)
PARAFUSOS = [(90.0, 9.5), (210.0, 9.5), (330.0, 8.0)]  # (ângulo, diâmetro)
PCD = 30.0


def construir():
    i0, i1 = INERCIA_X
    peca = tubo(INERCIA_R, 58, (i0, 0, 0), (i1, 0, 0))  # anel de inércia
    peca += tubo(59, 51, (i0 + 6, 0, 0), (i1 - 6, 0, 0))  # borracha, recuada
    peca += tubo(52, CUBO_R - 2, (i0 + 2, 0, 0), (i1 - 2, 0, 0))
    # polia: aro em V, alma com alívios e o pescoço que a une ao anel
    a, b = PLANO - CANAL_LARGURA / 2, PLANO + CANAL_LARGURA / 2
    aro = aro_em_v(PLANO, RAIO)
    aro -= cil(RAIO - 15, (a - 1, 0, 0), (b - 4, 0, 0))
    peca += aro
    peca += tubo(70, 60, (i1 - 1, 0, 0), (a + 1, 0, 0))
    peca += cil(CUBO_R, (CUBO_X[0], 0, 0), (PLANO + CANAL_LARGURA / 2, 0, 0))
    peca += cil(26, (PLANO + 6, 0, 0), (CUBO_X[1] - 3, 0, 0))
    for i in range(6):
        t = math.pi / 6 + i * math.pi / 3
        y, z = 52 * math.cos(t), 52 * math.sin(t)
        peca -= cil(9, (b - 6, y, z), (b + 1, y, z))
    for ang, d in PARAFUSOS:
        t = math.radians(ang)
        y, z = PCD * math.cos(t), PCD * math.sin(t)
        peca += cil(d, (b - 1, y, z), (b + 2, y, z)) + sextavado((b + 1.5, y, z), (1, 0, 0), d * 1.6, 6)
    # furo central com o chavetamento (item 6)
    peca -= cil(12, (CUBO_X[1] - 12, 0, 0), (CUBO_X[1] + 1, 0, 0))
    return peca.rotate(Axis.Z, -90)


if __name__ == "__main__":
    principal("polia_virabrequim", construir)
