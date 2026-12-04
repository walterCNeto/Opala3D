"""Carburador de corpo duplo progressivo: câmara de carburação com os dois dutos, a cuba e a flange."""
from _auxiliares import carb_corpo
from _comum import principal


def construir():
    return carb_corpo()


if __name__ == "__main__":
    principal("carburador", construir)
