"""Longarina esquerda (a direita é o espelho) — forma estimada: o manual não tem figura numerada.

Perfil caixa de chapa, da frente da travessa dianteira até a traseira, por baixo do assoalho: no
trecho dianteiro leva o suporte da barra estabilizadora (e, na direita, o do braço intermediário),
abre para fora sob o habitáculo (suportes do escapamento), sobe sobre o eixo traseiro e termina ao
lado do tanque (suporte traseiro do escapamento). O traçado está em _estrutura.py.

Referencial local = o do carro, centrado em geo.pos.
"""
from _comum import principal, secoes
from _escape import local
from _estrutura import LONG_MEIA_L, LONG_PAREDE, LONGARINA


def casca(L, folga, sobra=0.0):
    """Sólido do perfil, encolhido `folga` mm por lado; `sobra` estica as pontas."""
    estacoes = list(LONGARINA)
    estacoes[0] = (estacoes[0][0] + sobra, *estacoes[0][1:])
    estacoes[-1] = (estacoes[-1][0] - sobra, *estacoes[-1][1:])
    meia = LONG_MEIA_L - folga
    contornos = [[L((x, y, -z + s)) for y, s in ((y0 + folga, -meia), (y1 - folga, -meia), (y1 - folga, meia),
                                                  (y0 + folga, meia))]
                 for x, z, y0, y1 in estacoes]
    peca = None
    for a, b in zip(contornos, contornos[1:]):
        trecho = secoes(a, b)
        peca = trecho if peca is None else peca + trecho
    return peca


def construir():
    L = local("longarina_e")
    return casca(L, 0.0) - casca(L, LONG_PAREDE, 2.0)


if __name__ == "__main__":
    principal("longarina_e", construir)
