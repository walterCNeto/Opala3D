"""Mangueiras superior e inferior do radiador — itens_ref 323:8 e 323:12 (circuito da Fig. 335).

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
    ini = (FRENTE_CABECOTE + 24, y + 11, z - 8)
    sup = varrido([L(p) for p in (ini, (1546, 718, -88), (1572, 745, -160), (1608, 762, -204),
                                  (1645, 767, -211), (fim_sup.X + 18, fim_sup.Y, fim_sup.Z))], SUP_R, SUP_RI)
    # sede da válvula termostática: flange na frente do cabeçote e a saída para a mangueira
    f0, f1 = FRENTE_CABECOTE, FRENTE_CABECOTE + 11
    sede = caixa((f0 - P.X, f1 - P.X), (y - 22 - P.Y, y + 22 - P.Y), (z - 40 - P.Z, z + 36 - P.Z))
    for dz in (-30, 26):
        sede += sextavado(L((f1 - 1, y, z + dz)), (1, 0, 0), 13, 8)
    sede += varrido([L((f0 + 8, y, z)), L((f0 + 18, y + 6, z - 3)), L((f0 + 32, y + 15, z - 13))], SUP_RI + 0.8)
    sup += sede
    sup += abracadeira((1536, 710, -72), (0.5, 0.45, -0.74), SUP_R)
    sup += abracadeira((fim_sup.X + 8, fim_sup.Y, fim_sup.Z), (1, 0, 0), SUP_R)
    # inferior: começa enfiada no bocal da bomba (descrito no referencial do carro centrado nela)
    a, b = (Vector(*p) for p in bomba_agua.BOCAL[-2:])
    d = (b - a).normalized()
    boca = B + b + d * 22
    fim_inf = Vector(R.X + BOCAL_X, R.Y + BOCAL_INF[0], R.Z + BOCAL_INF[1])
    inf = varrido([L(p) for p in (tuple(boca - d * 8), tuple(boca + d * 22 + Vector(6, 0, 0)), (1574, 420, 172),
                                  (1615, 391, 206), (1648, 383, 219), (fim_inf.X + 18, fim_inf.Y, fim_inf.Z))],
                  INF_R, INF_RI)
    inf += abracadeira(tuple(boca + d * 3), tuple(d), INF_R)
    inf += abracadeira((fim_inf.X + 8, fim_inf.Y, fim_inf.Z), (1, 0, 0), INF_R)
    return sup.solids() + inf.solids()


if __name__ == "__main__":
    principal("mangueiras", construir, VARIOS_SOLIDOS)
