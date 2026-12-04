"""Regulador do avanço centrífugo — Fig. 363 item 12."""
from _auxiliares import contrapeso
from _comum import principal


def construir():
    return contrapeso(1)


if __name__ == "__main__":
    principal("dist_contrapeso_1", construir)
