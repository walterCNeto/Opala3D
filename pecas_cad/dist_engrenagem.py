"""Engrenagem do distribuidor — Fig. 363 item 27."""
from _auxiliares import dist_engrenagem
from _comum import principal


def construir():
    return dist_engrenagem()


if __name__ == "__main__":
    principal("dist_engrenagem", construir)
