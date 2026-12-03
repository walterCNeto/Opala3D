"""Tubo dianteiro do escapamento — forma estimada: o manual não tem figura numerada do escapamento.

Flange de três parafusos na saída do coletor, descida atrás do motor, travessia sob o assoalho e o
trecho pelo lado direito do túnel até o bocal de entrada do silenciador, com a abraçadeira.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import cil, dobrado, principal, sextavado
from _escape import DIANTEIRO, ENTRADA_X, FLANGE, FUROS, LUVA, SILENCIADOR, TUBO_R, TUBO_RI, abracadeira, local

# ---------------------------------------------------------------- parâmetros (mm)
CURVA = 62.0
FLANGE_R, FLANGE_E = 43.0, 10.0


def construir():
    L = local("tubo_escape_diant")
    peca = dobrado([L(p) for p in DIANTEIRO], CURVA, TUBO_R, TUBO_RI)
    x, y, z = FLANGE
    flange = cil(FLANGE_R, L((x, y - FLANGE_E, z)), L((x, y, z)))
    for dx, dz in FUROS:
        flange += sextavado(L((x + dx, y - FLANGE_E + 0.5, z + dz)), (0, -1, 0), 13, 8)
    flange += cil(TUBO_R + 7, L((x, y - 24, z)), L((x, y - FLANGE_E + 0.5, z)))
    peca += flange
    peca -= cil(TUBO_RI, L((x, y - 28, z)), L((x, y + 1, z)))
    return peca + abracadeira(L, (ENTRADA_X + LUVA + 9, SILENCIADOR[1], SILENCIADOR[2]), (1, 0, 0))


if __name__ == "__main__":
    principal("tubo_escape_diant", construir)
