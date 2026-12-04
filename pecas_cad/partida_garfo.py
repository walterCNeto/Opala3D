"""Alavanca de acionamento (garfo) — Fig. 360 item 2."""
from _auxiliares import partida_garfo
from _comum import principal


def construir():
    return partida_garfo()


if __name__ == "__main__":
    principal("partida_garfo", construir)
