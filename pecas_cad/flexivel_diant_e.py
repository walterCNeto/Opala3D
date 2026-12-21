"""Flexível do freio dianteiro E (traçado estimado)."""
from _comum import principal
from _freios import flexivel

VARIOS_SOLIDOS = True

# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "tubo", "pos": [0.306, 1.793, 0.831], "dir": [0.1531, 0.8966, 0.4155], "d": 11.0, "tipo": "rosca"},
    {"id": "mangueira", "pos": [-1.531, -8.966, -4.155], "dir": [-0.1531, -0.8966, -0.4155], "d": 11.0, "tipo": "espiga"},
]


def construir():
    return flexivel("flexivel_diant_e")


if __name__ == "__main__":
    principal("flexivel_diant_e", construir, VARIOS_SOLIDOS)
