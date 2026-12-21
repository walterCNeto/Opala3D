"""Câmara da válvula termostática — catálogo 27:1 (Fig. de arrefecimento do motor).

Fundida, presa à frente do cabeçote (x = 1508, geo.pos no centro do furo de saída): flange com orelhas, copo da válvula e o
assento (anel) onde a válvula fecha. A válvula e o corpo (tampa com o bocal da mangueira) são peças à parte.
"""
from _comum import caixa, cil, espiga, principal, tubo


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "bypass", "pos": [24.0, -30.0, 10.0], "dir": [0, -1, 0], "d": 19.0, "tipo": "espiga"},
]


def construir():
    p = caixa((0, 8), (-26, 26), (-32, 32))  # flange
    p += cil(7, (0, 0, 40), (8, 0, 40)) + cil(7, (0, 0, -40), (8, 0, -40))  # orelhas dos parafusos
    p += caixa((0, 8), (-5, 5), (-40, 40))
    p += tubo(22, 17, (8, 0, 0), (36, 0, 0))  # copo
    p += tubo(17, 12, (12, 0, 0), (16, 0, 0))  # assento da válvula
    p += caixa((12, 16), (-17, 17), (-3, 3))  # travessa do assento
    p += espiga((24.0, -30.0, 10.0), (0, -1, 0), 19.0, comp=14.0)  # saída do circuito curto, para a bomba d'água
    return p


if __name__ == "__main__":
    principal("camara_termostato", construir)
