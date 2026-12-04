"""Ventilador — Fig. 359 item 13."""
from _auxiliares import alt_ventilador
from _comum import principal


def construir():
    return alt_ventilador()


if __name__ == "__main__":
    principal("alt_ventilador", construir)
