"""Silenciador oval — forma estimada: o manual não tem figura numerada do escapamento.

Corpo de seção elíptica com as pontas estampadas, as duas costuras em anel das tampas, a costura
longitudinal dos lados e os bocais de entrada e saída.

Referencial local = o do carro, centrado em geo.pos (o centro do corpo).
"""
from build123d import Edge, Plane, Wire, loft, Face

from _comum import caixa, principal, tubo
from _escape import LUVA, SIL_MEIO, TUBO_R

# ---------------------------------------------------------------- parâmetros (mm)
MEIA_ALTURA, MEIA_LARGURA = 66.0, 114.0
# (x, fração da seção)
ESTACOES = [(-SIL_MEIO, 0.42), (-SIL_MEIO + 16, 0.80), (-SIL_MEIO + 48, 1.0), (SIL_MEIO - 48, 1.0),
            (SIL_MEIO - 16, 0.80), (SIL_MEIO, 0.42)]
COSTURA_X = SIL_MEIO - 56
COSTURA_ALTA, COSTURA_L = 4.0, 9.0
ABA_E, ABA_SOBRA = 5.0, 9.0


def elipse(x, ry, rz):
    return Face(Wire(Edge.make_ellipse(rz, ry, Plane(origin=(x, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0)))))


def construir():
    peca = None
    for (xa, sa), (xb, sb) in zip(ESTACOES, ESTACOES[1:]):
        trecho = loft([elipse(xa, MEIA_ALTURA * sa, MEIA_LARGURA * sa), elipse(xb, MEIA_ALTURA * sb, MEIA_LARGURA * sb)],
                      ruled=True)
        peca = trecho if peca is None else peca + trecho
    for x in (-COSTURA_X, COSTURA_X):
        anel = [elipse(x + d, MEIA_ALTURA + COSTURA_ALTA, MEIA_LARGURA + COSTURA_ALTA)
                for d in (-COSTURA_L / 2, COSTURA_L / 2)]
        peca += loft(anel, ruled=True)
    for s in (-1, 1):  # costura longitudinal, onde as duas meias-conchas se dobram
        z = sorted((s * (MEIA_LARGURA - 8), s * (MEIA_LARGURA + ABA_SOBRA)))
        peca += caixa((-COSTURA_X, COSTURA_X), (-ABA_E / 2, ABA_E / 2), z)
    for s in (-1, 1):  # bocais
        a, b = sorted((s * (SIL_MEIO - 4), s * (SIL_MEIO + LUVA)))
        peca += tubo(TUBO_R + 5, TUBO_R - 0.5, (a, 0, 0), (b, 0, 0))
    return peca


if __name__ == "__main__":
    principal("silenciador", construir)
