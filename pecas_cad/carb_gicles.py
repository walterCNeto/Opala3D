"""Giclês principais, no fundo da cuba."""
from _auxiliares import carb_gicles
from _comum import principal

VARIOS_SOLIDOS = True


def construir():
    return carb_gicles()


if __name__ == "__main__":
    principal("carb_gicles", construir, VARIOS_SOLIDOS)
