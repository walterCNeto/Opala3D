"""Alavanca do freio de estacionamento E (fig. 353 item 9) e a ponta do cabo."""
from _comum import principal
from _freios import alavanca_estac

VARIOS_SOLIDOS = True


def construir():
    return alavanca_estac()


if __name__ == "__main__":
    principal("alavanca_estac_e", construir, VARIOS_SOLIDOS)
