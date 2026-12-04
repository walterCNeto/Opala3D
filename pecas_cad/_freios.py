"""Biblioteca das peças dos freios (disco, tambor e comando hidráulico).

As cotas vêm de data/freios.json, as mesmas que o app (src/freios.ts) usa na cinemática. Referencial de
cada STL: o do carro, centrado no geo.pos da peça (sem rotação): x frente, y cima, z direita. Peças "_e":
z negativo é o lado de fora do carro.

O conjunto da pinça é desenhado em (u, v, w) em volta do centro do disco (u radial até a pinça, v
tangencial, w = z do carro) e girado para o ângulo que sai das posições do disco e da pinça.
"""
import json
import math

from build123d import Axis, Plane, Pos, Vector

from _comum import RAIZ, caixa, cil, dobrado, filete, prisma, sextavado, tubo, varrido

CFG = json.loads((RAIZ / "data" / "freios.json").read_text(encoding="utf-8"))
DISCO, TAMBOR, PEDAL, MESTRE = CFG["disco"], CFG["tambor"], CFG["pedal"], CFG["mestre"]

_CD, _CP = Vector(*DISCO["centro"]), Vector(*DISCO["pinca_pos"])
ANGULO = math.degrees(math.atan2((_CP - _CD).Y, (_CP - _CD).X))
FOLGA = DISCO["folga_pastilha"]
FACE = DISCO["espessura"] / 2  # meia largura do disco
PAST_0 = FACE + FOLGA  # face de atrito da pastilha, em repouso
PAST_1, PAST_2 = PAST_0 + 5.0, PAST_0 + 10.0  # lona/placa e costas da placa
PISTAO_U, PISTAO_R = 108.0, 24.0
GUIA_U, GUIA_V = 134.0, 52.0


def plano_w(w, u=0.0, v=0.0):
    """Plano uv em w, com normal +w (também serve de plano xy)."""
    return Plane(origin=(u, v, w), x_dir=(1, 0, 0), z_dir=(0, 0, 1))


def placa(pontos, w0, w1):
    return prisma(pontos, w1 - w0, plano_w(w0))


def cil_w(r, u, v, w0, w1):
    return cil(r, (u, v, w0), (u, v, w1))


def circulo(r, n=48, cu=0.0, cv=0.0):
    return [(cu + r * math.cos(2 * math.pi * i / n), cv + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def setor(r0, r1, a0, a1, n=20):
    """Contorno de um setor de anel entre os raios r0 e r1, de a0 a a1 (graus)."""
    angs = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(r1 * math.cos(a), r1 * math.sin(a)) for a in angs] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in reversed(angs)]


def junta(pecas):
    corpo = pecas[0]
    for p in pecas[1:]:
        corpo = corpo + p
    return corpo


# ---------------------------------------------------------------- freio dianteiro a disco

def disco():
    """Disco ventilado (duas pistas e aletas) com o chapéu para fora e os 5 furos da roda."""
    r, ri = DISCO["raio"], DISCO["raio_interno"]
    pista = 6.0
    pecas = [tubo(r, ri, (0, 0, s * (FACE - pista)), (0, 0, s * FACE)) for s in (-1, 1)]
    for i in range(28):  # aletas de ventilação
        t = 360 * i / 28
        pecas.append(caixa((ri + 2, r - 4), (-2.5, 2.5), (-FACE + pista - 0.5, FACE - pista + 0.5)).rotate(Axis.Z, t))
    pecas.append(tubo(ri + 3, 66, (0, 0, -FACE), (0, 0, -FACE + pista)))  # raiz da pista de fora
    pecas.append(tubo(70, 63, (0, 0, -44), (0, 0, -FACE + 2)))  # parede do chapéu
    topo = placa(circulo(70), -52, -43)
    topo -= cil_w(24, 0, 0, -53, -42)
    for k in range(5):
        a = 2 * math.pi * k / 5
        topo -= cil_w(7, 60.3 * math.cos(a), 60.3 * math.sin(a), -53, -42)
    pecas.append(topo)
    pecas.append(tubo(33, 24, (0, 0, -61), (0, 0, -50)))  # cubo e capa do rolamento
    return junta(pecas)


def pinca():
    """Corpo da pinça flutuante: alojamento do pistão do lado de dentro, ponte e dedos do lado de fora."""
    dedos = placa(setor(88, 152, -19, 19), -PAST_2 - 9, -PAST_2 - 0.05)
    ponte = placa(setor(DISCO["raio"] + 4, 153, -17, 17), -PAST_2 - 1, 36)
    corpo = dedos + ponte
    corpo += tubo(32, PISTAO_R + 0.3, (PISTAO_U, 0, PAST_2 + 7), (PISTAO_U, 0, 47))
    corpo += cil_w(32, PISTAO_U, 0, 46, 52)
    corpo += placa(setor(126, 153, -17, 17), 28, 40)
    for s in (-1, 1):  # orelhas dos pinos-guia
        orelha = placa([(124, s * 22), (150, s * 34), (144, s * 62), (124, s * 60)], 28, 38)
        corpo += orelha - cil_w(5.2, GUIA_U, s * GUIA_V, 20, 45)
    corpo += cil_w(8, PISTAO_U + 17, 22, 50, 56)  # entrada do flexível
    corpo -= cil_w(PISTAO_R + 0.3, PISTAO_U, 0, 20, 46)
    return corpo.rotate(Axis.Z, ANGULO)


def na_pinca_pos(peca):
    """O corpo é exportado em volta do geo.pos da pinça (não do centro do disco)."""
    d = _CD - _CP
    return Pos(d.X, d.Y, 0) * peca


def suporte():
    """Suporte (cavalete) aparafusado na ponta de eixo: guia as pastilhas e leva os pinos-guia."""
    pecas = []
    for s in (-1, 1):
        braco = placa([(76, s * 33), (76, s * 70), (96, s * 72), (144, s * 61), (144, s * 45), (96, s * 33)], 14, 24)
        braco -= cil_w(6, 86, s * 61, 10, 30)
        braco -= cil_w(4.8, GUIA_U, s * GUIA_V, 10, 30)
        pecas.append(braco)
        pecas.append(placa([(90, s * 33), (136, s * 33), (136, s * 40), (90, s * 40)], 14, 24))  # batente da pastilha
    pecas.append(placa([(72, -40), (82, -40), (82, 40), (72, 40)], 25, 32))
    for s in (-1, 1):
        pecas.append(placa([(72, s * 32), (82, s * 32), (82, s * 66), (72, s * 66)], 22, 32))
    return junta(pecas).rotate(Axis.Z, ANGULO)


def pistao_pinca():
    p = cil_w(PISTAO_R, PISTAO_U, 0, PAST_2, 45)
    p -= cil_w(PISTAO_R - 5, PISTAO_U, 0, PAST_2 + 6, 46)
    p -= tubo(PISTAO_R + 2, PISTAO_R - 1.8, (PISTAO_U, 0, PAST_2 + 3), (PISTAO_U, 0, PAST_2 + 6))  # canal do guarda-pó
    return p.rotate(Axis.Z, ANGULO)


def pastilha(s):
    """s = +1 interna, -1 externa: lona de atrito e placa com as orelhas."""
    w = sorted((s * PAST_0, s * PAST_1))
    atrito = placa(setor(92, 131, -15, 15, 12), *w)
    atrito -= caixa((88, 135), (-1.5, 1.5), (min(s * PAST_0, s * (PAST_0 + 3)), max(s * PAST_0, s * (PAST_0 + 3))))
    w = sorted((s * (PAST_1 - 0.2), s * PAST_2))
    chapa = placa([(88, -32), (130, -32), (134, -22), (134, 22), (130, 32), (88, 32)], *w)
    return (atrito + chapa).rotate(Axis.Z, ANGULO)


def pinos_guia():
    pecas = []
    for s in (-1, 1):
        v = s * GUIA_V
        pecas.append(cil_w(4.6, GUIA_U, v, 14, 46))
        pecas.append(cil_w(7.5, GUIA_U, v, 42, 44.5) + sextavado((GUIA_U, v, 44.2), (0, 0, 1), 12, 6))
    return junta(pecas).rotate(Axis.Z, ANGULO)


def sangrador():
    """Parafuso de sangria no alto do alojamento do pistão."""
    u, v = PISTAO_U + 12, -14.0
    p = cil_w(4.5, u, v, 52, 53.5) + sextavado((u, v, 53), (0, 0, 1), 9, 3.5) + cil_w(2.8, u, v, 56, 58.5)
    p -= cil_w(1.2, u, v, 57, 59)
    return p.rotate(Axis.Z, ANGULO)


# ---------------------------------------------------------------- freio traseiro a tambor
# (u, v, w) = (x, y, z) relativos ao centro do tambor

RI, RL = TAMBOR["raio_interno"], TAMBOR["raio_lona"]
PX, PV = TAMBOR["pivo_sapata"]
CV, CW = TAMBOR["cilindro_v"], TAMBOR["cilindro_w"]


def tambor():
    pecas = [tubo(RI + 9, RI, (0, 0, -22), (0, 0, 30))]
    for k in range(4):  # aletas
        w = -16 + k * 12.6
        pecas.append(tubo(125, RI + 8, (0, 0, w - 2.5), (0, 0, w + 2.5)))
    face = placa(circulo(RI + 9), -30, -21)
    face -= cil_w(28, 0, 0, -31, -20)
    for k in range(5):
        a = 2 * math.pi * k / 5
        face -= cil_w(7, 60.3 * math.cos(a), 60.3 * math.sin(a), -31, -20)
    pecas.append(face)
    pecas.append(tubo(42, 28, (0, 0, -44), (0, 0, -28)))
    return junta(pecas)


def espelho():
    prato = tubo(RI - 2, 47, (0, 0, 27), (0, 0, 31.5))
    prato += tubo(122, RI - 4, (0, 0, 31), (0, 0, 35))
    prato -= cil_w(7, 0, CV, 20, 40)  # passagem do niple do cilindro
    prato -= cil_w(6, -49, -65, 20, 40)  # passagem do cabo do estacionamento
    pecas = [prato, cil_w(4, 0, 98, 9, 28)]  # pino de ancoragem
    pecas.append(cil_w(7, 0, 98, 26, 29))
    for s in (-1, 1):  # ressaltos e hastes de retenção das sapatas
        pecas.append(cil_w(2.2, s * 87, 0, 3, 28) + cil_w(5, s * 87, 0, 2, 4))
    for a in (35, 145, 215, 325):  # parafusos na ponta do eixo
        x, y = 62 * math.cos(math.radians(a)), 62 * math.sin(math.radians(a))
        pecas.append(sextavado((x, y, 31), (0, 0, 1), 13, 6))
    return junta(pecas)


def sapata(s):
    """s = +1 primária (da frente), -1 secundária: alma, mesa curva e a lona rebitada."""
    fora = [(97 * math.cos(math.radians(-62 + 124 * i / 24)), 97 * math.sin(math.radians(-62 + 124 * i / 24))) for i in range(25)]
    dentro = [(80 * math.cos(math.radians(50 - 100 * i / 20)), 80 * math.sin(math.radians(50 - 100 * i / 20))) for i in range(21)]
    # as pontas retas encostam no pistão (em cima) e no regulador (embaixo)
    contorno = [(PX + 0.2, PV - 6), *fora, (30.2, 90), (30.2, 73), *dentro, (PX + 0.2, PV + 7)]
    alma = placa(contorno, 5, 9)
    alma -= cil_w(5.2, 87, 0, 0, 12)
    mesa = placa(setor(96.5, 100.2, -58, 62, 30), -9, 23)
    lona = placa(setor(100, RL, -52, 55, 30), -7, 21)
    p = alma + mesa + lona
    return p if s > 0 else p.mirror(Plane.YZ)


def cilindro_roda():
    corpo = tubo(11, 7.2, (-23, CV, CW), (23, CV, CW))
    corpo += caixa((-10, 10), (CV - 11, CV + 11), (CW + 6, CW + 19)) - cil((7.2), (-24, CV, CW), (24, CV, CW))
    corpo += cil_w(6, 0, CV, CW + 16, 38)  # niple de entrada, através do espelho
    corpo += sextavado((0, CV, 35), (0, 0, 1), 13, 7)
    corpo += cil_w(3, 9, CV + 6, CW + 16, 38) + sextavado((9, CV + 6, 36), (0, 0, 1), 7, 4)  # sangria
    return corpo


def pistao_cil(s):
    p = cil(7.0, (s * 4, CV, CW), (s * 18, CV, CW))
    p += cil(4.0, (s * 17, CV, CW), (s * 30, CV, CW))
    p -= tubo(8, 5.6, (s * 8, CV, CW), (s * 11, CV, CW))  # canal da gaxeta
    return p


def coifa(s):
    return tubo(12.2, 4.3, (s * 23.05, CV, CW), (s * 26, CV, CW)) + tubo(9.5, 4.3, (s * 25.8, CV, CW), (s * 28, CV, CW))


def mola(cfg, w, r=3.6, fio=0.95):
    """Mola helicoidal horizontal entre as duas sapatas, com os ganchos retos."""
    v, meio = cfg["v"], cfg["meio_vao"]
    corpo = meio - 16
    pecas = []
    n = int(corpo * 2 / 4.2)
    for i in range(n):  # espiras como anéis inclinados: leve e legível
        x = -corpo + (i + 0.5) * 2 * corpo / n
        pecas.append(tubo(r, r - 2 * fio, (x - fio, v, w), (x + fio, v, w)))
    pecas.append(cil(0.8, (-corpo, v + r - 1.15, w), (corpo, v + r - 1.15, w)))
    for s in (-1, 1):
        pecas.append(cil(1.4, (s * (corpo - 1), v + r - 1.15, w), (s * (meio + 2), v, w)))
        pecas.append(cil(2.2, (s * meio, v, w - 8), (s * meio, v, w + 2)))
    return junta(pecas)


def regulador():
    """Extensor das sapatas com a roda estrelada e a alavanquinha do ajuste automático."""
    pecas = [cil(4.2, (-27, PV, 7), (27, PV, 7))]
    for s in (-1, 1):
        for w in (3.2, 9.4):  # garfos que abraçam as almas
            pecas.append(caixa((min(s * 26, s * PX), max(s * 26, s * PX)), (PV - 6, PV + 6), (w, w + 1.6)))
        pecas.append(caixa((min(s * 25, s * 28), max(s * 25, s * 28)), (PV - 6, PV + 6), (3.2, 11)))
    estrela = []
    for k in range(40):
        a = math.pi * k / 20
        rr = 10.5 if k % 2 == 0 else 8.2
        estrela.append((rr * math.cos(a), rr * math.sin(a)))
    pecas.append(prisma(estrela, 6, Plane(origin=(7, PV, 7), x_dir=(0, 1, 0), z_dir=(1, 0, 0))))
    pecas.append(caixa((8, 12), (PV + 9.5, PV + 28), (11, 13)))
    pecas.append(cil_w(3, 10, PV + 27, 11, 16))
    return junta(pecas)


def alavanca_estac():
    """Alavanca do estacionamento presa à sapata secundária, com a ponta do cabo que sai pelo espelho."""
    chapa = placa([(-52, 68), (-42, 62), (-60, 30), (-62, -20), (-44, -62), (-48, -71), (-56, -66), (-74, -22), (-72, 32)], 17, 20)
    chapa += cil_w(5, -51, 60, 8.8, 21)  # pino no alto da sapata
    chapa += cil_w(2.6, -49, -65, 19, 40) + cil_w(4.5, -49, -65, 37, 41)
    return chapa


# ---------------------------------------------------------------- comando

def pedal():
    px, py, pz = PEDAL["pivo"]
    zh, zs, bh = PEDAL["z_haste"] - pz, PEDAL["z_sapata"] - pz, PEDAL["braco_haste"]
    jx, jy = PEDAL["joelho"][0] - px, PEDAL["joelho"][1] - py
    sx, sy = PEDAL["sapata"][0] - px, PEDAL["sapata"][1] - py
    p = cil(10, (0, 0, zh - 12), (0, 0, zs + 10))
    p += caixa((-8, 8), (-bh - 8, 0), (zh - 17, zh - 9)) + cil(5, (0, -bh, zh - 18), (0, -bh, zh + 8))  # braço da haste
    for a, b in (((0, 0), (jx, jy)), ((jx, jy), (sx + 6, sy + 12))):
        p += cil(7.5, (a[0], a[1], zs), (b[0], b[1], zs))
        p += cil(8, (b[0], b[1], zs - 8), (b[0], b[1], zs + 8))
    sapata = caixa((-8, 8), (-30, 30), (-27, 27)).rotate(Axis.Z, -22)
    return p + Pos(sx, sy, zs) * filete(sapata.solids()[0], raio=3.0)


def haste():
    """Haste do servo: olhal no braço do pedal e o êmbolo que entra no hidrovácuo."""
    fim = MESTRE["pos"][0] - 75 - 150 + 40 - PEDAL["pivo"][0]  # 40 mm dentro do servo
    p = tubo(11, 5.3, (0, 0, -8), (0, 0, 8))
    p += cil(5.5, (9, 0, 0), (fim, 0, 0)) + sextavado((30, 0, 0), (1, 0, 0), 17, 10)
    p += cil(9, (fim - 65, 0, 0), (fim - 40, 0, 0))  # coifa na parede corta-fogo
    return p


def servo_furo(corpo):
    return corpo - cil(10, (-76, 0, 0), (-5, 0, 0))


def _pistao_mestre(x0, x1):
    p = cil(MESTRE["raio_furo"] - 0.3, (x0, 0, 0), (x1, 0, 0))
    p -= tubo(13, 7.5, (x0 + 8, 0, 0), (x1 - 9, 0, 0))  # corpo rebaixado entre as gaxetas
    return p


def pistao_primario():
    x0, x1 = MESTRE["pistao_primario"]
    return _pistao_mestre(x0, x1) + cil(3, (x1 - 1, 0, 0), (x1 + 6, 0, 0))


def pistao_secundario():
    x0, x1 = MESTRE["pistao_secundario"]
    p = _pistao_mestre(x0, x1)
    for k in range(7):  # mola de retorno à frente
        x = x1 + 2 + k * 3.4
        p += tubo(8.5, 6.8, (x, 0, 0), (x + 1.4, 0, 0))
    return p + cil(1, (x1 - 1, 7.6, 0), (x1 + 24, 7.6, 0))


def valvula():
    dx, dy, dz = CFG["valvula"]["dim"]
    p = filete(caixa((-dx / 2 + 8, dx / 2 - 8), (-dy / 2 + 4, dy / 2 - 4), (-dz / 2 + 4, dz / 2 - 4)).solids()[0], raio=3.0)
    p += cil(12, (-dx / 2, 0, 0), (-dx / 2 + 9, 0, 0)) + sextavado((dx / 2 - 9, 0, 0), (1, 0, 0), 19, 9)
    for x in (-15, 7, 20):  # tomadas de cima e de baixo
        p += sextavado((x, dy / 2 - 5, 0), (0, 1, 0), 11, 7)
    for x in (-7, 20):
        p += sextavado((x, -dy / 2 + 5, 0), (0, -1, 0), 11, 7)
    return p + cil(2.5, (0, 0, dz / 2 - 5), (0, 0, dz / 2 + 4))


def _local(p, origem):
    return tuple(Vector(*p) - Vector(*origem))


def tubos(pid):
    trechos = CFG["tubos"][pid]
    origem = trechos[0][0]
    pecas = []
    for t in trechos:
        pontos = [_local(p, origem) for p in t]
        pecas.append(dobrado(pontos, 14, 3.0) if len(pontos) > 2 else cil(3.0, pontos[0], pontos[1]))
        for a, b in ((pontos[0], pontos[1]), (pontos[-1], pontos[-2])):  # porcas das pontas
            d = (Vector(*b) - Vector(*a)).normalized()
            pecas.append(sextavado(tuple(Vector(*a)), tuple(d), 9, 8))
    return junta(pecas)


def flexivel(pid):
    f = CFG["flexiveis"][pid]
    a = f["chassi"]
    pontos = [_local(p, a) for p in (a, *f["caminho"], f["roda"])]
    p = varrido(pontos, f["raio"])
    for i, j in ((0, 1), (-1, -2)):
        d = (Vector(*pontos[j]) - Vector(*pontos[i])).normalized()
        q = Vector(*pontos[i])
        p += cil(6.5, tuple(q - d * 2), tuple(q + d * 10)) + sextavado(tuple(q + d * 3), tuple(d), 13, 6)
    return p


