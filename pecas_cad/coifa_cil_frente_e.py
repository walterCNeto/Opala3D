"""Coifa da frente do cilindro da roda traseira E (fig. 354 item 1)."""
from _comum import principal
from _freios import coifa


def construir():
    return coifa(1)


if __name__ == "__main__":
    principal("coifa_cil_frente_e", construir)
