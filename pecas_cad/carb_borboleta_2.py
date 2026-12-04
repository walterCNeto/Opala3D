"""Borboleta do 2º estágio com o eixo."""
from _auxiliares import carb_borboleta_2
from _comum import principal


def construir():
    return carb_borboleta_2()


if __name__ == "__main__":
    principal("carb_borboleta_2", construir)
