"""Suportes de borracha do escapamento — forma estimada: o manual não tem figura numerada.

Um antes e um depois do silenciador: chapa parafusada na face de dentro da longarina esquerda,
coxim de borracha em elo pendurado nela e a cinta em volta do tubo. O terceiro, atrás do eixo, desce
da face de baixo da longarina ao lado do tanque. São três corpos soltos.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _comum import caixa, cil, principal, sextavado, tubo
from _escape import PONTEIRA_INI, SILENCIADOR, TUBO_R, local
from _estrutura import LONGARINA, LONG_MEIA_L

VARIOS_SOLIDOS = True
# ---------------------------------------------------------------- parâmetros (mm)
# sob o assoalho: face de dentro da longarina e a altura do pino de cima
FACE_Z = -(LONGARINA[2][1] - LONG_MEIA_L)
PINO_ALTO = 281.0
PONTOS = [(-288.0, 227.0, -289.5), (-972.0, 224.0, -289.5)]  # eixo do tubo em cada suporte
AFASTAMENTO = 66.0  # do eixo do tubo ao coxim, para o lado de fora
# atrás do eixo: face de baixo da longarina
FACE_Y = LONGARINA[-1][2]
TRASEIRO_X = -2060.0


def coxim(L, x, zc, alto, baixo):
    """Elo de borracha com os dois pinos."""
    corpo = caixa(*zip(L((x - 8, baixo - 11, zc - 13)), L((x + 8, alto + 12, zc + 13))))
    corpo -= caixa(*zip(L((x - 9, baixo + 8, zc - 4)), L((x + 9, alto - 8, zc + 4))))
    for h in (alto, baixo):
        corpo += cil(4.5, L((x - 14, h, zc)), L((x + 14, h, zc)))
    return corpo


def cinta(L, x, y, z):
    return tubo(TUBO_R + 4, TUBO_R - 1, L((x + 10, y, z)), L((x + 18, y, z)))


def suporte_lateral(L, x, y, z):
    zc, baixo = z - AFASTAMENTO, y + 4
    chapa_z = FACE_Z + 6  # para dentro do carro
    peca = caixa(*zip(L((x - 22, 240, FACE_Z - 1)), L((x + 22, 296, chapa_z))))
    for h in (252, 268):
        peca += sextavado(L((x + 6, h, chapa_z - 0.5)), (0, 0, 1), 10, 5)
    peca += coxim(L, x, zc, PINO_ALTO, baixo)
    # cinta no tubo, a haste até o pino de baixo e o braço do pino de cima até a chapa
    peca += cinta(L, x, y, z)
    peca += cil(4.5, L((x + 14, y, z - TUBO_R - 1)), L((x + 14, baixo, zc)))
    peca += cil(4.5, L((x - 14, PINO_ALTO, zc)), L((x - 14, PINO_ALTO, FACE_Z + 2)))
    return peca


def suporte_traseiro(L, x, y, z):
    baixo, alto = y + TUBO_R + 22, y + TUBO_R + 52
    peca = caixa(*zip(L((x - 24, FACE_Y - 6, z - 24)), L((x + 24, FACE_Y + 1, z + 24))))
    for dz in (-13, 13):
        peca += sextavado(L((x + 10, FACE_Y - 5.5, z + dz)), (0, -1, 0), 10, 5)
    peca += coxim(L, x, z, alto, baixo)
    peca += cinta(L, x, y, z)
    peca += cil(4.5, L((x + 14, y + TUBO_R + 1, z)), L((x + 14, baixo, z)))
    peca += cil(5.5, L((x - 14, alto, z)), L((x - 14, FACE_Y - 4, z)))
    return peca


def construir():
    L = local("suportes_escape")
    pecas = [suporte_lateral(L, *p) for p in PONTOS]
    pecas.append(suporte_traseiro(L, TRASEIRO_X, PONTEIRA_INI[1], PONTEIRA_INI[2]))
    return [s for p in pecas for s in p.solids()]


if __name__ == "__main__":
    principal("suportes_escape", construir, VARIOS_SOLIDOS)
