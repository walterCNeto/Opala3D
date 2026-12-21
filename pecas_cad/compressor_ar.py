"""Compressor do ar-condicionado (corpo fundido) — catálogo 346:1 (compressor c/ embreagem).

Eixo na direção x (frente do carro), à direita do motor; a origem é o ponto do eixo em x = 1560 (geo.pos), de modo que o canal da polia (x = 14) cai no plano x = 1574 da correia do A/C.
O corpo é um cilindro com aletas, a cabeça com o coletor lateral (+z: as duas bocas das linhas do 16c: descarga em cima
e sucção embaixo) e as duas orelhas de fixação para o suporte. A polia e o prato da embreagem são peças à parte
(polia_compressor_ar, embreagem_compressor_ar): a bobina fixa, aqui, fica entre o corpo e a polia.
Desenhada já no referencial do carro, centrada em geo.pos.
"""
from _comum import caixa, cil, principal, tubo


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "descarga", "pos": [-9.0, 60.0, 70.0], "dir": [0, 0, 1], "d": 18.0, "tipo": "espiga"},
    {"id": "succao", "pos": [-14.0, -20.0, 73.0], "dir": [0, 0, 1], "d": 22.0, "tipo": "espiga"},
]


def construir():
    p = cil(52, (-36, 0, 0), (-10, 0, 0))  # carcaça dos cilindros
    p += cil(50, (-10, 0, 0), (0, 0, 0))  # cabeçote
    for x in (-32, -24, -16):  # aletas de fundição
        p += cil(54, (x - 1.5, 0, 0), (x + 1.5, 0, 0))
    p += caixa((-34, 2), (-34, 72), (40, 62))  # coletor das bocas, no lado +z
    p += cil(9, (-9, 60, 55), (-9, 60, 70))  # boca de descarga (alta)
    p += cil(11, (-14, -20, 55), (-14, -20, 72))  # boca de sucção (baixa)
    p += cil(13, (-14, -20, 70), (-14, -20, 73))  # cordão da mangueira
    for y in (-42, 42):  # orelhas de fixação (lado do motor, -z)
        p += caixa((-36, -26), (y - 10, y + 10), (-76, -28))
    p += tubo(38, 22, (0, 0, 0), (5, 0, 0))  # bobina da embreagem magnética (fixa)
    p += cil(8, (-30, 48, 0), (-30, 58, 0))  # bujão de carga
    return p


if __name__ == "__main__":
    principal("compressor_ar", construir)
