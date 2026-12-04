"""Haste de acionamento do servo-freio, do pedal até dentro do hidrovácuo (forma estimada)."""
from _comum import principal
from _freios import haste

VARIOS_SOLIDOS = True


def construir():
    return haste()


if __name__ == "__main__":
    principal("haste_servo", construir, VARIOS_SOLIDOS)
