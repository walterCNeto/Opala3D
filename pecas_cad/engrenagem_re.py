"""Engrenagem da ré — Fig. 343 item 32: engrenagem reta que desliza nas estrias do eixo principal
(gira com ele) até engrenar na intermediária; o garfo da haste da ré pega no canal do cubo.
Referencial: o do câmbio, na posição solta (ocioso)."""
from _transmissao import FASE, MOD_RE, RAIO_RE, X, ZOR, cil, eixo_x, engrenagem, principal

VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    x0, x1 = X["re_ocioso"]
    peca = engrenagem(ZOR, RAIO_RE["o"], x0, x1, FASE["or"], furo=27.5)
    cubo = eixo_x(36, x1, x1 + 8) - cil(27.5, (x1 - 1, 0, 0), (x1 + 9, 0, 0))
    peca += cubo
    # canal do garfo no cubo (a luva da ré)
    xg = X["garfo_re"]
    peca -= eixo_x(36.5, xg - 2.5, xg + 2.5) - eixo_x(30, xg - 3, xg + 3)
    return peca

if __name__ == "__main__":
    principal("engrenagem_re", construir)
