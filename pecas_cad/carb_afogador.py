"""Borboleta do afogador com o eixo."""
from _auxiliares import carb_afogador
from _comum import principal


def construir():
    return carb_afogador()


if __name__ == "__main__":
    principal("carb_afogador", construir)
