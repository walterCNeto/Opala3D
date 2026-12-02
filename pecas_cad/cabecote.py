"""Cabeçote — Fig. 325-B item 19.

Itens do catálogo: 16 e 18 as 12 válvulas (cabeças nas câmaras, com os diâmetros de parts.json),
com 23 (molas), 27 (pratos), 21 (balancins), 22 (porcas) e 14 (prisioneiros); 20 parafusos de
fixação ao bloco; face esquerda com as 6 saídas de escape e as 3 entradas de admissão, aos pares;
face direita com as 6 velas (324:3 e 325-B:1).

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, +z direita).
"""
from build123d import Vector

from _comum import caixa, cil, cone, filete, geo_de, principal, sextavado
from _motor import (ADMISSAO_X, CILINDROS, DIAMETRO, DUTO_Y, DUTOS_ADM, ESCAPE_X, FACE_COLETORES, MANCAIS,
                    VALVULA_ADM, VALVULA_ESC)

# ---------------------------------------------------------------- parâmetros (mm)
MEIO_X, BASE, TOPO = 350.0, -45.0, 45.0
FACE_E, FACE_D = FACE_COLETORES, 92.0
POCO_Y = 24.0  # fundo do vão dos balancins
POCO_X, POCO_Z = 334.0, (-62.0, 58.0)
CAMARA = 7.0
VELA_Y, VELA_PONTA = -12.0, 125.0
PORTA_Y = DUTO_Y - geo_de("cabecote")["pos"][1]
DUTO_ESC, DUTO_ADM, DUTO_ALT = 36.0, 58.0, 30.0


def corpo():
    peca = filete(caixa((-MEIO_X, MEIO_X), (BASE, TOPO), (-104, FACE_D)), raio=7.0)
    peca += caixa((-MEIO_X, MEIO_X), (BASE, BASE + 12), (-108, FACE_D + 6))  # mesa da junta
    # face dos coletores: um ressalto em volta de cada duto
    for x, larg in [(x, DUTO_ESC) for x in ESCAPE_X] + [(x, DUTO_ADM) for x in DUTOS_ADM]:
        peca += filete(caixa((x - larg / 2 - 7, x + larg / 2 + 7), (PORTA_Y - 23, PORTA_Y + 23),
                             (FACE_E, -100)), raio=4.0)
    # saída d'água na frente
    peca += cil(19, (MEIO_X - 20, 4, -45), (MEIO_X + 8, 4, -45))
    peca -= cil(12, (MEIO_X - 6, 4, -45), (MEIO_X + 9, 4, -45))
    return peca


def velas(peca):
    for x in CILINDROS:
        peca += cil(17, (x, VELA_Y, FACE_D - 4), (x, VELA_Y, FACE_D + 3))
        peca += sextavado((x, VELA_Y, FACE_D + 2), (0, 0, 1), 20, 8)
        peca += cone(8, 6, (x, VELA_Y, FACE_D + 9), (x, VELA_Y, VELA_PONTA - 6))
        for z in (FACE_D + 14, FACE_D + 19):  # frisos do isolador
            peca += cil(9, (x, VELA_Y, z), (x, VELA_Y, z + 2.5))
        peca += cil(4, (x, VELA_Y, VELA_PONTA - 7), (x, VELA_Y, VELA_PONTA))
    return peca


def comando(peca):
    """Molas, pratos, balancins e prisioneiros das 12 válvulas, no vão sob a tampa."""
    for x in ESCAPE_X + ADMISSAO_X:
        z = -26.0
        peca += cil(15, (x, POCO_Y - 1, z), (x, POCO_Y + 3, z))
        for k in range(4):  # item 23: espiras
            y = POCO_Y + 2 + k * 5.5
            peca += cil(12.5, (x, y, z), (x, y + 3.5, z))
        peca += cil(7.5, (x, POCO_Y, z), (x, POCO_Y + 24, z))
        peca += cil(13.5, (x, POCO_Y + 23, z), (x, POCO_Y + 26, z))  # item 27
        peca += cil(4, (x, POCO_Y + 25, z), (x, POCO_Y + 31, z))
        # item 21: balancim, do topo da válvula à vareta, sobre o prisioneiro
        peca += caixa((x - 7, x + 7), (POCO_Y + 30, POCO_Y + 37), (z - 4, 36))
        peca += cil(5, (x, POCO_Y - 1, 6), (x, POCO_Y + 44, 6))
        peca += sextavado((x, POCO_Y + 36.5, 6), (0, 1, 0), 13, 6)
        peca += cil(4, (x, POCO_Y - 1, 32), (x, POCO_Y + 33, 32))  # item 17: vareta
    return peca


def construir():
    peca = velas(corpo())
    peca -= caixa((-POCO_X, POCO_X), (POCO_Y, TOPO + 1), POCO_Z)
    peca = comando(peca)
    # item 20: parafusos do cabeçote
    for x in MANCAIS:
        for z, y in ((-80, TOPO), (74, TOPO)):
            peca += cil(11, (x, y - 2, z), (x, y + 2, z)) + sextavado((x, y + 1.5, z), (0, 1, 0), 15, 8)
    # câmaras de combustão com as cabeças das válvulas
    for x in CILINDROS:
        peca -= cil(DIAMETRO / 2, (x, BASE - 1, 0), (x, BASE + CAMARA, 0))
    for xs, d in ((ESCAPE_X, VALVULA_ESC), (ADMISSAO_X, VALVULA_ADM)):
        for x in xs:
            peca += cil(d / 2, (x, BASE + 2.5, 0), (x, BASE + CAMARA + 0.5, 0))
            peca += cil(5, (x, BASE + 1.5, 0), (x, BASE + 3, 0))
    # dutos
    for x, larg in [(x, DUTO_ESC) for x in ESCAPE_X] + [(x, DUTO_ADM) for x in DUTOS_ADM]:
        vao = caixa((x - larg / 2, x + larg / 2), (PORTA_Y - DUTO_ALT / 2, PORTA_Y + DUTO_ALT / 2),
                    (FACE_E - 1, FACE_E + 36))
        peca -= filete(vao, [e for e in vao.edges() if abs(e.tangent_at().Z) > 0.9], 8.0)
    return peca


if __name__ == "__main__":
    principal("cabecote", construir)
