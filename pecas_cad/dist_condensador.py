"""Condensador — Fig. 363 itens 5 e 6."""
from _auxiliares import dist_condensador
from _comum import principal


def construir():
    return dist_condensador()


if __name__ == "__main__":
    principal("dist_condensador", construir)
