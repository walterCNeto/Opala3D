"""Escovas e suporte — Fig. 359 itens 28 e 29."""
from _auxiliares import alt_escovas
from _comum import principal


def construir():
    return alt_escovas()


if __name__ == "__main__":
    principal("alt_escovas", construir)
