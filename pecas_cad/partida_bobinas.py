"""Bobinas de campo — Fig. 360 item 16."""
from _auxiliares import partida_bobinas
from _comum import principal

VARIOS_SOLIDOS = True


def construir():
    return partida_bobinas()


if __name__ == "__main__":
    principal("partida_bobinas", construir, VARIOS_SOLIDOS)
