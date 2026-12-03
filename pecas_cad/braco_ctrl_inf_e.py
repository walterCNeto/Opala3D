"""Braço de controle inferior da suspensão traseira esquerda — Fig. 351B item 18 (Fig. 351A item 8).

Chapa estampada em canal aberto por baixo, mais baixa no meio, com um olhal e a bucha (7, 20) em cada
ponta, atravessados ao carro, os parafusos (17, 19) e os furos da alma.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import cil, perfil, principal, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
OLHAL_X, OLHAL_R = 255.0, 25.0
MEIA_Z, PAREDE, ALMA = 25.0, 4.0, 5.0
BUCHA_Z, LUVA_R = 28.0, 13.0
CIMA = [(-OLHAL_X, 22), (-170, 20), (-80, 8), (80, 8), (170, 20), (OLHAL_X, 22)]  # (x, y) da alma
BAIXO = [(OLHAL_X, -20), (150, -27), (0, -32), (-150, -27), (-OLHAL_X, -20)]


def construir():
    peca = perfil(CIMA + BAIXO, -MEIA_Z, 2 * MEIA_Z)
    miolo = [(x, y - ALMA) for x, y in CIMA] + [(x, y - 12) for x, y in BAIXO]
    peca -= perfil(miolo, -MEIA_Z + PAREDE, 2 * (MEIA_Z - PAREDE))
    for s in (-1, 1):
        x = s * OLHAL_X
        peca += cil(OLHAL_R, (x, 0, -MEIA_Z), (x, 0, MEIA_Z))
        peca += cil(LUVA_R + 5, (x, 0, -BUCHA_Z + 2), (x, 0, BUCHA_Z - 2)) + cil(LUVA_R, (x, 0, -BUCHA_Z), (x, 0, BUCHA_Z))
        for z in (-1, 1):
            peca += sextavado((x, 0, z * (BUCHA_Z - 1)), (0, 0, z), 19, 9)
    for x, r in ((-45, 9), (45, 9), (0, 5)):
        peca -= cil(r, (x, -12, 0), (x, 12, 0))
    return peca


if __name__ == "__main__":
    principal("braco_ctrl_inf_e", construir)
