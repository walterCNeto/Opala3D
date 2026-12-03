"""Barra estabilizadora dianteira — forma estimada: o manual não tem figura numerada da peça.

Barra em "U": o trecho transversal à frente da travessa, as duas pontas dobradas para trás até os
braços inferiores, com o olhal, o parafuso da bieleta e os coxins em cada uma; no trecho
transversal, as buchas de borracha com as cintas e os suportes parafusados por baixo das
longarinas.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _comum import caixa, cil, dobrado, geo_de, principal, sextavado, tubo
from _estrutura import LONGARINA

# ---------------------------------------------------------------- parâmetros (mm)
P = Vector(*geo_de("barra_estab_diant")["pos"])
BARRA_R, CURVA = 11.5, 70.0
FRENTE_X, PONTA_X, ALTURA = 1590.0, 1390.0, 200.0
# os cantos e as pontas ficam por dentro do pneu esterçado e abaixo dos tirantes no fim do curso
MEIA_FRENTE, MEIA_PONTA = 385.0, 540.0
BRACO_Y = geo_de("bandeja_inf_e")["pos"][1] - 4.0  # face de baixo da alma do braço inferior
BUCHA_Z = LONGARINA[0][1]  # sob a longarina
TOPO_SUPORTE = LONGARINA[0][2] + 1.0


def L(p):
    return tuple(Vector(*p) - P)


def bloco(x, y, z):
    a, b = L((x[0], y[0], z[0])), L((x[1], y[1], z[1]))
    return caixa((a[0], b[0]), (a[1], b[1]), (a[2], b[2]))


def bieleta(z):
    """Olhal na ponta da barra, parafuso até o braço inferior e os coxins."""
    x = PONTA_X
    peca = cil(19, L((x, ALTURA - 7, z)), L((x, ALTURA + 7, z)))
    # a porca de cima fica rente ao braço: o tirante esterçado passa logo acima
    for y0, y1 in ((ALTURA - 17, ALTURA - 6), (ALTURA + 6, ALTURA + 16), (BRACO_Y - 11, BRACO_Y + 0.5)):
        peca += cil(15, L((x, y0, z)), L((x, y1, z)))
    peca += cil(6, L((x, ALTURA - 23, z)), L((x, BRACO_Y + 7, z)))
    peca += tubo(10, 5, L((x, ALTURA + 15, z)), L((x, BRACO_Y - 10, z)))
    peca += sextavado(L((x, ALTURA - 16.5, z)), (0, -1, 0), 17, 8)
    return peca + sextavado(L((x, BRACO_Y + 0.5, z)), (0, 1, 0), 17, 5)


def suporte(z):
    """Bucha de borracha, cinta em U, haste e a aba parafusada na longarina."""
    x = FRENTE_X
    peca = bloco((x - 20, x + 15), (ALTURA - 19, ALTURA + 20), (z - 20, z + 20))
    peca += bloco((x - 25, x + 59), (ALTURA + 17, ALTURA + 25), (z - 14, z + 14))  # cinta
    # a haste sobe à frente da barra central: atrás dela passam os tirantes esterçados
    peca += bloco((x + 52, x + 59), (ALTURA + 24, TOPO_SUPORTE - 3), (z - 14, z + 14))
    # aba fina e sem cabeças por baixo: o terminal interno do tirante passa logo ali
    return peca + bloco((x + 14, x + 59), (TOPO_SUPORTE - 4, TOPO_SUPORTE), (z - 24, z + 24))


def construir():
    caminho = [(PONTA_X, ALTURA, -MEIA_PONTA), (1452, ALTURA, -MEIA_PONTA), (FRENTE_X, ALTURA, -MEIA_FRENTE),
               (FRENTE_X, ALTURA, MEIA_FRENTE), (1452, ALTURA, MEIA_PONTA), (PONTA_X, ALTURA, MEIA_PONTA)]
    peca = dobrado([L(p) for p in caminho], CURVA, BARRA_R)
    for s in (-1, 1):
        peca += bieleta(s * MEIA_PONTA) + suporte(s * BUCHA_Z)
    return peca


if __name__ == "__main__":
    principal("barra_estab_diant", construir)
