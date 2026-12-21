"""Corpo do cilindro da roda traseira E (fig. 353 item 16): tubo com os dois alojamentos, niple e sangria."""
from _comum import principal
from _freios import cilindro_roda

VARIOS_SOLIDOS = True

# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "entrada", "pos": [0.0, 80.0, 42.0], "dir": [0, 0, 1], "d": 9.5, "tipo": "rosca"},
]


def construir():
    return cilindro_roda()


if __name__ == "__main__":
    principal("cilindro_roda_tras_e", construir, VARIOS_SOLIDOS)
