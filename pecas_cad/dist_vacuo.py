"""Cápsula do avanço a vácuo — Fig. 363 item 14."""
from _auxiliares import dist_vacuo
from _comum import principal


def construir():
    return dist_vacuo()


if __name__ == "__main__":
    principal("dist_vacuo", construir)
