"""Borboleta do 1º estágio (disco em duas metades)."""
from _auxiliares import carb_borboleta_1
from _comum import principal

VARIOS_SOLIDOS = True


def construir():
    return carb_borboleta_1()


if __name__ == "__main__":
    principal("carb_borboleta_1", construir, VARIOS_SOLIDOS)
