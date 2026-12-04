"""Válvula equalizadora/distribuidora dos dois circuitos (forma estimada)."""
from _comum import principal
from _freios import valvula

VARIOS_SOLIDOS = True


def construir():
    return valvula()


if __name__ == "__main__":
    principal("valvula_freio", construir, VARIOS_SOLIDOS)
