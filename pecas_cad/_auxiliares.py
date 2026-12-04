"""Biblioteca dos auxiliares do motor por dentro: carburador, distribuidor, alternador e motor de partida.

As cotas móveis vêm de data/auxiliares.json, as mesmas que o app (src/auxiliares.ts) usa na cinemática.
Referencial de cada STL: o do carro, centrado em pos do conjunto (x frente, y cima, z direita); o
alternador e o motor de partida principais são girados no fim para o local de geo (rot [0, 0, 90]).
Geometria leve: sem filetes, no máximo 36 dentes/aletas e molas em zigue-zague.
"""
import json
import math

from build123d import Axis, Plane, Vector

from _comum import RAIZ, aba, caixa, cil, cone, contorno, esfera, furar_aba, perfil, prisma, sextavado, tubo, varrido
from _ignicao import ANGULOS, CENTRAL_Y, TORRE_R, TORRE_Y, torre
from _motor import CANAL_LARGURA, CARB_Z, DISTRIB_ASSENTO, PLANO_CORREIA, POLIAS, PRISIONEIRO, aro_em_v

CFG = json.loads((RAIZ / "data" / "auxiliares.json").read_text(encoding="utf-8"))
CARB, DIST, ALT, PART = CFG["carburador"], CFG["distribuidor"], CFG["alternador"], CFG["partida"]


def junta(pecas):
    corpo = pecas[0]
    for p in pecas[1:]:
        corpo = corpo + p
    return corpo


def plano_x(x):
    """Plano yz em x, com u = y, v = z e normal para a frente."""
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def plano_y(y):
    """Plano horizontal em y, com u = x, v = -z e normal para cima."""
    return Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))


def planta(pontos, y0, y1):
    """Contorno [(x, z)] em planta, de y0 a y1."""
    return contorno(pontos, y0, y1 - y0)


def polar(r, graus):
    a = math.radians(graus)
    return r * math.cos(a), r * math.sin(a)


def cil_y(r, x, z, y0, y1):
    return cil(r, (x, y0, z), (x, y1, z))


def tubo_y(re, ri, x, z, y0, y1):
    return tubo(re, ri, (x, y0, z), (x, y1, z))


def setor_x(x0, x1, r0, r1, a0, a1, n=4):
    """Fatia de anel em torno de x (0 grau = cima, 90 = direita)."""
    ang = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    return prisma([polar(r1, a) for a in ang] + [polar(r0, a) for a in reversed(ang)], x1 - x0, plano_x(x0))


def zigzague(a, b, y, raio_fio=0.5, largura=1.6, voltas=4):
    """Mola leve entre os pontos (x, z) a e b: arame em zigue-zague, sem hélice."""
    ax, az, bx, bz = *a, *b
    d = math.hypot(bx - ax, bz - az)
    nx, nz = -(bz - az) / d, (bx - ax) / d
    pts = [(ax, y, az)]
    for i in range(1, 2 * voltas):
        t, s = i / (2 * voltas), largura if i % 2 else -largura
        pts.append((ax + (bx - ax) * t + nx * s, y, az + (bz - az) * t + nz * s))
    pts.append((bx, y, bz))
    peca = None
    for p, q in zip(pts, pts[1:]):
        trecho = cil(raio_fio, p, q) + esfera(raio_fio, q)
        peca = trecho if peca is None else peca + trecho
    return peca


# ================================================================ carburador (corpo duplo progressivo)
Z = CARB["z"]  # eixo das passagens
assert abs(Z - (CARB_Z - (-230))) < 1e-6
BASE, TOPO, FLANGE_E = -37.5, 37.5, 8.0
X1, X2 = CARB["x_estagio"]
DUTO = CARB["raio_duto"]
BY, BR = CARB["borboleta"]["y"], CARB["borboleta"]["raio"]
FLANGE = [(-60, -9), (-60, 9), (-48, 13), (-24, 30), (0, 34), (24, 30), (48, 13), (60, 9), (60, -9), (48, -13),
          (24, -30), (0, -34), (-24, -30), (-48, -13)]
TAMPA = [(-34, -31), (-34, 31), (30, 31), (36, 34), (62, 34), (62, -34), (36, -34), (30, -31)]
ALAVANCA = [(-6, -13), (6, -15), (10, -23), (27, -32), (22, -37), (6, -30), (-8, -33), (-13, -27), (-9, -19)]  # (x, y)
BOCAL_R, BOCAL_I = 34.0, 30.4


def carb_corpo():
    """Câmara de carburação: flange, os dois dutos, a cuba aberta em cima e os prisioneiros."""
    peca = planta([(x, z + Z) for x, z in FLANGE], BASE, BASE + FLANGE_E)
    peca += caixa((-34, 34), (BASE + 4, 20), (Z - 26, Z + 26))
    peca += caixa((32, 62), (-14, 20), (Z - 30, Z + 30))
    peca -= caixa((36, 59), (-10, 21), (Z - 27, Z + 27))  # cuba
    for x in (X1, X2):
        peca -= cil_y(DUTO, x, Z, BASE - 1, 21)
    peca -= cil(3.5, (X1, BY, Z - 40), (X1, BY, Z + 40))  # mancais dos eixos das borboletas
    peca -= cil(3.5, (X2, BY, Z - 40), (X2, BY, Z + 40))
    # alojamento do diafragma da bomba, na face da frente
    peca += tubo(13, 10.4, (60, 2, Z - 12), (66, 2, Z - 12))
    # parafuso de mistura e bujão
    peca += cil(3.5, (-30, -24, Z - 24), (-44, -24, Z - 35)) + sextavado((-43, -24, Z - 34.2), (-14, 0, -11), 8, 5)
    peca += sextavado((61.5, -4, Z + 18), (1, 0, 0), 15, 8)
    for x in (-PRISIONEIRO, PRISIONEIRO):
        peca -= cil_y(5, x, Z, BASE - 1, BASE + FLANGE_E + 1)
        peca += cil_y(5.2, x, Z, BASE, BASE + FLANGE_E)
        peca += cil_y(8, x, Z, BASE + FLANGE_E - 0.3, BASE + FLANGE_E + 1.5)
        peca += sextavado((x, BASE + FLANGE_E + 1, Z), (0, 1, 0), 12, 7)
        peca += cil_y(4, x, Z, BASE + FLANGE_E + 7, BASE + FLANGE_E + 14)
    return peca


def carb_tampa():
    """Tampa: chapa sobre o corpo e a cuba, bocal de ar, ponte-fecho, sede da agulha e entrada."""
    af = CARB["afogador"]
    peca = planta([(x, z + Z) for x, z in TAMPA], 20.4, 28)
    peca += cil_y(BOCAL_R, 0, Z, 27, TOPO) + tubo_y(BOCAL_R + 2.5, BOCAL_R - 1, 0, Z, 28, 31)
    for x, z in ((-29, -27), (-29, 27), (55, -29), (55, 29)):
        peca += cil_y(4.0, x, Z + z, 27, 31.5)
    peca += cil_y(7, 50, Z + CARB["boia"]["z_agulha"], 27, 34)  # sede da agulha
    peca += cil(6, (51.7, 27.2, Z + 16), (70, 27.2, Z + 16)) + sextavado((59, 27.2, Z + 16), (1, 0, 0), 12, 8)
    peca += varrido([(68, 27.2, Z + 16), (78, 26, Z + 17), (84, 19, Z + 20), (85, 8, Z + 23)], 4.0)
    for x in (X1, X2):
        peca -= cil_y(DUTO, x, Z, 19, 29)
    peca -= cil_y(BOCAL_I, 0, Z, 26, TOPO + 1)
    peca -= cil_y(3.0, 50, Z + 16, 19, 28.5)
    peca -= cil(2.9, (af["x"], af["y"], Z - 45), (af["x"], af["y"], Z + 45))
    peca += caixa((-4, 3), (33.5, TOPO), (Z - BOCAL_I - 1, Z + BOCAL_I + 1))  # ponte-fecho
    return peca


def carb_venturis():
    """Difusores dos dois estágios, assentados nos dutos acima das borboletas."""
    saida = []
    for x in (X1, X2):
        anel = cil_y(DUTO - 0.55, x, Z, -1, 13)
        anel -= cone(12, 8.5, (x, -1.1, Z), (x, 6, Z)) + cone(8.5, 12, (x, 5.99, Z), (x, 13.1, Z))
        saida += anel.solids()
    return saida


def borboleta(x):
    """Disco no duto, em duas metades (o eixo passa no meio)."""
    disco = cil_y(BR, x, Z, BY - 0.7, BY + 0.7) - cil(3.4, (x, BY, Z - 20), (x, BY, Z + 20))
    return disco.solids()


def carb_borboleta_1():
    return borboleta(X1)


def carb_eixo_acel():
    """Eixo do 1º estágio com a alavanca do acelerador, a porca e a mola de retorno."""
    peca = cil(3.0, (X1, BY, Z - 44), (X1, BY, Z + 29))
    chapa = perfil([(x + X1, y) for x, y in ALAVANCA], Z - 44, 4)
    for x, y in ((21, -31), (-7, -27)):
        chapa -= cil(2.6, (x + X1, y, Z - 46), (x + X1, y, Z - 38))
    peca += chapa + cil(7, (X1, BY, Z - 40.5), (X1, BY, Z - 36)) + sextavado((X1, BY, Z - 43.8), (0, 0, -1), 10, 5)
    peca += tubo(6.5, 2.8, (X1, BY, Z - 36.5), (X1, BY, Z - 29))  # mola de retorno
    return peca


def carb_borboleta_2():
    """Eixo do 2º estágio com o disco e a alavanca curta."""
    peca = cil(3.0, (X2, BY, Z - 33), (X2, BY, Z + 29))
    disco = cil_y(BR, X2, Z, BY - 0.7, BY + 0.7)
    peca += disco
    peca += caixa((X2 - 4, X2 + 4), (BY - 9, BY + 3), (Z - 33, Z - 29.5))
    return peca


def carb_afogador():
    af = CARB["afogador"]
    peca = cil(2.4, (af["x"], af["y"], Z - 38), (af["x"], af["y"], Z + 36))
    peca += cil_y(af["raio"], af["x"], Z, af["y"] - 0.6, af["y"] + 0.6)
    peca += caixa((af["x"] - 3, af["x"] + 3), (af["y"] - 13, af["y"] + 3), (Z - 40, Z - 36.5))
    return peca


def carb_boia():
    """Flutuador de latão com os braços no pino e a lingueta que empurra a agulha."""
    px, py = CARB["boia"]["pivo"]
    peca = cil(1.6, (px, py, Z - 23), (px, py, Z + 23))
    peca += caixa((42, 57), (-2, 8), (Z - 22, Z - 2)) + caixa((42, 57), (-2, 8), (Z + 2, Z + 22))
    peca += caixa((42, 57), (-1, 3), (Z - 3, Z + 3))
    for z in (-12, 12):
        peca += caixa((px, 43), (py - 1.2, py + 0.4), (Z + z - 2, Z + z + 2))
    peca += caixa((47.5, 52.5), (7.8, 11.5), (Z + 13, Z + 19))
    return peca


def carb_agulha():
    z = Z + CARB["boia"]["z_agulha"]
    x = CARB["boia"]["x_agulha"]
    return cil_y(2.2, x, z, 12.0, 22.0) + cone(2.2, 0.5, (x, 21.9, z), (x, 25.5, z))


def carb_gicles():
    saida = []
    for z in (-12, 12):
        j = cil_y(2.6, 40.5, Z + z, -9.6, -6.0) + sextavado((40.5, -6.1, Z + z), (0, 1, 0), 4, 1.2)
        j -= cil_y(0.8, 40.5, Z + z, -11, -3)
        saida += j.solids()
    return saida


def carb_bomba():
    """Diafragma da bomba de aceleração com a haste e o batente."""
    c = (2, Z - 12)
    peca = cil(9.6, (63.4, c[0], c[1]), (65, c[0], c[1])) + cil(2.2, (64.5, c[0], c[1]), (73, c[0], c[1]))
    peca += cil(5, (72.5, c[0], c[1]), (74.5, c[0], c[1]))
    return peca


# ================================================================ distribuidor (fig. 363)
ASSENTO = -DISTRIB_ASSENTO
FUNDO = ASSENTO - 38.0
CAME, PLAT, PESO, VAC = DIST["came"], DIST["platinado"], DIST["contrapeso"], DIST["vacuo"]
assert {int(k): v for k, v in DIST["torres_graus"].items()} == {k: round(math.degrees(v)) for k, v in ANGULOS.items()}


def dist_corpo():
    """Sede (15): haste que entra no bloco, cuba aberta, aba do grampo, presilhas e terminal."""
    peca = cil_y(13.5, 0, 0, ASSENTO - 18, ASSENTO + 6) + cil_y(17, 0, 0, ASSENTO, -34)
    peca += caixa((-9, 34), (ASSENTO, ASSENTO + 6), (-10, 10)) + sextavado((26, ASSENTO + 5, 0), (0, 1, 0), 12, 7)
    peca += cone(16, 31, (0, -36, 0), (0, -24, 0)) + cil_y(31, 0, 0, -24.1, 16)
    peca += cil_y(37, 0, 0, 14, 20.4)
    peca -= cil_y(28, 0, 0, -22, 22)
    peca -= cil_y(5.6, 0, 0, ASSENTO - 20, -21)
    peca -= caixa((10, 36), (-8, -1.5), (-27, -17))  # rasgo da haste do vácuo
    for s in (-1, 1):
        peca += caixa((-5, 5), (-6, 34), sorted((s * 39.8, s * 43))) + caixa((-5, 5), (-8, -2), sorted((s * 28.5, s * 40.5)))
    peca += cil(5, (-29, -14, 0), (-41, -14, 0)) + sextavado((-40, -14, 0), (-1, 0, 0), 8, 5)
    return peca


def dist_tampa():
    """Tampa (1): saídas das velas e da bobina, eletrodos internos e o carvão central."""
    peca = cil_y(39, 0, 0, 21, 34) + cone(39, 36, (0, 33, 0), (0, 47, 0))
    for c in ANGULOS:
        x, z = torre(c)
        peca += cone(TORRE_R + 1.5, TORRE_R, (x, 44, z), (x, TORRE_Y - 10, z))
        peca += cil_y(TORRE_R, x, z, TORRE_Y - 11, TORRE_Y)
    peca += cone(13, 10, (0, 45, 0), (0, CENTRAL_Y - 14, 0)) + cil_y(10, 0, 0, CENTRAL_Y - 15, CENTRAL_Y)
    peca -= cil_y(31, 0, 0, 20, 41.5)
    for c in ANGULOS:
        x, z = torre(c)
        peca -= cil_y(4.4, x, z, TORRE_Y - 11, TORRE_Y + 1)
        graus = math.degrees(ANGULOS[c])
        eletrodo = caixa((25.8, 31.5), (33.5, 42), (-2.2, 2.2)).rotate(Axis.Y, -graus)
        peca += eletrodo
    peca -= cil_y(4.4, 0, 0, CENTRAL_Y - 15, CENTRAL_Y + 1)
    peca += cil_y(2.4, 0, 0, 39.2, 42)
    return peca


def dist_rotor():
    """Rotor (2, cachimbo): encaixa no topo do came e aponta para a torre da vez."""
    peca = cil_y(9.6, 0, 0, 24, 37.5)
    braco = caixa((0, 22), (33, 37.5), (-5, 5)) + caixa((14, 23.8), (37, 38.4), (-2.5, 2.5))
    peca += braco.rotate(Axis.Y, -math.degrees(ANGULOS[1]))
    peca -= cil_y(7.6, 0, 0, 23, 31)
    return peca


def dist_eixo():
    """Árvore (23) com o prato dos pesos, os pinos e os postes das molas."""
    peca = cil_y(5.0, 0, 0, FUNDO, -1) + cil_y(19, 0, 0, -17.4, -15.2)
    for s in (1, -1):
        peca += cil_y(1.4, s * PESO["pivo_r"], 0, -15.3, -10.9)
        px, pz = PESO["mola_fixa"]
        peca += cil_y(1.3, s * px, s * pz, -15.3, -11.2)
    return peca


def dist_engrenagem():
    """Engrenagem (27) na ponta de baixo, movida pela árvore de comando."""
    y0, y1 = FUNDO + 2, FUNDO + 14
    peca = cil_y(10.5, 0, 0, y0, y1)
    for i in range(13):
        a = i * 360 / 13
        pts = [polar(10, a - 9), polar(12.8, a - 4), polar(12.8, a + 4), polar(10, a + 9)]
        peca += planta(pts, y0, y1)
    peca -= cil_y(5.4, 0, 0, y0 - 1, y1 + 1)
    return peca


def contrapeso(n):
    """Regulador do avanço centrífugo (12): meia-lua que gira no pino do prato."""
    angs = [5 + i * 11 for i in range(11)]  # 5..115 graus
    pts = [polar(19.8 if a > 15 else 18.5, a) for a in angs] + [polar(9, a) for a in reversed(angs)]
    peca = planta(pts, -14.8, -11.6) + cil_y(3.8, PESO["pivo_r"], 0, -14.8, -11.6)
    peca -= cil_y(2.0, PESO["pivo_r"], 0, -16, -10)
    mx, mz = PESO["mola_movel"]
    peca += cil_y(1.2, mx, mz, -11.7, -11.1)
    return peca if n == 1 else peca.rotate(Axis.Y, 180)


def mola_peso(n):
    (ax, az), (bx, bz) = PESO["mola_fixa"], PESO["mola_movel"]
    mola = zigzague((ax, az), (bx, bz), PESO["mola_y"])
    return mola if n == 1 else mola.rotate(Axis.Y, 180)


def levante_came(graus):
    """Raio extra do came no ângulo `graus` (graus de distribuidor desde o começo do ressalto)."""
    x = (graus % 60) / CAME["abertura_graus"]
    return CAME["levante"] * math.sin(math.pi * x) if x < 1 else 0.0


def dist_came():
    """Árvore com o ressalto (10): bucha sobre o eixo, travessa dos pesos e os 6 ressaltos."""
    n = 90
    pts = [polar(CAME["raio_base"] + levante_came(360 * i / n - CAME["seguidor_graus"]), 360 * i / n) for i in range(n)]
    peca = cil_y(7.0, 0, 0, -9, 30) + planta(pts, 1, 10) + cil_y(11.5, 0, 0, -9, -7.6)
    peca -= cil_y(5.5, 0, 0, -10, 24)
    return peca


def dist_prato():
    """Prato móvel (7) que o vácuo gira, com o pino da haste e o pivô do platinado."""
    peca = tubo_y(27, 11.2, 0, 0, -2.6, -0.6)
    peca += cil_y(1.2, 0, -VAC["pino_r"], -6.4, -2.5)
    px, pz = PLAT["pivo"]
    peca += cil_y(1.2, px, pz, -0.7, 8)
    return peca


def dist_platinado():
    """Braço móvel do platinado: pivô, calço que encosta no came e o contato."""
    px, pz = PLAT["pivo"]
    # o calço é uma cunha fina: os flancos são mais íngremes que o ressalto do came
    barra = [(px, pz - 1.4), (-3.2, 13.6), (-0.5, 9.9), (0.0, 8.05), (0.5, 9.9), (3.2, 13.6), (14.5, 14.0),
             (14.5, 16.4), (-3.0, 15.8), (px, pz + 1.8)]
    peca = planta(barra, 3, 7) + cil_y(2.8, px, pz, 3, 7)
    peca += cil(1.8, (13, 5, 14.2), (13, 5, 12.7))
    peca -= cil_y(1.8, px, pz, 2, 8)
    return peca


def dist_contato():
    """Prato fixo do platinado (18): base e o contato parado."""
    peca = caixa((10, 16), (-0.1, 1.6), (9.4, 12.4)) + caixa((11, 15), (1.5, 7), (9.4, 11.1))
    peca += cil(1.8, (13, 5, 11), (13, 5, 12.4))
    return peca


def dist_condensador():
    x, z = -19.0, -8.0
    return cil_y(5.4, x, z, -0.1, 16) + cil_y(1.4, x, z, 15.9, 19) + caixa((x - 6.0, x - 4.6), (-0.1, 8), (z - 3.5, z + 3.5))


def dist_vacuo():
    """Cápsula do avanço a vácuo (14): suporte, as conchas, o furo da haste e a tomada."""
    z, y = -22.0, VAC["y"]
    peca = cil(21, (42, y, z), (52, y, z)) + cil(26, (51, y, z), (56, y, z)) + cone(23, 14, (55, y, z), (70, y, z))
    peca += cil(5, (69, y, z), (80, y, z))
    peca += varrido([(78, y, z), (86, y - 2, z - 6), (86, -22, z - 12), (76, -34, z - 20)], 3.4)
    peca += caixa((27, 43), (-14, -9.5), (z - 6, z + 6))
    peca -= cil(2.4, (41, y, z), (50, y, z))
    return peca


def dist_haste_vacuo():
    z, y = -VAC["pino_r"], VAC["y"]
    peca = tubo_y(2.9, 1.8, 0, z, y - 1.0, y + 1.0)
    peca += cil(1.2, (2.4, y, z), (44, y, z))
    return peca


# ================================================================ alternador (fig. 359)
TAMPA_R = 62.0
PASSANTES = (20.0, 160.0, 290.0)
BLOCO_Z = 117.0
PIVO_Y, PIVO_Z = -66.0, 22.0
ESTICADOR = (70.0, 14.0)
_PLANO = PLANO_CORREIA - ALT["pos"][0]
VENT_X = (29.0, 32.6)


def alt_carcaca_diant():
    """Tampa dianteira (19) em casca, com o mancal, as orelhas, o suporte no bloco e o esticador."""
    peca = cil(TAMPA_R, (4, 0, 0), (18, 0, 0)) + cone(TAMPA_R, TAMPA_R - 9, (17.9, 0, 0), (26, 0, 0))
    peca -= cil(56, (3, 0, 0), (18, 0, 0))
    for i in range(10):
        a = i * 36 + 4
        peca -= setor_x(15, 27, 29, 50, a, a + 21)
    peca += cil(17, (16, 0, 0), (28, 0, 0))
    peca -= cil(9.0, (2, 0, 0), (30, 0, 0))
    for ang in PASSANTES:  # ressaltos e cabeças dos parafusos passantes
        y, z = polar(TAMPA_R, ang)
        peca += cil(6.5, (7, y, z), (20, y, z)) + sextavado((19.5, y, z), (1, 0, 0), 9, 5)
    # orelha de baixo, pivô e suporte
    peca += prisma([(-58, -4), (-72, PIVO_Z - 11), (-76, PIVO_Z), (-72, PIVO_Z + 11), (-52, 38)], 12, plano_x(8))
    peca += cil(6, (-48, PIVO_Y, PIVO_Z), (26, PIVO_Y, PIVO_Z))
    peca += sextavado((-47, PIVO_Y, PIVO_Z), (-1, 0, 0), 17, 8) + sextavado((25, PIVO_Y, PIVO_Z), (1, 0, 0), 17, 8)
    s0, s1 = -4.0 + 8.4, 9.0 + 4
    peca += prisma([(-65, 14), (-76, 14), (-80, 30), (-66, BLOCO_Z - 8), (-24, BLOCO_Z - 8), (-24, BLOCO_Z - 22),
                    (-54, 66)], s1 - s0, plano_x(s0))
    face = Plane(origin=(0, 0, BLOCO_Z - 9), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    pontos = [(s0 - 38, -72), (s1 + 4, -72), (s1 + 4, -18), (s0 - 12, -18), (s0 - 38, -50)]
    furos = [(s0 - 28, -58), (s0 - 8, -30)]
    peca += aba(pontos, 9, face, furos, 9)
    for u, v in furos:
        peca += sextavado((u, v, BLOCO_Z - 8.5), (0, 0, -1), 14, 7) + cil(4.6, (u, v, BLOCO_Z - 9), (u, v, BLOCO_Z))
    y, z = ESTICADOR
    o0, o1 = 7.0, 19.0
    peca += prisma([(56, -8), (y + 6, z - 9), (y + 9, z), (y + 6, z + 9), (54, 34)], o1 - o0, plano_x(o0))
    dir_ = Vector(0, 64 - y, BLOCO_Z - z)
    n = Vector(0, -dir_.Z, dir_.Y).normalized() * 9
    p0, p1 = Vector(0, y, z) - dir_.normalized() * 9, Vector(0, 64, BLOCO_Z)
    braco = prisma([(p.Y, p.Z) for p in (p0 + n, p1 + n, p1 - n, p0 - n)], 6, plano_x(o1 - 1))
    d = dir_.normalized()
    for k in range(9):
        c = Vector(0, y, z) + d * (16 + k * 4)
        braco -= cil(4.5, (o1 - 3, c.Y, c.Z), (o1 + 7, c.Y, c.Z))
    peca += braco
    peca += cil(5, (o0 - 2, y, z), (o1 + 6, y, z)) + sextavado((o1 + 4.5, y, z), (1, 0, 0), 15, 8)
    peca += cil(11, (o1 - 1, 64, BLOCO_Z - 7), (o1 + 7, 64, BLOCO_Z - 7))
    peca += sextavado((o1 + 6.5, 64, BLOCO_Z - 7), (1, 0, 0), 15, 7)
    return peca


def alt_carcaca_tras():
    """Tampa traseira (1) em casca, com o mancal, os terminais e a orelha de baixo."""
    peca = cil(TAMPA_R, (-45, 0, 0), (-18.5, 0, 0)) + cone(TAMPA_R - 12, TAMPA_R, (-56, 0, 0), (-44.9, 0, 0))
    peca -= cil(56, (-49, 0, 0), (-18, 0, 0))
    for i in range(12):
        a = i * 30 + 6
        peca -= setor_x(-57, -48, 27, 45, a, a + 14)
    peca += cil(14, (-56, 0, 0), (-46, 0, 0)) + cil(21, (-63, 0, 0), (-55.5, 0, 0))
    peca -= cil(8.8, (-58, 0, 0), (-18, 0, 0))
    for y, z, r in ((34, -14, 4.5), (-8, -37, 3.5)):
        peca += cil(r + 5, (-60, y, z), (-50, y, z)) + sextavado((-59.5, y, z), (-1, 0, 0), 2 * r + 5, 5)
        peca += cil(r, (-70, y, z), (-64, y, z))
    conector = caixa((-65, -50), (-40, -24), (6, 32))
    for z in (13, 24):
        conector -= caixa((-66, -58), (-36, -28), (z - 2, z + 2))
    peca += conector
    orelha = prisma([(-58, -4), (-72, PIVO_Z - 11), (-76, PIVO_Z), (-72, PIVO_Z + 11), (-50, 40)], 11, plano_x(-42))
    orelha -= cil(6.8, (-45, PIVO_Y, PIVO_Z), (-28, PIVO_Y, PIVO_Z))
    peca += orelha
    return peca


def alt_estator():
    """Estator (9): pacote de chapas com 18 dentes e as cabeças das bobinas."""
    peca = tubo(63.5, 53, (-14, 0, 0), (0, 0, 0))
    for i in range(18):
        a = i * 20
        peca += setor_x(-14, 0, 47, 54, a, a + 9, 2)
    peca += tubo(60, 51, (-17.8, 0, 0), (-13.9, 0, 0)) + tubo(60, 51, (-0.1, 0, 0), (3.5, 0, 0))
    return peca


def alt_rotor():
    """Rotor (11): eixo, bobina de campo, as duas rodas polares com 6 garras cada e os anéis."""
    peca = cil(8, (-50, 0, 0), (55, 0, 0)) + cil(30, (-15.5, 0, 0), (-11, 0, 0)) + cil(30, (-3, 0, 0), (1.5, 0, 0))
    peca += cil(25, (-11.1, 0, 0), (-2.9, 0, 0))
    for i in range(6):
        a = i * 60
        peca += setor_x(-15.5, -11, 28, 44.5, a - 12, a + 12) + setor_x(-11.1, -2, 38, 44.5, a - 9, a + 9)
        b = a + 30
        peca += setor_x(-3, 1.5, 28, 44.5, b - 12, b + 12) + setor_x(-12, -2.9, 38, 44.5, b - 9, b + 9)
    peca += cil(11, (-36, 0, 0), (-33.4, 0, 0)) + cil(11, (-29.8, 0, 0), (-27, 0, 0))
    return peca


def alt_ponte():
    """Ponte retificadora: placa em ferradura com os 6 diodos (3 positivos e 3 negativos)."""
    peca = setor_x(-45.5, -43, 21, 50, 195, 345, 12) + setor_x(-45.5, -43, 21, 50, 55, 115, 6)
    for a in (205, 232, 259, 286, 313, 80):
        y, z = polar(40, a)
        peca += cil(4.4, (-43.2, y, z), (-37.5, y, z)) + cil(1.2, (-37.6, y, z), (-34, y, z))
    return peca.solids()


def alt_regulador():
    """Regulador de voltagem embutido, na parte de baixo da tampa traseira."""
    peca = caixa((-39, -25), (-42, -28), (12, 33))
    for z in (16, 23, 30):
        peca += caixa((-41.5, -38.9), (-37, -33), (z - 1.5, z + 1.5))
    return peca


def alt_escovas():
    """Suporte (29) com as duas escovas (28) encostadas nos anéis do rotor."""
    peca = caixa((-38, -25), (21, 40), (-8, 8))
    for x in (-34.7, -28.4):
        peca += caixa((x - 1.2, x + 1.2), (11.5, 21.2), (-3, 3))
    return peca


def alt_ventilador():
    """Ventilador (13) de chapa com 11 pás."""
    v0, v1 = VENT_X
    peca = cil(31, (v0, 0, 0), (v1, 0, 0))
    for i in range(11):
        a = i * 360 / 11
        pts = [polar(27, a - 13), polar(54, a - 12), polar(60, a + 9), polar(46, a + 8), polar(27, a + 13)]
        peca += prisma(pts, v1 - v0, plano_x(v0))
    peca -= cil(8.6, (v0 - 1, 0, 0), (v1 + 1, 0, 0))
    return peca


def alt_polia():
    """Polia (14) com o canal da correia, o colar, a arruela e a porca."""
    raio = POLIAS["alternador"][2]
    x0, x1 = _PLANO - CANAL_LARGURA / 2, _PLANO + CANAL_LARGURA / 2
    peca = cil(13, (33.2, 0, 0), (x0 + 1, 0, 0)) + aro_em_v(_PLANO, raio)
    peca -= cil(raio, (x1 - 3, 0, 0), (x1 + 1, 0, 0)) - cil(raio - 6, (x1 - 4, 0, 0), (x1 + 2, 0, 0))
    peca -= cil(raio - 10, (x1 - 4, 0, 0), (x1 + 1, 0, 0)) - cil(17, (x1 - 5, 0, 0), (x1 + 2, 0, 0))
    peca += cil(14, (x1 - 5, 0, 0), (x1 + 2, 0, 0))
    peca -= cil(8.6, (32, 0, 0), (x1 + 0.5, 0, 0))
    peca += sextavado((x1 + 1.5, 0, 0), (1, 0, 0), 21, 7)
    return peca


# ================================================================ motor de partida Bosch (fig. 360)
CARCACA_R, CARCACA_I = 44.0, 40.6
FLANGE_X = -18.0
FLANGE_ORELHAS = [(46.0, 40.0), (-40.0, -34.0)]
MANCAL_X, MANCAL_R = (-108.0, -92.0), 17.0
SOL_Y, SOL_R, SOL_X = 66.0, 20.0, (2.0, 90.0)
GARFO = PART["garfo"]
PINHAO = PART["pinhao"]


def partida_carcaca():
    """Carcaça com a tampa do lado do acionamento (9): flange, focinho, mancal, corcova e o pivô."""
    peca = tubo(CARCACA_R, CARCACA_I, (-3.1, 0, 0), (79, 0, 0))
    peca += tubo(CARCACA_R + 1.5, CARCACA_I, (3, 0, 0), (9, 0, 0)) + tubo(CARCACA_R + 1.5, CARCACA_I, (70, 0, 0), (76, 0, 0))
    for x in (18.0, 58.0):
        peca += cil(7, (x, -CARCACA_R + 2.5, 0), (x, -CARCACA_R - 2, 0))
    face = plano_x(FLANGE_X)
    pontos = [(58, 28), (58, 50), (44, 54), (14, 50), (-14, 46), (-30, 44), (-46, -22), (-52, -34), (-46, -46),
              (-30, -46), (-4, -50), (30, -36), (46, -4)]
    peca += aba(pontos, 12, face) + cil(47, (FLANGE_X, 0, 0), (-2.5, 0, 0))
    for y, z in FLANGE_ORELHAS:
        peca += cil(10, (FLANGE_X, y, z), (FLANGE_X + 13, y, z))
    # corcova da alavanca
    peca += prisma([(-38, 30), (1.6, 30), (1.6, 86), (-32, 86), (-38, 60)], 39,
                   Plane(origin=(0, 0, -19.5), x_dir=(1, 0, 0), z_dir=(0, 0, 1)))
    peca += caixa((6, 40), (40, 45.7), (-13, 13))  # apoio do solenoide
    # cavidades: da roda livre e do garfo
    peca -= cil(36, (-30, 0, 0), (-4.8, 0, 0))
    peca -= caixa((-34, 2.5), (14, 80), (-17.6, 17.6))
    peca -= cil(7.6, (-20, 0, 0), (0, 0, 0))
    # focinho aberto até o mancal
    m0, m1 = MANCAL_X
    casca = cone(25, CARCACA_R - 4, (m0 + 6, 0, 0), (FLANGE_X + 0.5, 0, 0))
    casca -= cone(18, CARCACA_R - 11, (m0 + 5, 0, 0), (FLANGE_X + 1.5, 0, 0))
    casca -= caixa((m1 - 1, FLANGE_X + 1), (-60, 60), (-60, 9))  # folga do volante e do garfo
    casca -= caixa((m1 + 6, FLANGE_X - 9), (-14, 12), (0, 60))
    casca -= cil(36, (-31, 0, 0), (-10, 0, 0))
    peca += casca
    mancal = cil(MANCAL_R, (m0, 0, 0), (m1, 0, 0)) + cil(MANCAL_R + 8, (m1 - 5, 0, 0), (m1 + 3, 0, 0))
    mancal += cil(9, (m0 - 2, 0, 0), (m0 + 1, 0, 0))
    mancal -= cil(7.6, (m0 + 1.5, 0, 0), (m1 + 4, 0, 0))
    peca += mancal
    # eixo da alavanca (10) atravessando a corcova
    px, py = GARFO["pivo"]
    peca += cil(2.8, (px, py, -18.5), (px, py, 18.5))
    for s in (-1, 1):
        peca += sextavado((px, py, s * 19.3), (0, 0, s), 8, 2)
    return furar_aba(peca, plano_x(FLANGE_X), 13, FLANGE_ORELHAS, 11.0, 17.0)


def partida_tampa_coletor():
    """Tampa anterior (22), do lado do coletor, com o mancal e os parafusos de fechamento."""
    peca = cil(CARCACA_R - 1, (79.5, 0, 0), (101, 0, 0)) + cone(CARCACA_R - 1, CARCACA_R - 10, (100, 0, 0), (107, 0, 0))
    peca += cil(13, (106, 0, 0), (110, 0, 0))
    peca -= cil(40, (79, 0, 0), (100, 0, 0))
    peca -= cil(7.6, (98, 0, 0), (107.5, 0, 0))
    for y, z in ((-24, 14), (24, -14)):
        peca += cil(6.5, (104, y, z), (109, y, z))
    return peca


def partida_induzido():
    """Rotor (15): eixo, pacote com 18 ranhuras, cabeças das bobinas e o coletor."""
    peca = cil(7, (-106, 0, 0), (105, 0, 0))
    pacote = cil(30.5, (8, 0, 0), (54, 0, 0))
    for i in range(18):
        a = i * 20
        pacote -= setor_x(7, 55, 25.5, 33, a, a + 7, 2)
    peca += pacote + cil(23, (4, 0, 0), (8.1, 0, 0)) + cil(23, (53.9, 0, 0), (61, 0, 0))
    coletor = cil(18, (66, 0, 0), (78.5, 0, 0))
    for i in range(18):
        coletor -= setor_x(65, 80, 16.5, 20, i * 20, i * 20 + 3, 1)
    peca += coletor
    return peca


def partida_bobinas():
    """Bobinas de campo (16): quatro quadros presos na carcaça."""
    saida = []
    for i in range(4):
        a = i * 90 + 6
        quadro = setor_x(2, 63, 33.4, 40.1, a, a + 78, 8) - setor_x(13, 52, 30, 42, a + 17, a + 61, 6)
        saida += quadro.solids()
    return saida


def partida_escovas():
    """Porta-escovas com as 4 escovas (20) sobre o coletor."""
    peca = tubo(39, 24, (80.3, 0, 0), (83, 0, 0))
    for i in range(4):
        escova = caixa((66.5, 81), (18.6, 25), (-5, 5))
        peca += escova.rotate(Axis.X, 45 + 90 * i)
    return peca


def partida_solenoide():
    """Solenoide (1) em cima, com o furo do núcleo, os bornes e o cabo até as bobinas."""
    x0, x1 = SOL_X
    peca = cil(SOL_R, (x0, SOL_Y, 0), (x1 - 18, SOL_Y, 0))
    peca += cil(SOL_R + 1.2, (x1 - 22, SOL_Y, 0), (x1 - 17, SOL_Y, 0))
    peca += cil(17, (x1 - 19, SOL_Y, 0), (x1, SOL_Y, 0))
    peca -= cil(9.0, (x0 - 1, SOL_Y, 0), (60, SOL_Y, 0))
    for dy, dz, r in ((9, -9, 5.0), (-8, 9, 5.0), (10, 8, 3.0)):
        peca += cil(r + 3, (x1 - 2, SOL_Y + dy, dz), (x1 + 4, SOL_Y + dy, dz))
        peca += sextavado((x1 + 3.5, SOL_Y + dy, dz), (1, 0, 0), 2 * r + 4, 5)
        peca += cil(r, (x1 + 8, SOL_Y + dy, dz), (x1 + 16, SOL_Y + dy, dz))
    pontos = [(x1 + 9, SOL_Y - 8, 9), (x1 + 17, SOL_Y - 18, 20), (x1 + 17, 36, 34), (66, 26, 43), (59, 23.5, 39.5)]
    for a, b in zip(pontos, pontos[1:]):
        peca += cil(4.5, a, b) + esfera(4.5, b)
    return peca


def partida_nucleo():
    """Núcleo do solenoide: puxado para dentro, leva a ponta de cima do garfo."""
    peca = cil(8.4, (-14, SOL_Y, 0), (40, SOL_Y, 0))
    for s in (-1, 1):
        peca += caixa((-23.5, -13.9), (SOL_Y - 5, SOL_Y + 5), sorted((s * 2.6, s * 5.4)))
    return peca


def barra_xy(a, b, largura, z0, z1):
    """Barra chata no plano xy entre os pontos a e b."""
    ax, ay, bx, by = *a, *b
    d = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / d * largura / 2, (bx - ax) / d * largura / 2
    pts = [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]
    return perfil(pts, z0, z1 - z0)


def partida_garfo():
    """Alavanca de acionamento (2): pinos na garganta do Bendix, ponte, haste e o furo do eixo."""
    (px, py), (bx, by), (sx, sy) = GARFO["pivo"], GARFO["pino_bendix"], GARFO["ponta_solenoide"]

    def na_reta(y):
        return (bx + (px - bx) * (y - by) / (py - by), y)

    peca = None
    for s in (-1, 1):
        z0, z1 = sorted((s * 21.0, s * 23.6))
        braco = barra_xy(na_reta(by - 2), na_reta(26), 3.2, z0, z1)
        braco += cil(1.6, (bx, by, s * 14.4), (bx, by, s * 21.5))
        peca = braco if peca is None else peca + braco
    peca += barra_xy(na_reta(22), na_reta(26), 3.2, -23.6, 23.6)
    peca += barra_xy(na_reta(24), (px, py), 4, -2, 2) + barra_xy((px, py), (sx, sy + 2), 3.4, -2, 2)
    peca += cil(5.5, (px, py, -3), (px, py, 3))
    peca -= cil(3.4, (px, py, -5), (px, py, 5))
    return peca


def partida_bendix():
    """Roda livre do Bendix (14): colar, garganta do garfo e o tambor dos roletes."""
    peca = cil(18, (-7, 0, 0), (-5.5, 0, 0)) + cil(13, (-13.1, 0, 0), (-6.9, 0, 0))
    peca += cil(19.4, (-18.6, 0, 0), (-13, 0, 0))
    peca -= cil(7.7, (-20, 0, 0), (-4, 0, 0))
    return peca


def partida_pinhao():
    """Pinhão de 11 dentes que engrena na cremalheira do volante (perfil de data/auxiliares.json)."""
    x0, x1 = PINHAO["x"]
    n = PINHAO["dentes"]
    pts = []
    for k in range(n):
        a = k * 360 / n
        for r, d in ((PINHAO["raio_raiz"], -PINHAO["meia_raiz_graus"]), (PINHAO["raio"], -PINHAO["meia_topo_graus"]),
                     (PINHAO["raio"], PINHAO["meia_topo_graus"]), (PINHAO["raio_raiz"], PINHAO["meia_raiz_graus"])):
            # (y, z): o ângulo do app é atan2(z, y)
            pts.append(polar(r, a + d))
    peca = prisma(pts, x1 - x0, plano_x(x0))
    peca -= cil(7.7, (x0 - 1, 0, 0), (x1 + 1, 0, 0))
    return peca
