"""Prato móvel do platinado — Fig. 363 item 7."""
from _auxiliares import dist_prato
from _comum import principal


def construir():
    return dist_prato()


if __name__ == "__main__":
    principal("dist_prato", construir)
