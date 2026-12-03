"""Radiador — Fig. 335 item 11.

Colmeia com as aletas (sulcos horizontais) e os tubos (sulcos verticais, mais rasos) nas duas faces,
caixas de água superior e inferior, laterais com as orelhas de fixação, tampa e os bocais das
mangueiras na face voltada para o motor.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import caixa, cil, filete, principal, sextavado
from _radiador import BOCAL_INF, BOCAL_SUP, BOCAL_X

# ---------------------------------------------------------------- parâmetros (mm)
ALTURA, LARGURA = 450.0, 650.0
CAIXA_Y = (172.0, 214.0)  # caixa superior; a inferior é simétrica
COLMEIA_X, COLMEIA_Z = 17.0, 300.0
ALETA_PASSO, ALETA_SULCO, ALETA_FUNDO = 9.0, 3.4, 7.0
TUBO_PASSO, TUBO_SULCO, TUBO_FUNDO = 13.0, 2.0, 3.0
TAMPA_Z = -150.0


def construir():
    y0 = CAIXA_Y[0]
    sulcos = []
    n = int(2 * y0 // ALETA_PASSO)
    for i in range(n):
        y = -y0 + (i + 0.5) * 2 * y0 / n
        for s in (-1, 1):
            sulcos.append(caixa(sorted((s * (COLMEIA_X - ALETA_FUNDO), s * (COLMEIA_X + 1))),
                                (y - ALETA_SULCO / 2, y + ALETA_SULCO / 2), (-COLMEIA_Z + 6, COLMEIA_Z - 6)))
    m = int(2 * (COLMEIA_Z - 8) // TUBO_PASSO)
    for i in range(m):
        z = -COLMEIA_Z + 8 + (i + 0.5) * 2 * (COLMEIA_Z - 8) / m
        for s in (-1, 1):
            sulcos.append(caixa(sorted((s * (COLMEIA_X - TUBO_FUNDO), s * (COLMEIA_X + 1))),
                                (-y0 + 3, y0 - 3), (z - TUBO_SULCO / 2, z + TUBO_SULCO / 2)))
    peca = caixa((-COLMEIA_X, COLMEIA_X), (-y0 - 1, y0 + 1), (-COLMEIA_Z, COLMEIA_Z)).cut(*sulcos)
    # caixas de água
    for s in (-1, 1):
        tanque = caixa((-28, 28), sorted((s * CAIXA_Y[0], s * CAIXA_Y[1])), (-COLMEIA_Z - 4, COLMEIA_Z + 4))
        peca += filete(tanque.solids()[0], raio=10.0)
    # laterais e orelhas de fixação com furo
    for s in (-1, 1):
        peca += caixa((-20, 20), (-y0 - 8, y0 + 8), sorted((s * (COLMEIA_Z - 2), s * (COLMEIA_Z + 8))))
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
    # bujão de dreno
    peca += sextavado((0, -CAIXA_Y[1] + 1, 260), (0, -1, 0), 14, 12)
    return peca


if __name__ == "__main__":
    principal("radiador", construir)
