"""Distribuidor com o dispositivo de vácuo — Fig. 325A item 4 (Fig. 324 itens 20 e 21).

Corpo com o eixo que entra na torre do bloco e a aba do grampo apoiada nela, a tampa com as 6 saídas
das velas e a central da bobina, as presilhas da tampa e a cápsula de vácuo voltada para a frente.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import caixa, cil, cone, principal, sextavado, tubo, varrido
from _ignicao import ANGULOS, CENTRAL_Y, TORRE_R, TORRE_Y, torre
from _motor import DISTRIB_ASSENTO

# ---------------------------------------------------------------- parâmetros (mm)
ASSENTO = -DISTRIB_ASSENTO  # topo da torre do bloco
FUNDO = ASSENTO - 38.0  # ponta do eixo, dentro do furo


def construir():
    # eixo com a ponta de acionamento, o corpo de apoio e a aba do grampo com o parafuso
    peca = cil(9, (0, FUNDO + 8, 0), (0, -30, 0)) + cil(13, (0, FUNDO, 0), (0, FUNDO + 10, 0))
    peca += cil(13.5, (0, ASSENTO - 18, 0), (0, ASSENTO + 6, 0)) + cil(17, (0, ASSENTO, 0), (0, -28, 0))
    peca += caixa((-9, 34), (ASSENTO, ASSENTO + 6), (-10, 10))
    peca += sextavado((26, ASSENTO + 5, 0), (0, 1, 0), 12, 7)
    # corpo
    peca += cone(16, 31, (0, -34, 0), (0, -18, 0)) + cil(31, (0, -19, 0), (0, 16, 0))
    peca += cil(37, (0, 14, 0), (0, 22, 0))
    # tampa com as saídas
    peca += cil(39, (0, 21, 0), (0, 34, 0)) + cone(39, 36, (0, 33, 0), (0, 47, 0))
    for c in ANGULOS:
        x, z = torre(c)
        peca += cone(TORRE_R + 1.5, TORRE_R, (x, 44, z), (x, TORRE_Y - 10, z))
        peca += tubo(TORRE_R, 4.4, (x, TORRE_Y - 11, z), (x, TORRE_Y, z))
    peca += cone(13, 10, (0, 45, 0), (0, CENTRAL_Y - 14, 0)) + tubo(10, 4.4, (0, CENTRAL_Y - 15, 0), (0, CENTRAL_Y, 0))
    # presilhas da tampa
    for s in (-1, 1):
        peca += caixa((-5, 5), (-6, 34), sorted((s * 36, s * 42))) + caixa((-5, 5), (-8, -2), sorted((s * 28, s * 40)))
    # cápsula de vácuo: haste, as duas conchas com o cordão e a tomada
    peca += caixa((24, 46), (-10, -2), (-9, 9))
    peca += cil(21, (42, -6, 0), (52, -6, 0)) + cil(27, (51, -6, 0), (56, -6, 0)) + cone(23, 14, (55, -6, 0), (70, -6, 0))
    peca += cil(5, (69, -6, 0), (80, -6, 0))
    peca += varrido([(78, -6, 0), (86, -8, -6), (86, -22, -22), (76, -34, -42)], 3.4)
    # terminal do primário, na lateral do corpo
    peca += cil(5, (-28, -4, 0), (-40, -4, 0)) + sextavado((-39, -4, 0), (-1, 0, 0), 8, 5)
    return peca


if __name__ == "__main__":
    principal("distribuidor", construir)
