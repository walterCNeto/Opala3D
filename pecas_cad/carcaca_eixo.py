"""Carcaça do eixo traseiro e sede do diferencial — Fig. 352 item 2 e Fig. 346 item 10.

Bojo central com o flange da tampa (10 furos, casados com os parafusos da tampa_diferencial),
focinho do pinhão à frente, tubos laterais com flange quadrado de 4 furos nas pontas e os suportes
das molas, dos braços de controle (superiores e inferiores) e dos amortecedores. O bojo é oco: o
"diferencial" continua como peça interna (esfera de raio 160).

Desenhada no referencial do carro centrado no eixo (x frente, y cima, z direita) e girada no fim
para o local de geo (rot [90, 0, 0]: y local = z do carro, z local = -y do carro).
As cotas dos suportes saem da `geo` das molas, braços e amortecedores traseiros.
"""
import math

from build123d import Axis, Plane

from _comum import (aba, caixa, cil, cone, esfera, furar_aba, nervura, principal, sextavado, tubo)

# ---------------------------------------------------------------- parâmetros (mm)
BOJO_R, CAVIDADE_R = 170.0, 162.0
FLANGE_X, FLANGE_E = -140.0, 14.0  # face traseira do flange (encosta na tampa)
FLANGE_R, BOCA_R = 133.0, 102.0
TAMPA_FUROS, TAMPA_PCD, TAMPA_FASE, TAMPA_FURO_D = 10, 118.0, 0.3, 10.0
FOCINHO_R, FOCINHO_X, FOCINHO_Y = 60.0, 172.0, 11.0  # altura da ponta do cardã
TUBO_R, TUBO_RI, MEIA_LARGURA = 45.0, 25.0, 650.0
BOCAL_R, BOCAL_Z = 62.0, 232.0
PONTA_MEIA, PONTA_E, PONTA_FURO, PONTA_FURO_D = 62.0, 14.0, 44.0, 13.0
MOLA_Z, MOLA_R, MOLA_Y = 520.0, 63.0, (29.0, 40.0)
SUP_Z, SUP_X, SUP_Y, SUP_VAO = 273.0, 27.0, 106.0, 70.0  # olhal dos braços superiores (girados 20°)
INF_Z, INF_X, INF_Y, INF_VAO = 520.0, 29.5, -74.0, 60.0  # olhal dos braços inferiores
PINO_R = 6.5  # parafusos que atravessam as buchas dos braços
AMORT_Z, AMORT_Y, AMORT_X = 560.0, -18.0, 138.0  # pino do olhal inferior do amortecedor
CHAPA = 7.0


def chapa_xy(z, contorno, furos=(), d=14.0, e=CHAPA):
    """Chapa vertical no plano xy, centrada em z."""
    plano = Plane(origin=(0, 0, z - e / 2), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    return aba(contorno, e, plano, furos, d)


def pino(x, y, z, meia):
    """Parafuso com cabeça e porca atravessando as duas orelhas; `meia` = distância do centro à face."""
    p = cil(PINO_R, (x, y, z - meia - 1), (x, y, z + meia + 1))
    for s in (-1, 1):
        p += sextavado((x, y, z + s * (meia - 0.5)), (0, 0, s), 18, 8)
    return p


def bojo():
    corpo = esfera(BOJO_R) - caixa((-200, FLANGE_X + 4), (-200, 200), (-200, 200))
    flange = cil(FLANGE_R, (FLANGE_X, 0, 0), (FLANGE_X + FLANGE_E, 0, 0))
    reforco = cone(FLANGE_R - 6, 108, (FLANGE_X + FLANGE_E - 1, 0, 0), (FLANGE_X + 42, 0, 0))
    focinho = cil(FOCINHO_R, (120, FOCINHO_Y, 0), (FOCINHO_X - 12, FOCINHO_Y, 0))
    boca = cil(FOCINHO_R + 8, (FOCINHO_X - 13, FOCINHO_Y, 0), (FOCINHO_X, FOCINHO_Y, 0))
    peca = corpo + flange + reforco + focinho + boca
    # nervuras de fundição do focinho para o bojo (fig. 346)
    for dy, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r = BOJO_R - 4
        a = (math.radians(68), math.radians(30))
        p = [(r * math.cos(t), r * math.sin(t) * dy, r * math.sin(t) * dz) for t in a]
        peca += nervura(p[0], p[1], (FOCINHO_X - 14, FOCINHO_Y + 50 * dy, 50 * dz), 11)
    # orelhas horizontais do flange até os bocais dos tubos
    for s in (-1, 1):
        peca += nervura((-137, 0, s * 112), (-52, 0, s * 205), (-52, 0, s * 112), 24)
    # bujão de óleo (fig. 352 item 18)
    peca += cil(17, (60, 20, 140), (60, 20, 168)) + sextavado((60, 20, 167), (0, 0, 1), 18, 6)
    return peca


def lado(s):
    """Tubo, flange da ponta e suportes de um lado (s = -1 esquerda, +1 direita)."""
    peca = cil(TUBO_R, (0, 0, s * 140), (0, 0, s * MEIA_LARGURA))
    peca += cone(96, BOCAL_R, (0, 0, s * 128), (0, 0, s * 188))
    peca += cil(BOCAL_R, (0, 0, s * 187), (0, 0, s * BOCAL_Z))
    peca += cil(BOCAL_R + 6, (0, 0, s * (BOCAL_Z - 14)), (0, 0, s * (BOCAL_Z - 4)))
    # ponta: sede do rolamento e flange quadrado com 4 furos
    peca += cil(54, (0, 0, s * (MEIA_LARGURA - 44)), (0, 0, s * MEIA_LARGURA))
    m, c = PONTA_MEIA, 16
    quadrado = [(m, -m + c), (m, m - c), (m - c, m), (-m + c, m), (-m, m - c), (-m, -m + c), (-m + c, -m), (m - c, -m)]
    z0 = s * (MEIA_LARGURA - PONTA_E / 2)
    peca += chapa_xy(z0, quadrado, e=PONTA_E)
    # assento da mola: prato com pino-guia
    zm = s * MOLA_Z
    peca += cil(MOLA_R, (0, MOLA_Y[0], zm), (0, MOLA_Y[1], zm))
    peca += cil(26, (0, MOLA_Y[1] - 1, zm), (0, 56, zm))
    for dz in (-34, 34):
        for sx in (-1, 1):
            peca += nervura((sx * 59, MOLA_Y[0] + 1, zm + dz), (sx * 30, MOLA_Y[0] + 1, zm + dz),
                            (sx * 36, -12, zm + dz), 6)
    # braço superior: duas orelhas em pé sobre o tubo
    zs = s * SUP_Z
    orelha = [(-34, 20), (56, 20), (50, SUP_Y + 8), (38, SUP_Y + 20), (14, SUP_Y + 20), (0, SUP_Y + 8)]
    for dz in (-SUP_VAO / 2, SUP_VAO / 2):
        peca += chapa_xy(zs + dz, orelha)
    peca += pino(SUP_X, SUP_Y, zs, SUP_VAO / 2 + CHAPA / 2)
    peca += caixa((-30, 32), (30, 54), (zs - SUP_VAO / 2, zs + SUP_VAO / 2))
    peca += tubo(TUBO_R + 7, TUBO_R - 3, (0, 0, zs - 40), (0, 0, zs + 40))
    # braço inferior: duas orelhas penduradas sob o tubo
    zi = s * INF_Z
    pendente = [(-34, -20), (48, -20), (50, INF_Y - 8), (38, INF_Y - 21), (18, INF_Y - 21), (4, INF_Y - 12)]
    for dz in (-INF_VAO / 2 - CHAPA / 2, INF_VAO / 2 + CHAPA / 2):
        peca += chapa_xy(zi + dz, pendente)
    peca += caixa((-26, 36), (-48, -34), (zi - INF_VAO / 2 - 2, zi + INF_VAO / 2 + 2))
    peca += pino(INF_X, INF_Y, zi, INF_VAO / 2 + CHAPA)
    meia = INF_VAO / 2 + CHAPA  # chapa de trás: fecha o suporte em caixa, como na fig. 352
    peca += caixa((-34, -26), (INF_Y - 18, -26), (zi - meia, zi + meia))
    # amortecedor: console sob o tubo e pino voltado para a frente
    za = s * AMORT_Z
    console = Plane(origin=(0, 0, za - 11), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    peca += aba([(-24, -20), (30, -36), (72, AMORT_Y - 16), (72, AMORT_Y + 14), (34, 4), (-24, 4)], 22, console)
    peca += cil(13, (66, AMORT_Y, za), (84, AMORT_Y, za))
    peca += cil(8, (80, AMORT_Y, za), (AMORT_X - 7, AMORT_Y, za))
    peca += sextavado((AMORT_X - 8, AMORT_Y, za), (1, 0, 0), 17, 8)
    return peca


def construir():
    peca = bojo() + lado(-1) + lado(1)
    # vazios: cavidade do diferencial, boca da tampa, furo do pinhão e dos semieixos
    peca -= esfera(CAVIDADE_R) - caixa((-200, FLANGE_X + FLANGE_E), (-200, 200), (-200, 200))
    peca -= cil(BOCA_R, (FLANGE_X - 1, 0, 0), (FLANGE_X + FLANGE_E + 1, 0, 0))
    peca -= cil(30, (110, FOCINHO_Y, 0), (FOCINHO_X + 1, FOCINHO_Y, 0))
    for s in (-1, 1):
        peca -= cil(TUBO_RI, (0, 0, s * 100), (0, 0, s * (MEIA_LARGURA + 1)))
        plano = Plane(origin=(0, 0, s * (MEIA_LARGURA - PONTA_E / 2) - PONTA_E / 2), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
        furos = [(a * PONTA_FURO, b * PONTA_FURO) for a in (-1, 1) for b in (-1, 1)]
        peca = furar_aba(peca, plano, PONTA_E, furos, PONTA_FURO_D)
    # flange da tampa: 10 furos nas mesmas posições dos parafusos da tampa_diferencial
    for i in range(TAMPA_FUROS):
        t = TAMPA_FASE + 2 * math.pi * i / TAMPA_FUROS
        y, z = TAMPA_PCD * math.cos(t), TAMPA_PCD * math.sin(t)
        peca -= cil(TAMPA_FURO_D / 2, (FLANGE_X - 1, y, z), (FLANGE_X + FLANGE_E + 14, y, z))
    return peca.rotate(Axis.X, -90)


if __name__ == "__main__":
    principal("carcaca_eixo", construir)
