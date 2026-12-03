"""Braço superior da suspensão dianteira esquerda — Fig. 350 item 9, com o eixo (6) e as buchas (1, 8).

Chapa estampada em "A": as duas pernas saem das buchas no eixo longitudinal de dentro (parafusado na
travessa pelo trecho central, com dois furos) e se juntam na ponta de fora, onde vai o pivô (28).
Abas viradas para baixo, arruelas e parafusos (4, 10) nas pontas do eixo.

Referencial local = o do carro, centrado em geo.pos (z negativo = para a roda).
"""
from _comum import caixa, cil, contorno, principal, sextavado, tubo

# ---------------------------------------------------------------- parâmetros (mm)
MEIA_X, MEIA_Z = 115.0, 130.0
BUCHA_R, BUCHA_X = 20.0, (55.0, 106.0)
EIXO_Z = MEIA_Z - BUCHA_R  # eixo das buchas
EIXO_R = 9.0
ALMA, FUNDO, PAREDE = (6.0, 13.0), -12.0, 5.0
PIVO_Z = -102.0
# metade da frente do contorno externo e do vão do "A" (x >= 0), em planta (x, z)
FORA = [(104, EIXO_Z), (90, 62), (46, -62), (36, -106), (24, -MEIA_Z)]
VAO = [(0, -34), (22, -14), (56, 74), (58, EIXO_Z)]


def planta(dx=0.0, dv=0.0):
    fora = [(x - dx, z) for x, z in FORA]
    vao = [(x + (dv if x else 0), z - (0 if x else dv)) for x, z in VAO]
    espelho = [(-x, z) for x, z in reversed(fora)]
    return fora + espelho + [(-x, z) for x, z in reversed(vao[1:])] + vao


def construir():
    peca = contorno(planta(), FUNDO, ALMA[1] - FUNDO)
    peca -= contorno(planta(PAREDE, PAREDE), FUNDO - 1, ALMA[0] - FUNDO + 1)
    # ressalto do pivô, com o cordão, o furo e os dois furos dos parafusos
    peca += cil(30, (0, ALMA[0], PIVO_Z), (0, ALMA[1], PIVO_Z))
    peca += tubo(24, 17, (0, ALMA[1] - 1, PIVO_Z), (0, 16, PIVO_Z))
    peca -= cil(17, (0, FUNDO - 1, PIVO_Z), (0, 17, PIVO_Z))
    for x in (-22, 22):
        peca -= cil(5, (x, FUNDO - 1, PIVO_Z + 22), (x, ALMA[1] + 1, PIVO_Z + 22))
    # buchas nos olhais, eixo, trecho central de fixação e parafusos
    for s in (-1, 1):
        a, b = s * BUCHA_X[0], s * BUCHA_X[1]
        peca += cil(BUCHA_R, (a + s * 5, 0, EIXO_Z), (b - s * 5, 0, EIXO_Z))
        peca += cil(BUCHA_R - 5, (a, 0, EIXO_Z), (b, 0, EIXO_Z))
        peca += cil(14, (b - s * 1, 0, EIXO_Z), (s * (MEIA_X - 6), 0, EIXO_Z))  # arruela
        peca += sextavado((s * (MEIA_X - 7), 0, EIXO_Z), (s, 0, 0), 17, 7)
    peca += cil(EIXO_R, (-BUCHA_X[0] - 2, 0, EIXO_Z), (BUCHA_X[0] + 2, 0, EIXO_Z))
    centro = caixa((-42, 42), (-9, 9), (EIXO_Z - 15, EIXO_Z + 11))
    for x in (-25, 25):
        centro -= cil(6, (x, -10, EIXO_Z - 5), (x, 10, EIXO_Z - 5))
    peca += centro
    return peca


if __name__ == "__main__":
    principal("bandeja_sup_e", construir)
