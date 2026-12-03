"""Assoalho traseiro — forma estimada: o manual não tem figura numerada.

Chapa que sobe atrás do banco (com a passagem do túnel), cobre o eixo traseiro, desce e segue sobre
o tanque, com o rebaixo que o aloja, e a travessa traseira entre as duas longarinas. O bocal do
tanque passa por baixo e por trás dela. O traçado está em _estrutura.py.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import caixa, perfil, principal
from _escape import local
from _estrutura import (LONGARINA, LONG_MEIA_L, PISO_E, PISO_MEIA_L, PISO_TRAS, REBAIXO_MEIA_L, REBAIXO_X,
                        REBAIXO_Y, TRAVESSA_TRAS)

TUNEL_VAO, TUNEL_ALTO = 147.0, 529.0  # por dentro do túnel do assoalho (gerar_pecas.py)
NERVURAS_Z = (-330.0, -110.0, 110.0, 330.0)


def construir():
    L = local("assoalho_tras")
    ox, oy, oz = (-c for c in L((0, 0, 0)))

    def bloco(x, y, z):
        return caixa((x[0] - ox, x[1] - ox), (y[0] - oy, y[1] - oy), (z[0] - oz, z[1] - oz))

    # a chapa: o perfil de lado com a espessura para cima (e para trás no trecho em pé)
    (x0, y0), (x1, y1) = PISO_TRAS[0], PISO_TRAS[1]
    baixo = PISO_TRAS[1:]
    cima = [(x, y + PISO_E) for x, y in baixo]
    contorno = [(x0, y0), (x0 + PISO_E, y0), (x0 + PISO_E, y1)] + cima[1:] + list(reversed(baixo))
    peca = perfil([(x - ox, y - oy) for x, y in contorno], -PISO_MEIA_L - oz, 2 * PISO_MEIA_L)
    peca -= bloco((x0 - 5, x0 + 8), (y0 - 5, TUNEL_ALTO), (-TUNEL_VAO, TUNEL_VAO))
    # rebaixo do tanque: janela na chapa, paredes e a tampa mais alta
    (ra, rb), z = REBAIXO_X, REBAIXO_MEIA_L
    piso = baixo[-1][1]
    externo = bloco((ra - PISO_E, rb + PISO_E), (piso, REBAIXO_Y + PISO_E), (-z - PISO_E, z + PISO_E))
    vao = bloco((ra, rb), (piso - 5, REBAIXO_Y), (-z, z))
    peca = (peca + externo) - vao
    # nervuras sobre o eixo
    a, b = PISO_TRAS[2][0], PISO_TRAS[3][0]
    for nz in NERVURAS_Z:
        peca += bloco((b + 30, a - 30), (PISO_TRAS[2][1] + 1, PISO_TRAS[2][1] + 11), (nz - 14, nz + 14))
    # travessa traseira, de uma longarina à outra
    meia = LONGARINA[-1][1] - LONG_MEIA_L + 1
    peca += bloco(*TRAVESSA_TRAS, (-meia, meia))
    return peca


if __name__ == "__main__":
    principal("assoalho_tras", construir)
