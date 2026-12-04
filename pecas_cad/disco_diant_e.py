"""Disco de freio dianteiro ventilado E: duas pistas com aletas, chapéu para fora com os 5 furos da roda."""
from _comum import principal
from _freios import disco

VARIOS_SOLIDOS = True


def construir():
    return disco()


if __name__ == "__main__":
    principal("disco_diant_e", construir, VARIOS_SOLIDOS)
