"""Braço móvel do platinado."""
from _auxiliares import dist_platinado
from _comum import principal


def construir():
    return dist_platinado()


if __name__ == "__main__":
    principal("dist_platinado", construir)
