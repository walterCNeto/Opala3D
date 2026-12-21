"""Bomba da direção hidráulica (N40), de palhetas — catálogo 235:1 (bomba s/ polia) e 232:1.

Eixo na direção x, à esquerda do motor (z = -355); a origem é o ponto do eixo em x = 1542 (geo.pos; o canal da polia, x = 32, cai no plano x = 1574 da correia). Carcaça fundida com o
assento do reservatório em cima, a boca de pressão na frente-embaixo (de onde sai a mangueira do 16c para a caixa) e o bocal de
sucção atrás. A polia é peça à parte (polia_bomba_direcao). Desenhada no referencial do carro, centrada em geo.pos.
"""
from _comum import caixa, cil, principal


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "pressao", "pos": [22.0, -38.0, -66.0], "dir": [0, 0, -1], "d": 14.0, "tipo": "espiga"},
    {"id": "succao", "pos": [-62.0, 0.0, 10.0], "dir": [-1, 0, 0], "d": 18.0, "tipo": "espiga"},
]


def construir():
    p = cil(44, (-45, 0, 0), (8, 0, 0))  # carcaça
    p += cil(34, (8, 0, 0), (22, 0, 0))  # tampa da frente, com o mancal
    p += cil(38, (-52, 0, 0), (-45, 0, 0))  # tampa de trás
    p += cil(26, (0, 36, 0), (0, 50, 0))  # assento do reservatório
    p += caixa((8, 22), (-40, -20), (-36, -14))  # ligação para a boca de pressão
    p += caixa((12, 30), (-46, -28), (-52, -32))  # bloco da boca de pressão
    p += cil(7, (22, -38, -43), (22, -38, -66))  # boca de pressão (mangueira de 14 mm)
    p += cil(8.5, (22, -38, -62), (22, -38, -65))  # cordão
    p += cil(9, (-52, 0, 10), (-62, 0, 10))  # bocal de sucção (mangueira de 18 mm)
    p += cil(6, (20, 0, 0), (46, 0, 0))  # ponta do eixo, onde entra a polia
    p += caixa((-40, -5), (14, 44), (30, 58))  # pé de fixação, no flanco de cima (o suporte passa por cima do alternador)
    return p


if __name__ == "__main__":
    principal("bomba_direcao_hidraulica", construir)
