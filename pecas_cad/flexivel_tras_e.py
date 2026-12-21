"""Flexível do freio traseiro E (fig. 353 item 14; traçado estimado)."""
from _comum import espiga, principal
from _freios import flexivel

VARIOS_SOLIDOS = True

# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "tubo", "pos": [-0.07, 1.396, 1.431], "dir": [-0.0349, 0.6979, 0.7153], "d": 11.0, "tipo": "rosca"},
    {"id": "mangueira", "pos": [0.349, -6.979, -7.153], "dir": [0.0349, -0.6979, -0.7153], "d": 11.0, "tipo": "espiga"},
    {"id": "cruzado", "pos": [0.0, 1.0, 20.0], "dir": [0, 0, 1], "d": 9.5, "tipo": "rosca"},
]


def construir():
    # derivação do tubo que atravessa o eixo, para o flexível do outro lado
    return flexivel("flexivel_tras_e") + espiga((0.0, 1.0, 20.0), (0, 0, 1), 9.5, comp=16.0, cordao=False)


if __name__ == "__main__":
    principal("flexivel_tras_e", construir, VARIOS_SOLIDOS)
