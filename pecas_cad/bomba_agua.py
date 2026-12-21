"""Bomba d'água — Fig. 334 (e a polia e o cubo da Fig. 336).

Itens do catálogo: 334:7 sede da bomba, com o bocal de entrada; 334:1/5 junta na flange que vai
contra o bloco, com as orelhas e os parafusos (6, 8 a 10); 334:11 rolamento no focinho; cubo da
polia na ponta do eixo, com os 4 furos. A polia (336:4) vai montada no cubo, como no carro.

Desenhada no referencial do carro centrado em geo.pos (x frente, y cima, z direita) e girada no fim
para o local de geo (rot [0, 0, 90]: y local = -x do carro).
"""
import math

from build123d import Axis, Plane, Vector

from _comum import cil, cone, esfera, espiga, geo_de, nervura, prisma, principal, sextavado
from _motor import CANAL_LARGURA, PLANO_CORREIA, POLIAS, aro_em_v

# ---------------------------------------------------------------- parâmetros (mm)
FACE_BLOCO, FLANGE_E = -30.0, 11.0  # x da face que encosta no bloco
ORELHAS = [(40.0, 50.0), (42.0, -48.0), (-50.0, -42.0), (-30.0, 38.0)]  # (y, z) dos parafusos da flange
ORELHA_R = 12.0
VOLUTA_R, VOLUTA_X = 50.0, (-21.0, 4.0)
FOCINHO = [(2.0, 40.0), (14.0, 27.0), (30.0, 24.0)]  # (x, raio)
# bocal de entrada: sai por baixo, para a direita do carro (mangueira inferior do radiador)
BOCAL = [(-10.0, -22.0, 24.0), (-14.0, -66.0, 62.0), (-14.0, -92.0, 88.0)]
BOCAL_R, BOCAL_RI = 21.0, 15.0
POLIA_R = POLIAS["bomba_agua"][2]
POLIA = PLANO_CORREIA - geo_de("bomba_agua")["pos"][0]  # x do canal
CUBO_R, CUBO_X, CUBO_PCD = 21.0, (POLIA + CANAL_LARGURA / 2, 47.0), 14.0


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "entrada_radiador", "pos": [-107.556, 14.0, 103.556], "dir": [-0.7071, 0.0, 0.7071], "d": 42.0, "tipo": "espiga"},
    {"id": "bypass", "pos": [36.0, 8.0, 20.0], "dir": [1, 0, 0], "d": 19.0, "tipo": "espiga"},
    {"id": "retorno_aquecedor", "pos": [24.0, 5.0, 66.0], "dir": [0, 0, 1], "d": 16.0, "tipo": "espiga"},
]


def plano_x(x):
    """Plano yz em x, com u = y, v = z e normal para a frente."""
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def contorno_flange():
    """Anel irregular: segue a voluta e avança em cada orelha."""
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        r = VOLUTA_R + 1
        for y, z in ORELHAS:
            d = math.atan2(math.sin(t - math.atan2(z, y)), math.cos(t - math.atan2(z, y)))
            if abs(d) < 0.30:
                r = max(r, VOLUTA_R + 1 + (math.hypot(y, z) - VOLUTA_R) * (1 - (d / 0.30) ** 2))
        pts.append((r * math.cos(t), r * math.sin(t)))
    return pts


def construir():
    # flange contra o bloco, com a junta saliente
    plano = plano_x(FACE_BLOCO)
    peca = prisma(contorno_flange(), FLANGE_E - 4, plano)
    peca += prisma([(u * 0.94, v * 0.94) for u, v in contorno_flange()], 2, plano.offset(FLANGE_E - 5))
    peca += prisma(contorno_flange(), 4, plano.offset(FLANGE_E - 3.5))
    for y, z in ORELHAS:
        peca += cil(ORELHA_R, (FACE_BLOCO, y, z), (FACE_BLOCO + FLANGE_E + 0.5, y, z))
        peca += cil(8.5, (FACE_BLOCO + FLANGE_E, y, z), (FACE_BLOCO + FLANGE_E + 3, y, z))  # arruela
        peca += sextavado((FACE_BLOCO + FLANGE_E + 2.5, y, z), (1, 0, 0), 13, 8)

    # item 7: sede (voluta), afunilando até o focinho do rolamento
    peca += cil(VOLUTA_R, (VOLUTA_X[0], 0, 0), (VOLUTA_X[1], 0, 0))
    for (x0, r0), (x1, r1) in zip(FOCINHO, FOCINHO[1:]):
        peca += cone(r0, r1, (x0, 0, 0), (x1, 0, 0))
    peca += cil(27, (FOCINHO[-1][0] - 8, 0, 0), (FOCINHO[-1][0], 0, 0))  # aba do rolamento
    for ang in (35, 150, 265):  # nervuras de fundição do focinho
        a = math.radians(ang)
        u = (0.0, math.cos(a), math.sin(a))
        peca += nervura((3, 20 * u[1], 20 * u[2]), (3, 47 * u[1], 47 * u[2]), (24, 21 * u[1], 21 * u[2]), 7)
    # ressalto do bujão no alto
    peca += cil(13, (-8, 30, -8), (-8, 60, -16)) + sextavado((-8, 59, -15.7), (0, 0.966, -0.258), 15, 8)

    # bocal de entrada com o cordão da mangueira
    for a, b in zip(BOCAL, BOCAL[1:]):
        peca += cil(BOCAL_R, a, b) + esfera(BOCAL_R, b)
    d = (Vector(*BOCAL[-1]) - Vector(*BOCAL[-2])).normalized()
    boca = Vector(*BOCAL[-1]) + d * 22
    peca += cil(BOCAL_R, BOCAL[-1], tuple(boca))
    peca += cil(BOCAL_R + 3, tuple(boca - d * 9), tuple(boca - d * 3))
    peca -= cil(BOCAL_RI, tuple(boca - d * 34), tuple(boca + d))

    # entrada do circuito curto (por cima) e retorno do aquecedor (pelo lado direito), no desenho antes da rotação final
    peca += espiga((-8.0, 36.0, 20.0), (0, 1, 0), 19.0, comp=20.0) + espiga((-5.0, 24.0, 66.0), (0, 0, 1), 16.0, comp=26.0)

    # eixo, polia estampada (canal em V) e cubo com 4 furos e parafusos
    peca += cil(14, (FOCINHO[-1][0] - 2, 0, 0), (CUBO_X[0] + 1, 0, 0))
    x0, x1 = POLIA - CANAL_LARGURA / 2, POLIA + CANAL_LARGURA / 2
    aro = aro_em_v(POLIA, POLIA_R)
    aro -= cil(POLIA_R - 15, (x0 - 1, 0, 0), (x1 - 4, 0, 0))  # miolo estampado
    aro += cil(20, (x0 + 11, 0, 0), (x1 - 3, 0, 0))
    peca += aro
    for i in range(5):  # alívios da polia
        t = math.pi / 10 + 2 * math.pi * i / 5
        peca -= cil(8, (x1 - 6, 31 * math.cos(t), 31 * math.sin(t)), (x1 + 1, 31 * math.cos(t), 31 * math.sin(t)))
    peca += cil(CUBO_R, (CUBO_X[0] - 1, 0, 0), (CUBO_X[1], 0, 0))
    peca += cil(7, (CUBO_X[1] - 1, 0, 0), (CUBO_X[1] + 7, 0, 0))  # piloto do ventilador
    peca -= cil(3, (CUBO_X[1] - 2, 0, 0), (CUBO_X[1] + 8, 0, 0))
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        y, z = CUBO_PCD * math.cos(t), CUBO_PCD * math.sin(t)
        peca -= cil(3.5, (CUBO_X[0] - 2, y, z), (CUBO_X[1] + 1, y, z))

    return peca.rotate(Axis.Z, -90)


if __name__ == "__main__":
    principal("bomba_agua", construir)
