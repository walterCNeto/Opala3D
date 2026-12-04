"""Pastilha interna E (fig. 357 itens 3 e 11): placa de montagem e material de atrito."""
from _comum import principal
from _freios import pastilha

VARIOS_SOLIDOS = True


def construir():
    return pastilha(1)


if __name__ == "__main__":
    principal("pastilha_int_e", construir, VARIOS_SOLIDOS)
