"""Reservatório de expansão do arrefecimento (plástico soprado, translúcido) com a tampa e a nipple da mangueira do radiador.

Origem no centro (x = 1460, y = 830, z = 330, geo.pos). Frasco arredondado com as marcas de nível, tampa, orelhas de fixação e
a nipple lateral na frente (+x), onde chega a mangueira do 16c.
"""
from _comum import caixa, cil, filete, principal


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "extravasor", "pos": [62.0, 18.0, 2.0], "dir": [1, 0, 0], "d": 9.0, "tipo": "espiga"},
]


def construir():
    p = filete(caixa((-45, 45), (-65, 65), (-36, 36)), None, 9)
    p += cil(20, (0, 62, 0), (0, 76, 0))  # gargalo
    p += cil(26, (0, 76, 0), (0, 86, 0))  # tampa
    p += cil(4.5, (44, 18, 2), (62, 18, 2)) + cil(6, (58, 18, 2), (61, 18, 2))  # nipple (o diâmetro da mangueira de 10 mm) e cordão
    for y in (-65, -55):
        p += caixa((-20, 20), (y, y + 10), (-56, -34)) + caixa((-20, 20), (y, y + 10), (34, 56))  # orelhas
    for y in (-20, 0, 20):  # marcas de nível em relevo
        p += caixa((44, 46), (y - 1, y + 1), (-14, 14))
    return p


if __name__ == "__main__":
    principal("reservatorio_expansao", construir)
