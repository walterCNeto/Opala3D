"""Carburador de corpo duplo progressivo: câmara de carburação com os dois dutos, a cuba e a flange."""
from _auxiliares import carb_corpo
from _comum import espiga, principal


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "entrada_combustivel", "pos": [85.0, 8.0, 31.0], "dir": [0.0877, -0.9649, 0.2632], "d": 8.0, "tipo": "espiga", "malha": "carb_tampa"},
    {"id": "retorno", "pos": [47.0, 3.0, -36.0], "dir": [0, 0, -1], "d": 6.0, "tipo": "espiga"},
    {"id": "vacuo_avanco", "pos": [-46.0, 0.0, 16.0], "dir": [-1, 0, 0], "d": 6.0, "tipo": "espiga"},
    {"id": "vacuo_marcha_lenta", "pos": [10.0, 5.0, -30.0], "dir": [0, 0, -1], "d": 5.0, "tipo": "espiga"},
]


def construir():
    # o bocal da entrada de combustível é o cotovelo da carb_tampa; aqui, o retorno (na cuba) e as duas tomadas de vácuo
    return (carb_corpo() + espiga((47.0, 3.0, -36.0), (0, 0, -1), 6.0, comp=15.0, cordao=False)
            + espiga((-46.0, 0.0, 16.0), (-1, 0, 0), 6.0, comp=14.0, cordao=False)
            + espiga((10.0, 5.0, -30.0), (0, 0, -1), 5.0, comp=14.0, cordao=False))


if __name__ == "__main__":
    principal("carburador", construir)
