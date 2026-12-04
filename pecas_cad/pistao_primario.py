"""Pistão primário do cilindro-mestre (circuito dianteiro), forma estimada."""
from _comum import principal
from _freios import pistao_primario

VARIOS_SOLIDOS = True


def construir():
    return pistao_primario()


if __name__ == "__main__":
    principal("pistao_primario", construir, VARIOS_SOLIDOS)
