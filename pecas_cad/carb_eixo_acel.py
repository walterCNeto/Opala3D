"""Eixo do 1º estágio com a alavanca do acelerador."""
from _auxiliares import carb_eixo_acel
from _comum import principal


def construir():
    return carb_eixo_acel()


if __name__ == "__main__":
    principal("carb_eixo_acel", construir)
