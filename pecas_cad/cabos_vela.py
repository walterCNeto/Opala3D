"""Cabos de vela (6) e o cabo da bobina — Fig. 324 item 5.

Cada cabo sai da torre da tampa do distribuidor, segue por uma pista própria ao lado do cabeçote e
termina no capuz sobre o terminal da vela; o central vai à bobina. São corpos soltos.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Vector

from _comum import cil, geo_de, principal, varrido
from _ignicao import CENTRAL_Y, CENTRO, TORRE_Y, VELA_U, X_VELA, terminal, torre

VARIOS_SOLIDOS = True
# ---------------------------------------------------------------- parâmetros (mm)
CABO_R, CAPUZ_R = 4.2, 8.5
P = Vector(*geo_de("cabos_vela")["pos"])
PISTA = {1: (764, 150), 2: (756, 161), 3: (748, 172), 4: (742, 150), 5: (738, 166), 6: (756, 150)}  # (y, z)
_B = geo_de("bobina")
BOBINA_TOPO = (_B["pos"][0], _B["pos"][1] + _B["h"] / 2, _B["pos"][2])


def L(p):
    return tuple(Vector(*p) - P)


def capuz(ponta, para):
    """Capuz de borracha de `ponta` na direção `para` (vetor unitário)."""
    a, u = Vector(*ponta), Vector(*para)
    return cil(CAPUZ_R, L(tuple(a)), L(tuple(a + u * 16))) + cil(CAPUZ_R - 2, L(tuple(a + u * 15)), L(tuple(a + u * 24)))


def construir():
    cx, cy, cz = CENTRO
    corpos = []
    for c in range(1, 7):
        tx, tz = torre(c)
        py, pz = PISTA[c]
        x0, x1 = cx + tx, X_VELA[c]
        topo = cy + TORRE_Y
        # sobe da torre, abre para a pista e chega alinhado com a vela
        t = terminal(c, 34)
        cabo = varrido([L(p) for p in (
            (x0, topo - 6, cz + tz), (x0, topo + 12, cz + tz),
            ((x0 * 2 + x1) / 3 + tx * 0.4, max(py, topo) + 14, (cz + tz + pz) / 2),
            (x0 + (x1 - x0) * 0.72, py, pz), (x1, (py + t[1]) / 2 + 4, (pz + t[2]) / 2 + 8),
            t, terminal(c, 16))], CABO_R)
        cabo += capuz(terminal(c, -2), VELA_U) + capuz((x0, topo - 3, cz + tz), (0, 1, 0))
        corpos += cabo.solids()
    # central: tampa → bobina
    topo = cy + CENTRAL_Y
    bx, by, bz = BOBINA_TOPO
    central = varrido([L(p) for p in (
        (cx, topo - 6, cz), (cx - 5, topo + 14, cz + 4), (cx - 45, topo + 4, cz + 12),
        (bx + 14, by + 50, bz + 8), (bx, by + 28, bz), (bx, by + 4, bz))], CABO_R)
    central += capuz((cx, topo - 3, cz), (0, 1, 0)) + capuz((bx, by, bz), (0, 1, 0))
    return corpos + central.solids()


if __name__ == "__main__":
    principal("cabos_vela", construir, VARIOS_SOLIDOS)
