"""Suporte da pinça flutuante E: aparafusado na ponta de eixo, guia as pastilhas e leva os pinos-guia (forma estimada)."""
from _comum import principal
from _freios import suporte

VARIOS_SOLIDOS = True


def construir():
    return suporte()


if __name__ == "__main__":
    principal("suporte_pinca_e", construir, VARIOS_SOLIDOS)
