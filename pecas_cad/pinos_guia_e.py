"""Pinos-guia da pinça flutuante E (forma estimada)."""
from _comum import principal
from _freios import pinos_guia

VARIOS_SOLIDOS = True


def construir():
    return pinos_guia()


if __name__ == "__main__":
    principal("pinos_guia_e", construir, VARIOS_SOLIDOS)
