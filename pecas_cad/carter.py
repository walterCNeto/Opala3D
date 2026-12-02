"""Cárter — Fig. 338 item 7.

Itens do catálogo: chapa estampada com o poço traseiro mais fundo e a parte da frente rasa; flange
da junta (10) com os furos e os parafusos (5, 6 e 12); 3 bujão de dreno com 4 (junta), atrás; meias
canas das pontas, para os elementos de vedação do virabrequim (2 e 9).

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, +z direita).
"""
from build123d import Plane

from _comum import caixa, cil, geo_de, principal, retangulo_chanfrado, secoes, sextavado
from _motor import EIXO_Y

# ---------------------------------------------------------------- parâmetros (mm)
_P = geo_de("carter")["pos"]
TRAS, FRENTE = 790.0 - _P[0], 1508.0 - _P[0]  # x das pontas, sob o bloco
TOPO, FUNDO = 75.0, -75.0
FLANGE_Z, FLANGE_E = 132.0, 6.0
POCO_FIM, RASO_INI = 75.0, 135.0  # x onde o poço começa a subir e onde fica raso
RASO_Y = 14.0
LARGURA_FUNDO, LARGURA_TOPO = 96.0, 116.0
CHAPA = 4.0
SELO_R = 38.0
SELO_FRENTE_R = 46.0  # a engrenagem da distribuição passa por aqui


def secao(x, y0, y1, meia0, meia1, c=14.0):
    """Octógono no plano yz em x: fundo y0 (meia0), boca y1 (meia1)."""
    return [(x, y0, -meia0 + c), (x, y0, meia0 - c), (x, y0 + c, meia0), (x, y1, meia1), (x, y1, -meia1),
            (x, y0 + c, -meia0)]


def cuba(folga):
    """Corpo da cuba; folga > 0 encolhe, para o vão interno."""
    f = folga
    topo = TOPO - FLANGE_E + (8 if f else 1)

    def s(x, y0, estreita=0.0):
        return secao(x, y0 + f, topo, LARGURA_FUNDO - f - estreita, LARGURA_TOPO - f)

    return secoes(s(TRAS + 10 + f, FUNDO + 6, 8), s(TRAS + 34 + f, FUNDO), s(POCO_FIM, FUNDO),
                  s(RASO_INI, RASO_Y), s(FRENTE - 40 - f, RASO_Y), s(FRENTE - 12 - f, RASO_Y + 12, 6))


def construir():
    contorno = retangulo_chanfrado((FRENTE - TRAS) / 2, FLANGE_Z, 20, (TRAS + FRENTE) / 2)
    flange = secoes(*([(x, y, z) for x, z in contorno] for y in (TOPO - FLANGE_E, TOPO)))
    peca = cuba(0) + flange
    peca -= cuba(CHAPA)
    # meias canas das pontas
    eixo = EIXO_Y - _P[1]
    pontas = ((TRAS, TRAS + 18, SELO_R), (FRENTE - 20, FRENTE, SELO_FRENTE_R))
    for x0, x1, r in pontas:
        peca += cil(r + 12, (x0, eixo, 0), (x1, eixo, 0)) & caixa((x0, x1), (TOPO - 58, TOPO), (-66, 66))
    for x0, x1, r in pontas:
        peca -= cil(r, (x0 - 1, eixo, 0), (x1 + 1, eixo, 0))
    # nervuras estampadas do fundo e das laterais
    for z in (-48, 0, 48):
        peca += caixa((TRAS + 60, POCO_FIM - 30), (FUNDO, FUNDO + 2.5), (z - 7, z + 7))
    # furos e parafusos do flange
    passo = [TRAS + 24 + i * (FRENTE - TRAS - 48) / 7 for i in range(8)]
    furos = [(x, s * 122) for x in passo for s in (-1, 1)]
    furos += [(x, z) for x in (TRAS + 8, FRENTE - 8) for z in (-82, 82)]
    for x, z in furos:
        peca += cil(8, (x, TOPO - FLANGE_E - 2, z), (x, TOPO - 1, z))
        peca += sextavado((x, TOPO - FLANGE_E - 1.5, z), (0, -1, 0), 11, 6)
        peca -= cil(3, (x, TOPO - 5, z), (x, TOPO + 1, z))
    # item 3: bujão de dreno, na parede de trás do poço
    y = FUNDO + 24
    peca += cil(15, (TRAS + 8, y, 0), (TRAS + 30, y, 0)) + cil(13, (TRAS + 5, y, 0), (TRAS + 9, y, 0))
    peca += sextavado((TRAS + 5.5, y, 0), (-1, 0, 0), 17, 9)
    return peca


if __name__ == "__main__":
    principal("carter", construir)
