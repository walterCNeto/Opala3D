"""Parafuso de sangria da pinça E (fig. 357 item 7)."""
from _comum import principal
from _freios import sangrador


def construir():
    return sangrador()


if __name__ == "__main__":
    principal("sangrador_e", construir)
