"""Haste de mudança (ré) com o garfo — Fig. 344 item 18 (garfo) e Fig. 345 (item 18):
barra que corre no alto da caixa, empurrada pelo setor, com o garfo em C que leva a engrenagem da ré.
Referencial: o do câmbio, na posição neutra."""
from _transmissao import R_LUVA_FUNDO, TR, X, garfo_haste, principal


VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    return garfo_haste(26, 110, TR["zre"], X["garfo_re"], 30.0, 5.0)

if __name__ == "__main__":
    principal("haste_re", construir)
