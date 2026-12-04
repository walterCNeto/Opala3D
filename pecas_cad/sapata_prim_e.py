"""Sapata primária (da frente) E com a lona (fig. 353 itens 13 e 23)."""
from _comum import principal
from _freios import sapata

VARIOS_SOLIDOS = True


def construir():
    return sapata(1)


if __name__ == "__main__":
    principal("sapata_prim_e", construir, VARIOS_SOLIDOS)
