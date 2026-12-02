"""Correia em V do ventilador — Fig. 336 item 6.

Passa pelo canal das polias do virabrequim, da bomba d'água e do alternador: arcos em volta de
cada uma ligados pelas tangentes, com a seção trapezoidal assentada no canal.

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, +z direita).
"""
import math

from build123d import Edge, Face, Plane, Solid, Vector, Wire

from _comum import geo_de, principal
from _motor import PLANO_CORREIA, POLIAS

# ---------------------------------------------------------------- parâmetros (mm)
FORA, DENTRO = 1.0, -7.0  # faces da correia em relação ao raio externo da polia
MEIA_FORA, MEIA_DENTRO = 4.8, 1.6
ORDEM = ["polia_virabrequim", "bomba_agua", "alternador"]  # anti-horário no plano (z, y)


def percurso():
    """Arestas do caminho médio da correia: arco em cada polia e a tangente até a próxima."""
    pos = Vector(*geo_de("correia")["pos"])
    meio = (FORA + DENTRO) / 2
    circulos = [(POLIAS[p][1], POLIAS[p][0], POLIAS[p][2] + meio) for p in ORDEM]  # (z, y, r)
    normais = []
    for i, (u, v, r) in enumerate(circulos):
        u2, v2, r2 = circulos[(i + 1) % len(circulos)]
        base = math.atan2(v2 - v, u2 - u)
        normais.append(base - math.acos((r - r2) / math.hypot(u2 - u, v2 - v)))

    def ponto(i, a):
        u, v, r = circulos[i]
        return Vector(PLANO_CORREIA - pos.X, v + r * math.sin(a) - pos.Y, u + r * math.cos(a) - pos.Z)

    arestas = []
    for i in range(len(circulos)):
        a0, a1 = normais[i - 1], normais[i]
        while a1 <= a0:
            a1 += 2 * math.pi
        arestas.append(Edge.make_three_point_arc(ponto(i, a0), ponto(i, (a0 + a1) / 2), ponto(i, a1)))
        arestas.append(Edge.make_line(ponto(i, normais[i]), ponto((i + 1) % len(circulos), normais[i])))
    return arestas, circulos, normais


def construir():
    arestas, _, _ = percurso()
    caminho = Wire(arestas)
    # seção no começo do primeiro arco: u radial (para fora), v ao longo de x
    inicio, tangente = arestas[0] @ 0, arestas[0] % 0
    radial = tangente.cross(Vector(1, 0, 0)).normalized()
    if radial.dot(inicio - arestas[0].arc_center) < 0:
        radial = -radial
    h = (FORA - DENTRO) / 2
    cantos = [inicio + radial * r + Vector(x, 0, 0)
              for r, x in ((h, -MEIA_FORA), (h, MEIA_FORA), (-h, MEIA_DENTRO), (-h, -MEIA_DENTRO))]
    face = Face(Wire.make_polygon(cantos, close=True))
    return Solid.sweep(face, caminho)


if __name__ == "__main__":
    principal("correia", construir)
