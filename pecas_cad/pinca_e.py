"""Pinça do freio a disco E — Fig. 357.

Itens do catálogo: 6 corpo da pinça, de dois pistões opostos (9) — duas metades unidas por
parafusos e pela ponte sobre a borda do disco; 3 e 11 placas e pastilhas, vistas pela janela da
ponte; 2 pinos com 1 (grampos); 7 parafuso de sangria; orelhas de fixação na ponta de eixo.

O corpo é desenhado em volta do centro do disco (u radial até a pinça, v tangencial, w = z do
carro) e girado para a posição que sai da `geo` da pinça e do disco_diant_e. Referencial local = o
do carro (x frente, y cima, z direita; peça do lado esquerdo: -z é o lado de fora).
"""
import math

from build123d import Axis, Plane, Pos, Vector

from _comum import cil, filete, geo_de, prisma, principal, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
_G, _D = geo_de("pinca_e"), geo_de("disco_diant_e")
CENTRO_DISCO = Vector(*_D["pos"]) - Vector(*_G["pos"])
ANGULO = math.degrees(math.atan2(-CENTRO_DISCO.Y, -CENTRO_DISCO.X))
FENDA = 11.5  # meia largura da fenda do disco (disco: 10)
METADE_E = 34.0  # w da face externa de cada metade, nas torres dos parafusos
CORPO_E = 28.0  # w da parede entre as torres e o cilindro
PONTE_U, PONTE_RO = 138.0, 162.5
JANELA_V, JANELA_W = 24.0, 17.0
PISTAO_U, PISTAO_R = 108.0, 29.0
ORELHA_V, ORELHA_U, ORELHA_FURO = 61.0, 86.0, 12.0


def plano_w(w):
    """Plano uv em w, com normal +w."""
    return Plane(origin=(0, 0, w), x_dir=(1, 0, 0), z_dir=(0, 0, 1))


def arco(r0, r1, meio0, meio1):
    """Contorno (u, v) entre os raios r0 e r1, com meio ângulo (graus) diferente em cada raio."""
    def lado(r, meio, sentido):
        return [(r * math.cos(a), r * math.sin(a))
                for a in (math.radians(sentido * meio * (i / 4 - 1)) for i in range(9))]

    return lado(r0, meio0, 1) + lado(r1, meio1, -1)


def metade(s):
    """s = -1 de fora, +1 de dentro."""
    w0, w1 = sorted((s * FENDA, s * CORPO_E))
    corpo = prisma(arco(84, PONTE_RO, 27, 20), w1 - w0, plano_w(w0))
    corpo = filete(corpo, raio=5.0)
    # torres dos parafusos, uma em cada ponta
    for v0, v1 in ((-50, -29), (29, 50)):
        w0, w1 = sorted((s * (CORPO_E - 6), s * METADE_E))
        corpo += filete(prisma([(126, v0), (155, v0), (155, v1), (126, v1)], w1 - w0, plano_w(w0)), raio=4.0)
    # corcova do cilindro, em degraus, e tampa do alojamento do pistão
    corpo += cil(PISTAO_R, (PISTAO_U, 0, s * (CORPO_E - 2)), (PISTAO_U, 0, s * (METADE_E + 3)))
    corpo += cil(PISTAO_R - 6, (PISTAO_U, 0, s * (METADE_E + 2)), (PISTAO_U, 0, s * (METADE_E + 6)))
    corpo += cil(9, (PISTAO_U, 0, s * (METADE_E + 5)), (PISTAO_U, 0, s * (METADE_E + 8)))
    return corpo


def construir():
    peca = metade(-1) + metade(1)
    # ponte sobre a borda do disco, com a janela das pastilhas
    ponte = prisma(arco(PONTE_U, PONTE_RO, 24, 20), 2 * (FENDA + 1), plano_w(-FENDA - 1))
    peca += ponte
    janela = prisma([(92, -JANELA_V), (172, -JANELA_V), (172, JANELA_V), (92, JANELA_V)], 2 * JANELA_W,
                    plano_w(-JANELA_W))
    peca -= janela
    # itens 3 e 11: placas de montagem e pastilhas, encostadas nas metades
    for s in (-1, 1):
        a, b = sorted((s * 10.4, s * (JANELA_W + 0.5)))
        placa = prisma([(94, -31), (145, -31), (151, -15), (151, 15), (145, 31), (94, 31)], b - a, plano_w(a))
        for v in (-14, 14):
            placa -= cil(6, (151, v, a - 1), (151, v, b + 1))
        peca += placa
    # item 2: dois pinos atravessando a janela, com cabeça e grampo (1)
    for v in (-15, 15):
        peca += cil(3.5, (156, v, -METADE_E + 8), (156, v, METADE_E - 8))
        for w in (-JANELA_W - 1, JANELA_W + 1):
            peca += cil(5.5, (156, v, w - 1.5), (156, v, w + 1.5))
    # parafusos que unem as metades, com a cabeça dos dois lados
    for v in (-38, 38):
        for s in (-1, 1):
            peca += cil(11, (143, v, s * (METADE_E - 2)), (143, v, s * (METADE_E + 1.5)))
            peca += sextavado((143, v, s * (METADE_E + 1)), (0, 0, s), 15, 7)
    # orelhas de fixação, na metade de dentro, com os furos
    for s in (-1, 1):
        contorno = [(84, s * 30), (ORELHA_U - 12, s * ORELHA_V), (ORELHA_U - 6, s * (ORELHA_V + 10)),
                    (ORELHA_U + 8, s * (ORELHA_V + 10)), (ORELHA_U + 16, s * (ORELHA_V - 6)), (118, s * 34)]
        peca += prisma(contorno, 15, plano_w(FENDA + 2))
        peca += cil(11, (ORELHA_U, s * ORELHA_V, FENDA + 1), (ORELHA_U, s * ORELHA_V, FENDA + 20))
        peca -= cil(ORELHA_FURO / 2, (ORELHA_U, s * ORELHA_V, 0), (ORELHA_U, s * ORELHA_V, FENDA + 21))
    # item 7: parafuso de sangria no alto da metade de dentro (-v fica para cima), com o bico
    u, v = 128.0, -27.0
    peca += cil(10, (u, v, CORPO_E - 2), (u, v, METADE_E + 4))
    peca += sextavado((u, v, METADE_E + 3.5), (0, 0, 1), 11, 7)
    peca += cil(3.5, (u, v, METADE_E + 10), (u, v, METADE_E + 19)) + cil(4.5, (u, v, METADE_E + 14), (u, v, METADE_E + 16))
    peca -= cil(1.5, (u, v, METADE_E + 11), (u, v, METADE_E + 20))
    # entrada da tubulação de freio
    peca += cil(10, (100, 29, CORPO_E - 2), (100, 29, METADE_E + 5))
    peca -= cil(4.5, (100, 29, METADE_E - 4), (100, 29, METADE_E + 6))
    # a fenda do disco passa por baixo da ponte
    peca -= cil(PONTE_U - 0.5, (0, 0, -10.4), (0, 0, 10.4))

    return Pos(CENTRO_DISCO.X, CENTRO_DISCO.Y, 0) * peca.rotate(Axis.Z, ANGULO)


if __name__ == "__main__":
    principal("pinca_e", construir)
