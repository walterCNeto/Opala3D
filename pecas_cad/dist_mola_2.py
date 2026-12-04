"""Mola do peso — Fig. 363 item 11."""
from _auxiliares import mola_peso
from _comum import principal


def construir():
    return mola_peso(2)


if __name__ == "__main__":
    principal("dist_mola_2", construir)
