"""Árvore do distribuidor com o prato dos pesos — Fig. 363 item 23."""
from _auxiliares import dist_eixo
from _comum import principal


def construir():
    return dist_eixo()


if __name__ == "__main__":
    principal("dist_eixo", construir)
