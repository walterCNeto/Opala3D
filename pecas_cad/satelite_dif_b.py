"""Satélite do diferencial (embaixo) — Fig. 346 item 24: pinhão cônico de 10 dentes que gira no eixo dos
satélites (item 25) e engrena nas duas planetárias; vai junto com a caixa e gira sobre o próprio eixo quando as
rodas giram diferente. Referencial: o do carro centrado em geo.pos (centro do eixo traseiro)."""
import math

from _comum import cil
from _transmissao import L_PLAN, SEN_SAT, ZS, cone_dentado

VARIOS_SOLIDOS = True
S = -1


def construir():
    eixo = (0, S, 0)
    corpo = cone_dentado(eixo, (0, 0, 0), ZS, *L_PLAN, -math.pi / ZS, (0, 0, -1), SEN_SAT)
    fundo = L_PLAN[1] * math.sqrt(1 - SEN_SAT ** 2)
    corpo += cil(15, (0, S * (fundo - 2), 0), (0, S * (fundo + 5), 0))
    corpo -= cil(7.5, (0, S * 20, 0), (0, S * (fundo + 6), 0))
    return corpo

if __name__ == "__main__":
    from _transmissao import principal
    principal("satelite_dif_b", construir)
