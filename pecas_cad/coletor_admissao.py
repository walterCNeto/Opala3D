"""Coletor de admissão — Fig. 333 item 11.

Itens do catálogo: as 3 entradas no cabeçote (aos pares de cilindros), com as flanges; o tubo que
as liga e a caixa central; a base do carburador, com a passagem central e os furos dos dois
prisioneiros (12; as porcas, 13, vão na peça carburador). Assenta no apoio do coletor de escape (15).

Referencial local = o do carro, centrado em geo.pos; fica por cima do coletor_escape, do mesmo lado.
"""
import json
from pathlib import Path

from _comum import caixa, cil, esfera, espiga, filete, geo_de, principal
from _motor import CARB_Z, DUTO_Y, DUTOS_ADM, FACE_COLETORES, PRISIONEIRO, local

# ---------------------------------------------------------------- parâmetros (mm)
L = local("coletor_admissao")
X0 = geo_de("cabecote")["pos"][0]
_C = geo_de("carburador")
BASE_Y = _C["pos"][1] - _C["dim"][1] / 2  # topo: onde o carburador assenta
FLANGE_E = 9.0
_CARB = json.loads((Path(__file__).resolve().parent.parent / "data" / "auxiliares.json").read_text(encoding="utf-8-sig"))["carburador"]
X_ESTAGIO, RAIO_DUTO = _CARB["x_estagio"], _CARB["raio_duto"]
RAMAL_R, DUTO_R = 20.0, 13.0
TUBO_Y, TUBO_Z, TUBO_R = 673.0, -178.0, 20.0


def bloco(x, y, z):
    a, b = L(x[0], y[0], z[0]), L(x[1], y[1], z[1])
    return caixa((a[0], b[0]), (a[1], b[1]), (a[2], b[2]))


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "vacuo_servo", "pos": [25.0, -6.4, -65.0], "dir": [0, 0, -1], "d": 10.0, "tipo": "espiga"},
    {"id": "vacuo_marcha_lenta", "pos": [-25.0, -6.4, -65.0], "dir": [0, 0, -1], "d": 5.0, "tipo": "espiga"},
]


def construir():
    xs = [X0 + x for x in DUTOS_ADM]
    peca = None
    for x in xs:
        trecho = bloco((x - 44, x + 44), (DUTO_Y - 17, DUTO_Y + 17), (FACE_COLETORES - FLANGE_E, FACE_COLETORES))
        a, b = L(x, DUTO_Y, FACE_COLETORES - 3), L(x, TUBO_Y, TUBO_Z)
        trecho += cil(RAMAL_R, a, b) + esfera(RAMAL_R, b)
        peca = trecho if peca is None else peca + trecho
    # tubo longitudinal
    peca += cil(TUBO_R, L(xs[0], TUBO_Y, TUBO_Z), L(xs[-1], TUBO_Y, TUBO_Z))
    # caixa central, descendo até o apoio no escape, e a base do carburador
    peca += filete(bloco((X0 - 52, X0 + 52), (649.5, BASE_Y - 8), (-246, -160)), raio=9.0)
    peca += filete(bloco((X0 - 62, X0 + 62), (BASE_Y - 10, BASE_Y), (-255, -176)), raio=3.0)
    # passagem do carburador, furos dos prisioneiros, dutos e flanges
    peca -= cil(18, L(X0, BASE_Y - 34, CARB_Z), L(X0, BASE_Y + 1, CARB_Z))
    # os dois dutos do carburador (x_estagio, raio_duto) continuam pelo coletor: a borboleta gira dentro deles e,
    # aberta, desce até a chapa da base (a flange do carburador entra 8,75 mm nela), então a passagem tem de cobrir o duto inteiro
    for dx in X_ESTAGIO:
        peca -= cil(RAIO_DUTO + 0.5, L(X0 + dx, BASE_Y - 34, CARB_Z), L(X0 + dx, BASE_Y + 1, CARB_Z))
    for dx in (-PRISIONEIRO, PRISIONEIRO):
        peca -= cil(4, L(X0 + dx, BASE_Y - 9, CARB_Z), L(X0 + dx, BASE_Y + 1, CARB_Z))
    for x in xs:
        peca -= cil(DUTO_R, L(x - 14, DUTO_Y, FACE_COLETORES + 1), L(x - 14, DUTO_Y, -150))
        peca -= cil(DUTO_R, L(x + 14, DUTO_Y, FACE_COLETORES + 1), L(x + 14, DUTO_Y, -150))
        for dx in (-36, 36):
            peca -= cil(4.5, L(x + dx, DUTO_Y, FACE_COLETORES + 1), L(x + dx, DUTO_Y, FACE_COLETORES - FLANGE_E - 1))
    # bocas laterais: tomada de vácuo na caixa
    peca += cil(5, L(X0 + 25, 668, -244), L(X0 + 25, 668, -255)) - cil(3, L(X0 + 25, 668, -240), L(X0 + 25, 668, -256))  # servo (10 mm)
    peca += espiga(L(X0 - 25, 668, -255), (0, 0, -1), 5.0, comp=22.0, cordao=False)  # válvula da marcha lenta (5 mm)
    return peca


if __name__ == "__main__":
    principal("coletor_admissao", construir)
