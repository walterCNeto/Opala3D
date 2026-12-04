"""Difusores (venturis) dos dois estágios."""
from _auxiliares import carb_venturis
from _comum import principal

VARIOS_SOLIDOS = True


def construir():
    return carb_venturis()


if __name__ == "__main__":
    principal("carb_venturis", construir, VARIOS_SOLIDOS)
