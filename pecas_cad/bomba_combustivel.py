"""Bomba de combustível mecânica (diafragma, no flanco do bloco) — catálogo "Linha do combustível", BOMBA completa.

Carcaça redonda de alumínio com a tampa de cima (câmara do diafragma, parafusos), a base chata de fixação no bloco e o balancim
(alavanca que o excêntrico do comando empurra), com a entrada (embaixo, para trás: vem do tanque) e a saída (para a direita:
segue para o filtro). Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import caixa, cil, espiga, principal, sextavado

# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "entrada", "pos": [-40.0, -20.0, 0.0], "dir": [-1, 0, 0], "d": 8.0, "tipo": "espiga"},
    {"id": "saida", "pos": [10.0, 40.0, 14.0], "dir": [0, 1, 0], "d": 8.0, "tipo": "espiga"},
]


def construir():
    # eixo da bomba em z (a base chata encosta no flanco do bloco, em z = -35; a tampa e o balancim ficam para fora/para dentro)
    p = cil(36, (0, 0, -35), (0, 0, -28))  # base de fixação
    p += cil(32, (0, 0, -30), (0, 0, 12))  # corpo
    p += cil(28, (0, 0, 11), (0, 0, 24))  # tampa da câmara do diafragma
    p += cil(20, (0, 0, 23), (0, 0, 32))  # câmara de bombeamento manual
    for k in range(6):  # parafusos da tampa
        import math
        a = math.pi / 3 * k
        p += sextavado((26 * math.cos(a), 26 * math.sin(a), 11), (0, 0, 1), 8, 4)
    p += caixa((-8, 8), (-36, -26), (-35, -8))  # balancim
    p += cil(5, (-12, -31, -20), (12, -31, -20))  # eixo do balancim
    p += espiga((-40.0, -20.0, 0.0), (-1, 0, 0), 8.0, comp=24.0)
    p += espiga((10.0, 40.0, 14.0), (0, 1, 0), 8.0, comp=24.0)
    return p


if __name__ == "__main__":
    principal("bomba_combustivel", construir)
