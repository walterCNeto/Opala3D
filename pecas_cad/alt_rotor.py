"""Rotor de garras — Fig. 359 item 11."""
from _auxiliares import alt_rotor
from _comum import principal


def construir():
    return alt_rotor()


if __name__ == "__main__":
    principal("alt_rotor", construir)
