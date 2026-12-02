"""Coletor de escapamento — Fig. 333 item 10.

Itens do catálogo: as 6 saídas do cabeçote (flanges com os furos dos prisioneiros 4 e 5) descendo
para o tronco, que junta tudo na flange de saída, embaixo, com 18 (parafusos); apoio central onde o
coletor de admissão assenta (15, prisioneiros).

Desenhado com y e z do carro convertidos para o local de geo (x frente, y cima, +z direita). A
saída fica onde o tubo_escape_diant começa.
"""
from build123d import Vector

from _comum import caixa, cil, cone, esfera, geo_de, principal, sextavado
from _motor import DUTO_Y, ESCAPE_X, FACE_COLETORES, local

# ---------------------------------------------------------------- parâmetros (mm)
_G = geo_de("coletor_escape")
L = local("coletor_escape")
X0 = geo_de("cabecote")["pos"][0]  # os dutos saem do cabeçote
FLANGE_E = 9.0
RAMAL_R, DUTO_R = 17.0, 12.0
TRONCO_Y, TRONCO_Z, TRONCO_R = 622.0, -150.0, 21.0
SAIDA_X = 960.0  # onde o tubo_escape_diant começa
SAIDA_Y = _G["pos"][1] - _G["dim"][1] / 2
SAIDA_Z = _G["pos"][2] - 20.0


def caminho(pontos, r):
    """Tubo por uma poligonal, com esferas nos cotovelos."""
    peca = cil(r, pontos[0], pontos[1])
    for a, b in zip(pontos[1:], pontos[2:]):
        peca += esfera(r, a) + cil(r, a, b)
    return peca


def ramal(x):
    """Do duto em x até o tronco, puxando para o meio como na figura."""
    meio = x - 16 if x > X0 else x + 16
    return [L(x, DUTO_Y, FACE_COLETORES - 2), L(x, DUTO_Y - 7, -138), L(meio, TRONCO_Y + 10, -147),
            L(meio * 0.97 + X0 * 0.03, TRONCO_Y, TRONCO_Z)]


def construir():
    xs = [X0 + x for x in ESCAPE_X]
    pontas = [ramal(x)[-1] for x in xs]
    peca = None
    for x in xs:
        a = L(x - 26, DUTO_Y - 17, FACE_COLETORES - FLANGE_E)
        b = L(x + 26, DUTO_Y + 17, FACE_COLETORES)
        flange = caixa((a[0], b[0]), (a[1], b[1]), (a[2], b[2]))
        trecho = flange + caminho(ramal(x), RAMAL_R)
        peca = trecho if peca is None else peca + trecho
    # tronco ligando os ramais, um a um, e engrossando até a saída
    for a, b in zip(pontas, pontas[1:]):
        peca += cil(TRONCO_R, a, b) + esfera(TRONCO_R, a)
    peca += esfera(TRONCO_R, pontas[-1])
    # descida e flange de saída, triangular, com três parafusos
    alto = L(SAIDA_X, TRONCO_Y, TRONCO_Z)
    baixo = L(SAIDA_X, SAIDA_Y, SAIDA_Z)
    # horizontal até em cima da flange: um trecho inclinado furaria a face dela
    sobre = (baixo[0], alto[1], baixo[2])
    peca += esfera(28, alto) + cil(28, alto, sobre) + esfera(28, sobre)
    peca += cil(28, (baixo[0], baixo[1] + 5, baixo[2]), sobre)
    peca += cil(43, baixo, (baixo[0], baixo[1] + 10, baixo[2]))
    # apoio da admissão sobre o tronco, com dois prisioneiros
    a, b = L(X0 - 48, TRONCO_Y, -188), L(X0 + 48, 647, -152)
    peca += caixa((a[0], b[0]), (a[1], b[1]), (a[2], b[2]))
    # furos: dutos, saída e prisioneiros
    for x in xs:
        peca -= cil(DUTO_R, L(x, DUTO_Y, FACE_COLETORES + 1), L(x, DUTO_Y, -150))
        for dx in (-19.5, 19.5):
            peca -= cil(4.5, L(x + dx, DUTO_Y, FACE_COLETORES + 1), L(x + dx, DUTO_Y, FACE_COLETORES - FLANGE_E - 1))
    peca -= cil(21, (baixo[0], baixo[1] - 1, baixo[2]), (baixo[0], baixo[1] + 26, baixo[2]))
    for dx, dz in ((33, 0), (-18, 28), (-18, -28)):
        x, y, z = baixo[0] + dx, baixo[1], baixo[2] + dz
        peca += sextavado((x, y + 9.5, z), (0, 1, 0), 12, 7)
    return peca


if __name__ == "__main__":
    principal("coletor_escape", construir)
