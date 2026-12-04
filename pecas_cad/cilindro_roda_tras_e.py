"""Corpo do cilindro da roda traseira E (fig. 353 item 16): tubo com os dois alojamentos, niple e sangria."""
from _comum import principal
from _freios import cilindro_roda

VARIOS_SOLIDOS = True


def construir():
    return cilindro_roda()


if __name__ == "__main__":
    principal("cilindro_roda_tras_e", construir, VARIOS_SOLIDOS)
