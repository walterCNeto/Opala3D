"""Servo-freio — forma estimada: o manual não tem figura numerada da peça (só o esboço na Fig. 355B).

Tambor de duas conchas com o cordão de fechamento, ressalto da frente onde parafusa o cilindro-mestre,
flange com quatro prisioneiros no painel corta-fogo e a tomada de vácuo.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Axis

from _comum import caixa, cil, cone, filete, principal, sextavado
from _freios import servo_furo

# ---------------------------------------------------------------- parâmetros (mm)
RAIO = 115.0
PAINEL, FRENTE = -75.0, 75.0  # x local da flange no corta-fogo e da face do cilindro-mestre


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "vacuo", "pos": [66.0, 60.0, 60.0], "dir": [1, 0, 0], "d": 10.0, "tipo": "espiga"},
]


def construir():
    peca = filete(caixa((PAINEL, PAINEL + 8), (-72, 72), (-72, 72)).solids()[0], raio=2.5)
    peca += cil(42, (PAINEL + 6, 0, 0), (PAINEL + 22, 0, 0))
    for y in (-56, 56):
        for z in (-56, 56):
            peca += cil(9, (PAINEL + 7, y, z), (PAINEL + 10, y, z)) + sextavado((PAINEL + 9, y, z), (1, 0, 0), 13, 8)
    # concha de trás, cordão e concha da frente
    peca += cone(78, RAIO - 7, (-56, 0, 0), (-34, 0, 0)) + cil(RAIO - 7, (-35, 0, 0), (-4, 0, 0))
    peca += cil(RAIO, (-5, 0, 0), (8, 0, 0))
    peca += cil(RAIO - 5, (7, 0, 0), (34, 0, 0)) + cone(RAIO - 5, 80, (33, 0, 0), (54, 0, 0))
    for k in range(12):  # garras do fechamento
        peca += caixa((-12, 12), (RAIO - 12, RAIO - 2), (-8, 8)).rotate(Axis.X, 30 * k)
    # ressalto da frente e apoios do cilindro-mestre
    peca += cil(48, (52, 0, 0), (62, 0, 0)) + cil(32, (60, 0, 0), (FRENTE, 0, 0))
    for z in (-37, 37):
        peca += cil(10, (53, 0, z), (FRENTE, 0, z))
    # tomada de vácuo na concha da frente
    peca += cil(12, (26, 60, 60), (56, 60, 60)) + cil(5, (54, 60, 60), (66, 60, 60)) + cil(6.5, (60, 60, 60), (63, 60, 60))
    return servo_furo(peca)  # entrada da haste do pedal


if __name__ == "__main__":
    principal("servo_freio", construir)
