"""Caixa de câmbio de 4 marchas (casca oca; a tampa lateral é a peça tampa_cambio) — Fig. 344.

Itens do catálogo: 6 sede (caixa) do câmbio; 10 tampa lateral com 6 parafusos (23) e os eixos das
alavancas (19 e 33); 3 bujão; 7 junta e 8 parafusos da extensão; 24 extensão (canhão) com 26
(vedador) na saída do cardã e 28/29 (conexão do velocímetro). Flange dianteiro na caixa seca.

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, z direita). O eixo de saída
é o do virabrequim (y = 0); a tampa lateral fica do lado esquerdo (-z).
"""
import math

from build123d import Plane

from _comum import (aba, caixa, cil, cone, filete, furar_aba, nervura, prisma, principal, retangulo_chanfrado,
                    secoes, sextavado, tubo)
from _transmissao import INT_Y, INT_Z

# ---------------------------------------------------------------- parâmetros (mm)
FRENTE, TRASEIRA = 260.0, -260.0
RETENTOR_R, RETENTOR_E = 47.0, 16.0
FLANGE_E, FLANGE_MEIA = 18.0, 120.0
FLANGE_CONTORNO = [(120, -52), (120, 52), (70, 104), (34, 120), (-34, 120), (-82, 104), (-120, 56),
                   (-120, -56), (-82, -104), (-34, -120), (34, -120), (70, -104)]  # (y, z)
FLANGE_FUROS = [(96, -62), (96, 62), (0, -102), (0, 102), (-98, -48), (-98, 48)]
CAIXA_X = (0.0, 228.0)
CAIXA_Y, CAIXA_Z, CAIXA_CHANFRO = (-112.0, 90.0), 88.0, 38.0
# tampa lateral (plano xy, lado esquerdo)
TAMPA_X, TAMPA_Y = (26.0, 206.0), (-62.0, 62.0)
TAMPA_Z0, TAMPA_E = -102.0, 15.0
TAMPA_FUROS = [(x, y) for x in (38.0, 116.0, 194.0) for y in (-50.0, 50.0)]
ALAVANCAS = [(76.0, -10.0, -112.0), (156.0, -6.0, -70.0)]  # (x, y, ângulo em graus)
# extensão
FLANGE_EXT_X = (-24.0, 0.0)
CONE = [(-22.0, 74.0, 78.0, 26.0), (-105.0, 50.0, 53.0, 27.0), (-205.0, 33.0, 33.0, 14.0)]  # x, meia y, meia z, chanfro
SAIDA_R = 47.0
BASE_ALAVANCA_X, BASE_ALAVANCA_Y = -80.0, 112.0
SEC_Y, SEC_Z = -70.0, 34.0  # eixo do trem de engrenagens do secundário
ALOJ_R = 50.0
BUCHA_R = 74.0  # base do retentor do eixo piloto
PARAF_R = 66.0  # círculo dos parafusos do retentor


def contorno_x(x, meia_y, meia_z, chanfro, cy=0.0):
    return [(x, y, z) for y, z in retangulo_chanfrado(meia_y, meia_z, chanfro, cy)]


def plano_x(x):
    """Plano yz em x, com u = y, v = z e normal para a frente."""
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def construir():
    # caixa (item 6): seção chanfrada, com cintas de reforço nas duas pontas
    cy = sum(CAIXA_Y) / 2
    meia_y = (CAIXA_Y[1] - CAIXA_Y[0]) / 2
    corpo = secoes(contorno_x(CAIXA_X[0], meia_y, CAIXA_Z, CAIXA_CHANFRO, cy),
                   contorno_x(CAIXA_X[1] + 2, meia_y, CAIXA_Z, CAIXA_CHANFRO, cy))
    peca = filete(corpo, raio=9.0)
    peca += secoes(contorno_x(0, meia_y + 5, CAIXA_Z + 5, CAIXA_CHANFRO, cy),
                   contorno_x(14, meia_y + 5, CAIXA_Z + 5, CAIXA_CHANFRO, cy))
    # alojamento do trem fixo (embaixo) e nervuras laterais do lado direito
    peca += cil(ALOJ_R, (6, SEC_Y, SEC_Z), (222, SEC_Y, SEC_Z))
    for y in (-30, 28):
        peca += caixa((12, 220), (y - 4, y + 4), (CAIXA_Z - 3, CAIXA_Z + 6))
    peca += cil(15, (130, 0, CAIXA_Z - 4), (130, 0, CAIXA_Z + 12)) + sextavado((130, 0, CAIXA_Z + 11), (0, 0, 1), 19, 8)  # item 3

    # flange dianteiro e retentor do eixo piloto
    x_flange = FRENTE - RETENTOR_E - FLANGE_E
    flange = aba(FLANGE_CONTORNO, FLANGE_E, plano_x(x_flange))
    peca += flange
    peca += cil(BUCHA_R, (x_flange + FLANGE_E - 1, 0, 0), (x_flange + FLANGE_E + 7, 0, 0))
    peca += cil(RETENTOR_R, (x_flange + FLANGE_E + 6, 0, 0), (FRENTE - 4, 0, 0))
    peca += cil(24, (FRENTE - 5, 0, 0), (FRENTE, 0, 0))
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        c = (x_flange + FLANGE_E + 6.5, PARAF_R * math.cos(t), PARAF_R * math.sin(t))
        peca += sextavado(c, (1, 0, 0), 13, 7)
    for s in (-1, 1):
        peca += nervura((x_flange + 1, 80, s * 50), (x_flange + 1, 106, s * 50), (150, 80, s * 50), 9)
        peca += nervura((x_flange + 1, -50, s * 84), (x_flange + 1, -50, s * 104), (150, -50, s * 84), 9)

    # item 24: extensão com flange aparafusado, afunilando até a saída do cardã
    flange_ext = prisma(retangulo_chanfrado(96, 94, 34, -6), FLANGE_EXT_X[1] - FLANGE_EXT_X[0] + 1,
                        plano_x(FLANGE_EXT_X[0]))
    peca += flange_ext
    peca += secoes(*(contorno_x(x, a, b, c) for x, a, b, c in CONE))
    peca += cone(35, 38, (-200, 0, 0), (-222, 0, 0))
    peca += cil(43, (-221, 0, 0), (-244, 0, 0))
    peca += cil(SAIDA_R, (-243, 0, 0), (-252, 0, 0))
    peca += tubo(SAIDA_R - 5, 28, (-251, 0, 0), (TRASEIRA, 0, 0))  # item 26: vedador
    peca -= cil(28, (-215, 0, 0), (TRASEIRA - 1, 0, 0))
    peca += cil(19, (-212, 0, 0), (-254, 0, 0))  # ponta do eixo principal
    for y, z in ((72, -62), (72, 62), (-84, -60), (-84, 60), (-2, -80), (-2, 80)):  # item 8
        peca += cil(10, (FLANGE_EXT_X[0] + 1, y, z), (FLANGE_EXT_X[0] - 3, y, z))
        peca += sextavado((FLANGE_EXT_X[0] - 2.5, y, z), (-1, 0, 0), 14, 8)
    for s in (-1, 1):
        peca += nervura((-23, s * 40, -s * 20), (-23, -96 if s < 0 else 84, -s * 20), (-130, s * 40, -s * 20), 10)
    # sede da alavanca de câmbio em cima da extensão
    x = BASE_ALAVANCA_X
    peca += caixa((x - 30, x + 30), (45, 92), (-30, 30))
    peca += cil(26, (x, 90, 0), (x, 102, 0)) + cil(17, (x, 100, 0), (x, BASE_ALAVANCA_Y, 0))
    peca -= cil(9, (x, 96, 0), (x, BASE_ALAVANCA_Y + 1, 0))
    # item 28: conexão do velocímetro, na lateral esquerda, com a presilha (item 29)
    peca += cil(21, (-150, -14, -30), (-150, -30, -76))
    peca += cil(12, (-150, -29, -73), (-150, -39, -102))
    peca += sextavado((-150, -37, -96), (0, -0.32, -0.95), 22, 9)
    peca += caixa((-190, -148), (-34, -20), (-72, -64))

    peca = furar_aba(peca, plano_x(x_flange), FLANGE_E, FLANGE_FUROS, 13.0, 22.0)
    return peca - cavidade(x_flange)


def cavidade(x_flange):
    """Vazio da caixa (as engrenagens ficam dentro), furos dos eixos e a janela da tampa lateral."""
    cy = sum(CAIXA_Y) / 2
    meia_y = (CAIXA_Y[1] - CAIXA_Y[0]) / 2
    vazio = secoes(contorno_x(14, meia_y - 9, CAIXA_Z - 10, CAIXA_CHANFRO - 10, cy),
                   contorno_x(218, meia_y - 9, CAIXA_Z - 10, CAIXA_CHANFRO - 10, cy))
    vazio += cil(ALOJ_R - 8, (14, SEC_Y, SEC_Z), (218, SEC_Y, SEC_Z))  # trem do secundário
    vazio += cil(26, (14, INT_Y, INT_Z), (40, INT_Y, INT_Z))  # intermediária da ré
    vazio += cil(27, (-205, 0, 0), (15, 0, 0))  # eixo principal pela parede de trás e pelo canhão
    vazio += cil(28, (210, 0, 0), (FRENTE + 1, 0, 0))  # eixo piloto e rolamento pela frente
    janela = prisma(retangulo_chanfrado(72, 50, 14, sum(TAMPA_X) / 2), 26,
                    Plane(origin=(0, 0, -96), x_dir=(1, 0, 0), z_dir=(0, 0, 1)))
    return vazio + janela


def tampa():
    """Item 10: tampa lateral com junta, 6 parafusos (23) e as buchas das alavancas (19 e 33); os eixos
    e os braços das alavancas são os setores (peças setor_12 e setor_34)."""
    plano = Plane(origin=(0, 0, TAMPA_Z0 + TAMPA_E), x_dir=(1, 0, 0), z_dir=(0, 0, -1))
    mx, meia = sum(TAMPA_X) / 2, (TAMPA_X[1] - TAMPA_X[0]) / 2
    # no plano (x_dir = x, normal = -z) o v aponta para -y; o contorno e os furos são simétricos em y
    peca = prisma(retangulo_chanfrado(meia - 5, TAMPA_Y[1] - 5, 16, mx), TAMPA_E - 8, plano)
    peca += prisma(retangulo_chanfrado(meia, TAMPA_Y[1], 18, mx), 8, plano.offset(TAMPA_E - 8))
    peca += prisma(retangulo_chanfrado(meia - 30, TAMPA_Y[1] - 24, 14, mx), 4, plano.offset(TAMPA_E - 1))
    # tampão por dentro, que fecha a janela da caixa
    peca += prisma(retangulo_chanfrado(70, 48, 14, mx), 12,
                   Plane(origin=(0, 0, TAMPA_Z0 + TAMPA_E + 11), x_dir=(1, 0, 0), z_dir=(0, 0, -1)))
    for x, y in TAMPA_FUROS:
        peca += cil(9, (x, y, TAMPA_Z0 + 2), (x, y, TAMPA_Z0 - 2))
        peca += sextavado((x, y, TAMPA_Z0 - 1.5), (0, 0, -1), 13, 7)
    for x, y, _ang in ALAVANCAS:
        peca += cil(17, (x, y, TAMPA_Z0), (x, y, -110))
    for x, y, _ang in ALAVANCAS:
        peca -= cil(9.5, (x, y, -84), (x, y, -112))
    return peca


if __name__ == "__main__":
    principal("cambio", construir)
