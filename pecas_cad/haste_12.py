"""Haste de mudança (1ª e 2ª) com o garfo — Fig. 344 item 18 (garfo) e Fig. 345 (item 25):
barra que corre no alto da caixa, empurrada pelo setor, com o garfo em C que leva a luva do sincronizador.
Referencial: o do câmbio, na posição neutra."""
from _transmissao import R_LUVA_FUNDO, TR, X, garfo_haste, principal


VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    return garfo_haste(60, 138, TR["z12"], X["sinc12"], R_LUVA_FUNDO, 8.0)

if __name__ == "__main__":
    principal("haste_12", construir)
