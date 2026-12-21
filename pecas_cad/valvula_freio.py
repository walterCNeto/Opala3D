"""Válvula equalizadora/distribuidora dos dois circuitos (forma estimada)."""
from _comum import principal
from _freios import valvula

VARIOS_SOLIDOS = True

# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "entrada_dianteiro", "pos": [-15.0, 19.0, 0.0], "dir": [0, 1, 0], "d": 9.5, "tipo": "rosca"},
    {"id": "saida_dianteiro_d", "pos": [7.0, 19.0, 0.0], "dir": [0, 1, 0], "d": 9.5, "tipo": "rosca"},
    {"id": "entrada_traseiro", "pos": [20.0, 19.0, 0.0], "dir": [0, 1, 0], "d": 9.5, "tipo": "rosca"},
    {"id": "saida_dianteiro_e", "pos": [-7.0, -19.0, 0.0], "dir": [0, -1, 0], "d": 9.5, "tipo": "rosca"},
    {"id": "saida_traseiro", "pos": [20.0, -19.0, 0.0], "dir": [0, -1, 0], "d": 9.5, "tipo": "rosca"},
]


def construir():
    return valvula()


if __name__ == "__main__":
    principal("valvula_freio", construir, VARIOS_SOLIDOS)
