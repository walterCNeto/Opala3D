"""Engrenagem intermediária da ré — Fig. 343 item 34 (e o eixo 36): pequena engrenagem fixa na caixa,
sempre engrenada com a da ré do trem do secundário; inverte o sentido quando a engrenagem da ré do
eixo principal desliza até ela. Referencial: o do câmbio."""
from _transmissao import FASE, INT_Y, INT_Z, RAIO_RE, ZI, eixo_x, engrenagem, principal

VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    peca = engrenagem(ZI, RAIO_RE["i"], 14, 32, FASE["i"], INT_Y, INT_Z)
    peca += eixo_x(8, 8, 42, INT_Y, INT_Z)
    return peca

if __name__ == "__main__":
    principal("engrenagem_intermediaria_re", construir)
