"""Árvore de manivelas — Fig. 326 item 18.

7 munhões e 6 moentes (diâmetros de parts.json), moentes de um seis em linha (pares 1-6, 2-5 e 3-4
a 120°, na ordem de ignição), braços com contrapesos, flange do volante atrás e a ponta da
engrenagem (8) e do compensador (7) na frente.

Desenhado no referencial do carro centrado em geo.pos, com o virabrequim em 0° (cilindro 1 no PMS),
e girado no fim para o local de geo (rot [0, 0, 90]: y local = -x do carro).
"""
import math

from build123d import Axis, Plane

from _comum import cil, principal, prisma
from _motor import CILINDROS, FASE, MANCAIS, RAIO_MANIVELA, RAIO_MOENTE, RAIO_MUNHAO

# ---------------------------------------------------------------- parâmetros (mm)
MEIO_MOENTE, MEIO_MUNHAO, MEIO_PONTA = 15.0, 14.0, 10.0
CONTRAPESO_R, CONTRAPESO_ANG, CONTRAPESO_E = 62.0, 56, 18.0
BRACO_R0, BRACO_R1 = 36.0, 30.0
FLANGE_R, FLANGE_X = 50.0, (-380.0, -362.0)
PONTA_R, PONTA_X = 16.8, 380.0


def direcao_moente(c):
    """(y, z) unitário do moente do cilindro c com o virabrequim em 0°."""
    a = math.radians(FASE[c])
    return math.cos(a), math.sin(a)


def chapa(x0, x1, pontos):
    """Prisma ao longo de x com o contorno [(y, z)]."""
    plano = Plane(origin=(x0, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))  # v = -y
    return prisma([(z, -y) for y, z in pontos], x1 - x0, plano)


def polar(r, a, cy=0.0, cz=0.0):
    return cy + r * math.cos(a), cz + r * math.sin(a)


def braco(c, x0, x1):
    """Braço entre o moente do cilindro c e o munhão vizinho, com o contrapeso do lado oposto."""
    uy, uz = direcao_moente(c)
    a = math.atan2(uz, uy)
    py, pz = RAIO_MANIVELA * uy, RAIO_MANIVELA * uz
    contorno = [polar(BRACO_R1, a + math.radians(g), py, pz) for g in range(-90, 91, 15)]
    contorno += [polar(BRACO_R0, a + math.radians(g)) for g in range(90, 271, 15)]
    peca = chapa(x0, x1, contorno)
    meio = (x0 + x1) / 2
    peso = [(0.0, 0.0)] + [polar(CONTRAPESO_R, a + math.pi + math.radians(g))
                           for g in range(-CONTRAPESO_ANG, CONTRAPESO_ANG + 1, 4)]
    return peca + chapa(meio - CONTRAPESO_E / 2, meio + CONTRAPESO_E / 2, peso)


def construir():
    meias = [MEIO_PONTA if i in (0, 6) else MEIO_MUNHAO for i in range(7)]
    peca = None
    for x, m in zip(MANCAIS, meias):
        munhao = cil(RAIO_MUNHAO, (x - m, 0, 0), (x + m, 0, 0))
        peca = munhao if peca is None else peca + munhao
    for i, x in enumerate(CILINDROS):
        uy, uz = direcao_moente(i + 1)
        y, z = RAIO_MANIVELA * uy, RAIO_MANIVELA * uz
        peca += cil(RAIO_MOENTE, (x - MEIO_MOENTE - 0.5, y, z), (x + MEIO_MOENTE + 0.5, y, z))
        peca += braco(i + 1, x + MEIO_MOENTE, MANCAIS[i] - meias[i] + 0.5)
        peca += braco(i + 1, MANCAIS[i + 1] + meias[i + 1] - 0.5, x - MEIO_MOENTE)
    # traseira: pescoço do retentor e flange do volante, com os 6 furos e o da bucha (17)
    peca += cil(RAIO_MUNHAO - 1, (FLANGE_X[1] - 1, 0, 0), (MANCAIS[-1], 0, 0))
    peca += cil(FLANGE_R, (FLANGE_X[0], 0, 0), (FLANGE_X[1], 0, 0))
    for k in range(6):
        y, z = polar(36, math.pi * k / 3)
        peca -= cil(5.5, (FLANGE_X[0] - 1, y, z), (FLANGE_X[0] + 14, y, z))
    peca -= cil(12, (FLANGE_X[0] - 1, 0, 0), (FLANGE_X[0] + 16, 0, 0))
    # ponta dianteira
    peca += cil(PONTA_R, (MANCAIS[0], 0, 0), (PONTA_X - 18, 0, 0))
    peca += cil(11.8, (PONTA_X - 20, 0, 0), (PONTA_X, 0, 0))
    return peca.rotate(Axis.Z, -90)


if __name__ == "__main__":
    principal("virabrequim", construir)
