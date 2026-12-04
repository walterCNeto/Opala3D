"""Rotor (cachimbo) — Fig. 363 item 2."""
from _auxiliares import dist_rotor
from _comum import principal


def construir():
    return dist_rotor()


if __name__ == "__main__":
    principal("dist_rotor", construir)
