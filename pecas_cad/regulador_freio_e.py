"""Regulador automático (extensor das sapatas, fig. 353 item 15) E, com a roda estrelada."""
from _comum import principal
from _freios import regulador

VARIOS_SOLIDOS = True


def construir():
    return regulador()


if __name__ == "__main__":
    principal("regulador_freio_e", construir, VARIOS_SOLIDOS)
