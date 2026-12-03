"""Geradores das peças elétricas e do chicote (lote 14), usados pelo gerar_pecas.py.

Formas estimadas, no referencial local de geo (mm; sem rotação: x frente, y cima, z direita). Os
tubos do chicote saem das polilinhas do data/chicote.json (tools/lote14.py), uma cor por código.
Um gerador pode criar sub-nodes em m.filhos: {nome: Malha}, na mesma origem da peça.
"""
import json
import math
from pathlib import Path

from mathutils import Vector

CHICOTE = json.loads((Path(__file__).resolve().parent.parent / "data" / "chicote.json").read_text(encoding="utf-8"))
SEG_FIO = 6


def linear(hexa):
    """"#rrggbb" (sRGB) → cor linear do Blender."""
    c = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def material_do_fio(codigo):
    return f"fio_{CHICOTE['legenda'][codigo]['cor'][1:]}"


def _liso(cor, metal=0.0, rug=0.5):
    return dict(asset=None, cor=linear(cor), metal=metal, rug=rug)


# materiais sem textura (os nomes começam em "el_" ou "fio_")
MATERIAIS = {
    "el_plastico": _liso("#202226", 0.0, 0.55),
    "el_baquelite": _liso("#4a2c1d", 0.0, 0.45),
    "el_metal": _liso("#b9bec4", 0.85, 0.35),
    "el_latao": _liso("#c8a24a", 0.9, 0.35),
    "el_branco": _liso("#e9ecef", 0.1, 0.25),
    "el_vermelho": _liso("#a3140f", 0.1, 0.25),
    "el_ambar": _liso("#e08a12", 0.1, 0.25),
    "el_azul": _liso("#2f6fd0", 0.0, 0.4),
    "el_verde": _liso("#2e9e57", 0.0, 0.4),
    **{material_do_fio(c): _liso(v["cor"], 0.0, 0.6) for c, v in CHICOTE["legenda"].items()},
}


def V(*a):
    return Vector(a)


def bornes(m, pontos, eixo="x", d=12.0):
    for p in pontos:
        m.cilindro(3.2, -d / 2, d / 2, "el_latao", eixo, p, 8, 0.6)


# amperagem → cor da lâmina (padrão das lâminas antigas, estimado)
COR_FUSIVEL = ("el_azul", "el_baquelite", "el_azul", "el_azul", "el_branco", "el_azul", "el_azul", "el_baquelite",
               "el_baquelite")


def caixa_fusiveis(m, geo, mat, ctx):
    """Caixa na lateral esquerda sob o painel, com as 9 lâminas de frente para o habitáculo (-x)."""
    dx, dy, dz = geo["dim"]
    m.caixa((dx - 12, dy, dz), (6, 0, 0), "el_plastico", 4)
    passo = (dz - 14) / 9
    for i in range(9):
        z = -dz / 2 + 7 + passo * (i + 0.5)
        for y in (-27, 27):  # molas de contato
            m.caixa((10, 8, passo * 0.7), (-dx / 2 + 10, y, z), "el_latao", 1)
        f = type(m)()
        f.caixa((7, 46, passo * 0.42), (-dx / 2 + 6, 0, z), COR_FUSIVEL[i], 1.5)
        for y in (-27, 27):
            f.caixa((9, 8, passo * 0.5), (-dx / 2 + 7, y, z), "el_metal", 1)
        m.filhos[f"fusivel_{i + 1}"] = f


def chave_ignicao(m, geo, mat, ctx):  # eixo z: sai pela direita da coluna
    m.cilindro(16, -22, 6, "el_metal", "z", seg=24)
    m.cilindro(12, 5, 14, "el_plastico", "z", seg=20)
    m.caixa((3, 12, 9), (0, 0, 17), "el_latao", 1)


def painel_instrumentos(m, geo, mat, ctx):
    """Cuba com a face voltada para o motorista (-x): velocímetro, medidores e luzes-espia."""
    dx, dy, dz = geo["dim"]
    m.caixa((dx - 8, dy, dz), (4, 0, 0), "el_plastico", 12)
    face = -dx / 2 + 7
    for z, r in ((0.0, 34.0), (-100.0, 28.0), (100.0, 28.0)):
        m.anel(r - 4, r, face - 7, face + 1, "el_metal", "x", (0, 0, z), 28)
        m.cilindro(r - 4, face - 2, face + 1, "el_baquelite", "x", (0, 0, z), 28, 0.5)
        m.caixa((2, r * 0.75, 2.5), (face - 4, r * 0.25, z + r * 0.18), "el_vermelho", 0)
    for z, cor in ((-58, "el_vermelho"), (-45, "el_vermelho"), (45, "el_verde"), (58, "el_azul")):
        m.cilindro(4.5, face - 5, face + 1, cor, "x", (0, 28, z), 10, 1)


def interruptor(m, geo, mat, ctx):  # botão de puxar, saindo para trás (-x)
    dx, dy, _ = geo["dim"]
    m.cilindro(dy / 2, -dx / 2 + 16, dx / 2, "el_plastico", "x", seg=20)
    m.cilindro(dy / 2 - 3, -dx / 2 + 11, -dx / 2 + 17, "el_metal", "x", seg=6)
    m.cilindro(4, -dx / 2 + 5, -dx / 2 + 12, "el_metal", "x", seg=10)
    m.cilindro(10, -dx / 2, -dx / 2 + 7, "el_plastico", "x", seg=20, chanfro=3)
    bornes(m, [(dx / 2 - 2, 8, -6), (dx / 2 - 2, -8, 6)])


def acendedor(m, geo, mat, ctx):
    dx, dy, _ = geo["dim"]
    m.cilindro(dy / 2 - 2, -dx / 2 + 9, dx / 2, "el_metal", "x", seg=20)
    m.anel(dy / 2 - 6, dy / 2, -dx / 2 + 6, -dx / 2 + 11, "el_metal", "x", seg=24)
    m.cilindro(9, -dx / 2, -dx / 2 + 10, "el_plastico", "x", seg=18, chanfro=3)


def comutador_farol(m, geo, mat, ctx):  # botão de pé no assoalho
    dx, dy, _ = geo["dim"]
    m.caixa((dx, 5, dx), (0, -dy / 2 + 2.5, 0), "el_metal", 1.5)
    m.cilindro(21, -dy / 2 + 4, 6, "el_metal", seg=24)
    m.cilindro(9, 5, 13, "el_metal", seg=14)
    m.cilindro(15, 12, dy / 2, "el_plastico", seg=24, chanfro=4)


def motor_limpador(m, geo, mat, ctx):
    dx, _, dz = geo["dim"]
    r = dx / 2 - 4
    m.cilindro(r, -dz / 2, dz / 2 - 56, "el_metal", "z", seg=28, chanfro=7)
    m.cilindro(r * 0.9, -dz / 2 + 14, -dz / 2 + 22, "el_plastico", "z", seg=28)
    m.caixa((dx - 6, r * 1.9, 56), (0, 0, dz / 2 - 28), "el_plastico", 14)
    m.cilindro(7, r * 0.9, r + 8, "el_latao", "y", (6, 0, dz / 2 - 26), 12)  # eixo da manivela
    m.caixa((14, 5, 52), (6, r + 6, dz / 2 - 50), "el_metal", 2)
    bornes(m, [(-r, -8, -dz / 2 + 24), (-r, -8, -dz / 2 + 36)])


def regulador(m, geo, mat, ctx):  # preso na parede corta-fogo
    dx, dy, dz = geo["dim"]
    m.caixa((5, dy, dz), (-dx / 2 + 2.5, 0, 0), "el_metal", 1)
    m.caixa((dx - 8, dy - 22, dz - 26), (4, 0, 0), "el_plastico", 7)
    for s in (-1, 1):
        m.cilindro(5, -dx / 2 + 4, -dx / 2 + 10, "el_latao", "x", (0, s * (dy / 2 - 6), s * (dz / 2 - 8)), 6)
    bornes(m, [(6, dy / 2 - 9, z) for z in (-24, 0, 24)], "y")


def sensor(m, geo, mat, ctx):
    """Interruptor ou bulbo roscado: o eixo é o lado maior da caixa; a rosca fica do lado do motor."""
    dim = geo["dim"]
    k = max(range(3), key=lambda i: dim[i])
    eixo = "xyz"[k]
    h, r = dim[k] / 2, min(dim[i] for i in range(3) if i != k) / 2
    # rosca no lado voltado para dentro: -x à frente do cabeçote, -z no lado direito, +z no esquerdo
    fora = -1.0 if eixo == "z" and geo["pos"][2] < 0 else 1.0

    def trecho(raio, a, b, material, seg=20):
        h0, h1 = sorted((fora * a, fora * b))
        m.cilindro(raio, h0, h1, material, eixo, seg=seg)

    trecho(r * 0.6, -h, -h * 0.35, "el_latao")
    trecho(r, -h * 0.45, h * 0.15, "el_latao", 6)
    trecho(r * 0.75, h * 0.1, h * 0.65, "el_plastico")
    trecho(r * 0.28, h * 0.6, h, "el_latao", 10)


def boia(m, geo, mat, ctx):  # tampa do medidor sobre o flange do tanque
    dx, dy, _ = geo["dim"]
    m.cilindro(dx / 2, -dy / 2, -dy / 2 + 5, "el_metal", seg=28, chanfro=1)
    m.cilindro(dx * 0.28, -dy / 2 + 4, dy / 2 - 2, "el_plastico", seg=20)
    bornes(m, [(0, dy / 2 - 3, -6), (0, dy / 2 - 3, 6)], "y", 6)


def pisca(m, geo, mat, ctx):
    dx, dy, _ = geo["dim"]
    m.cilindro(dx / 2, -dy / 2, dy / 2 - 10, "el_metal", seg=28, chanfro=5)
    m.cilindro(dx / 2 - 5, dy / 2 - 11, dy / 2 - 5, "el_plastico", seg=24)
    bornes(m, [(x, dy / 2 - 4, 0) for x in (-9, 9)], "y", 8)


def chave_seta(m, geo, mat, ctx):  # alavanca para a esquerda (-z), com o corpo junto à coluna
    _, _, dz = geo["dim"]
    m.cilindro(11, dz / 2 - 24, dz / 2, "el_plastico", "z", seg=18)
    m.cilindro(4.5, -dz / 2 + 24, dz / 2 - 22, "el_metal", "z", seg=12)
    m.cilindro(8, -dz / 2, -dz / 2 + 28, "el_plastico", "z", seg=16, chanfro=4)


def rele(m, geo, mat, ctx):
    dx, dy, dz = geo["dim"]
    m.caixa((dx, 5, dz), (0, -dy / 2 + 2.5, 0), "el_metal", 1)
    m.caixa((dx - 18, dy - 17, dz - 10), (0, -3, 0), "el_plastico", 6)
    bornes(m, [(x, dy / 2 - 7, 0) for x in (-14, 0, 14)], "y")


def botao_buzina(m, geo, mat, ctx):  # eixo y = eixo da coluna, para o motorista
    r, h = geo["r"], geo["h"]
    m.cilindro(r, -h / 2, h / 2 - 4, "el_plastico", seg=40, chanfro=3)
    m.anel(r * 0.55, r * 0.66, h / 2 - 5, h / 2 - 1, "el_metal", seg=40)
    m.cilindro(r * 0.28, h / 2 - 5, h / 2, "el_metal", seg=28, chanfro=1.5)


def buzina(m, geo, mat, ctx):  # corneta caracol de frente (+x)
    dx, dy, _ = geo["dim"]
    r = dy / 2
    m.cilindro(r, -4, dx / 2 - 10, "el_plastico", "x", seg=32, chanfro=6)
    m.anel(r * 0.72, r * 0.92, dx / 2 - 11, dx / 2 - 4, "el_plastico", "x", seg=32)
    m.cilindro(r * 0.34, dx / 2 - 11, dx / 2, "el_metal", "x", seg=24, chanfro=3)
    m.cilindro(r * 0.62, -dx / 2 + 10, -3, "el_metal", "x", seg=28, chanfro=5)
    m.caixa((10, r * 1.3, 18), (-dx / 2 + 5, r * 0.3, 0), "el_metal", 2)
    bornes(m, [(-dx / 2 + 14, -r * 0.35, z) for z in (-9, 9)])


def luz(m, geo, mat, ctx):
    """Plafonier ou lâmpada de serviço: base escura e a lente na maior face."""
    dx, dy, dz = geo["dim"]
    if dy <= min(dx, dz):  # teto: lente para baixo
        m.caixa((dx, dy * 0.4, dz), (0, dy * 0.3, 0), "el_metal", 2)
        m.caixa((dx - 14, dy * 0.7, dz - 12), (0, -dy * 0.15, 0), "el_branco", 5)
    else:  # cofre e porta-malas: copo com a lente para trás
        m.caixa((dx * 0.4, dy, dz), (dx * 0.3, 0, 0), "el_metal", 2)
        m.caixa((dx * 0.7, dy - 8, dz - 18), (-dx * 0.15, 0, 0), "el_branco", 7)


def porta(m, geo, mat, ctx):  # pino do interruptor para fora do carro
    _, dy, dz = geo["dim"]
    fora = math.copysign(1.0, geo["pos"][2])

    def trecho(r, a, b, material, seg=16):
        h0, h1 = sorted((fora * a, fora * b))
        m.cilindro(r, h0, h1, material, "z", seg=seg, chanfro=1)

    trecho(dy / 2, -dz / 2, dz / 2 - 12, "el_metal")
    trecho(dy / 2 - 2, dz / 2 - 13, dz / 2 - 8, "el_metal", 6)
    trecho(5, dz / 2 - 9, dz / 2, "el_plastico")


def cabo_fusivel(m, geo, mat, ctx):
    """Trecho grosso entre o borne do solenoide e o chicote, com a luva de identificação."""
    pos = Vector(geo["pos"])
    pts = [V(906, 462, 196) - pos, V(900, 492, 214) - pos, V(880, 520, 228) - pos, V(862, 548, 233) - pos]
    m.tubo(pts, 5.5, material_do_fio("SN"), seg=10)
    m.tubo(pts[1:3], 8.5, "el_plastico", seg=12)
    for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        m.tubo([a, a.lerp(b, 0.35)], 8, "el_latao", seg=10)


# ---------------------------------------------------------------- lâmpadas (versão simples)

def _lente(m, geo, material, aro=True):
    dx, dy, dz = geo["dim"]
    m.caixa((dx * 0.45, dy, dz), (0, 0, 0), "el_metal" if aro else "el_plastico", 3)
    frente = 1.0 if geo["pos"][0] > 0 else -1.0
    m.caixa((dx * 0.45, dy - 12, dz - 14), (frente * dx * 0.27, 0, 0), material, 4)


def farol(m, geo, mat, ctx):
    _lente(m, geo, "el_branco")
    frente = geo["dim"][0] / 2
    for z in (-60, 20, 100):
        m.caixa((3, geo["dim"][1] - 24, 5), (frente - 1.5, 0, z), "el_metal", 0)


def farolete(m, geo, mat, ctx):
    _lente(m, geo, "el_ambar")


def lanterna(m, geo, mat, ctx):
    _lente(m, geo, "el_vermelho")


def farol_re(m, geo, mat, ctx):
    _lente(m, geo, "el_branco")


def luz_placa(m, geo, mat, ctx):
    _lente(m, geo, "el_branco", False)


# ---------------------------------------------------------------- chicote

def chicote(m, geo, mat, ctx):
    """Os fios do circuito (menos os que são peças prontas), um tubo por fio, na cor do código."""
    circuito = ctx["id"].split("_", 1)[1]
    pos = Vector(geo["pos"])
    for f in CHICOTE["fios"]:
        if f["circuito"] != circuito or "peca" in f:
            continue
        pts = [Vector(p) - pos for p in f["pontos"]]
        m.tubo(ctx["arredondar"](pts, 28, 4), CHICOTE["raio_mm"], material_do_fio(f["fio"]), seg=SEG_FIO)


GERADORES = [
    (r"^chicote_", chicote),
    (r"^caixa_fusiveis$", caixa_fusiveis),
    (r"^chave_ignicao$", chave_ignicao),
    (r"^painel_instrumentos$", painel_instrumentos),
    (r"^interruptor_(luzes|limpador)$", interruptor),
    (r"^acendedor$", acendedor),
    (r"^comutador_farol$", comutador_farol),
    (r"^motor_limpador$", motor_limpador),
    (r"^regulador$", regulador),
    (r"^(interruptor_(pressao_oleo|re|luz_freio)|bulbo_temperatura)$", sensor),
    (r"^boia_combustivel$", boia),
    (r"^pisca$", pisca),
    (r"^chave_seta$", chave_seta),
    (r"^rele_buzina$", rele),
    (r"^botao_buzina$", botao_buzina),
    (r"^buzina_[ed]$", buzina),
    (r"^luz_(teto|cofre|porta_malas)$", luz),
    (r"^interruptor_porta_[ed]$", porta),
    (r"^cabo_fusivel$", cabo_fusivel),
    (r"^farol_[ed]$", farol),
    (r"^farolete_[ed]$", farolete),
    (r"^lanterna_tras_[ed]$", lanterna),
    (r"^farol_re_[ed]$", farol_re),
    (r"^luz_placa$", luz_placa),
]

PECAS_DETALHE = "|".join(p.strip("^$") for p, _ in GERADORES if p != r"^chicote_") + r"|chicote_[A-M]"
