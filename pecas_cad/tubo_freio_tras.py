"""Tubulação rígida do circuito traseiro: cilindro-mestre, válvula, assoalho e o eixo (traçado estimado)."""
from _comum import principal
from _freios import tubos

VARIOS_SOLIDOS = True


def construir():
    return tubos("tubo_freio_tras")


if __name__ == "__main__":
    principal("tubo_freio_tras", construir, VARIOS_SOLIDOS)
