"""Eixo principal do câmbio — Fig. 343 item 19.

Ponta no fundo do eixo piloto, mancais sob as engrenagens, cubos dos dois sincronizadores (13 e 26),
estrias onde desliza a engrenagem da ré, mancal de trás e a saída para o cardã. Gira com a engrenagem
engatada. Referencial: o do câmbio.
"""
from _transmissao import X, eixo_x, estrela, plano_x, prisma, principal

VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    peca = eixo_x(10, 172, 186)  # ponta (fundo do eixo piloto)
    peca += eixo_x(22, 4, 172)
    for c in (X["sinc12"], X["sinc34"]):
        peca += eixo_x(34, c - 11, c + 11)  # cubo do sincronizador
        peca += eixo_x(27, c - 12, c - 11) + eixo_x(27, c + 11, c + 12)
    peca += prisma(estrela(16, 24.0, 0.0), 36, plano_x(16))  # estrias da engrenagem da ré
    peca += eixo_x(24, 0, 16)  # mancal de trás
    peca += eixo_x(19, -254, 4)  # saída
    peca += eixo_x(22, -100, -88)  # rosca sem-fim do velocímetro
    return peca

if __name__ == "__main__":
    principal("eixo_principal", construir)
