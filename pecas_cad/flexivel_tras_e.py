"""Flexível do freio traseiro E (fig. 353 item 14; traçado estimado)."""
from _comum import principal
from _freios import flexivel

VARIOS_SOLIDOS = True


def construir():
    return flexivel("flexivel_tras_e")


if __name__ == "__main__":
    principal("flexivel_tras_e", construir, VARIOS_SOLIDOS)
