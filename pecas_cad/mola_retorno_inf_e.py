"""Mola de baixo das sapatas E."""
from _comum import principal
from _freios import CFG, mola

VARIOS_SOLIDOS = True


def construir():
    return mola(CFG["tambor"]["mola_inf"], 13)


if __name__ == "__main__":
    principal("mola_retorno_inf_e", construir, VARIOS_SOLIDOS)
