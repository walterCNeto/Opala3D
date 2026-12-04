"""Pinhão do Bendix — Fig. 360 item 14."""
from _auxiliares import partida_pinhao
from _comum import principal


def construir():
    return partida_pinhao()


if __name__ == "__main__":
    principal("partida_pinhao", construir)
