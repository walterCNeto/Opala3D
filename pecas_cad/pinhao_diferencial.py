"""Pinhão do diferencial — Fig. 346 item 29 (par da coroa): pinhão cônico de 15 dentes, eixo estriado com o
flange do cardã. O eixo é inclinado como o do cardã e passa pelo centro do eixo traseiro.
Referencial: o do carro centrado em geo.pos (centro do eixo traseiro)."""
import math

from _comum import cil
from _transmissao import EIXO_PINHAO, INCL, L_COROA, SEN_PINHAO, ZPN, cone_dentado

VARIOS_SOLIDOS = True


def construir():
    d = EIXO_PINHAO
    cabeca = cone_dentado(d, (0, 0, 0), ZPN, *L_COROA, -math.pi / ZPN, (0, 0, -1), SEN_PINHAO)
    corpo = cabeca - cil(10, (L_COROA[0], 0, 0), (L_COROA[0] + 3, 0, 0)).rotate(__import__("build123d").Axis.Z, 0)
    x0 = L_COROA[1] * math.cos(math.asin(SEN_PINHAO)) - 2
    p = lambda t: (t * d[0], t * d[1], 0.0)
    corpo = corpo + cil(24, p(x0), p(173)) + cil(40, p(171), p(176))  # eixo e flange do cardã (fora do focinho)
    corpo = corpo - cil(9, p(168), p(177))
    return corpo

if __name__ == "__main__":
    from _transmissao import principal
    principal("pinhao_diferencial", construir)
