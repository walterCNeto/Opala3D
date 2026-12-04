"""Motor de arranque Bosch: carcaça e tampa do acionamento (Fig. 360 item 9)."""
from build123d import Axis

from _auxiliares import partida_carcaca
from _comum import principal


def construir():
    return partida_carcaca().rotate(Axis.Z, -90)  # local de geo (rot [0, 0, 90])


if __name__ == "__main__":
    principal("motor_partida", construir)
