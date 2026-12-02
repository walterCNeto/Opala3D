"""Engrenagem do virabrequim (distribuição) — Fig. 326 item 8.

Referencial local = o do carro, centrado em geo.pos, no eixo do virabrequim.
"""
from _comum import caixa, cil, geo_de, principal
from _distribuicao import LINHA, RAIOS, engrenagem
from _motor import DENTES, ENGRENAGEM_X

_DX = geo_de("bloco")["pos"][0] - geo_de("engrenagem_virabrequim")["pos"][0]
X0, X1 = ENGRENAGEM_X[0] + _DX, ENGRENAGEM_X[1] + _DX


def construir():
    peca = engrenagem(RAIOS[0], DENTES[0], LINHA, X0, X1)
    peca += cil(26, (X0, 0, 0), (X1 + 0.8, 0, 0))
    peca -= cil(17, (X0 - 1, 0, 0), (X1 + 2, 0, 0))
    peca -= caixa((X0 - 1, X1 + 2), (15, 20), (-3, 3))  # rasgo da chaveta
    return peca


if __name__ == "__main__":
    principal("engrenagem_virabrequim", construir)
