"""Prato da embreagem magnética do compressor (usinagem): disco, cubo e ponta do eixo com a porca.

Desenhado na posição DESACOPLADA (3 mm de folga até a face da polia); ao acoplar o app o move 3 mm para a polia, e o gira
com o eixo do compressor. Mesma origem do compressor_ar (eixo x, ponto x = 1560).
"""
from _comum import cil, principal, sextavado, tubo


def construir():
    p = tubo(46, 16, (27, 0, 0), (30.5, 0, 0))  # prato
    p += cil(18, (27, 0, 0), (38, 0, 0))  # cubo
    p += cil(8, (4, 0, 0), (40, 0, 0))  # eixo, passando folgado pelo furo da polia
    p += sextavado((38, 0, 0), (1, 0, 0), 17, 6)  # porca
    for a in (0, 120, 240):  # braços de mola do prato
        import math
        t = math.radians(a)
        p += cil(3, (27, 18 * math.cos(t), 18 * math.sin(t)), (27, 40 * math.cos(t), 40 * math.sin(t)))
    return p


if __name__ == "__main__":
    principal("embreagem_compressor_ar", construir)
