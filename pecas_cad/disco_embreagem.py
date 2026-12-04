"""Disco da embreagem (de fricção) — Fig. 339 item 25: cubo estriado, chapa de aço com 6 janelas e molas de
amortecimento, e as duas guarnições rebitadas (31). Gira com o eixo piloto; fica preso entre o volante
e o disco de pressão. Referencial: o do carro centrado em geo.pos (x = 720)."""
import math

from _comum import cil, prisma
from _transmissao import C_EMB, estrela, ex, perfil_revolvido, plano_x, principal

VARIOS_SOLIDOS = True
X0, X1 = C_EMB["disco"]  # 733.0 .. 742.5
CH = (X0 + 3.0, X0 + 6.0)  # chapa de aço


def construir():
    pecas = []
    # cubo com estrias internas (16 dentes) e flange
    cubo = prisma([(24 * math.cos(2 * math.pi * k / 48), 24 * math.sin(2 * math.pi * k / 48)) for k in range(48)], 26, plano_x(ex(X1 - 26.5)))
    cubo -= prisma(estrela(16, 16.5, 0.0, 0.8, 0.9), 28, plano_x(ex(X1 - 27.5)))
    pecas.append(cubo)
    pecas.append(perfil_revolvido([(ex(CH[0]), 20), (ex(CH[0]), 114), (ex(CH[1]), 114), (ex(CH[1]), 20)]))  # chapa (entra 4 mm no cubo)
    # guarnições (lado do volante e lado do disco de pressão)
    pecas.append(perfil_revolvido([(ex(X1 - 3.5), 72), (ex(X1 - 3.5), 118), (ex(X1), 118), (ex(X1), 72)]))
    pecas.append(perfil_revolvido([(ex(X0), 72), (ex(X0), 118), (ex(X0 + 3.5), 118), (ex(X0 + 3.5), 72)]))
    for k in range(6):  # molas de amortecimento, tangenciais, nas janelas
        a = 2 * math.pi * k / 6
        d, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        c = (56 * d[0], 56 * d[1])
        pecas.append(cil(4.4, (ex((CH[0] + CH[1]) / 2), c[0] - 14 * n[0], c[1] - 14 * n[1]),
                         (ex((CH[0] + CH[1]) / 2), c[0] + 14 * n[0], c[1] + 14 * n[1])))
    for k in range(12):  # rebites das guarnições
        a = 2 * math.pi * k / 12 + 0.13
        y, z = 95 * math.cos(a), 95 * math.sin(a)
        pecas.append(cil(2.6, (ex(X0 + 1.0), y, z), (ex(X1 - 1.0), y, z)))
    corpo = pecas[0]
    for p in pecas[1:]:
        corpo = corpo + p
    return corpo

if __name__ == "__main__":
    principal("disco_embreagem", construir)
