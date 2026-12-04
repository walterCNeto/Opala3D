"""Prato fixo do platinado — Fig. 363 item 18."""
from _auxiliares import dist_contato
from _comum import principal


def construir():
    return dist_contato()


if __name__ == "__main__":
    principal("dist_contato", construir)
