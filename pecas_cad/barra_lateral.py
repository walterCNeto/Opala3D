"""Barra estabilizadora lateral do eixo traseiro — Fig. 351B item 16.

Barra tubular atravessada ao carro com um olhal em cada ponta (eixo longitudinal), onde entram as
buchas (9, 13) e a luva (14).

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import cil, cone, principal, tubo

# ---------------------------------------------------------------- parâmetros (mm)
COMPRIMENTO = 1150.0
BARRA_R = 15.0
OLHAL_R, OLHAL_FURO, OLHAL_X = 30.0, 19.0, 22.0
OLHAL_Z = COMPRIMENTO / 2 - OLHAL_R


def construir():
    fim = OLHAL_Z - OLHAL_R + 4
    peca = cil(BARRA_R, (0, 0, -fim), (0, 0, fim))
    for s in (-1, 1):
        z = s * OLHAL_Z
        peca += cone(BARRA_R, BARRA_R + 5, (0, 0, s * (fim - 22)), (0, 0, s * fim))
        peca += cil(OLHAL_R, (-OLHAL_X, 0, z), (OLHAL_X, 0, z))
        peca -= cil(OLHAL_FURO, (-OLHAL_X - 1, 0, z), (OLHAL_X + 1, 0, z))
        peca += tubo(OLHAL_FURO + 0.5, 8, (-OLHAL_X + 2, 0, z), (OLHAL_X - 2, 0, z))  # bucha
    return peca


if __name__ == "__main__":
    principal("barra_lateral", construir)
