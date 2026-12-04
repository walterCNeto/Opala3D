"""Tambor do freio traseiro E (fig. 352 item 10): pista interna, aletas e o fundo com os furos da roda."""
from _comum import principal
from _freios import tambor

VARIOS_SOLIDOS = True


def construir():
    return tambor()


if __name__ == "__main__":
    principal("tambor_tras_e", construir, VARIOS_SOLIDOS)
