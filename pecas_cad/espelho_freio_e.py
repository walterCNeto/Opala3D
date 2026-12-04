"""Prato ou espelho do freio traseiro E (fig. 353 item 3), com o pino de ancoragem e os de retenção das sapatas."""
from _comum import principal
from _freios import espelho

VARIOS_SOLIDOS = True


def construir():
    return espelho()


if __name__ == "__main__":
    principal("espelho_freio_e", construir, VARIOS_SOLIDOS)
