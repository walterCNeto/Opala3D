"""Balancins (12) — Fig. 325-B item 21: do topo da válvula à vareta, sobre o prisioneiro.

Origem no centro de oscilação, z para o lado da vareta.
"""
from build123d import Plane

from _comum import caixa, cil, prisma, principal
from _motor import PIVO_Z, VARETA_Z

# ---------------------------------------------------------------- parâmetros (mm)
MEIA, ALT, FURO = 7.0, 4.0, 6.5


def construir():
    z0, z1 = -PIVO_Z, VARETA_Z - PIVO_Z  # válvula, vareta
    perfil = [(z0 - 5, -ALT), (z0 + 5, -ALT), (-9, -ALT + 0.5), (9, -ALT + 0.5), (z1 - 4, -ALT), (z1 + 4, -ALT),
              (z1 + 5, 1.0), (8, ALT), (-8, ALT), (z0 - 5, 0.5)]  # (z, y)
    plano = Plane(origin=(-MEIA, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))  # v = -y
    peca = prisma([(z, -y) for z, y in perfil], 2 * MEIA, plano)
    peca -= caixa((-3.5, 3.5), (1, ALT + 1), (z0 + 6, -9))  # alívio estampado
    peca -= cil(FURO, (0, -ALT - 1, 0), (0, ALT + 1, 0))
    return peca


if __name__ == "__main__":
    principal("balancins", construir)
