"""Agulha da boia."""
from _auxiliares import carb_agulha
from _comum import principal


def construir():
    return carb_agulha()


if __name__ == "__main__":
    principal("carb_agulha", construir)
