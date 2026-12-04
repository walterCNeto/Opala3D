"""Regulador de voltagem."""
from _auxiliares import alt_regulador
from _comum import principal


def construir():
    return alt_regulador()


if __name__ == "__main__":
    principal("alt_regulador", construir)
