"""Estator — Fig. 359 item 9."""
from _auxiliares import alt_estator
from _comum import principal


def construir():
    return alt_estator()


if __name__ == "__main__":
    principal("alt_estator", construir)
