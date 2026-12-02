"""Árvore comando de válvulas — Fig. 325-A item 23.

12 ressaltos (um por válvula, na fase de cada uma) e os 4 colos das buchas (26). O raio do ressalto
na direção do tucho é a base mais o levante da válvula dividido pela razão do balancim.

Referencial local = o do carro, centrado em geo.pos (eixo do comando), com o virabrequim em 0°.
"""
import math

from build123d import Plane

from _comum import cil, geo_de, prisma, principal
from _motor import (ABERTURA, ADMISSAO_X, COMANDO_BASE, EIXO_TUCHO, ENGRENAGEM_X, ESCAPE_X, FASE, MANCAIS,
                    RAZAO_BALANCIM, levante_valvula)

# ---------------------------------------------------------------- parâmetros (mm)
HASTE_R, COLO_R, COLO_MEIA, RESSALTO_MEIA = 12.0, 23.5, 9.0, 7.0
TRAS = -342.0
_DX = geo_de("bloco")["pos"][0] - geo_de("arvore_comando")["pos"][0]


def ressalto(x, c, tipo):
    centro = sum(ABERTURA[tipo]) / 2
    # o comando gira meia volta por volta, ao contrário do virabrequim
    nariz = math.atan2(EIXO_TUCHO[1], EIXO_TUCHO[0]) - math.radians((FASE[c] + centro) / 2)
    pontos = []
    for g in range(-180, 180, 4):
        r = COMANDO_BASE + levante_valvula(centro + 2 * g, tipo) / RAZAO_BALANCIM
        a = nariz + math.radians(g)
        pontos.append((r * math.sin(a), -r * math.cos(a)))  # (u = z, v = -y)
    plano = Plane(origin=(x - RESSALTO_MEIA, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))
    return prisma(pontos, 2 * RESSALTO_MEIA, plano)


def construir():
    peca = cil(HASTE_R, (TRAS, 0, 0), (ENGRENAGEM_X[0] + _DX + 0.5, 0, 0))
    for i in (0, 2, 4, 6):
        x = MANCAIS[i] + _DX
        peca += cil(COLO_R, (max(TRAS, x - COLO_MEIA), 0, 0), (x + COLO_MEIA, 0, 0))
    for tipo, xs in (("adm", ADMISSAO_X), ("esc", ESCAPE_X)):
        for i, x in enumerate(xs):
            peca += ressalto(x + _DX, i + 1, tipo)
    return peca


if __name__ == "__main__":
    principal("arvore_comando", construir)
