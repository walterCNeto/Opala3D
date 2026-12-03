"""Carburador DFV do motor 250 — Fig. 329.

Itens do catálogo: câmara de carburação de baixo (25), com a flange de 2 furos sobre o coletor de
admissão (junta 24), os prisioneiros e as porcas; borboleta (4) e eixo (38); alavanca do acelerador
(22) e mola (23); sede do carburador com a cuba (32), parafuso de mistura (26, 27) e bujão (30); haste
(35); câmara de cima (5), a tampa, com o bocal de ar, a borboleta do afogador, a ponte-fecho (2) e o
tubo de entrada de combustível (detalhe da figura).

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, z direita).
"""
from _comum import caixa, cil, contorno, filete, geo_de, perfil, principal, sextavado, tubo, varrido
from _motor import CARB_Z, PRISIONEIRO

# ---------------------------------------------------------------- parâmetros (mm)
BASE, TOPO = -37.5, 37.5  # apoio no coletor e face do filtro de ar
Z = CARB_Z - geo_de("carburador")["pos"][2]  # eixo da passagem
FLANGE_E = 8.0
GARGANTA, PAREDE = 18.0, 26.0  # raios da passagem e do corpo de baixo
BOCAL_R = 34.0
FLANGE = [(-60, -9), (-60, 9), (-48, 13), (-24, 30), (0, 34), (24, 30), (48, 13), (60, 9), (60, -9), (48, -13),
          (24, -30), (0, -34), (-24, -30), (-48, -13)]  # (x, z) em torno da passagem
TAMPA = [(-33, -31), (-33, 31), (8, 31), (14, 35), (58, 35), (58, -35), (14, -35), (8, -31)]
ALAVANCA = [(-6, -13), (6, -15), (10, -23), (27, -32), (22, -37), (6, -30), (-8, -33), (-13, -27), (-9, -19)]  # (x, y)


def construir():
    # flange oval de 2 furos
    peca = contorno([(x, z + Z) for x, z in FLANGE], BASE, FLANGE_E)
    # corpo de baixo (câmara de carburação) e a sede com a cuba para a frente
    peca += cil(PAREDE, (0, BASE + 4, Z), (0, -6, Z))
    peca += filete(caixa((-31, 31), (-9, 21), (Z - 29, Z + 29)).solids()[0], raio=5.0)
    peca += filete(caixa((12, 56), (-12, 21), (Z - 33, Z + 33)).solids()[0], raio=5.0)  # cuba
    # tampa: chapa saliente, bocal de ar e ressalto sobre a cuba
    peca += contorno([(x, z + Z) for x, z in TAMPA], 20, 8)
    peca += cil(BOCAL_R, (0, 27, Z), (0, TOPO, Z)) + cil(BOCAL_R + 2.5, (0, 28, Z), (0, 31, Z))
    peca += cil(12, (38, 27, Z - 8), (38, 35, Z - 8)) + sextavado((38, 34, Z - 8), (0, 1, 0), 15, 3)
    for x, z in ((-27, -26), (-27, 26), (50, -29), (50, 29)):
        peca += cil(4.5, (x, 27, Z + z), (x, 31.5, Z + z))
    # passagem de ar e mistura
    peca -= cil(GARGANTA, (0, BASE - 1, Z), (0, 8, Z))
    peca -= cil(13, (0, 7, Z), (0, 20, Z))  # difusor (14)
    peca -= cil(BOCAL_R - 5, (0, 18, Z), (0, TOPO + 1, Z))
    # borboleta do acelerador no eixo atravessado
    peca += cil(4, (0, -19, Z - 44), (0, -19, Z + 34))
    peca += cil(GARGANTA + 0.6, (-0.6, -20.0, Z), (0.6, -18.0, Z))
    # borboleta do afogador e o eixo dela, no bocal; ponte-fecho por cima
    peca += cil(2.6, (0, 29, Z - BOCAL_R + 1), (0, 29, Z + BOCAL_R - 1))
    peca += caixa((-20, 20), (28, 30), (Z - 20, Z + 20))
    peca += caixa((-4, 4), (33, TOPO), (Z - BOCAL_R + 2, Z + BOCAL_R - 2))
    peca += cil(3, (0, 29, Z), (0, 34, Z))
    # alavanca do acelerador: chapa na ponta de fora do eixo, com os olhais e a porca
    chapa = perfil(ALAVANCA, Z - 44, 4)
    for x, y in ((21, -31), (-7, -27)):
        chapa -= cil(2.6, (x, y, Z - 46), (x, y, Z - 38))
    peca += chapa + cil(7, (0, -19, Z - 40), (0, -19, Z - 34)) + sextavado((0, -19, Z - 44), (0, 0, -1), 10, 5)
    peca += tubo(7, 3.5, (0, -19, Z - 35), (0, -19, Z - 24))  # mola de retorno
    # haste: da alavanca do lado do motor até a tampa
    peca += caixa((-4, 18), (-23, -15), (Z + 31, Z + 35))
    peca += varrido([(15, -19, Z + 34), (24, -6, Z + 37), (24, 12, Z + 37), (22, 24, Z + 33), (18, 25, Z + 27)], 2.4)
    # parafuso de mistura e bujão lateral
    peca += cil(3.5, (-14, -22, Z - 14), (-33, -24, Z - 33)) + sextavado((-32, -23.9, Z - 32), (-13, -1.4, -13), 8, 5)
    peca += sextavado((55, -2, Z - 14), (1, 0, 0), 17, 9)
    # tubo de entrada de combustível na tampa
    peca += cil(6, (52, 25, Z + 16), (70, 25, Z + 16)) + sextavado((57, 25, Z + 16), (1, 0, 0), 16, 9)
    peca += varrido([(68, 25, Z + 16), (78, 24, Z + 17), (84, 17, Z + 20), (85, 6, Z + 23)], 4.2)
    # furos da flange, prisioneiros e porcas
    for x in (-PRISIONEIRO, PRISIONEIRO):
        peca -= cil(5, (x, BASE - 1, Z), (x, BASE + FLANGE_E + 1, Z))
        peca += cil(5.2, (x, BASE, Z), (x, BASE + FLANGE_E, Z))
        peca += cil(8, (x, BASE + FLANGE_E - 0.3, Z), (x, BASE + FLANGE_E + 1.5, Z))
        peca += sextavado((x, BASE + FLANGE_E + 1, Z), (0, 1, 0), 12, 7)
        peca += cil(4, (x, BASE + FLANGE_E + 7, Z), (x, BASE + FLANGE_E + 15, Z))
    return peca


if __name__ == "__main__":
    principal("carburador", construir)
