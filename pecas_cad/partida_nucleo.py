"""Núcleo do solenoide."""
from _auxiliares import partida_nucleo
from _comum import principal


def construir():
    return partida_nucleo()


if __name__ == "__main__":
    principal("partida_nucleo", construir)
