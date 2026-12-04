"""Planetária do diferencial (lado esquerdo) — Fig. 346 item 27: engrenagem cônica de 16 dentes com o cubo
estriado onde entra a semiárvore; engrena nos dois satélites. A direita é o espelho (planetaria_d).
Referencial: o do carro centrado em geo.pos (centro do eixo traseiro)."""
import math

from _comum import cil, tubo
from _transmissao import L_PLAN, SEN_PLAN, ZPL, cone_dentado, estrela, plano_x

VARIOS_SOLIDOS = True


def construir():
    corpo = cone_dentado((0, 0, -1), (0, 0, 0), ZPL, *L_PLAN, math.pi / 2, (1, 0, 0), SEN_PLAN, sentido=-1)
    fundo = L_PLAN[1] * math.sqrt(1 - SEN_PLAN ** 2)
    corpo -= cil(24, (0, 0, -fundo + 3), (0, 0, -10))  # alivia o miolo
    corpo += tubo(28, 18.5, (0, 0, -fundo - 46), (0, 0, -fundo + 4))  # cubo
    corpo -= cil(18.5, (0, 0, -fundo - 47), (0, 0, -10))
    return corpo

if __name__ == "__main__":
    from _transmissao import principal
    principal("planetaria_e", construir)
