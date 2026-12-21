"""Corpo da câmara da válvula (a tampa com o bocal da mangueira superior) — catálogo 27:5.

Mesma origem da camara_termostato (x = 1508). Fundido: anel que fecha o copo (a junta 27:6 entre os dois) e o bocal inclinado
para cima e para a esquerda, de onde sai a mangueira superior do radiador (16c).
"""
from _comum import cil, principal, tubo


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "saida_radiador", "pos": [54.0, 21.0, -40.0], "dir": [0.2161, 0.4539, -0.8645], "d": 42.0, "tipo": "espiga"},
]


def construir():
    p = tubo(22, 17, (34, 0, 0), (50, 0, 0))  # anel da tampa
    p += cil(22, (50, 0, 0), (54, 0, 0))  # fundo
    p += cil(26, (33, 0, 0), (36, 0, 0))  # flange da junta
    p += cil(21, (44, 0, 0), (54, 21, -40))  # bocal da mangueira superior
    p += cil(23.5, (51, 17, -34), (53, 20, -38))  # cordão
    return p


if __name__ == "__main__":
    principal("corpo_camara_termostato", construir)
