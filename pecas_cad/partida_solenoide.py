"""Solenoide — Fig. 360 item 1."""
from _auxiliares import partida_solenoide
from _comum import principal


def construir():
    return partida_solenoide()


if __name__ == "__main__":
    principal("partida_solenoide", construir)
