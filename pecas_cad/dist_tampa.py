"""Tampa do distribuidor — Fig. 363 item 1."""
from _auxiliares import dist_tampa
from _comum import principal


def construir():
    return dist_tampa()


if __name__ == "__main__":
    principal("dist_tampa", construir)
