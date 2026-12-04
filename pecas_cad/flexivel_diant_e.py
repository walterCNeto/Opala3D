"""Flexível do freio dianteiro E (traçado estimado)."""
from _comum import principal
from _freios import flexivel

VARIOS_SOLIDOS = True


def construir():
    return flexivel("flexivel_diant_e")


if __name__ == "__main__":
    principal("flexivel_diant_e", construir, VARIOS_SOLIDOS)
