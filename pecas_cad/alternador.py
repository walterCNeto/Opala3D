"""Tampa dianteira do alternador (Fig. 359 item 19), com o suporte e o esticador."""
from build123d import Axis

from _auxiliares import alt_carcaca_diant
from _comum import principal


def construir():
    return alt_carcaca_diant().rotate(Axis.Z, -90)  # local de geo (rot [0, 0, 90])


if __name__ == "__main__":
    principal("alternador", construir)
