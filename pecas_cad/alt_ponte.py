"""Ponte retificadora (diodos) — Fig. 359 itens 7 e 30."""
from _auxiliares import alt_ponte
from _comum import principal

VARIOS_SOLIDOS = True


def construir():
    return alt_ponte()


if __name__ == "__main__":
    principal("alt_ponte", construir, VARIOS_SOLIDOS)
