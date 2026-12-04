"""Tampa posterior do alternador — Fig. 359 item 1."""
from _auxiliares import alt_carcaca_tras
from _comum import principal


def construir():
    return alt_carcaca_tras()


if __name__ == "__main__":
    principal("alt_carcaca_tras", construir)
