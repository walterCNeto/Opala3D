"""Induzido (rotor) — Fig. 360 item 15."""
from _auxiliares import partida_induzido
from _comum import principal


def construir():
    return partida_induzido()


if __name__ == "__main__":
    principal("partida_induzido", construir)
