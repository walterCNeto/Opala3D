"""Polia do compressor do ar-condicionado (usinagem), com três canais em V; gira solta no eixo (rolamento no cubo).

Mesma origem do compressor_ar (eixo x, ponto x = 1560, geo.pos). Fica logo à frente da bobina fixa.
"""
from _comum import cil, principal, tubo


def construir():
    p = tubo(50, 34, (5, 0, 0), (24, 0, 0))  # aro
    for x in (8.5, 14, 19.5):  # canais em V da correia
        p -= tubo(52, 48, (x - 1.4, 0, 0), (x + 1.4, 0, 0))
    p += tubo(36, 18, (5, 0, 0), (9, 0, 0))  # disco
    p += tubo(22, 12, (5, 0, 0), (24, 0, 0))  # cubo com o furo do eixo
    return p


if __name__ == "__main__":
    principal("polia_compressor_ar", construir)
