"""Diafragma da bomba de aceleração."""
from _auxiliares import carb_bomba
from _comum import principal


def construir():
    return carb_bomba()


if __name__ == "__main__":
    principal("carb_bomba", construir)
