"""Pinça flutuante do freio a disco E: corpo (fig. 357 item 6) com o alojamento do pistão do lado de dentro, a ponte
sobre o disco, os dedos que puxam a pastilha de fora e as orelhas dos pinos-guia. O manual desenha uma pinça fixa de dois
pistões; a flutuante é uma forma estimada."""
from _comum import principal
from _freios import na_pinca_pos, pinca

VARIOS_SOLIDOS = True

# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "entrada", "pos": [-0.676, -27.872, 56.0], "dir": [0, 0, 1], "d": 16.0, "tipo": "rosca"},
]


def construir():
    return na_pinca_pos(pinca())


if __name__ == "__main__":
    principal("pinca_e", construir, VARIOS_SOLIDOS)
