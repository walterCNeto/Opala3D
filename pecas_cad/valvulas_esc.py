"""Válvulas de escape (6) — Fig. 325-B item 16, com os pratos (27). Uma malha, seis instâncias."""
from _comum import principal
from _motor import VALVULA_ESC
from _valvula import valvula


def construir():
    return valvula(VALVULA_ESC)


if __name__ == "__main__":
    principal("valvulas_esc", construir)
