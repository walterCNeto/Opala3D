"""Traçado do escapamento depois dos coletores, no referencial do carro (mm; x frente, y cima,
+z direita). Usado pelos tubos, pelo silenciador, pela ponteira e pelos suportes."""
from build123d import Vector

from _comum import cil, geo_de, sextavado, tubo

TUBO_R, TUBO_RI = 25.0, 22.5
SILENCIADOR = (-650.0, 224.0, -290.0)  # centro; todo o escapamento corre pelo lado esquerdo
SIL_MEIO = 300.0  # meio comprimento do corpo
LUVA = 35.0  # bocal que sai de cada ponta do silenciador
ENTRADA_X = SILENCIADOR[0] + SIL_MEIO
SAIDA_X = SILENCIADOR[0] - SIL_MEIO

_COL = geo_de("coletor_escape")
FLANGE = (960.0, _COL["pos"][1] - _COL["dim"][1] / 2, _COL["pos"][2] - 20.0)  # saída do coletor
FUROS = ((33, 0), (-18, 28), (-18, -28))  # (dx, dz), os mesmos do coletor_escape.py

# tubo dianteiro: desce da flange pelo lado esquerdo do motor, passa por dentro da longarina e segue
# sob o assoalho, à esquerda do túnel, até o silenciador
DIANTEIRO = [(960, FLANGE[1] - 4, FLANGE[2]), (960, FLANGE[1] - 70, FLANGE[2]), (950, 465, -210), (885, 272, -220),
             (780, 245, -232), (590, 238, -250), (330, 232, -285), (-120, 228, -288),
             (ENTRADA_X + 150, SILENCIADOR[1], SILENCIADOR[2]), (ENTRADA_X + 5, SILENCIADOR[1], SILENCIADOR[2])]
# tubo traseiro: sai do silenciador, sobe por cima do eixo (entre o braço superior e o diferencial),
# desce e passa ao lado do tanque
PONTEIRA_INI = (-2440.0, 262.0, -515.0)
TRASEIRO = [(SAIDA_X - 5, SILENCIADOR[1], SILENCIADOR[2]), (-1025, 226, -288), (-1090, 390, -238), (-1190, 505, -195),
            (-1480, 505, -205), (-1730, 268, -420), (-1920, 262, -515), PONTEIRA_INI]
PONTEIRA_FIM = (-2635.0, 282.0, -520.0)


def local(pid):
    """Converte um ponto do carro para o referencial local de geo.pos da peça."""
    o = Vector(*geo_de(pid)["pos"])
    return lambda p: tuple(Vector(*p) - o)


def abracadeira(L, centro, direcao, r=TUBO_R):
    """Cinta em volta do tubo, com as orelhas e o parafuso do lado de baixo."""
    c, u = Vector(*centro), Vector(*direcao).normalized()
    peca = tubo(r + 4, r - 1, L(tuple(c - u * 9)), L(tuple(c + u * 9)))
    baixo = c + Vector(0, -(r + 6), 0)
    lado = u.cross(Vector(0, 1, 0)).normalized()
    peca += cil(5, L(tuple(baixo - lado * 11)), L(tuple(baixo + lado * 11)))
    peca += cil(7, L(tuple(c + Vector(0, -(r + 1), 0))), L(tuple(baixo)))
    return peca + sextavado(L(tuple(baixo + lado * 10)), tuple(lado), 11, 7)
