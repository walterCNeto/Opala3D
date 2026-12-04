"""Escovas e porta-escovas — Fig. 360 itens 18 e 20."""
from _auxiliares import partida_escovas
from _comum import principal


def construir():
    return partida_escovas()


if __name__ == "__main__":
    principal("partida_escovas", construir)
