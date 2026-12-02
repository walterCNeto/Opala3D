"""Válvula com o prato (27) e as travas (28): origem no topo da haste, y para cima."""
from _comum import cil, cone
from _motor import CAMARA, FACE_BLOCO_Y, TOPO_VALVULA

HASTE_R = 8.67 / 2
CABECA_E = 3.5
FACE = FACE_BLOCO_Y + CAMARA - CABECA_E - TOPO_VALVULA  # face de baixo da cabeça, fechada


def valvula(diametro):
    r = diametro / 2
    peca = cil(r, (0, FACE, 0), (0, FACE + 1.6, 0))
    peca += cone(r, r - 3, (0, FACE + 1.5, 0), (0, FACE + CABECA_E, 0))
    peca += cone(r - 8, HASTE_R, (0, FACE + CABECA_E - 0.1, 0), (0, FACE + 13, 0))
    peca += cil(HASTE_R, (0, FACE + 3, 0), (0, 0, 0))
    peca += cil(13.0, (0, -8, 0), (0, -4.5, 0))  # prato
    peca += cone(7.5, 6, (0, -4.6, 0), (0, -2.2, 0))  # travas
    return peca
