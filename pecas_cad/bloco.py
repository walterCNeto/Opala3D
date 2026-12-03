"""Bloco do motor 250 — Fig. 325-A item 17, com as Figs. 323 e 324.

Itens do catálogo: seis camisas ocas (diâmetro de parts.json) abertas na galeria do virabrequim,
7 mancais, a galeria do comando e dos tuchos e o rebaixo das engrenagens da distribuição; 325-A:1 tampas
laterais dos tuchos, do lado direito, com os parafusos; 28 a 31 bujões (selos d'água); no lado
direito o apoio do distribuidor, o flange da bomba de combustível e o do filtro de óleo; na frente a
sede e os furos da bomba d'água; dos dois lados os suportes dos coxins (323:19 e 324:25), que
assentam na travessa; no lado esquerdo os ressaltos do alternador.

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, +z direita).
"""
import math

from build123d import Plane, Vector

from _comum import caixa, cil, filete, geo_de, prisma, principal, retangulo_chanfrado, sextavado, tubo
from _distribuicao import MODULO, RAIOS
from _motor import (DISTRIB_ASSENTO, ADMISSAO_X, CILINDROS, COMANDO_BASE, COMANDO_Y, COMANDO_Z, DIAMETRO, EIXO_TUCHO, EIXO_Y,
                    ENGRENAGEM_X, ESCAPE_X, MANCAIS, local)
from bomba_agua import FACE_BLOCO, ORELHAS

# ---------------------------------------------------------------- parâmetros (mm)
FRENTE, TRASEIRA = 360.0, -360.0
TOPO, FUNDO = 133.0, -133.0
CILINDRO_Z = (-100.0, 104.0)  # paredes da parte de cima (esquerda, direita)
SAIA_Z = 122.0
MANCAL_E, SELA_R, CAVIDADE_Z, CAVIDADE_Y = 22.0, 32.0, 102.0, -42.0
GALERIA_Z, GALERIA_Y = (-88.0, 96.0), -10.0  # parte alta da galeria, onde giram bielas e ressaltos
CAMISA_FUNDO = -62.0  # as camisas abrem na galeria e recortam o topo dos mancais
GALERIA_COMANDO, GALERIA_TUCHO = 24.0, 11.6
TAMPAS_TUCHOS = [(140.0, 214.0), (-232.0, 180.0)]  # (centro x, largura)
TAMPA_Y, TAMPA_Z = (2.0, 112.0), 116.0
TRAVESSA_Z, COXIM_Z = 185.0, 226.0
COXIM_X, COXIM_R = 180.0, 28.0

L = local("bloco")
EIXO = EIXO_Y - geo_de("bloco")["pos"][1]


def plano_z(z, s=1):
    """Plano xy em z, normal para s·z; u = x, v = ±y."""
    return Plane(origin=(0, 0, z), x_dir=(1, 0, 0), z_dir=(0, 0, s))


def corpo():
    x = (TRASEIRA + 6, FRENTE - 4)
    peca = filete(caixa(x, (-30, TOPO), CILINDRO_Z), raio=10.0)
    # saia do cárter, mais larga, com a transição inclinada e o trilho da junta
    secao = [(-SAIA_Z, FUNDO), (SAIA_Z, FUNDO), (SAIA_Z, -52), (CILINDRO_Z[1], -18), (CILINDRO_Z[0], -18),
             (-SAIA_Z, -52)]  # (z, y)
    plano = Plane(origin=(x[0], 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))  # v = -y
    peca += prisma([(z, -y) for z, y in secao], x[1] - x[0], plano)
    peca += caixa(x, (FUNDO, FUNDO + 9), (-125, 125))
    # faces da frente e de trás
    peca += caixa((FRENTE - 14, FRENTE - 4), (FUNDO, TOPO), (-104, 106))
    peca += caixa((TRASEIRA, TRASEIRA + 16), (-84, TOPO), (-125, 125))
    peca += cil(104, (TRASEIRA, EIXO, 0), (TRASEIRA + 16, EIXO, 0)) & caixa((-400, 0), (FUNDO, 200), (-125, 125))
    # nervuras das camisas, dos dois lados, e a galeria de óleo
    for i in range(7):
        xn = max(-332.0, min(332.0, 111.76 * (3 - i)))
        peca += cil(7, (xn, -24, CILINDRO_Z[0] + 2), (xn, TOPO - 14, CILINDRO_Z[0] + 2))
    peca += cil(9, (x[0] + 4, -24, CILINDRO_Z[0]), (x[1] - 4, -24, CILINDRO_Z[0]))
    # selos d'água (itens 28 a 31)
    for xs in (-168, -56, 56, 168):
        peca += tubo(19, 14, (xs, 62, CILINDRO_Z[0] + 2), (xs, 62, CILINDRO_Z[0] - 4))
    return peca


def lado_direito():
    """Tampas dos tuchos, apoio do distribuidor, bomba de combustível e filtro de óleo."""
    peca = None
    for cx, larg in TAMPAS_TUCHOS:
        meia_y, cy = (TAMPA_Y[1] - TAMPA_Y[0]) / 2, sum(TAMPA_Y) / 2
        base = prisma(retangulo_chanfrado(larg / 2, meia_y, 14, cx, cy), TAMPA_Z - CILINDRO_Z[1] + 6,
                      plano_z(CILINDRO_Z[1] - 6))
        base += prisma(retangulo_chanfrado(larg / 2 - 12, meia_y - 12, 10, cx, cy), 5, plano_z(TAMPA_Z - 1))
        for dx in (-larg / 4, larg / 4):  # parafusos com arruela larga
            base += cil(11, (cx + dx, cy, TAMPA_Z + 3), (cx + dx, cy, TAMPA_Z + 6))
            base += sextavado((cx + dx, cy, TAMPA_Z + 5.5), (0, 0, 1), 13, 7)
        peca = base if peca is None else peca + base
    # distribuidor: torre sob a peça, com o furo da árvore
    d = geo_de("distribuidor")
    dx, dy, dz = L(d["pos"][0], d["pos"][1] - DISTRIB_ASSENTO, d["pos"][2])
    torre = cil(30, (dx, dy - 46, dz), (dx, dy, dz)) + cil(37, (dx, dy - 9, dz), (dx, dy, dz))
    torre += caixa((dx - 24, dx + 24), (dy - 56, dy - 16), (CILINDRO_Z[1] - 6, dz))
    torre -= cil(14, (dx, dy - 40, dz), (dx, dy + 1, dz))
    peca += torre
    # bomba de combustível: flange oval com dois furos
    b = geo_de("bomba_combustivel")
    bx, by, bz = L(b["pos"][0], b["pos"][1], b["pos"][2] - b["dim"][2] / 2)
    oval = [(-46, -10), (-30, -26), (30, -26), (46, -10), (46, 10), (30, 26), (-30, 26), (-46, 10)]
    flange = cil(30, (bx, by, 108), (bx, by, bz - 6))
    flange += prisma([(bx + u, by + v) for u, v in oval], 8, plano_z(bz - 8))
    flange -= cil(17, (bx, by, bz - 30), (bx, by, bz + 1))
    for u in (-34, 34):
        flange -= cil(5, (bx + u, by, bz - 12), (bx + u, by, bz + 1))
    peca += flange
    # filtro de óleo: ressalto no eixo do filtro
    f = geo_de("filtro_oleo")
    a = math.radians(f["rot"][0])
    eixo = Vector(0, math.cos(a), math.sin(a))
    base = Vector(*L(*f["pos"])) - eixo * (f["h"] / 2)
    peca += cil(38, tuple(base - eixo * 58), tuple(base))
    return peca


def coxim(s):
    """Suporte (323:19 / 324:25): braço aparafusado no bloco e o coxim assentado na travessa."""
    # topo da travessa em |z| = COXIM_Z (perfil do gerar_pecas: de (185, 214) a (300, 360))
    inc = (360.0 - 214.0) / (300.0 - TRAVESSA_Z)
    pe = Vector(*L(COXIM_X + geo_de("bloco")["pos"][0], 214.0 + inc * (COXIM_Z - TRAVESSA_Z), s * COXIM_Z))
    n = Vector(0, 1, -s * inc).normalized()
    pe -= n * 0.6  # assentado: contato com a travessa
    peca = cil(COXIM_R, tuple(pe), tuple(pe + n * 7)) + cil(COXIM_R - 6, tuple(pe + n * 6), tuple(pe + n * 26))
    peca += cil(COXIM_R, tuple(pe + n * 25), tuple(pe + n * 33))
    topo = pe + n * 30
    plano = Plane(origin=(COXIM_X - 30, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))  # v = -y
    braco = [(s * 112, -40), (s * topo.Z * s, topo.Y + 8), (s * topo.Z * s, topo.Y - 8), (s * 112, -100)]
    peca += prisma([(z, -y) for z, y in braco], 14, plano)
    peca += prisma([(z, -y) for z, y in braco], 14, plano.offset(46))
    peca += caixa((COXIM_X - 38, COXIM_X + 38), (-108, -32), sorted((s * 108, s * 127)))
    peca += cil(COXIM_R - 3, tuple(topo - n * 3), tuple(topo + n * 6))
    for dx, y in ((-26, -46), (26, -46), (-26, -94), (26, -94)):
        peca += sextavado((COXIM_X + dx, y, s * 126.5), (0, 0, s), 15, 8)
    return peca


def alternador():
    """Ressaltos do suporte e do braço do alternador, no lado esquerdo."""
    g = geo_de("alternador")["pos"]
    peca = None
    for y, x0, x1, meia in ((g[1] - 45, g[0] - 40, g[0] + 15, 40), (g[1] + 64, g[0] - 5, g[0] + 15, 14)):
        a, b = L(x0, y - meia, -123.0), L(x1, y + meia, -92.0)
        bloco = caixa((a[0], b[0]), (a[1], b[1]), (a[2], b[2]))
        peca = bloco if peca is None else peca + bloco
    return peca


def trem_de_valvulas(peca):
    """Galeria do comando, alojamentos inclinados dos tuchos e varetas e rebaixo das engrenagens."""
    cy, cz = EIXO + COMANDO_Y, COMANDO_Z
    peca -= cil(GALERIA_COMANDO, (TRASEIRA + 12, cy, cz), (FRENTE + 1, cy, cz))
    for x in ADMISSAO_X + ESCAPE_X:
        def p(d):
            return x, cy + EIXO_TUCHO[0] * d, cz + EIXO_TUCHO[1] * d

        peca -= cil(GALERIA_TUCHO, p(COMANDO_BASE - 4), p((TOPO + 2 - cy) / EIXO_TUCHO[0]))
    for raio, y, z in ((RAIOS[0], EIXO, 0.0), (RAIOS[1], cy, cz)):
        peca -= cil(raio + 0.8 * MODULO + 1.5, (ENGRENAGEM_X[0] - 0.5, y, z), (ENGRENAGEM_X[1] + 1, y, z))
    return peca


def construir():
    peca = corpo() + lado_direito() + coxim(1) + coxim(-1) + alternador()
    # sede e furos da bomba d'água, nos pontos das orelhas dela
    bomba = geo_de("bomba_agua")["pos"]
    cx, cy, _ = L(bomba[0] + FACE_BLOCO, bomba[1], 0)
    peca += cil(54, (cx - 8, cy, 0), (FRENTE, cy, 0)) & caixa((300, 370), (-200, TOPO), (-125, 125))
    for y, z in ORELHAS:
        peca += cil(11, (FRENTE - 14, cy + y, z), (FRENTE, cy + y, z)) & caixa((300, 370), (-200, TOPO), (-125, 125))
    for y, z in ORELHAS:
        peca -= cil(4.5, (FRENTE - 18, cy + y, z), (FRENTE + 1, cy + y, z))
    peca -= cil(30, (FRENTE - 30, cy, 0), (FRENTE + 1, cy, 0))
    # chapa atrás da engrenagem do comando
    cy = EIXO + COMANDO_Y
    peca += cil(RAIOS[1] + 6, (ENGRENAGEM_X[0] - 11, cy, COMANDO_Z), (ENGRENAGEM_X[0] - 0.5, cy, COMANDO_Z))
    # camisas dos seis cilindros
    for x in CILINDROS:
        peca -= cil(DIAMETRO / 2, (x, CAMISA_FUNDO, 0), (x, TOPO + 1, 0))
        peca -= cil(DIAMETRO / 2 + 1.5, (x, TOPO - 2, 0), (x, TOPO + 1, 0))
    # furos dos parafusos do cabeçote
    for x in MANCAIS:
        for z in (-76, 76):
            peca -= cil(6, (x, TOPO - 30, z), (x, TOPO + 1, z))
    # cárter: um vão entre cada par de mancais e a sela do virabrequim, de ponta a ponta
    for a, b in zip(MANCAIS, MANCAIS[1:]):
        peca -= caixa((b + MANCAL_E / 2, a - MANCAL_E / 2), (FUNDO - 1, CAVIDADE_Y), (-CAVIDADE_Z, CAVIDADE_Z))
        peca -= caixa((b + MANCAL_E / 2, a - MANCAL_E / 2), (CAVIDADE_Y - 1, GALERIA_Y), GALERIA_Z)
    peca -= cil(SELA_R, (TRASEIRA - 1, EIXO, 0), (FRENTE + 1, EIXO, 0))
    return trem_de_valvulas(peca)


if __name__ == "__main__":
    principal("bloco", construir)
