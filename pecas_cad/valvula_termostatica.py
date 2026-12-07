"""Válvula termostática (elemento de cera, disco, haste e mola) — catálogo 27:4.

Mesma origem da camara_termostato (centro do furo, x = 1508). Fechada: o disco apoia no assento (x = 16). Aberta (o app a
empurra até 9 mm para a frente com a temperatura): o disco sai do assento e a água passa para o radiador.
"""
from _comum import cil, principal, tubo


def construir():
    p = cil(15, (16.4, 0, 0), (19.4, 0, 0))  # disco
    p += cil(7, (10, 0, 0), (16.4, 0, 0))  # elemento de cera
    p += cil(3, (19.4, 0, 0), (31, 0, 0))  # haste
    p += tubo(8, 5.5, (19.4, 0, 0), (30, 0, 0))  # mola
    p += cil(6, (30, 0, 0), (32, 0, 0))
    return p


if __name__ == "__main__":
    principal("valvula_termostatica", construir)
