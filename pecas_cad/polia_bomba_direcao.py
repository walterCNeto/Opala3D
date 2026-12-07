"""Polia da bomba da direção hidráulica — catálogo 235:9 / 232:3 (usinagem estampada), dois canais em V.

Mesma origem da bomba_direcao_hidraulica (eixo x, ponto x = 1542, geo.pos); gira com o motor.
"""
from _comum import principal, tubo


def construir():
    p = tubo(48, 30, (24, 0, 0), (40, 0, 0))  # aro
    for x in (29, 35):
        p -= tubo(50, 45.5, (x - 1.4, 0, 0), (x + 1.4, 0, 0))
    p += tubo(32, 14, (24, 0, 0), (28, 0, 0))  # disco
    p += tubo(18, 8, (24, 0, 0), (44, 0, 0))  # cubo com o furo do eixo
    return p


if __name__ == "__main__":
    principal("polia_bomba_direcao", construir)
