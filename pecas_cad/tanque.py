"""Tanque de combustível — forma estimada: o manual não tem figura numerada da peça.

Duas conchas estampadas (cantos arredondados, vincos no fundo e rebaixo em cima) unidas pela aba com
a costura de solda, o bocal de abastecimento saindo pela face de trás e subindo até o centro do painel traseiro, atrás
da placa, com a tampa, o
flange do medidor com a saída de combustível para a frente e as duas cintas de fixação.

Referencial local = o do carro, centrado em geo.pos.
"""
from build123d import Axis

from _comum import caixa, cil, dobrado, principal, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
MEIO_X, MEIO_Z = 222.0, 450.0
FUNDO, TOPO = -100.0, 94.0
CANTO, BORDA = 55.0, 30.0  # raios dos cantos em planta e das quinas das conchas
ABA, ABA_E = 14.0, 8.0
CINTA_Z, CINTA_L, CINTA_E = (-235.0, 235.0), 46.0, 4.0
BOCAL_R = 27.0
# do tanque ao centro do painel traseiro, atrás da placa
BOCAL = [(-MEIO_X + 25, 40, 0), (-320, 40, 0), (-338, 95, 0), (-338, 310, 0), (-362, 310, 0)]


def concha(y0, y1, de_baixo):
    c = caixa((-MEIO_X, MEIO_X), (y0, y1), (-MEIO_Z, MEIO_Z))
    c = c.fillet(CANTO, c.edges().filter_by(Axis.Y))
    face = c.faces().sort_by(Axis.Y)[0 if de_baixo else -1]
    return c.fillet(BORDA, face.edges())


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "saida", "pos": [270.0, -45.0, -90.0], "dir": [0.669, -0.743, 0.0], "d": 13.0, "tipo": "rosca"},
    {"id": "retorno", "pos": [130.0, 108.0, -250.0], "dir": [0, 1, 0], "d": 9.5, "tipo": "rosca"},
]


def construir():
    peca = concha(FUNDO, 1, True) + concha(-1, TOPO, False)
    # aba das duas conchas e o cordão da costura
    aba = caixa((-MEIO_X - ABA, MEIO_X + ABA), (-ABA_E / 2, ABA_E / 2), (-MEIO_Z - ABA, MEIO_Z + ABA))
    peca += aba.fillet(CANTO + ABA, aba.edges().filter_by(Axis.Y))
    cordao = caixa((-MEIO_X - 7, MEIO_X + 7), (-6.5, 6.5), (-MEIO_Z - 7, MEIO_Z + 7))
    peca += cordao.fillet(CANTO + 7, cordao.edges().filter_by(Axis.Y))
    # estampas: três vincos no fundo e o rebaixo em cima
    for x in (-110.0, 0.0, 110.0):
        peca -= cil(16, (x, FUNDO - 10, -150), (x, FUNDO - 10, 150))
    peca -= caixa((-120, 120), (TOPO - 5, TOPO + 5), (60, 190))
    # medidor de nível: flange com os parafusos e o tubo de saída que desce pela frente
    peca += cil(52, (60, TOPO - 6, -90), (60, TOPO + 6, -90))
    for dx, dz in ((38, 0), (-38, 0), (0, 38), (0, -38)):
        peca += sextavado((60 + dx, TOPO + 5, -90 + dz), (0, 1, 0), 9, 5)
    saida = [(60, TOPO + 3, -90), (60, TOPO + 15, -90), (MEIO_X + 22, TOPO + 15, -90), (MEIO_X + 30, -25, -90),
             (MEIO_X + 48, -45, -90)]
    peca += dobrado(saida, 9, 6.5)
    peca += cil(9.5, (MEIO_X + 34, -31, -90), (MEIO_X + 43, -40, -90))
    # retorno do carburador: bico roscado em cima, do lado esquerdo
    peca += cil(4.75, (130, TOPO - 4, -250), (130, TOPO + 14, -250)) + sextavado((130, TOPO + 4, -250), (0, 1, 0), 11, 6)
    # bocal de abastecimento, o pescoço e a tampa
    peca += dobrado(BOCAL, 20, BOCAL_R)
    x, y, z = BOCAL[-1]
    peca += cil(BOCAL_R + 9, (x - 2, y, z), (x + 10, y, z)) + cil(BOCAL_R + 5, (x - 17, y, z), (x - 1, y, z))
    peca += caixa((x - 21, x - 14), (y - 24, y + 24), (z - 7, z + 7))  # pega da tampa
    peca += cil(BOCAL_R + 5, (-MEIO_X - 22, 40, 0), (-MEIO_X + 5, 40, 0))
    # cintas: por baixo e pelas faces, com as pontas dobradas e os parafusos
    for z in CINTA_Z:
        faixa = (z - CINTA_L / 2, z + CINTA_L / 2)
        cinta = caixa((-MEIO_X - ABA - CINTA_E, MEIO_X + ABA + CINTA_E), (FUNDO - CINTA_E, TOPO + 8), faixa)
        cinta = cinta.fillet(CANTO, [e for e in cinta.edges().filter_by(Axis.Z) if e.center().Y < 0])
        vao = caixa((-MEIO_X - ABA, MEIO_X + ABA), (FUNDO, TOPO + 30), (faixa[0] - 1, faixa[1] + 1))
        vao = vao.fillet(CANTO - CINTA_E, [e for e in vao.edges().filter_by(Axis.Z) if e.center().Y < 0])
        cinta -= vao
        for s in (-1, 1):
            a, b = sorted((s * (MEIO_X + ABA), s * (MEIO_X + ABA + 26)))
            cinta += caixa((a, b), (TOPO + 2, TOPO + 8), faixa)
            cinta += sextavado((s * (MEIO_X + ABA + 15), TOPO + 7.5, z), (0, 1, 0), 15, 8)
        peca += cinta
    return peca


if __name__ == "__main__":
    principal("tanque", construir)
