"""Bateria — forma estimada: o manual não tem figura numerada da peça.

Caixa com a aba de fixação no pé e as nervuras das faces, a tampa, as 6 tampinhas dos elementos e
os dois polos cônicos (+ atrás, mais grosso; − à frente), com os sinais em relevo na tampa.

Referencial local = o do carro, centrado em geo.pos.
"""
from _bateria import POLO_NEG_X, POLO_POS_X, POLO_TOPO, POLO_Z, TAMPA_Y
from _comum import caixa, cil, cone, filete, principal, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
MEIO_X, MEIO_Z = 116.0, 81.0
FUNDO = -100.0
ELEMENTOS_Z = 22.0
PASSO = 34.0


def construir():
    corpo = caixa((-MEIO_X, MEIO_X), (FUNDO, TAMPA_Y[0] + 1), (-MEIO_Z, MEIO_Z))
    peca = filete(corpo.solids()[0], raio=6)
    peca += caixa((-MEIO_X - 4, MEIO_X + 4), (FUNDO, FUNDO + 12), (-MEIO_Z - 4, MEIO_Z + 4))
    for x in (-68.0, -22.8, 22.8, 68.0):
        for s in (-1, 1):
            z = sorted((s * (MEIO_Z - 2), s * (MEIO_Z + 2.5)))
            peca += caixa((x - 3, x + 3), (FUNDO + 10, TAMPA_Y[0] - 8), z)
    peca += caixa((-MEIO_X - 3, MEIO_X + 3), TAMPA_Y, (-MEIO_Z - 3, MEIO_Z + 3))
    for i in range(6):  # tampinhas dos elementos
        x = (i - 2.5) * PASSO
        base = TAMPA_Y[1]
        peca += cil(14, (x, base - 1, ELEMENTOS_Z), (x, base + 4, ELEMENTOS_Z))
        peca += sextavado((x, base + 3, ELEMENTOS_Z), (0, 1, 0), 19, 7)
        peca -= caixa((x - 7, x + 7), (base + 7.5, base + 11), (ELEMENTOS_Z - 2, ELEMENTOS_Z + 2))
    for x, r in ((POLO_POS_X, 10.5), (POLO_NEG_X, 9.0)):
        y = TAMPA_Y[1]
        peca += cil(r + 6, (x, y - 1, POLO_Z), (x, y + 5, POLO_Z))
        peca += cone(r, r - 2.5, (x, y + 4, POLO_Z), (x, POLO_TOPO, POLO_Z))
    # sinais ao lado dos polos, do lado de dentro de cada um
    y = (TAMPA_Y[1] - 1, TAMPA_Y[1] + 3)
    for x, mais in ((POLO_POS_X + 36, True), (POLO_NEG_X - 36, False)):
        peca += caixa((x - 11, x + 11), y, (POLO_Z - 3, POLO_Z + 3))
        if mais:
            peca += caixa((x - 3, x + 3), y, (POLO_Z - 11, POLO_Z + 11))
    return peca


if __name__ == "__main__":
    principal("bateria", construir)
