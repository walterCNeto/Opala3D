"""Haste do avanço a vácuo."""
from _auxiliares import dist_haste_vacuo
from _comum import principal


def construir():
    return dist_haste_vacuo()


if __name__ == "__main__":
    principal("dist_haste_vacuo", construir)
