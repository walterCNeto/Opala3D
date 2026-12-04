"""Sede do distribuidor — Fig. 363 item 15."""
from _auxiliares import dist_corpo
from _comum import principal


def construir():
    return dist_corpo()


if __name__ == "__main__":
    principal("distribuidor", construir)
