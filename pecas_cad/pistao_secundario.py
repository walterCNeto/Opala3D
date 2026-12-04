"""Pistão secundário do cilindro-mestre (circuito traseiro) com a mola de retorno, forma estimada."""
from _comum import principal
from _freios import pistao_secundario

VARIOS_SOLIDOS = True


def construir():
    return pistao_secundario()


if __name__ == "__main__":
    principal("pistao_secundario", construir, VARIOS_SOLIDOS)
