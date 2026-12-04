"""Árvore com o ressalto (came de 6) — Fig. 363 item 10."""
from _auxiliares import dist_came
from _comum import principal


def construir():
    return dist_came()


if __name__ == "__main__":
    principal("dist_came", construir)
