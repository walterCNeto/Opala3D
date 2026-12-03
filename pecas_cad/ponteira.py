"""Ponteira do escapamento — forma estimada: o manual não tem figura numerada do escapamento.

Luva que veste o fim do tubo traseiro, a curva curta para baixo do para-choque e a boca mais larga
com o lábio, saindo atrás do lado esquerdo.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _comum import dobrado, principal, tubo
from _escape import PONTEIRA_FIM, PONTEIRA_INI, TUBO_R, local

# ---------------------------------------------------------------- parâmetros (mm)
R, RI = 29.0, 24.5
LABIO_R = 32.0


def construir():
    L = local("ponteira")
    ini, fim = Vector(*PONTEIRA_INI), Vector(*PONTEIRA_FIM)
    meio = (ini.X - 65, ini.Y, ini.Z)
    peca = dobrado([L(tuple(ini + Vector(8, 0, 0))), L(meio), L(PONTEIRA_FIM)], 90, R, RI)
    d = (fim - Vector(*meio)).normalized()
    return peca + tubo(LABIO_R, RI, L(tuple(fim - d * 14)), L(tuple(fim + d * 1)))


if __name__ == "__main__":
    principal("ponteira", construir)
