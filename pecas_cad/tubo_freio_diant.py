"""Tubulação rígida do circuito dianteiro: cilindro-mestre, válvula e as duas rodas (traçado estimado)."""
from _comum import principal
from _freios import tubos

VARIOS_SOLIDOS = True


def construir():
    return tubos("tubo_freio_diant")


if __name__ == "__main__":
    principal("tubo_freio_diant", construir, VARIOS_SOLIDOS)
