"""Eixo piloto do câmbio — Fig. 343 item 8 (com o rolamento e o anel do item 7/10 no mancal).

Ponta no mancal do virabrequim, trecho estriado que recebe o cubo do disco de fricção, mancal no
flange da caixa, engrenagem de entrada (28 dentes) e a coroa de dentes do sincronizador da 4ª.
Gira com o disco de fricção (embreagem). Referencial: o do câmbio (geo.pos x = 430).
"""
from _transmissao import (CFG, FASE, X, ZC0, ZP, eixo_x, engrenagem, estrela, plano_x, prisma, principal,
                          raios_par)

VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    x0, x1 = X["piloto"]
    rp, _ = raios_par(ZP, ZC0)
    peca = engrenagem(ZP, rp, x0, x1, FASE["piloto"])
    peca += prisma(estrela(20, 32, 0.0), 10, plano_x(x0 - 10))  # dentes do sincronizador da 4ª (x0 - 10 .. x0)
    peca += eixo_x(30, x1 - 0.5, 224) + eixo_x(24, 222, 262)  # mancal
    peca += prisma(estrela(16, 16.0, 0.0, 0.8, 0.9), 38, plano_x(262))  # estrias do cubo do disco
    peca += eixo_x(11, 299, 321)  # ponta no mancal do virabrequim
    peca += eixo_x(18, x0 - 24, x0 - 9)  # fundo, onde entra a ponta do eixo principal
    peca -= eixo_x(12, x0 - 25, x0 - 12)
    return peca

if __name__ == "__main__":
    principal("eixo_piloto", construir)
