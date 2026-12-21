"""Cápsula do avanço a vácuo — Fig. 363 item 14."""
from _auxiliares import dist_vacuo
from _comum import principal


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "vacuo", "pos": [76.0, -34.0, -42.0], "dir": [-0.5707, -0.6849, -0.4566], "d": 6.8, "tipo": "espiga"},
]


def construir():
    return dist_vacuo()


if __name__ == "__main__":
    principal("dist_vacuo", construir)
