"""Alternador — Fig. 359 (e o braço de fixação 323:21).

Itens do catálogo: 19 tampa dianteira e 1 tampa traseira, com as aberturas de ventilação; 9 pacote
do estator aparente entre as duas; 13 ventilador; 14 polia, com 15 (arruela) e 16 (porca); 6
parafusos passantes; 3 tampa do rolamento traseiro, 5 e 24 terminais; suporte inferior no bloco e
braço de fixação (esticador) em cima.

Desenhado no referencial do carro centrado em geo.pos (x frente, y cima, z direita; o bloco fica
em +z) e girado no fim para o local de geo (rot [0, 0, 90]: y local = -x do carro).
"""
import math

from build123d import Axis, Plane, Vector

from _comum import aba, caixa, cil, cone, furar_aba, prisma, principal, sextavado, tubo

# ---------------------------------------------------------------- parâmetros (mm)
TAMPA_R = 62.0
TRASEIRA_X = (-56.0, -17.0)
ESTATOR_X, ESTATOR_R = (-18.0, 5.0), 63.5
DIANTEIRA_X = (4.0, 26.0)
VENTILADOR_X, PAS, PA_R = (31.0, 34.0), 11, 60.0
POLIA_R, POLIA_X = 35.0, (43.0, 65.0)
PASSANTES = (20.0, 160.0, 290.0)  # graus no plano yz (0 = cima, 90 = direita)
BLOCO_Z = 117.0  # face esquerda do bloco, relativa a geo.pos
PIVO_Y, PIVO_Z = -66.0, 22.0  # orelhas de baixo e parafuso do suporte
ESTICADOR = (70.0, 14.0)  # (y, z) da orelha de cima


def polar(r, graus):
    a = math.radians(graus)
    return r * math.cos(a), r * math.sin(a)


def plano_x(x):
    """Plano yz em x, com u = y, v = z e normal para a frente."""
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def setor_anular(x0, x1, r0, r1, a0, a1):
    """Janela de ventilação: fatia de anel entre os raios e os ângulos (graus)."""
    n = 5
    ang = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    pts = [polar(r1, a) for a in ang] + [polar(r0, a) for a in reversed(ang)]
    return prisma(pts, x1 - x0, plano_x(x0))


def tampas():
    # item 19: tampa dianteira, com a borda inclinada e o mancal
    x0, x1 = DIANTEIRA_X
    diant = cil(TAMPA_R, (x0, 0, 0), (x1 - 8, 0, 0)) + cone(TAMPA_R, TAMPA_R - 9, (x1 - 8, 0, 0), (x1, 0, 0))
    for i in range(10):
        a = i * 36 + 4
        diant -= setor_anular(x1 - 11, x1 + 1, 29, 51, a, a + 21)
    for i in range(14):  # rasgos na periferia
        a = i * 360 / 14
        if all(abs((a - p + 180) % 360 - 180) > 12 for p in (0, 180, *PASSANTES)):
            diant -= setor_anular(x0 + 5, x1 - 9, TAMPA_R - 6, TAMPA_R + 2, a - 5, a + 5)
    diant += cil(23, (x1 - 12, 0, 0), (x1 + 3, 0, 0))
    # item 9: estator, com os pacotes de chapa em ressalto
    e0, e1 = ESTATOR_X
    estator = cil(ESTATOR_R - 2.5, (e0, 0, 0), (e1, 0, 0))
    for k in range(4):
        x = e0 + 2 + k * (e1 - e0 - 4) / 4
        estator += cil(ESTATOR_R, (x, 0, 0), (x + 3.5, 0, 0))
    # item 1: tampa traseira, mais funda, com as fendas
    t0, t1 = TRASEIRA_X
    tras = cil(TAMPA_R, (t0 + 11, 0, 0), (t1, 0, 0)) + cone(TAMPA_R - 12, TAMPA_R, (t0, 0, 0), (t0 + 11, 0, 0))
    for i in range(12):
        a = i * 30 + 6
        tras -= setor_anular(t0 - 1, t0 + 9, 27, 46, a, a + 14)
        if all(abs((a + 7 - p + 180) % 360 - 180) > 14 for p in (0, 180, *PASSANTES)):
            tras -= setor_anular(t0 + 15, t1 - 7, TAMPA_R - 6, TAMPA_R + 2, a + 3, a + 11)
    return diant + estator + tras


def acionamento():
    """Eixo, colar (12), ventilador (13), polia (14), arruela (15) e porca (16)."""
    peca = cil(9, (-50, 0, 0), (POLIA_X[1] + 9, 0, 0))
    v0, v1 = VENTILADOR_X
    peca += cil(14, (DIANTEIRA_X[1], 0, 0), (v0 + 1, 0, 0))
    peca += cil(31, (v0, 0, 0), (v1, 0, 0))
    for i in range(PAS):  # pá pontuda, com a aba dobrada para a tampa
        a = i * 360 / PAS
        pts = [polar(27, a - 13), polar(PA_R - 6, a - 12), polar(PA_R, a + 9), polar(46, a + 8), polar(27, a + 13)]
        peca += prisma(pts, v1 - v0, plano_x(v0))
        dobra = [polar(36, a - 13), polar(PA_R - 6, a - 12), polar(PA_R - 8, a - 8), polar(36, a - 8)]
        peca += prisma(dobra, 8, plano_x(v0 - 7))
    x0, x1 = POLIA_X
    meio, w = (x0 + x1) / 2, x1 - x0
    peca += cil(13, (v1 - 1, 0, 0), (x0 + 1, 0, 0))
    peca += cil(POLIA_R, (x0, 0, 0), (x0 + w * 0.22, 0, 0))
    peca += cone(POLIA_R, POLIA_R - 11, (x0 + w * 0.22, 0, 0), (meio, 0, 0))
    peca += cone(POLIA_R - 11, POLIA_R, (meio, 0, 0), (x1 - w * 0.22, 0, 0))
    peca += cil(POLIA_R, (x1 - w * 0.22, 0, 0), (x1, 0, 0))
    peca -= cil(POLIA_R, (x1 - 3, 0, 0), (x1 + 1, 0, 0)) - cil(POLIA_R - 6, (x1 - 4, 0, 0), (x1 + 2, 0, 0))
    peca -= cil(POLIA_R - 10, (x1 - 4, 0, 0), (x1 + 1, 0, 0)) - cil(17, (x1 - 5, 0, 0), (x1 + 2, 0, 0))
    peca += cil(14, (x1 - 5, 0, 0), (x1 + 2, 0, 0))
    peca += sextavado((x1 + 1.5, 0, 0), (1, 0, 0), 21, 7)
    return peca


def traseira():
    """Tampa do rolamento (3), terminais (5, 24) com porcas e o conector do regulador."""
    x = TRASEIRA_X[0]
    peca = cil(21, (x - 7, 0, 0), (x + 3, 0, 0)) + cil(14, (x - 12, 0, 0), (x - 6, 0, 0))
    for y, z, r in ((34, -14, 4.5), (-8, -37, 3.5)):
        peca += cil(r + 5, (x - 4, y, z), (x + 12, y, z))
        peca += sextavado((x - 3.5, y, z), (-1, 0, 0), 2 * r + 5, 5)
        peca += cil(r, (x - 14, y, z), (x - 8, y, z))
    peca += caixa((x - 9, x + 12), (-40, -24), (6, 32))
    for z in (13, 24):
        peca -= caixa((x - 10, x - 2), (-36, -28), (z - 2, z + 2))
    return peca


def fixacao():
    """Parafusos passantes (6), orelhas, suporte inferior no bloco e braço de fixação."""
    peca = None
    for ang in PASSANTES:
        y, z = polar(TAMPA_R - 1, ang)
        trecho = cil(4, (TRASEIRA_X[0] + 8, y, z), (DIANTEIRA_X[1] - 6, y, z))
        for x0, x1 in ((TRASEIRA_X[0] + 8, TRASEIRA_X[0] + 24), (DIANTEIRA_X[0] + 3, DIANTEIRA_X[1] - 6)):
            trecho += cil(8, (x0, y, z), (x1, y, z))  # ressaltos das duas tampas
        trecho += sextavado((DIANTEIRA_X[1] - 6.5, y, z), (1, 0, 0), 10, 6)
        peca = trecho if peca is None else peca + trecho
    # orelhas de baixo (uma em cada tampa), espaçador e parafuso do pivô
    for x0, x1 in ((TRASEIRA_X[0] + 14, TRASEIRA_X[0] + 25), (DIANTEIRA_X[0] + 4, DIANTEIRA_X[0] + 16)):
        peca += prisma([(-44, -4), (-72, PIVO_Z - 11), (-76, PIVO_Z), (-72, PIVO_Z + 11), (-46, 42)], x1 - x0,
                       plano_x(x0))
    a, b = TRASEIRA_X[0] + 8, DIANTEIRA_X[0] + 22
    peca += cil(6, (a, PIVO_Y, PIVO_Z), (b, PIVO_Y, PIVO_Z))
    peca += sextavado((a + 1, PIVO_Y, PIVO_Z), (-1, 0, 0), 17, 8)
    peca += sextavado((b - 1, PIVO_Y, PIVO_Z), (1, 0, 0), 17, 8)
    # suporte: chapa sob as orelhas até a flange no bloco, com a alma de reforço
    s0, s1 = DIANTEIRA_X[0] - 8, DIANTEIRA_X[0] + 5
    peca += prisma([(-60, PIVO_Z - 8), (-76, PIVO_Z - 8), (-80, PIVO_Z + 8), (-66, BLOCO_Z - 8), (-24, BLOCO_Z - 8),
                    (-24, BLOCO_Z - 22), (-54, 66)], s1 - s0, plano_x(s0))
    face = Plane(origin=(0, 0, BLOCO_Z - 9), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    contorno = [(s0 - 34, -72), (s1 + 8, -72), (s1 + 8, -18), (s0 - 8, -18), (s0 - 34, -50)]
    furos = [(s0 - 22, -58), (s0 - 2, -30)]
    peca += aba(contorno, 9, face, furos, 9)
    for u, v in furos:
        peca += sextavado((u, v, BLOCO_Z - 8.5), (0, 0, -1), 14, 7)
        peca += cil(4.6, (u, v, BLOCO_Z - 9), (u, v, BLOCO_Z))

    # orelha de cima na tampa dianteira e o braço de fixação com o rasgo do esticador
    y, z = ESTICADOR
    o0, o1 = DIANTEIRA_X[0] + 3, DIANTEIRA_X[0] + 15
    peca += prisma([(48, -12), (y + 6, z - 9), (y + 9, z), (y + 6, z + 9), (48, 34)], o1 - o0, plano_x(o0))
    dir_ = Vector(0, 64 - y, BLOCO_Z - z)
    n = Vector(0, -dir_.Z, dir_.Y).normalized() * 9
    p0, p1 = Vector(0, y, z) - dir_.normalized() * 9, Vector(0, 64, BLOCO_Z)
    braco = prisma([(p.Y, p.Z) for p in (p0 + n, p1 + n, p1 - n, p0 - n)], 6, plano_x(o1 - 1))
    d = dir_.normalized()
    for k in range(9):  # rasgo
        c = Vector(0, y, z) + d * (16 + k * 4)
        braco -= cil(4.5, (o1 - 3, c.Y, c.Z), (o1 + 7, c.Y, c.Z))
    peca += braco
    peca += cil(5, (o0 - 2, y, z), (o1 + 6, y, z)) + sextavado((o1 + 4.5, y, z), (1, 0, 0), 15, 8)
    peca += cil(11, (o1 - 1, 64, BLOCO_Z - 7), (o1 + 7, 64, BLOCO_Z - 7))
    peca += sextavado((o1 + 6.5, 64, BLOCO_Z - 7), (1, 0, 0), 15, 7)
    return peca


def construir():
    peca = tampas() + acionamento() + traseira() + fixacao()
    return peca.rotate(Axis.Z, -90)


if __name__ == "__main__":
    principal("alternador", construir)
