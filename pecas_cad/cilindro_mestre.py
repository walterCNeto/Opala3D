"""Cilindro-mestre duplo (Bendix) — Fig. 355A item 1.

Corpo furado (os pistões são peças próprias), com a flange de duas orelhas que parafusa no servo, as bases do
reservatório (reservatorio_freio.py) e as saídas dos dois circuitos na lateral.

Referencial local = o do carro, centrado em geo.pos.
"""
import math

from build123d import Plane

from _comum import cil, cone, prisma, principal, sextavado, tubo
from _freios import MESTRE

# ---------------------------------------------------------------- parâmetros (mm)
FACE = -75.0  # x local da flange contra o servo
CORPO_R, FIM = 24.0, 92.0
RESERVATORIOS = (-24.0, 44.0)  # x de cada um
ABA = [(-48, -10), (-48, 10), (-24, 28), (0, 33), (24, 28), (48, 10), (48, -10), (24, -28), (0, -33), (-24, -28)]  # (z, y)


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "saida_dianteiro", "pos": [-16.0, -4.0, -40.0], "dir": [0, 0, -1], "d": 9.5, "tipo": "rosca"},
    {"id": "saida_traseiro", "pos": [52.0, -4.0, -40.0], "dir": [0, 0, -1], "d": 9.5, "tipo": "rosca"},
]


def construir():
    # no plano da flange u = -z e v = y
    peca = prisma(ABA, 11, Plane(origin=(FACE, 0, 0), x_dir=(0, 0, -1), z_dir=(1, 0, 0)))
    for z in (-37, 37):
        peca -= cil(5.5, (FACE - 1, 0, z), (FACE + 12, 0, z))
        peca += tubo(9.5, 4.5, (FACE + 10, 0, z), (FACE + 14, 0, z)) + sextavado((FACE + 13, 0, z), (1, 0, 0), 13, 8)
    peca += cil(30, (FACE + 8, 0, 0), (FACE + 24, 0, 0)) + cil(CORPO_R, (FACE + 20, 0, 0), (FIM - 8, 0, 0))
    peca += cone(CORPO_R, 19, (FIM - 9, 0, 0), (FIM, 0, 0)) + sextavado((FIM - 1, 0, 0), (1, 0, 0), 22, 7)
    for x in RESERVATORIOS:  # bases em que se encaixa o reservatório
        peca += cil(19, (x, 8, 0), (x, 30, 0))
    # saídas dos circuitos, para o lado de fora do carro
    for x in (-16, 52):
        peca += cil(13, (x, -4, -10), (x, -4, -32)) + sextavado((x, -4, -31), (0, 0, -1), 14, 9)
        peca -= cil(3.5, (x, -4, -26), (x, -4, -42))
    # furo dos dois pistões e passagens para o reservatório
    peca -= cil(MESTRE["raio_furo"], (FACE - 1, 0, 0), (FIM - 12, 0, 0))
    for x in RESERVATORIOS:
        peca -= cil(5, (x, 0, 0), (x, 31, 0))
    return peca


if __name__ == "__main__":
    principal("cilindro_mestre", construir)
