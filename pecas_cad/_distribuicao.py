"""Engrenagens da distribuição: perfil de dentes trapezoidais no plano yz."""
import math

from build123d import Plane

from _comum import prisma
from _motor import COMANDO_Y, COMANDO_Z, DENTES

ENTRE_EIXOS = math.hypot(COMANDO_Y, COMANDO_Z)
RAIOS = tuple(ENTRE_EIXOS * n / sum(DENTES) for n in DENTES)  # primitivos (virabrequim, comando)
MODULO = 2 * RAIOS[0] / DENTES[0]
LINHA = math.atan2(COMANDO_Z, COMANDO_Y)  # direção virabrequim → comando (do eixo y para o z)


def engrenagem(raio, dentes, fase, x0, x1):
    """Engrenagem com um dente centrado na direção `fase` (rad, de y para z)."""
    fora, fundo = raio + 0.8 * MODULO, raio - MODULO
    passo = 2 * math.pi / dentes
    pontos = []
    for k in range(dentes):
        for da, r in ((-0.36, fundo), (-0.14, fora), (0.14, fora), (0.36, fundo)):
            t = fase + (k + da) * passo
            pontos.append((r * math.sin(t), -r * math.cos(t)))  # (u = z, v = -y)
    return prisma(pontos, x1 - x0, Plane(origin=(x0, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0)))
