"""Válvulas de admissão (6) — Fig. 325-B item 18, com os pratos (27). Uma malha, seis instâncias."""
from _comum import principal
from _motor import VALVULA_ADM
from _valvula import valvula


def construir():
    return valvula(VALVULA_ADM)


if __name__ == "__main__":
    principal("valvulas_adm", construir)
