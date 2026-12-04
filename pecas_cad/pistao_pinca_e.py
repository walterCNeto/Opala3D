"""Pistão da pinça E (fig. 357 item 9): copo com o canal do guarda-pó."""
from _comum import principal
from _freios import pistao_pinca


def construir():
    return pistao_pinca()


if __name__ == "__main__":
    principal("pistao_pinca_e", construir)
