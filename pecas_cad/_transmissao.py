"""Biblioteca das peças internas da transmissão (embreagem, câmbio, diferencial).

As cotas vêm de data/transmissao.json, as mesmas que o app (src/transmissao.ts) usa na cinemática.
Referencial de cada STL: o do carro, centrado em `origem` (o geo.pos da peça; sem rotação):
x frente, y cima, z direita.

Engrenagens: contorno de dentes trapezoidais ("contáveis"), com a fase de cada uma calculada para
que o par engrene no repouso (`fase_engrena`). Ângulos medidos de +y para +z em torno do eixo x
(o sentido positivo da rotação de three.js em x).
"""
import json
import math

from build123d import Axis, Face, Plane, Vector, Wire, revolve

from _comum import RAIZ, caixa, cil, prisma, principal as _principal, secoes, sextavado

CFG = json.loads((RAIZ / "data" / "transmissao.json").read_text(encoding="utf-8"))
EIXO_Y = CFG["eixo"]["y"]
C_EMB, C_CAM, C_DIF = CFG["embreagem"], CFG["cambio"], CFG["diferencial"]

# ---------------------------------------------------------------- câmbio: geometria das engrenagens
SEC_Y, SEC_Z = C_CAM["secundario"]
ENTRE_EIXOS = math.hypot(SEC_Y, SEC_Z)
PSI = math.atan2(SEC_Z, SEC_Y)  # direção do eixo principal para o secundário
D = C_CAM["dentes"]
ZP, ZC0 = D["piloto"], D["sec_entrada"]
ZO = {1: D["g1"][0], 2: D["g2"][0], 3: D["g3"][0]}
ZC = {1: D["g1"][1], 2: D["g2"][1], 3: D["g3"][1]}
ZOR, ZCR = D["re"]
ZI = D["intermediaria"]
MOD_RE = C_CAM["modulo_re"]  # módulo do trio da ré (mm)
RAIO_RE = {"o": MOD_RE * ZOR / 2, "c": MOD_RE * ZCR / 2, "i": MOD_RE * ZI / 2}


def raios_par(za, zb):
    """Raios primitivos de um par entre o eixo principal e o secundário (distância fixa)."""
    return ENTRE_EIXOS * za / (za + zb), ENTRE_EIXOS * zb / (za + zb)


def fase_engrena(fase1, z1, psi12, z2):
    """Fase (centro do dente 0) da engrenagem 2, vista da 1 na direção psi12, para engrenar com ela."""
    p1 = 2 * math.pi / z1
    desvio = (fase1 + p1 / 2 - psi12) % p1
    return psi12 + math.pi - desvio * z1 / z2


def intermediaria_pos():
    """(y, z) do eixo da intermediária da ré: no triângulo dos três eixos, do lado de baixo."""
    d1, d2 = RAIO_RE["o"] + RAIO_RE["i"], RAIO_RE["c"] + RAIO_RE["i"]
    t = (d1 ** 2 - d2 ** 2 + ENTRE_EIXOS ** 2) / (2 * ENTRE_EIXOS)
    h = math.sqrt(d1 ** 2 - t ** 2)
    ux, uz = SEC_Y / ENTRE_EIXOS, SEC_Z / ENTRE_EIXOS
    return (t * ux - h * uz, t * uz + h * ux)  # perpendicular (-uz, ux): do lado de baixo


INT_Y, INT_Z = intermediaria_pos()


def fases():
    """Fase de cada engrenagem no repouso (todas engrenadas)."""
    f = {}
    f["c0"] = PSI + math.pi
    f["piloto"] = fase_engrena(f["c0"], ZC0, PSI + math.pi, ZP)
    for g in (1, 2, 3):
        f[f"c{g}"] = PSI + math.pi
        f[f"o{g}"] = fase_engrena(f[f"c{g}"], ZC[g], PSI + math.pi, ZO[g])
    psi_ci = math.atan2(INT_Z - SEC_Z, INT_Y - SEC_Y)
    f["cr"] = psi_ci
    f["i"] = fase_engrena(f["cr"], ZCR, psi_ci, ZI)
    psi_io = math.atan2(-INT_Z, -INT_Y)
    f["or"] = fase_engrena(f["i"], ZI, psi_io, ZOR)
    return f


FASE = fases()

# ---------------------------------------------------------------- primitivos


def plano_x(x, cy=0.0, cz=0.0):
    """Plano yz em x (u = y, v = z), normal para a frente, com a origem em (cy, cz)."""
    return Plane(origin=(x, cy, cz), x_dir=(0, 1, 0), z_dir=(1, 0, 0))


def estrela(z, rp, fase, add=1.0, ded=1.25):
    """Contorno (u, v) de uma engrenagem reta de z dentes e raio primitivo rp (módulo = 2rp/z)."""
    m = 2 * rp / z
    p = 2 * math.pi / z
    rt, rr = rp + add * m, rp - ded * m
    pts = []
    for j in range(z):
        c = fase + j * p
        for da, r in ((-0.30, rr), (-0.15, rt), (0.15, rt), (0.30, rr)):
            a = c + da * p
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def engrenagem(z, rp, x0, x1, fase, cy=0.0, cz=0.0, furo=None):
    """Engrenagem reta entre x0 e x1, com o centro em (cy, cz) e furo central opcional."""
    g = prisma(estrela(z, rp, fase), x1 - x0, plano_x(x0, cy, cz))
    if furo:
        g -= cil(furo, (x0 - 1, cy, cz), (x1 + 1, cy, cz))
    return g


def eixo_x(r, x0, x1, cy=0.0, cz=0.0):
    return cil(r, (x0, cy, cz), (x1, cy, cz))


def perfil_revolvido(pontos):
    """Sólido de revolução em torno do eixo x do referencial do carro (y = z = 0) a partir de
    (x, raio); fecha o polígono sozinho."""
    face = Face(Wire.make_polygon([Vector(x, r, 0) for x, r in pontos], close=True))
    return revolve(face, axis=Axis.X)


def cone_dentado(eixo, apice, z, l0, l1, fase, e1, rp_por_l, sentido=1, add=1.0, ded=1.25):
    """Engrenagem cônica reta: loft de dois contornos semelhantes (semelhança em torno do ápice).
    `eixo`: vetor unitário do eixo; `e1`: referência (unitária, ⟂ ao eixo) do ângulo 0; `rp_por_l`:
    sen(semiângulo do cone primitivo); o dente cresce de l0 a l1 (distância ao ápice)."""
    eixo, e1 = Vector(*eixo), Vector(*e1)
    e2 = eixo.cross(e1)
    ap = Vector(*apice)
    sen_d = rp_por_l
    cos_d = math.sqrt(1 - sen_d ** 2)
    delta = math.asin(sen_d)
    p = 2 * math.pi / z
    # os cones de topo e de raiz têm o mesmo ápice do primitivo: os contornos de dois l são semelhantes
    theta_a = math.atan(add * 2 * sen_d / z)
    theta_f = math.atan(ded * 2 * sen_d / z)

    def contorno(l):
        a = l * cos_d
        r_tip, r_root = a * math.tan(delta + theta_a), a * math.tan(delta - theta_f)
        pts = []
        for j in range(z):
            c = fase + j * p
            for da, r in ((-0.30, r_root), (-0.15, r_tip), (0.15, r_tip), (0.30, r_root)):
                ang = sentido * (c + da * p)
                pts.append(ap + eixo * a + e1 * (r * math.cos(ang)) + e2 * (r * math.sin(ang)))
        return pts

    return secoes(contorno(l0), contorno(l1))


def anel_x(x0, x1, r_ext, r_int):
    return cil(r_ext, (x0, 0, 0), (x1, 0, 0)) - cil(r_int, (x0 - 1, 0, 0), (x1 + 1, 0, 0))


def principal(pid, construir, varios=True):
    """Exporta a peça (referencial local: o do carro centrado no geo.pos; vários corpos por padrão)."""
    _principal(pid, construir, varios)


def ex(x):
    """x do carro -> x local da embreagem (geo.pos x = pos_x)."""
    return x - C_EMB["pos_x"]


# ---------------------------------------------------------------- câmbio: posições (x local do câmbio)
X = C_CAM["x"]
TR = C_CAM["trilhos"]
R_LUVA_INT, R_LUVA_EXT, R_LUVA_FUNDO = 36.5, 48.0, 42.0  # sincronizadores


def garfo_haste(x0, x1, z_trilho, x_garfo, r_canal=R_LUVA_FUNDO, esp=8.0, r_haste=5.0):
    """Haste de mudança (x0..x1 no alto da caixa) com o garfo em C que abraça o canal da luva em x_garfo."""
    y = TR["y"]
    a = math.radians(100)
    n = 14
    angs = [-a + 2 * a * i / n for i in range(n + 1)]
    ro, ri = r_canal + 8.0, r_canal + 0.5
    contorno = [(ro * math.cos(t), ro * math.sin(t)) for t in angs] + \
               [(ri * math.cos(t), ri * math.sin(t)) for t in reversed(angs)]
    peca = prisma(contorno, esp, plano_x(x_garfo - esp / 2))
    peca += caixa((x_garfo - esp / 2, x_garfo + esp / 2), (r_canal + 4, y - 6), (-8, 8))
    peca += caixa((x_garfo - esp / 2, x_garfo + esp / 2), (y - 9, y + 9), (min(0, z_trilho) - 8, max(0, z_trilho) + 8))
    peca += eixo_x(r_haste, x0, x1, y, z_trilho)
    peca += eixo_x(r_haste + 4, x_garfo - 6, x_garfo + 6, y, z_trilho)
    for dx in (-18, 0, 18):  # entalhes (travas)
        peca -= eixo_x(r_haste + 0.1, x_garfo + dx + 25 - 1.5, x_garfo + dx + 25 + 1.5, y, z_trilho) \
            - eixo_x(r_haste - 1.6, x_garfo + dx + 25 - 2, x_garfo + dx + 25 + 2, y, z_trilho)
    return peca


# ---------------------------------------------------------------- diferencial (referencial: o do eixo, origem no centro)
DD = C_DIF["dentes"]
ZR, ZPN, ZS, ZPL = DD["coroa"], DD["pinhao"], DD["satelite"], DD["planetaria"]
INCL = math.radians(C_DIF["inclinacao_pinhao_graus"])
SEN_COROA = ZR / math.hypot(ZR, ZPN)  # seno do semiângulo do cone primitivo da coroa
SEN_PINHAO = ZPN / math.hypot(ZR, ZPN)
SEN_PLAN = ZPL / math.hypot(ZPL, ZS)
SEN_SAT = ZS / math.hypot(ZPL, ZS)
L_COROA = (88.0, 114.0)  # distância ao ápice, dos dentes da coroa e do pinhão
L_PLAN = (36.0, 50.0)  # idem, dos satélites e planetárias
EIXO_PINHAO = (math.cos(INCL), math.sin(INCL), 0.0)
