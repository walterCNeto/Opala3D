"""Suportes de borracha do escapamento — forma estimada: o manual não tem figura numerada.

Um antes e um depois do silenciador: chapa parafusada por baixo do assoalho, coxim de borracha em
elo pendurado nela e a cinta em volta do tubo. São dois corpos soltos. Atrás do eixo o assoalho não
está modelado e não há suporte desenhado.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _comum import caixa, cil, principal, sextavado, tubo
from _escape import SILENCIADOR, TUBO_R, local

VARIOS_SOLIDOS = True
# ---------------------------------------------------------------- parâmetros (mm)
CHAPA = 298.0  # 1 mm para dentro da chapa do assoalho (face de baixo em y = 297)
PONTOS = [(-288.0, 227.0, 289.5), (-972.0, 224.0, 289.5)]  # eixo do tubo em cada suporte
AFASTAMENTO = 66.0  # do eixo do tubo ao coxim, para o lado de fora


def suporte(L, x, y, z):
    zc = z + AFASTAMENTO
    peca = caixa(*zip(L((x - 20, CHAPA - 6, zc - 22)), L((x + 20, CHAPA, zc + 22))))
    for dz in (-13, 13):
        peca += sextavado(L((x, CHAPA - 5.5, zc + dz)), (0, -1, 0), 10, 5)
    # coxim: elo de borracha com os dois pinos
    alto, baixo = CHAPA - 17, y + 4
    corpo = caixa(*zip(L((x - 8, baixo - 11, zc - 13)), L((x + 8, alto + 12, zc + 13))))
    corpo -= caixa(*zip(L((x - 9, baixo + 8, zc - 4)), L((x + 9, alto - 8, zc + 4))))
    peca += corpo
    for h in (alto, baixo):
        peca += cil(4.5, L((x - 14, h, zc)), L((x + 14, h, zc)))
    # cinta no tubo e a haste até o pino de baixo
    peca += tubo(TUBO_R + 4, TUBO_R - 1, L((x + 10, y, z)), L((x + 18, y, z)))
    peca += cil(4.5, L((x + 14, y, z + TUBO_R + 1)), L((x + 14, baixo, zc)))
    peca += cil(4.5, L((x - 14, alto, zc)), L((x - 14, CHAPA - 4, zc)))
    return peca


def construir():
    L = local("suportes_escape")
    return [s for p in PONTOS for s in suporte(L, *p).solids()]


if __name__ == "__main__":
    principal("suportes_escape", construir, VARIOS_SOLIDOS)
