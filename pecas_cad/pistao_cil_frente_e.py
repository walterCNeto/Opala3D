"""Pistão da frente do cilindro da roda traseira E (fig. 354 item 2)."""
from _comum import principal
from _freios import pistao_cil


def construir():
    return pistao_cil(1)


if __name__ == "__main__":
    principal("pistao_cil_frente_e", construir)
