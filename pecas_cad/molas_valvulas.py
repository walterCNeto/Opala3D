"""Molas das válvulas (12) — Fig. 325-B item 23: hélice com as pontas assentadas.

Origem na base (assento no cabeçote), y para cima: o app encurta a mola na escala y.
"""
from build123d import Axis, Edge, Face, Plane, Pos, Solid, Wire

from _comum import principal, tubo
from _motor import MOLA_ALTURA

# ---------------------------------------------------------------- parâmetros (mm)
RAIO, ARAME, ESPIRAS, PONTA = 10.5, 1.9, 4.5, 2.2


def construir():
    z0 = PONTA - 0.8
    altura = MOLA_ALTURA - 2 * z0
    helice = Wire([Edge.make_helix(altura / ESPIRAS, altura, RAIO)])
    secao = Face(Wire.make_circle(ARAME, Plane(origin=helice @ 0, z_dir=helice % 0)))
    fio = Pos(0, 0, z0) * Solid.sweep(secao, helice, is_frenet=True)
    peca = fio.rotate(Axis.X, -90)  # eixo da hélice de z para y
    for y in (0.0, MOLA_ALTURA - PONTA):
        peca += tubo(RAIO + ARAME, RAIO - ARAME, (0, y, 0), (0, y + PONTA, 0))
    return peca


if __name__ == "__main__":
    principal("molas_valvulas", construir)
