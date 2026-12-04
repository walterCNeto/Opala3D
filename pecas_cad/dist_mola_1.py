"""Mola do peso — Fig. 363 item 11."""
from _auxiliares import mola_peso
from _comum import principal


def construir():
    return mola_peso(1)


if __name__ == "__main__":
    principal("dist_mola_1", construir)
