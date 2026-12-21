"""Cabeçote — Fig. 325-B item 19.

Itens do catálogo: câmaras de combustão, guias das válvulas, passagens das varetas (17) e
alojamentos das velas; 14 prisioneiros, 24 apoios e 22 porcas dos balancins; 20 parafusos de
fixação ao bloco; face esquerda com as 6 saídas de escape e as 3 entradas de admissão, aos pares.
Válvulas, molas, balancins, varetas e velas são peças próprias.

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, +z direita).
"""
from build123d import Vector

from _comum import caixa, cil, cone, espiga, filete, geo_de, principal, sextavado
from _motor import (ADMISSAO_X, CAMARA, CILINDROS, COMANDO_Y, COMANDO_Z, DIAMETRO, DUTO_Y, DUTOS_ADM, EIXO_TUCHO,
                    EIXO_Y, ESCAPE_X, FACE_COLETORES, MANCAIS, MOLA_BASE, PIVO_Z, TOPO_VALVULA, VELA_FORA_P,
                    VELA_PONTA_P)

# ---------------------------------------------------------------- parâmetros (mm)
MEIO_X, BASE, TOPO = 350.0, -45.0, 45.0
FACE_E, FACE_D = FACE_COLETORES, 92.0
POCO_Y = 24.0  # fundo do vão dos balancins
POCO_X, POCO_Z = 334.0, (-62.0, 58.0)
POS_Y = geo_de("cabecote")["pos"][1]
PORTA_Y = DUTO_Y - POS_Y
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


def balancins(peca):
    """Assentos das molas, prisioneiros (14), apoios (24) e porcas (22) dos balancins."""
    topo = TOPO_VALVULA - POS_Y
    for x in ESCAPE_X + ADMISSAO_X:
        peca += cil(15, (x, POCO_Y - 1, 0), (x, MOLA_BASE - POS_Y, 0))
        peca += cil(4, (x, POCO_Y - 1, PIVO_Z), (x, topo + 15, PIVO_Z))
        peca += cone(8.5, 6, (x, topo + 8.2, PIVO_Z), (x, topo + 11, PIVO_Z))
        peca += sextavado((x, topo + 10.5, PIVO_Z), (0, 1, 0), 13, 4)
    return peca


def furos(peca):
    """Guias das válvulas, passagens das varetas e alojamentos das velas."""
    topo = TOPO_VALVULA - POS_Y
    y0 = EIXO_Y + COMANDO_Y - POS_Y

    def vareta(x, y):
        return x, y, COMANDO_Z + EIXO_TUCHO[1] * (y - y0) / EIXO_TUCHO[0]

    for x in ESCAPE_X + ADMISSAO_X:
        peca -= cil(4.6, (x, BASE - 1, 0), (x, topo, 0))
        peca -= cil(7.5, vareta(x, BASE - 2), vareta(x, POCO_Y + 4))
    ponta = Vector(0, VELA_PONTA_P[0] - POS_Y, VELA_PONTA_P[1])
    eixo = (Vector(0, VELA_FORA_P[0] - POS_Y, VELA_FORA_P[1]) - ponta).normalized()
    for x in CILINDROS:
        base = ponta + Vector(x, 0, 0)
        peca -= cil(7.2, tuple(base), tuple(base + eixo * 52))
        peca -= cil(13, tuple(base + eixo * 52), tuple(base + eixo * 92))
    return peca


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "saida_aquecedor", "pos": [-362.0, 6.0, 75.0], "dir": [-1, 0, 0], "d": 16.0, "tipo": "espiga"},
]


def construir():
    peca = corpo()
    peca -= caixa((-POCO_X, POCO_X), (POCO_Y, TOPO + 1), POCO_Z)
    peca = balancins(peca)
    # item 20: parafusos do cabeçote
    for x in MANCAIS:
        for z, y in ((-80, TOPO), (74, TOPO)):
            peca += cil(11, (x, y - 2, z), (x, y + 2, z)) + sextavado((x, y + 1.5, z), (0, 1, 0), 15, 8)
    # câmaras de combustão
    for x in CILINDROS:
        peca -= cil(DIAMETRO / 2, (x, BASE - 1, 0), (x, BASE + CAMARA, 0))
    # dutos
    for x, larg in [(x, DUTO_ESC) for x in ESCAPE_X] + [(x, DUTO_ADM) for x in DUTOS_ADM]:
        vao = caixa((x - larg / 2, x + larg / 2), (PORTA_Y - DUTO_ALT / 2, PORTA_Y + DUTO_ALT / 2),
                    (FACE_E - 1, FACE_E + 36))
        peca -= filete(vao, [e for e in vao.edges() if abs(e.tangent_at().Z) > 0.9], 8.0)
    peca += espiga((-362.0, 6.0, 75.0), (-1, 0, 0), 16.0, comp=28.0)  # saída da água para o aquecedor, na traseira
    return furos(peca)


if __name__ == "__main__":
    principal("cabecote", construir)
