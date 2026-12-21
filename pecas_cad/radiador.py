"""Radiador — Fig. 335 item 11.

Colmeia com as aletas (sulcos horizontais) nas duas faces,
caixas de água superior e inferior, laterais com as orelhas de fixação, tampa e os bocais das
mangueiras na face voltada para o motor.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import caixa, cil, filete, perfil, principal, sextavado
from _comum import espiga
from _radiador import BOCAL_INF, BOCAL_SUP, BOCAL_X

# ---------------------------------------------------------------- parâmetros (mm)
ALTURA, LARGURA = 450.0, 650.0
CAIXA_Y = (172.0, 214.0)  # caixa superior; a inferior é simétrica
COLMEIA_X, COLMEIA_Z = 17.0, 300.0
ALETA_PASSO, ALETA_SULCO, ALETA_FUNDO = 9.0, 3.4, 7.0
TAMPA_Z = -150.0


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "superior", "pos": [-50.0, 192.0, -210.0], "dir": [-1, 0, 0], "d": 34.0, "tipo": "espiga"},
    {"id": "inferior", "pos": [-50.0, -192.0, 220.0], "dir": [-1, 0, 0], "d": 40.0, "tipo": "espiga"},
    {"id": "extravasor", "pos": [0.0, 218.0, -190.0], "dir": [0, 0, -1], "d": 9.0, "tipo": "espiga"},
]


def construir():
    # colmeia: um único prisma de perfil dentado (as aletas), sem booleanas sulco a sulco
    y0 = CAIXA_Y[0]
    n = int(2 * y0 // ALETA_PASSO)
    fundo = COLMEIA_X - ALETA_FUNDO
    frente = [(COLMEIA_X, -y0 - 1)]
    for i in range(n):
        y = -y0 + (i + 0.5) * 2 * y0 / n
        a, b = y - ALETA_SULCO / 2, y + ALETA_SULCO / 2
        frente += [(COLMEIA_X, a), (fundo, a), (fundo, b), (COLMEIA_X, b)]
    frente.append((COLMEIA_X, y0 + 1))
    peca = perfil(frente + [(-x, y) for x, y in reversed(frente)], -COLMEIA_Z + 6, 2 * COLMEIA_Z - 12)
    # caixas de água
    for s in (-1, 1):
        tanque = caixa((-28, 28), sorted((s * CAIXA_Y[0], s * CAIXA_Y[1])), (-COLMEIA_Z - 4, COLMEIA_Z + 4))
        peca += filete(tanque.solids()[0], raio=10.0)
    # laterais e orelhas de fixação com furo
    for s in (-1, 1):
        peca += caixa((-20, 20), (-y0 - 8, y0 + 8), sorted((s * (COLMEIA_Z - 8), s * (COLMEIA_Z + 8))))
        for y in (-120, 120):
            orelha = caixa((-5, 5), (y - 22, y + 22), sorted((s * (COLMEIA_Z + 6), s * LARGURA / 2)))
            orelha -= cil(5, (-6, y, s * (LARGURA / 2 - 9)), (6, y, s * (LARGURA / 2 - 9)))
            peca += orelha
    # gargalo e tampa
    topo = ALTURA / 2
    peca += cil(19, (0, CAIXA_Y[1] - 2, TAMPA_Z), (0, topo - 6, TAMPA_Z))
    peca += cil(26, (0, topo - 7, TAMPA_Z), (0, topo - 2, TAMPA_Z)) + cil(15, (0, topo - 3, TAMPA_Z), (0, topo, TAMPA_Z))
    peca += caixa((-6, 6), (topo - 7, topo - 3), (TAMPA_Z - 33, TAMPA_Z + 33))
    # bocais das mangueiras, com o cordão, furados até dentro da caixa
    for y, z, r in (BOCAL_SUP, BOCAL_INF):
        peca += cil(r, (-20, y, z), (BOCAL_X, y, z)) + cil(r + 2, (BOCAL_X + 3, y, z), (BOCAL_X + 7, y, z))
        peca -= cil(r - 4, (BOCAL_X - 1, y, z), (-10, y, z))
    # extravasor: a espiga da mangueira do reservatório de expansão, no gargalo, para o lado esquerdo
    peca += espiga((0.0, 218.0, -190.0), (0, 0, -1), 9.0, comp=30.0)
    # bujão de dreno
    peca += sextavado((0, -CAIXA_Y[1] + 1, 260), (0, -1, 0), 14, 12)
    return peca


if __name__ == "__main__":
    principal("radiador", construir)
