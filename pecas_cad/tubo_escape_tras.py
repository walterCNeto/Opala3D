"""Tubo traseiro do escapamento — forma estimada: o manual não tem figura numerada do escapamento.

Do bocal de saída do silenciador, sobe e passa por cima do eixo traseiro (entre o braço superior e o
diferencial), desce e segue ao lado do tanque até a ponteira, com as abraçadeiras das emendas.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import dobrado, principal
from _escape import LUVA, PONTEIRA_INI, SAIDA_X, SILENCIADOR, TRASEIRO, TUBO_R, TUBO_RI, abracadeira, local

# ---------------------------------------------------------------- parâmetros (mm)
CURVA = 58.0


def construir():
    L = local("tubo_escape_tras")
    peca = dobrado([L(p) for p in TRASEIRO], CURVA, TUBO_R, TUBO_RI)
    peca += abracadeira(L, (SAIDA_X - LUVA - 9, SILENCIADOR[1], SILENCIADOR[2]), (1, 0, 0))
    return peca + abracadeira(L, (PONTEIRA_INI[0] + 20, PONTEIRA_INI[1], PONTEIRA_INI[2]), (1, 0, 0))


if __name__ == "__main__":
    principal("tubo_escape_tras", construir)
