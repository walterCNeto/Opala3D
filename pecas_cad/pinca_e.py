"""Pinça flutuante do freio a disco E: corpo (fig. 357 item 6) com o alojamento do pistão do lado de dentro, a ponte
sobre o disco, os dedos que puxam a pastilha de fora e as orelhas dos pinos-guia. O manual desenha uma pinça fixa de dois
pistões; a flutuante é uma forma estimada."""
from _comum import principal
from _freios import na_pinca_pos, pinca

VARIOS_SOLIDOS = True


def construir():
    return na_pinca_pos(pinca())


if __name__ == "__main__":
    principal("pinca_e", construir, VARIOS_SOLIDOS)
