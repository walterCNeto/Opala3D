"""Reservatório de expansão do arrefecimento (plástico soprado, translúcido) com a tampa e a nipple da mangueira do radiador.

Origem no centro (x = 1460, y = 830, z = 330, geo.pos). Frasco arredondado com as marcas de nível, tampa, orelhas de fixação e
a nipple lateral na frente (+x), onde chega a mangueira do 16c.
"""
from _comum import caixa, cil, filete, principal


def construir():
    p = filete(caixa((-45, 45), (-65, 65), (-36, 36)), None, 9)
    p += cil(20, (0, 62, 0), (0, 76, 0))  # gargalo
    p += cil(26, (0, 76, 0), (0, 86, 0))  # tampa
    p += cil(7, (44, 18, 2), (62, 18, 2)) + cil(9, (58, 18, 2), (61, 18, 2))  # nipple e cordão
    for y in (-65, -55):
        p += caixa((-20, 20), (y, y + 10), (-56, -34)) + caixa((-20, 20), (y, y + 10), (34, 56))  # orelhas
    for y in (-20, 0, 20):  # marcas de nível em relevo
        p += caixa((44, 46), (y - 1, y + 1), (-14, 14))
    return p


if __name__ == "__main__":
    principal("reservatorio_expansao", construir)
