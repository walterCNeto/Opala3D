"""Tampa do lado do coletor — Fig. 360 item 22."""
from _auxiliares import partida_tampa_coletor
from _comum import principal


def construir():
    return partida_tampa_coletor()


if __name__ == "__main__":
    principal("partida_tampa_coletor", construir)
