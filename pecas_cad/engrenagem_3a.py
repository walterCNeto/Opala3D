"""Engrenagem da 3ª — Fig. 343 item 15: livre sobre o eixo principal, engrena sempre com o trem
do secundário; os dentes de encaixe (lado do sincronizador) prendem-na à luva quando engatada.
Referencial: o do câmbio."""
from _transmissao import FASE, X, ZC, ZO, cil, eixo_x, engrenagem, estrela, plano_x, prisma, principal, raios_par

G = 3


VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    x0, x1 = X["g3"]
    rp, _ = raios_par(ZO[G], ZC[G])
    peca = engrenagem(ZO[G], rp, x0, x1, FASE["o3"], furo=24.0)
    # coroa de encaixe do lado do sincronizador: 1ª e 3ª engatam para trás; a 2ª, para a frente
    lado = {1: (x1, x1 + 8), 2: (x0 - 8, x0), 3: (x1, x1 + 8)}[G]
    coroa = prisma(estrela(20, 32, 0.0), lado[1] - lado[0], plano_x(lado[0])) - cil(24, (lado[0] - 1, 0, 0), (lado[1] + 1, 0, 0))
    peca += coroa
    # furos de alívio na alma
    import math
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        r = (rp - 4 + 30) / 2
        peca -= eixo_x(min(9.0, (rp - 34) / 2.4), x0 - 1, x1 + 1, r * math.cos(a), r * math.sin(a))
    return peca


if __name__ == "__main__":
    principal("engrenagem_3a", construir)
