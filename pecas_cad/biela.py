"""Biela — Fig. 325-A item 9, com a capa e as porcas (10).

Alma em I entre o olhal do pino e a cabeça no moente. A mesma malha serve às seis (campo "malha").

Referencial local: origem no centro do moente, y até o pino do pistão, x ao longo do virabrequim.
"""
from build123d import Plane

from _comum import caixa, cil, prisma, principal, sextavado
from _motor import BIELA, PINO_R, RAIO_MOENTE

# ---------------------------------------------------------------- parâmetros (mm)
MEIA_X, ALMA_X = 13.0, 11.0
CABECA_R, OLHAL_R = 32.0, 17.0
PARAFUSO_Z = 29.0


def trapezio(x0, espessura, meia0, meia1, y0, y1):
    """Prisma ao longo de x com meia largura meia0 em y0 e meia1 em y1."""
    plano = Plane(origin=(x0, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))  # v = -y
    return prisma([(-meia0, -y0), (meia0, -y0), (meia1, -y1), (-meia1, -y1)], espessura, plano)


def construir():
    peca = trapezio(-ALMA_X, 2 * ALMA_X, 17, 11, 20, BIELA - 8)
    for x0 in (-ALMA_X - 1, ALMA_X - 6):  # rebaixos laterais do perfil em I
        peca -= trapezio(x0, 7, 9, 6, 40, BIELA - 22)
    peca += cil(CABECA_R, (-MEIA_X, 0, 0), (MEIA_X, 0, 0))
    peca += cil(OLHAL_R, (-MEIA_X, BIELA, 0), (MEIA_X, BIELA, 0))
    # orelhas dos parafusos da capa e as porcas
    for s in (-1, 1):
        peca += caixa((-MEIA_X + 2, MEIA_X - 2), (-13, 13), sorted((s * 22, s * (PARAFUSO_Z + 6))))
        peca += cil(4.5, (0, -16, s * PARAFUSO_Z), (0, 16, s * PARAFUSO_Z))
        peca += sextavado((0, -12.5, s * PARAFUSO_Z), (0, -1, 0), 10, 5)
    peca -= cil(RAIO_MOENTE, (-MEIA_X - 1, 0, 0), (MEIA_X + 1, 0, 0))
    peca -= cil(PINO_R, (-MEIA_X - 1, BIELA, 0), (MEIA_X + 1, BIELA, 0))
    for s in (-1, 1):  # fenda da junta entre a biela e a capa
        peca -= caixa((-MEIA_X - 1, MEIA_X + 1), (-0.5, 0.5), sorted((s * 34, s * 40)))
    return peca


if __name__ == "__main__":
    principal("biela", construir)
