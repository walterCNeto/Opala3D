"""Boia da cuba, com o pino e a lingueta da agulha."""
from _auxiliares import carb_boia
from _comum import principal


def construir():
    return carb_boia()


if __name__ == "__main__":
    principal("carb_boia", construir)
