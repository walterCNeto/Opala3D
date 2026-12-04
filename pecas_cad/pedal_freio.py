"""Pedal do freio, suspenso: eixo transversal, braço da haste do servo e braço da sapata (forma estimada)."""
from _comum import principal
from _freios import pedal

VARIOS_SOLIDOS = True


def construir():
    return pedal()


if __name__ == "__main__":
    principal("pedal_freio", construir, VARIOS_SOLIDOS)
