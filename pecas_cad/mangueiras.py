"""Mangueiras superior e inferior do radiador (lote 20: a superior sai da câmara do termostato nova e a inferior passa por cima do compressor do A/C) — itens_ref 323:8 e 323:12 (circuito da Fig. 335).

Superior: da sede da válvula termostática (Fig. 335 item 3), na frente do cabeçote, ao bocal de cima
do radiador, passando por fora do disco do ventilador. Inferior: do bocal de entrada da bomba d'água
ao bocal de baixo. Abraçadeiras nas pontas. São dois corpos soltos.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

import bomba_agua
from _comum import caixa, cil, geo_de, principal, sextavado, tubo, varrido
from _radiador import BOCAL_INF, BOCAL_SUP, BOCAL_X

VARIOS_SOLIDOS = True
# ---------------------------------------------------------------- parâmetros (mm)
P = Vector(*geo_de("mangueiras")["pos"])
R = Vector(*geo_de("radiador")["pos"])
B = Vector(*geo_de("bomba_agua")["pos"])
FRENTE_CABECOTE = geo_de("cabecote")["pos"][0] + geo_de("cabecote")["dim"][0] / 2
SEDE = (690.0, -52.0)  # (y, z) no carro da sede da válvula termostática
SUP_R, SUP_RI = 21.0, 16.0
INF_R, INF_RI = 25.0, 20.0


def L(p):
    return tuple(Vector(*p) - P)


def abracadeira(centro, direcao, r):
    c, u = Vector(*centro), Vector(*direcao).normalized()
    anel = tubo(r + 2.2, r - 1.5, L(tuple(c - u * 5)), L(tuple(c + u * 5)))
    lado = u.cross(Vector(0, 1, 0)).normalized()
    q = c + lado * (r + 3)
    return anel + cil(3.5, L(tuple(q - u * 8)), L(tuple(q + u * 8))) + sextavado(L(tuple(q + u * 7)), tuple(u), 8, 5)


def construir():
    y, z = SEDE
    fim_sup = Vector(R.X + BOCAL_X, R.Y + BOCAL_SUP[0], R.Z + BOCAL_SUP[1])
    # lote 20: a sede é a câmara da válvula (camara_termostato / corpo_camara_termostato); a mangueira sai do bocal do corpo
    ini = (1558.0, 713.0, -18.0)
    sup = varrido([L(p) for p in (ini, (1566, 738, -70), (1572, 752, -120), (1588, 760, -165), (1608, 763, -204),
                                  (1645, 767, -211), (fim_sup.X + 18, fim_sup.Y, fim_sup.Z))], SUP_R, SUP_RI)
    sup += abracadeira((1563, 726, -42), (0.2, 0.4, -0.9), SUP_R)
    sup += abracadeira((fim_sup.X + 8, fim_sup.Y, fim_sup.Z), (1, 0, 0), SUP_R)
    # inferior: começa enfiada no bocal da bomba (descrito no referencial do carro centrado nela)
    a, b = (Vector(*p) for p in bomba_agua.BOCAL[-2:])
    d = (b - a).normalized()
    boca = B + b + d * 22
    fim_inf = Vector(R.X + BOCAL_X, R.Y + BOCAL_INF[0], R.Z + BOCAL_INF[1])
    inf = varrido([L(p) for p in (tuple(boca - d * 8), tuple(boca + d * 22 + Vector(6, 0, 0)), (1546, 466, 160),
                                  (1568, 488, 214), (1596, 484, 252), (1628, 450, 256), (1660, 408, 234), (fim_inf.X + 18, fim_inf.Y, fim_inf.Z))],
                  INF_R, INF_RI)
    inf += abracadeira(tuple(boca + d * 3), tuple(d), INF_R)
    inf += abracadeira((fim_inf.X + 8, fim_inf.Y, fim_inf.Z), (1, 0, 0), INF_R)
    return sup.solids() + inf.solids()


if __name__ == "__main__":
    principal("mangueiras", construir, VARIOS_SOLIDOS)
