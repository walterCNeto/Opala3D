"""Câmara da válvula termostática — catálogo 27:1 (Fig. de arrefecimento do motor).

Fundida, presa à frente do cabeçote (x = 1508, geo.pos no centro do furo de saída): flange com orelhas, copo da válvula e o
assento (anel) onde a válvula fecha. A válvula e o corpo (tampa com o bocal da mangueira) são peças à parte.
"""
from _comum import caixa, cil, principal, tubo


def construir():
    p = caixa((0, 8), (-26, 26), (-32, 32))  # flange
    p += cil(7, (0, 0, 40), (8, 0, 40)) + cil(7, (0, 0, -40), (8, 0, -40))  # orelhas dos parafusos
    p += caixa((0, 8), (-5, 5), (-40, 40))
    p += tubo(22, 17, (8, 0, 0), (36, 0, 0))  # copo
    p += tubo(17, 12, (12, 0, 0), (16, 0, 0))  # assento da válvula
    p += caixa((12, 16), (-17, 17), (-3, 3))  # travessa do assento
    return p


if __name__ == "__main__":
    principal("camara_termostato", construir)
