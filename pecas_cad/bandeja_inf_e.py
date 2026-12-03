"""Braço inferior da suspensão dianteira esquerda — Fig. 350 item 18.

Chapa estampada em canal aberto por baixo: olhal de dentro com a bucha (16) e o parafuso (17), corpo
curvo que se alarga no assento da mola, com a borda e o furo do amortecedor, e a ponta de fora com o
furo do pivô (19) e os três furos.

Referencial local = o do carro, centrado em geo.pos (z negativo = para a roda).
"""
from _comum import cil, contorno, geo_de, principal, sextavado, tubo

# ---------------------------------------------------------------- parâmetros (mm)
Z = geo_de("bandeja_inf_e")["pos"][2]
DENTRO = -260.0 - Z  # eixo da bucha de dentro
MOLA = -500.0 - Z
PIVO = -680.0 - Z
BUCHA_R, BUCHA_FURO, BUCHA_L = 24.0, 7.0, 42.0
ALMA = (-4.0, 6.0)  # y da alma; as abas descem até FUNDO
FUNDO, PAREDE = -20.0, 5.0
ASSENTO_R, ASSENTO_BORDA, FURO_AMORT = 70.0, 15.0, 28.0

# bordas da frente e de trás em planta (x, z), de dentro para fora
FRENTE = [(30, DENTRO), (34, DENTRO - 50), (58, MOLA + 85), (80, MOLA + 30), (80, MOLA - 30), (58, MOLA - 95),
          (36, PIVO + 30), (30, PIVO)]
TRAS = [(-30, PIVO), (-48, PIVO + 40), (-80, MOLA - 55), (-90, MOLA), (-80, MOLA + 50), (-52, DENTRO - 62),
        (-30, DENTRO)]


def planta(margem):
    """Contorno do braço, encolhido `margem` mm na largura."""
    return [(x - margem if x > 0 else x + margem, z) for x, z in FRENTE + TRAS]


def construir():
    peca = contorno(planta(0), FUNDO, ALMA[1] - FUNDO)
    peca -= contorno(planta(PAREDE), FUNDO - 1, ALMA[0] - FUNDO + 1)
    # ponta de fora arredondada, em volta do pivô
    peca += cil(32, (0, ALMA[0], PIVO), (0, ALMA[1], PIVO))
    peca += tubo(32, 27, (0, FUNDO, PIVO), (0, ALMA[0] + 1, PIVO))
    # assento da mola: fundo, borda e a parede que fecha o canal por baixo
    peca += cil(ASSENTO_R, (0, ALMA[0], MOLA), (0, ALMA[1], MOLA))
    peca += tubo(ASSENTO_R, ASSENTO_R - 9, (0, ALMA[1] - 1, MOLA), (0, ASSENTO_BORDA, MOLA))
    peca += tubo(48, 40, (0, FUNDO + 6, MOLA), (0, ALMA[0] + 1, MOLA))
    peca -= cil(FURO_AMORT, (0, FUNDO - 1, MOLA), (0, ASSENTO_BORDA + 1, MOLA))
    # olhal de dentro: a chapa abraça a bucha, que sobra dos dois lados com a luva e o parafuso
    peca += cil(BUCHA_R, (-BUCHA_L + 6, 0, DENTRO), (BUCHA_L - 6, 0, DENTRO))
    peca += cil(BUCHA_R - 6, (-BUCHA_L, 0, DENTRO), (BUCHA_L, 0, DENTRO))
    peca += sextavado((BUCHA_L - 1, 0, DENTRO), (1, 0, 0), 22, 10)
    peca -= cil(BUCHA_FURO, (-BUCHA_L - 1, 0, DENTRO), (-BUCHA_L + 14, 0, DENTRO))
    # furo do pivô, os três furos dos parafusos e o alívio da alma
    peca -= cil(20, (0, FUNDO - 1, PIVO), (0, ALMA[1] + 1, PIVO))
    for x, z in ((24, PIVO + 52), (-4, PIVO + 62), (-30, PIVO + 74)):
        peca -= cil(6, (x, FUNDO - 1, z), (x, ALMA[1] + 1, z))
    peca -= cil(13, (-4, FUNDO - 1, DENTRO - 70), (-4, ALMA[1] + 1, DENTRO - 70))
    return peca


if __name__ == "__main__":
    principal("bandeja_inf_e", construir)
