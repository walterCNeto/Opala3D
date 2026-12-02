"""Motor de arranque Bosch — Fig. 360.

Itens do catálogo: 25 carcaça cilíndrica, com 26 (parafuso da sapata) e 27 (cabo até o solenoide);
1 solenoide montado em cima, com os bornes; 9 tampa do lado do acionamento, com a flange de duas
orelhas (parafusos 5/11) que prende na caixa seca, a corcova da alavanca (2, eixo 10) e o mancal da
bucha (8); 22 tampa do coletor, com 23 (parafusos); 14 Bendix com o pinhão aparente.

Desenhado no referencial do carro centrado em geo.pos (x frente, y cima, z direita) e girado no fim
para o local de geo (rot [0, 0, 90]: y local = -x do carro). O volante do motor fica atrás (-x) e do
lado -z; o pinhão engrena nele.
"""
import math

from build123d import Axis, Plane, Vector

from _comum import aba, caixa, cil, cone, esfera, furar_aba, prisma, principal, sextavado, tubo

# ---------------------------------------------------------------- parâmetros (mm)
CARCACA_R, CARCACA_X = 44.0, (-8.0, 80.0)
TAMPA_COLETOR_X = (79.0, 110.0)
FLANGE_X, FLANGE_E = -18.0, 12.0  # face de trás da flange (o volante do motor termina em -22)
FLANGE_ORELHAS = [(46.0, 40.0), (-40.0, -34.0)]  # (y, z) dos furos
MANCAL_X, MANCAL_R = (-108.0, -92.0), 17.0
PINHAO_X, PINHAO_R, PINHAO_RAIZ, DENTES = (-58.0, -35.0), 23.0, 17.0, 9
SOL_Y, SOL_R, SOL_X = 66.0, 28.0, (2.0, 90.0)


def plano_x(x):
    """Plano yz em x, com u = y, v = z e normal para a frente."""
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def carcaca():
    x0, x1 = CARCACA_X
    peca = cil(CARCACA_R, (x0, 0, 0), (x1, 0, 0))
    for x in (x0 + 5, x1 - 5):
        peca += cil(CARCACA_R + 1.5, (x - 3, 0, 0), (x + 3, 0, 0))
    for x in (18.0, 58.0):  # item 26: parafusos das sapatas
        peca += cil(8.5, (x, -CARCACA_R + 4, 0), (x, -CARCACA_R - 2, 0))
        peca -= caixa((x - 1.5, x + 1.5), (-CARCACA_R - 3, -CARCACA_R + 0.5), (-8, 8))
    # item 22: tampa do coletor, abaulada, com 2 parafusos (23)
    a, b = TAMPA_COLETOR_X
    peca += cil(CARCACA_R - 1, (a, 0, 0), (b - 9, 0, 0))
    peca += cone(CARCACA_R - 1, CARCACA_R - 10, (b - 10, 0, 0), (b - 3, 0, 0))
    peca += cil(13, (b - 4, 0, 0), (b, 0, 0))
    for y, z in ((-24, 14), (24, -14)):
        peca += cil(6.5, (b - 6, y, z), (b - 1, y, z))
        peca -= caixa((b - 3, b), (y - 1.2, y + 1.2), (z - 6, z + 6))
    return peca


def tampa_acionamento():
    """Item 9: flange, corcova da alavanca e o focinho aberto que deixa o pinhão à mostra."""
    face = plano_x(FLANGE_X)
    contorno = [(58, 28), (58, 50), (44, 54), (14, 50), (-14, 46), (-30, 44), (-46, -22), (-52, -34), (-46, -46),
                (-30, -46), (-4, -50), (30, -36), (46, -4)]  # (y, z)
    peca = aba(contorno, FLANGE_E, face)
    peca += cil(CARCACA_R + 3, (FLANGE_X, 0, 0), (CARCACA_X[0] + 1, 0, 0))
    # focinho: braços por fora (+z) e por baixo até o mancal; o lado do volante (-z) fica aberto
    m0, m1 = MANCAL_X
    casca = cone(25, CARCACA_R - 4, (m0 + 6, 0, 0), (FLANGE_X + 1, 0, 0))
    casca -= cone(18, CARCACA_R - 11, (m0 + 5, 0, 0), (FLANGE_X + 2, 0, 0))
    casca -= caixa((m1 - 1, FLANGE_X - 5), (-60, 60), (-60, 9))
    casca -= caixa((m1 + 6, FLANGE_X - 9), (-14, 12), (0, 60))  # janela
    peca += casca
    peca += cil(MANCAL_R, (m0, 0, 0), (m1, 0, 0)) + cil(MANCAL_R + 8, (m1 - 5, 0, 0), (m1 + 3, 0, 0))
    peca += cil(8, (m0 - 2, 0, 0), (m0 + 1, 0, 0))  # item 8: bucha
    # corcova da alavanca (2), do mancal da tampa ao solenoide, com o eixo (10)
    peca += prisma([(FLANGE_X - 20, 20), (SOL_X[0] + 4, 20), (SOL_X[0] + 4, SOL_Y + 20), (FLANGE_X - 2, SOL_Y + 14),
                    (FLANGE_X - 20, 44)], 32, Plane(origin=(0, 0, -16), x_dir=(1, 0, 0), z_dir=(0, 0, 1)))
    peca += cil(8, (-13, 42, -20), (-13, 42, 20)) + sextavado((-13, 42, 19), (0, 0, 1), 15, 7)
    for y, z in FLANGE_ORELHAS:
        peca += cil(10, (FLANGE_X, y, z), (FLANGE_X + FLANGE_E + 1, y, z))
    return peca


def acionamento():
    """Item 14: eixo estriado, Bendix (tambor da roda livre e colar) e o pinhão."""
    peca = cil(9, (MANCAL_X[0] + 2, 0, 0), (CARCACA_X[0] + 2, 0, 0))
    x0, x1 = PINHAO_X
    peca += cil(PINHAO_RAIZ, (x0, 0, 0), (x1, 0, 0))
    for i in range(DENTES):
        a = 2 * math.pi * i / DENTES
        pts = [(r * math.cos(a + d), r * math.sin(a + d))
               for r, d in ((PINHAO_RAIZ - 2, -0.20), (PINHAO_R, -0.10), (PINHAO_R, 0.10), (PINHAO_RAIZ - 2, 0.20))]
        peca += prisma(pts, x1 - x0, plano_x(x0))
    peca += cil(12, (x0 - 6, 0, 0), (x0 + 1, 0, 0))  # anel de encosto (13)
    peca += cil(26, (x1 - 1, 0, 0), (FLANGE_X + 1, 0, 0))  # roda livre
    peca += cil(28.5, (x1 + 4, 0, 0), (x1 + 9, 0, 0))
    return peca


def solenoide():
    """Item 1: em cima, paralelo à carcaça, com a tampa de baquelite e os três bornes."""
    x0, x1 = SOL_X
    peca = cil(SOL_R, (x0, SOL_Y, 0), (x1 - 18, SOL_Y, 0))
    peca += cil(SOL_R + 2.5, (x0, SOL_Y, 0), (x0 + 7, SOL_Y, 0))
    peca += cil(SOL_R + 1.5, (x1 - 22, SOL_Y, 0), (x1 - 17, SOL_Y, 0))
    peca += cil(SOL_R - 6.5, (x1 - 19, SOL_Y, 0), (x1, SOL_Y, 0))
    for dy, dz, r in ((9, -10, 5.0), (-9, 11, 5.0), (13, 9, 3.0)):
        peca += cil(r + 3.5, (x1 - 2, SOL_Y + dy, dz), (x1 + 4, SOL_Y + dy, dz))
        peca += sextavado((x1 + 3.5, SOL_Y + dy, dz), (1, 0, 0), 2 * r + 4, 5)
        peca += cil(r, (x1 + 8, SOL_Y + dy, dz), (x1 + 16, SOL_Y + dy, dz))
    # apoio do solenoide sobre a carcaça
    peca += caixa((6, 40), (CARCACA_R - 6, SOL_Y - SOL_R + 6), (-15, 15))
    # item 27: cabo do borne até a entrada das bobinas na carcaça
    pontos = [(x1 + 9, SOL_Y - 9, 11), (x1 + 17, SOL_Y - 18, 20), (x1 + 17, 36, 34), (66, 24, 43), (58, 20, 34)]
    for a, b in zip(pontos, pontos[1:]):
        peca += cil(5, a, b) + esfera(5, b)
    peca += cil(9, (58, 17, 29), (58, 26, 46))
    return peca


def construir():
    peca = carcaca() + tampa_acionamento() + acionamento() + solenoide()
    peca = furar_aba(peca, plano_x(FLANGE_X), FLANGE_E + 1, FLANGE_ORELHAS, 11.0, 17.0)
    return peca.rotate(Axis.Z, -90)


if __name__ == "__main__":
    principal("motor_partida", construir)
