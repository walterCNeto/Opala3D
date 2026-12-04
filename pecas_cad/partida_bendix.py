"""Roda livre do Bendix — Fig. 360 item 14."""
from _auxiliares import partida_bendix
from _comum import principal


def construir():
    return partida_bendix()


if __name__ == "__main__":
    principal("partida_bendix", construir)
