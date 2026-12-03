"""Ponta de eixo dianteira esquerda — Fig. 350 item 23.

Braço forjado em pé entre os dois pivôs (19, 28), com os olhais, o cubo central com a flange, o eixo
da roda (mancais em dois diâmetros, rosca e porca 24, furo da cupilha 20) para fora do carro e a
orelha de trás onde prende o braço de direção.

Referencial local = o do carro, centrado em geo.pos (z positivo = para o centro do carro).
"""
from build123d import Plane

from _comum import cil, cone, geo_de, prisma, principal, secoes, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
P = geo_de("ponta_eixo_e")["pos"]


def L(x, y, z):
    return (x - P[0], y - P[1], z - P[2])


PIVO_INF, PIVO_SUP = L(1333.5, 250, -680), L(1333.5, 560, -660)
BRACO = L(1333.5, 270, -614)  # orelha sob o braço de direção
OLHAL_R, OLHAL_H = 21.0, 20.0
# seções do braço em pé: (y, z do centro, meia largura em x, meia espessura em z)
BRACO_PE = [(-40, 8, 17, 13), (-12, 20, 30, 12), (18, 24, 30, 12), (58, 36, 17, 11), (130, 46, 13, 10),
            (190, 44, 13, 10), (222, 30, 17, 11)]
FLANGE = [(-44, -20), (-44, 20), (-20, 40), (20, 40), (44, 20), (44, -20), (20, -38), (-20, -38)]  # (x, y)


def secao(y, z, mx, mz):
    return [(-mx, y, z - mz), (mx, y, z - mz), (mx, y, z + mz), (-mx, y, z + mz)]


def orelha_do_braco():
    """Haste do cubo até a orelha, sob o braço de direção, com o pino que sobe."""
    bx, by, bz = BRACO

    def quadro(x, y, z, mx, my):
        return [(x - mx, y - my, z), (x + mx, y - my, z), (x + mx, y + my, z), (x - mx, y + my, z)]

    haste = secoes(quadro(0, -28, 20, 20, 12), quadro(bx, by, bz - 10, 17, 6))
    return haste + cil(19, (bx, by - 6, bz), (bx, by + 6, bz)) + cil(8, (bx, by + 5, bz), (bx, by + 20, bz))


def construir():
    peca = None
    for a, b in zip(BRACO_PE, BRACO_PE[1:]):
        trecho = secoes(secao(*a), secao(*b))
        peca = trecho if peca is None else peca + trecho
    # olhais dos pivôs, do lado de dentro do braço, com o pino até o centro da junta
    for (x, y, z), s in ((PIVO_INF, 1), (PIVO_SUP, -1)):
        yo = y + s * 30
        peca += cil(OLHAL_R, (x, yo - OLHAL_H / 2, z), (x, yo + OLHAL_H / 2, z))
        peca += cone(8, 11, (x, y, z), (x, yo, z))
        peca += sextavado((x, yo + s * (OLHAL_H / 2 - 1), z), (0, s, 0), 17, 9)
    # cubo central e flange do freio
    flange = prisma(FLANGE, 10, Plane(origin=(0, 0, 6), x_dir=(1, 0, 0), z_dir=(0, 0, 1)))
    for x, y in ((-32, -17), (-32, 17), (32, 17), (32, -17)):
        flange -= cil(5.5, (x, y, 5), (x, y, 17))
    peca += flange + cil(31, (0, 0, 4), (0, 0, 30))
    # eixo da roda
    peca += cil(27, (0, 0, -2), (0, 0, 8)) + cil(21, (0, 0, -28), (0, 0, -1)) + cone(21, 15, (0, 0, -34), (0, 0, -27))
    peca += cil(15, (0, 0, -56), (0, 0, -33)) + cil(9.5, (0, 0, -78), (0, 0, -55))
    peca += sextavado((0, 0, -57), (0, 0, -1), 27, 12)
    peca -= cil(2.2, (-14, 0, -74), (14, 0, -74))  # furo da cupilha
    return peca + orelha_do_braco()


if __name__ == "__main__":
    principal("ponta_eixo_e", construir)
