"""Sincronizador da 1ª e 2ª — Fig. 343 item 26: luva com canal para o garfo e os dois anéis sincronizadores
cônicos de bronze. Desliza nas estrias do cubo (que faz parte do eixo principal) e gira com ele.
Referencial: o do câmbio, na posição neutra."""
from _transmissao import R_LUVA_EXT, R_LUVA_FUNDO, R_LUVA_INT, X, cil, eixo_x, principal

C = X["sinc12"]


VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    # luva: 24 mm de largura, flancos de 7 mm e canal central de 10 mm
    luva = eixo_x(R_LUVA_EXT, C - 12, C - 5) + eixo_x(R_LUVA_FUNDO, C - 5, C + 5) + eixo_x(R_LUVA_EXT, C + 5, C + 12)
    luva -= cil(R_LUVA_INT, (C - 13, 0, 0), (C + 13, 0, 0))
    pecas = [luva]
    # anéis sincronizadores (item 23/28): anéis de bronze, um de cada lado do cubo
    for lado in (-1, 1):
        a, b = (C + lado * 12, C + lado * 17) if lado > 0 else (C - 17, C - 12)
        anel = eixo_x(34.5, a, b) - cil(30, (a - 1, 0, 0), (b + 1, 0, 0))
        pecas.append(anel)
    corpo = pecas[0]
    for p in pecas[1:]:
        corpo = corpo + p
    return corpo

if __name__ == "__main__":
    principal("sincronizador_12", construir)
