"""Lote 16b: pontos de fixação (data/parts.json, campo pontos_fixacao) dos conjuntos já detalhados.

Uso:  python tools/lote16b.py      (só a biblioteca padrão; idempotente)

Cada ponto leva a posição (mm, relativa a geo.pos, nos eixos do carro), a normal (para fora da peça), o tipo,
a medida (rosca e comprimento em mm), os números GM do item do catálogo e, quando a medida não saiu da
extração do catálogo (data/fixadores_gm.json), estimado=true. O build público não tem o catálogo: por isso
cada ponto leva a medida e os números, e nada mais da transcrição.

A quantidade de cada grupo de pontos é a quantidade do item do catálogo (a "qtd" do carro todo; as peças _e
se espelham em _d, então cada lado leva a metade). O que não fecha (qtd "AN" = conforme necessário, ou que não
divide entre as peças) sai no relatório, no fim. As posições vêm das caixas das malhas (geo.envelope) e de
sondagens nos .glb (face do cubo da roda, flange da extensão do câmbio, flange do cárter).
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from catalogo_regras import carregar_config, situacao  # noqa: E402
import _dados as D  # noqa: E402

R = pathlib.Path(__file__).resolve().parents[1]
PARTS = R / "data" / "parts.json"
CAT = json.loads((R / "data" / "catalogo_gm.json").read_text(encoding="utf-8"))
EXTRACAO = json.loads((R / "data" / "fixadores_gm.json").read_text(encoding="utf-8"))["fixadores"]
CFG = carregar_config(R / "data")
POL = 25.4

ehfix = re.compile(r"^(PARAFUSO|PORCA|ARRUELA|PRESILHA)")
APLICAM = [
    i for i in CAT["itens"]
    if i.get("classe") == "modelavel" and ehfix.match(i["descricao"]) and situacao(i, CFG) == "aplica"
]
MEDIDA_DO_PN = {}
for f in EXTRACAO:
    if f["pn"] and f["rosca"]:
        MEDIDA_DO_PN.setdefault(f["pn"], f)

parts = json.loads(PARTS.read_text(encoding="utf-8"))
PECA = {p["id"]: p for s in parts["sistemas"] for p in s["pecas"]}


# ---------------------------------------------------------------- geometria
def rot_matriz(rot):
    """Euler XYZ do three.js (graus): R = Rx . Ry . Rz."""
    a, b, c = (math.radians(v) for v in (rot or [0, 0, 0]))
    rx = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]
    ry = [[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]
    rz = [[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]
    mul = lambda m, n: [[sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(mul(rx, ry), rz)


def aplicar(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def vsum(a, b):
    return [x + y for x, y in zip(a, b)]


def esc(v, k):
    return [x * k for x in v]


def cruz(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def caixa(pid):
    """Centro e semieixos (offsets em relação a geo.pos) da caixa da malha; peças sem giro."""
    g = PECA[pid]["geo"]
    e = g.get("envelope")
    if e:
        c, d = e.get("centro", [0, 0, 0]), e["dim"]
    else:
        c, d = [0, 0, 0], g["dim"]
    return c, [x / 2 for x in d]


def circulo(centro, raio, n, normal, ang0=0.0):
    """n pontos num círculo perpendicular a normal; normais iguais à normal."""
    nz = unit(normal)
    ref = [0, 1, 0] if abs(nz[1]) < 0.9 else [0, 0, 1]
    u = unit(cruz(ref, nz))
    v = cruz(nz, u)
    saida = []
    for k in range(n):
        t = math.radians(ang0) + 2 * math.pi * k / n
        p = vsum(centro, vsum(esc(u, raio * math.cos(t)), esc(v, raio * math.sin(t))))
        saida.append((p, nz))
    return saida


def linha(a, b, n, normal):
    saida = []
    for k in range(n):
        t = 0.5 if n == 1 else k / (n - 1)
        saida.append(([a[i] + (b[i] - a[i]) * t for i in range(3)], normal))
    return saida


def perimetro(x0, x1, z0, z1, y, n, normal):
    """n pontos igualmente espaçados no retângulo (x, z) na altura y, a partir do canto (x0, z0)."""
    lados = [((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))]
    tam = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in lados]
    total = sum(tam)
    saida = []
    for k in range(n):
        d = total * k / n
        for (a, b), t in zip(lados, tam):
            if d <= t + 1e-9:
                f = d / t
                saida.append(([a[0] + (b[0] - a[0]) * f, y, a[1] + (b[1] - a[1]) * f], normal))
                break
            d -= t
    return saida


# ---------------------------------------------------------------- catálogo
def linhas(secao, item, pns=None):
    achadas = [i for i in APLICAM if i["secao"].startswith(secao) and i["item"] == item and (not pns or i["pn"] in pns)]
    if not achadas:
        raise SystemExit(f"item do catálogo não encontrado: {secao} / {item} / {pns}")
    return achadas


def qtd_do_item(rows):
    nums = [r["qtd"] for r in rows if isinstance(r["qtd"], int)]
    return max(nums) if nums else None  # None = "AN"


def medida(rows, fallback, tipo):
    """(rosca, passo, comprimento mm, estimado): da extração se houver, senão o padrão do conjunto."""
    for r in rows:
        f = MEDIDA_DO_PN.get(r["pn"])
        if not f:
            continue
        pol = f["unidade"] == "pol"
        comp = f["comprimento"] * (POL if pol else 1) if f["comprimento"] else None
        sem_comp = tipo in ("porca", "porca_trava", "arruela_lisa", "arruela_pressao", "presilha")
        if comp or sem_comp:
            return f["rosca"], f.get("passo"), round(comp, 1) if comp else None, False
        return f["rosca"], f.get("passo"), fallback[1], True
    return fallback[0], None, fallback[1], True


ESPESSURA_ARRUELA = 2.0  # mm: o fixador empilhado sobre a arruela sobe isso


class Grupo:
    def __init__(self, donos, tipo, rows, fallback, padrao, n=None, acab=None):
        self.donos, self.tipo, self.rows, self.fallback = donos, tipo, rows, fallback
        self.padrao, self.n_an, self.acab = padrao, n, acab


GRUPOS = []


def G(*a, **k):
    g = Grupo(*a, **k)
    GRUPOS.append(g)
    return g


# ---------------------------------------------------------------- os conjuntos
# 1. cabeçote: parafusos em grade (2 fileiras de 7 sob a tampa de válvulas)
def pad_cabecote(n, p):
    c, h = caixa("cabecote")
    xs = [-300 + 100 * k for k in range(7)]
    zs = [c[2] - 45, c[2] + 45]
    topo = c[1] + h[1]
    pts = [([x, topo, z], [0, 1, 0]) for z in zs for x in xs]
    return pts[:n]


G(["cabecote"], "parafuso_sextavado", linhas("Cabeçote do motor", 8), ("7/16", 90.0), pad_cabecote, n=14, acab="fosfatizado")


# 2. tampa de válvulas: 2 fileiras de 5, sobre a borda
def pad_tampa(n, p):
    xs = [-290, -145, 0, 145, 290]
    return [([x, 30, z], [0, 1, 0]) for z in (-86, 86) for x in xs][:n]


G(["tampa_valvulas"], "parafuso_flangeado", linhas("Cabeçote do motor", 6), ("1/4", 12.7), pad_tampa, n=10, acab="fosfatizado")


# 3. cárter: flange (perímetro), borda traseira, borda dianteira, placa dianteira, presilhas
def flange_carter():
    c, h = caixa("carter")
    return c[0] - h[0] + 8, c[0] + h[0] - 8, -h[2] + 8, h[2] - 8, 68.0  # y: logo abaixo do flange (topo em +75)


def pad_perimetro_carter(n, p):
    x0, x1, z0, z1, y = flange_carter()
    return perimetro(x0, x1, z0, z1, y, n, [0, -1, 0])


G(["carter"], "parafuso_flangeado", linhas("Carter de óleo", 5, ["03927726"]), ("1/4", 15.9), pad_perimetro_carter, acab="fosfatizado")


def pad_traseira_carter(n, p):
    x0, x1, z0, z1, y = flange_carter()
    return linha([x0, y, -60], [x0, y, 60], n, [0, -1, 0])


G(["carter"], "parafuso_flangeado", linhas("Carter de óleo", 5, ["00839896", "93256994"]), ("5/16", 14.3), pad_traseira_carter, acab="fosfatizado")


def pad_dianteira_carter(n, p):
    x0, x1, z0, z1, y = flange_carter()
    return linha([x1, y, -30], [x1, y, 30], n, [0, -1, 0])


G(["carter"], "parafuso_flangeado", linhas("Carter de óleo", 5, ["00100109"]), ("1/4", 19.1), pad_dianteira_carter, acab="fosfatizado")
G(["carter"], "arruela_lisa", linhas("Carter de óleo", 8), ("1/4", None), pad_dianteira_carter)


def pad_placa_carter(n, p):
    c, h = caixa("carter")
    x = c[0] + h[0]
    return [([x, 30 + 25 * (k // 4), -60 + 40 * (k % 4)], [1, 0, 0]) for k in range(n)]


G(["carter"], "parafuso_flangeado", linhas("Carter de óleo", 12), ("1/4", 16.0), pad_placa_carter, acab="fosfatizado")


def pad_presilha_carter(n, p):
    c, h = caixa("carter")
    return [([x, -10, h[2]], [0, 0, 1]) for x in (-120, 0, 120)][:n]


G(["carter"], "presilha", linhas("Carter de óleo", 7, ["52281248"]), ("M6", None), lambda n, p: pad_presilha_carter(3, p)[:n])
G(["carter"], "presilha", linhas("Carter de óleo", 7, ["52285349"]), ("M6", None), lambda n, p: [pad_presilha_carter(3, p)[2]][:n])


# 4. coletores
def pad_coletor_esc_topo(n, p):
    c, h = caixa("coletor_escape")
    # a arruela assenta 2 mm abaixo do topo para a porca (ou o parafuso) sobre ela ficar na caixa da malha
    return [([x, c[1] + h[1] - ESPESSURA_ARRUELA, c[2]], [0, 1, 0]) for x in (-120, 0, 120)][:n]


G(["coletor_escape"], "arruela_lisa", linhas("Coletor de admissão e escape", 21), ("3/8", None), pad_coletor_esc_topo, n=3)
G(["coletor_escape"], "porca", linhas("Coletor de admissão e escape", 3), ("5/16", None), lambda n, p: [pad_coletor_esc_topo(3, p)[0], pad_coletor_esc_topo(3, p)[2]][:n], acab="zincado")
G(["coletor_escape"], "parafuso_sextavado", linhas("Coletor de admissão e escape", 19), ("3/8", 25.4), lambda n, p: [pad_coletor_esc_topo(3, p)[1]][:n])


def pad_prend_central(n, p):
    c, h = caixa("coletor_escape")
    return [([x, c[1], c[2] + h[2]], [0, 0, 1]) for x in (-75, 75)][:n]


def pad_prend_lateral(n, p):
    c, h = caixa("coletor_escape")
    return [([x, c[1], c[2] + h[2]], [0, 0, 1]) for x in (-250, 250)][:n]


G(["coletor_escape"], "parafuso_sextavado", linhas("Coletor de admissão e escape", 16, ["00181115", "93271264"]), ("3/8", 25.4), pad_prend_central)
G(["coletor_escape"], "parafuso_sextavado", linhas("Coletor de admissão e escape", 16, ["00179849"]), ("3/8", 38.1), pad_prend_lateral)


def pad_flange_escape(n, p):
    c, h = caixa("coletor_escape")
    return [([c[0] - h[0], c[1], c[2] + dz], [-1, 0, 0]) for dz in (-35, 0, 35)][:n]


G(["coletor_escape"], "porca", linhas("Coletor de admissão e escape", 20), ("3/8", None), pad_flange_escape, n=3, acab="fosfatizado")


def pad_prisioneiros_carb(n, p):
    c, h = caixa("coletor_admissao")
    return [([5 + dx, c[1] + h[1], -35 + dz], [0, 1, 0]) for dx in (-45, 45) for dz in (-25, 25)][:n]


G(["coletor_admissao"], "prisioneiro", None, ("5/16", 38.0), pad_prisioneiros_carb, n=4)
def pad_porcas_carb(n, p):
    # a porca assenta sobre o flange do carburador (que fica sobre o coletor), 10 mm acima da base do prisioneiro;
    # as posições são em relação ao carburador, não ao coletor
    c, h = caixa("coletor_admissao")
    dz = PECA["coletor_admissao"]["geo"]["pos"][2] - PECA["carburador"]["geo"]["pos"][2]
    dy = PECA["coletor_admissao"]["geo"]["pos"][1] - PECA["carburador"]["geo"]["pos"][1]
    return [([q[0], q[1] + 10.0 + dy, q[2] + dz], nrm) for q, nrm in pad_prisioneiros_carb(4, p)][:n]


G(["carburador"], "porca_trava", linhas("Coletor de admissão e escape", 4), ("5/16", None), pad_porcas_carb)


# 5. bomba d'água: 4 parafusos do ventilador e polia (o parafuso do catálogo não aplica ao carro: sem PN)
def pad_bomba(n, p):
    return circulo([52, 0, 0], 40, n, [1, 0, 0], 45)


G(["bomba_agua"], "arruela_pressao", linhas("Bomba de água", 5), ("5/16", None), pad_bomba)
G(["bomba_agua"], "parafuso_sextavado", None, ("5/16", 19.1), pad_bomba, n=4)


# 6. volante e platô
def pad_volante(n, p):
    return circulo([-12, 0, 0], 45, n, [-1, 0, 0])


def pad_plato(n, p):
    return circulo([-8, 0, 0], 102, n, [-1, 0, 0], 15)


G(["volante_motor"], "parafuso_sextavado", linhas("Pedal e controle da embreagem", 22), ("7/16", 25.4), pad_volante, acab="fosfatizado")
G(["disco_pressao"], "arruela_pressao", linhas("Pedal e controle da embreagem", 20), ("5/16", None), pad_plato)
G(["disco_pressao"], "parafuso_sextavado", linhas("Pedal e controle da embreagem", 19), ("5/16", 19.1), pad_plato, acab="fosfatizado")


# 7. carcaça do câmbio: extensão (flange em x = 234)
def pad_extensao(n, p):
    return circulo([-196, 0, 0], 72, 6, [-1, 0, 0], 30)[:n]


G(["cambio"], "arruela_pressao", linhas("Carcaça e mecanismo da transmissão mecânica de 4", 14, ["11011519", "52282337"]), ("M10", None), pad_extensao)
G(["cambio"], "parafuso_sextavado", linhas("Carcaça e mecanismo da transmissão mecânica de 4", 13, ["07316479"]), ("M10", 32.0), lambda n, p: pad_extensao(6, p)[:4][:n], acab="fosfatizado")
G(["cambio"], "parafuso_sextavado", linhas("Carcaça e mecanismo da transmissão mecânica de 4", 13, ["07316473"]), ("M10", 32.0), lambda n, p: pad_extensao(6, p)[4:][:n], acab="fosfatizado")
G(["cambio"], "parafuso_sextavado", linhas("Carcaça e mecanismo da transmissão mecânica de 4", 19), ("M6", 15.0), lambda n, p: [([-196, 50, 82], [0, 0, 1])][:n])


# 8. roda: 5 porcas por roda (PCD 114,3) sobre a face do cubo, com os prisioneiros
def pad_roda(n, p):
    return circulo([0, 0, -34], 57.15, n, [0, 0, -1], 90)


G(["roda_diant_e", "roda_tras_e"], "prisioneiro", None, ("M12", 24.0), pad_roda, n=20)
G(["roda_diant_e", "roda_tras_e"], "porca", linhas("Rodas e calotas", 2), ("M12", None), pad_roda)


# 9. pinça e suporte: parafusos na ponta de eixo (2 por lado) e arruelas de pressão
def pad_suporte(n, p):
    return [([-110, y, 30], [0, 0, 1]) for y in (10, 120)][:n]


G(["suporte_pinca_e"], "arruela_pressao", linhas("Freio à disco dianteiro", 12), ("7/16", None), pad_suporte)
G(["suporte_pinca_e"], "parafuso_sextavado", linhas("Freio à disco dianteiro", 11), ("7/16", 38.1), pad_suporte, acab="fosfatizado")


# 10. tambor e espelho: parafusos do prato na carcaça (4 por lado) e porcas
def pad_prato_fora(n, p):
    return circulo([0, 0, 2], 62, n, [0, 0, -1], 45)


def pad_prato_dentro(n, p):
    return circulo([0, 0, 37], 62, n, [0, 0, 1], 45)


G(["espelho_freio_e"], "parafuso_sextavado", linhas("Eixo traseiro", 13), ("7/16", 38.1), pad_prato_fora, acab="fosfatizado")
G(["espelho_freio_e"], "porca", linhas("Eixo traseiro", 14), ("7/16", None), pad_prato_dentro)


def pad_cil_roda(n, p):
    return [([x, 80, 42], [0, 0, 1]) for x in (-12, 12)][:n]


G(["cilindro_roda_tras_e"], "parafuso_flangeado", linhas("Freio traseiro à tambor", 6), ("5/16", 16.0), pad_cil_roda)


# 11. bandejas, travessa, barra estabilizadora e amortecedor
def pad_sup_calco(n, p):
    return [([x, 20, 100], [0, 1, 0]) for x in (-75, 75)][:n]


def pad_sup_encosto(n, p):
    return [([x, 20, -100], [0, 1, 0]) for x in (-20, 20)][:n]


G(["bandeja_sup_e"], "parafuso_sextavado", linhas("Braço controle da suspensão dianteira", 3), ("7/16", 31.8), pad_sup_calco, acab="fosfatizado")
G(["bandeja_sup_e"], "arruela_lisa", linhas("Braço controle da suspensão dianteira", 8, ["06696943", "93218734"]), ("7/16", None), pad_sup_encosto)
G(["bandeja_sup_e"], "arruela_lisa", linhas("Braço controle da suspensão dianteira", 11, ["06696859", "93249893"]), ("7/16", None), lambda n, p: [([0, 20, 0], [0, 1, 0])][:n])
G(["bandeja_inf_e"], "parafuso_sextavado", linhas("Braço controle da suspensão dianteira", 19), ("1/2", 70.0), lambda n, p: [([0, 24, 200], [0, 1, 0])][:n], acab="fosfatizado")
G(["bandeja_inf_e"], "porca_trava", linhas("Braço controle da suspensão dianteira", 20), ("1/2", None), lambda n, p: [([0, -24, 200], [0, -1, 0])][:n], acab="fosfatizado")
G(["amort_diant_e"], "parafuso_sextavado", linhas("Amortecedor e mola da suspensão dianteira", 2), ("1/2", 44.5), lambda n, p: [([20, -150, 0], [1, 0, 0]), ([-20, -150, 0], [-1, 0, 0])][:n], acab="fosfatizado")


def pad_trav(frente):
    x = 100 if frente else -100
    return lambda n, p: [([x, 90, z], [0, 1, 0]) for z in (-450, 450)][:n]


def pad_trav_baixo(frente):
    x = 100 if frente else -100
    return lambda n, p: [([x, -90, z], [0, -1, 0]) for z in (-450, 450)][:n]


G(["travessa_diant"], "parafuso_sextavado", linhas("Travessa da suspensão dianteira", 2), ("1/2", 76.2), pad_trav(True), acab="fosfatizado")
G(["travessa_diant"], "porca_trava", linhas("Travessa da suspensão dianteira", 6), ("1/2", None), pad_trav_baixo(True), acab="fosfatizado")
G(["travessa_diant"], "parafuso_sextavado", linhas("Travessa da suspensão dianteira", 8), ("1/2", 76.2), pad_trav(False), acab="fosfatizado")
G(["travessa_diant"], "porca_trava", linhas("Travessa da suspensão dianteira", 10), ("1/2", None), pad_trav_baixo(False), acab="fosfatizado")


def pad_estab_braco(n, p):
    c, h = caixa("barra_estab_diant")
    return [([c[0] + dx, c[1] + h[1], z], [0, 1, 0]) for z in (-350, 350) for dx in (-35, 35)][:n]


def pad_estab_suporte(n, p):
    c, h = caixa("barra_estab_diant")
    return [([c[0], c[1] + h[1], z], [0, 1, 0]) for z in (-500, 500)][:n]


G(["barra_estab_diant"], "parafuso_sextavado", linhas("Barra estabilizadora dianteira", 4), ("3/8", 25.4), pad_estab_braco, acab="fosfatizado")
G(["barra_estab_diant"], "parafuso_sextavado", linhas("Barra estabilizadora dianteira", 5), ("3/8", 31.8), pad_estab_suporte, acab="fosfatizado")


# 12. suspensão traseira
G(["braco_ctrl_inf_e"], "parafuso_sextavado", linhas("Suspensão traseira", 14), ("M12", 70.0), lambda n, p: [([255, 0, 36], [0, 0, 1])][:n], acab="fosfatizado")
G(["braco_ctrl_inf_e"], "parafuso_sextavado", linhas("Suspensão traseira", 24), ("M12", 70.0), lambda n, p: [([-255, 0, 36], [0, 0, 1])][:n], acab="fosfatizado")
G(["barra_lateral"], "porca_trava", linhas("Suspensão traseira", 20), ("M12", None), lambda n, p: [([0, 30, 570], [0, 1, 0])][:n], acab="fosfatizado")


# 13. coxins: suporte do motor no bloco (LE/LD fica literal: a qtd do catálogo) e adaptador do câmbio
def pad_suporte_bloco(n, p):
    return [([250, -20, 122 * (1 if k % 2 else -1)], [0, 0, 1 if k % 2 else -1]) for k in range(n)]


G(["bloco"], "parafuso_sextavado", linhas("Montagem dianteira do motor", 2, ["07360637"]), ("3/8", 28.6), pad_suporte_bloco, acab="fosfatizado")
G(["bloco"], "arruela_pressao", linhas("Montagem dianteira do motor", 3), ("3/8", None), lambda n, p: [([250, 5, 122 * (1 if k % 2 else -1)], [0, 0, 1 if k % 2 else -1]) for k in range(n)], n=2)
G(["bloco"], "parafuso_sextavado", linhas("Montagem dianteira do motor", 2, ["07360636"]), ("3/8", 22.2), lambda n, p: [([250, 5, 122 * (1 if k % 2 else -1)], [0, 0, 1 if k % 2 else -1]) for k in range(n)], n=2, acab="fosfatizado")


def pad_adaptador(n, p):
    return [([-40, -118, z], [0, -1, 0]) for z in (-40, 40)][:n]


G(["cambio"], "parafuso_sextavado", linhas("Montagem traseira do motor", 12), ("M10", 25.0), pad_adaptador, acab="fosfatizado")
G(["cambio"], "arruela_pressao", linhas("Montagem traseira do motor", 11), ("M12", None), lambda n, p: [([40, -118, 0], [0, -1, 0])][:n])
G(["cambio"], "parafuso_sextavado", linhas("Montagem traseira do motor", 10), ("M12", 67.0), lambda n, p: [([40, -118, 0], [0, -1, 0])][:n], acab="fosfatizado")


# 14. escapamento, árvore de transmissão e diferencial
G(["silenciador"], "parafuso_sextavado", linhas("Sistema de escapamento do motor", 10), ("M8", 25.0), lambda n, p: [([x, 70, 0], [0, 1, 0]) for x in (-200, 200)][:n])


def eixo_cardan():
    g = PECA["cardan"]["geo"]
    a = aplicar(rot_matriz(g.get("rot")), [0, 1, 0])
    return a, g["h"] / 2


def pad_cardan_flange(n, p):
    a, meia = eixo_cardan()
    fim = esc(a, meia)  # a ponta de +y (a traseira, com o giro de 93°)
    return circulo(fim, 30, n, a, 45)


def pad_cardan_porca(n, p):
    a, meia = eixo_cardan()
    return [(esc(a, -meia), esc(a, -1))][:n]


G(["cardan"], "parafuso_sextavado", linhas("Árvore de transmissão", 12), ("5/16", 25.4), pad_cardan_flange, n=4, acab="fosfatizado")
G(["cardan"], "porca_trava", linhas("Árvore de transmissão", 13), ("M12", None), pad_cardan_porca)


def pad_tampa_dif(n, p):
    return circulo([-10, 0, 0], 112, n, [-1, 0, 0], 18)


G(["tampa_diferencial"], "parafuso_sextavado", linhas("Eixo traseiro", 4), ("3/8", 22.2), pad_tampa_dif, acab="fosfatizado")


# ---------------------------------------------------------------- geração
def lados(donos):
    return {d: (2 if d.endswith("_e") else 1) for d in donos}


def gerar():
    saida = {}  # id da peça -> [pontos]
    relatorio = []
    for g in GRUPOS:
        rows = g.rows
        qtd = qtd_do_item(rows) if rows else None
        peso = lados(g.donos)
        total_lados = sum(peso.values())
        if qtd is not None:
            n_part = qtd // total_lados
        else:
            n_part = (g.n_an or 0) // total_lados if g.n_an else 0
        if n_part == 0 and qtd is None:
            n_part = g.n_an or 1
        rosca, passo, comp, est = medida(rows, g.fallback, g.tipo) if rows else (g.fallback[0], None, g.fallback[1], True)
        pns = sorted({r["pn"] for r in rows}) if rows else []
        gerados = 0
        for d in g.donos:
            pts = g.padrao(n_part, PECA[d])
            for pos, normal in pts:
                ponto = {"pos": [round(x, 1) for x in pos], "normal": [round(x, 3) for x in unit(normal)], "tipo": g.tipo, "rosca": rosca}
                if passo:
                    ponto["passo"] = passo
                if comp:
                    ponto["comprimento"] = comp
                if pns:
                    ponto["pns"] = pns
                if est:
                    ponto["estimado"] = True
                if g.acab == "fosfatizado":
                    ponto["acabamento"] = "fosfatizado"
                saida.setdefault(d, []).append(ponto)
            gerados += len(pts) * peso[d]
        nome = f"{g.tipo} {rosca}" + (f" x{comp}" if comp else "") + (f" {pns}" if pns else " (sem item)")
        relatorio.append((nome, ", ".join(g.donos), qtd if rows else "—", gerados, est))
    return saida, relatorio


def sobe_fixador_sobre_arruela(saida):
    """Quem tem arruela embaixo (mesma posição e normal, tipo arruela) sobe a espessura dela."""
    for pid, pts in saida.items():
        arruelas = {(tuple(p["pos"]), tuple(p["normal"])) for p in pts if p["tipo"].startswith("arruela")}
        for p in pts:
            if p["tipo"].startswith("arruela"):
                continue
            chave = (tuple(p["pos"]), tuple(p["normal"]))
            if chave in arruelas:
                p["pos"] = [round(p["pos"][i] + p["normal"][i] * ESPESSURA_ARRUELA, 1) for i in range(3)]


# ids (ou "id/pontos_fixacao") que este gerador pode tirar do parts.json sem erro; nenhum por enquanto
REMOCOES_ESPERADAS = set()

# os sistemas dos conjuntos já detalhados antes do lote 17: só neles o 16b é dono dos pontos de fixação
SISTEMAS_16B = ("estrutura", "susp_diant", "direcao", "susp_tras", "eixo_traseiro", "freios", "motor", "transmissao", "escapamento", "rodas")


def escrever(saida):
    """Aditivo: só as peças deste lote ganham, trocam ou perdem pontos_fixacao. As peças dos lotes 14 e 17-21 (que levam os
    próprios pontos, gerados com a peça) ficam como estão."""
    parts = D.ler_parts()
    pecas = D.todas(parts)
    for pid in saida:
        if pid not in pecas:
            raise SystemExit(f"peça {pid} não está em parts.json")
    for sid in SISTEMAS_16B:
        s = D.sistema(parts, sid)
        for i, p in enumerate(s["pecas"] if s else []):
            if p["id"] in saida:
                s["pecas"][i] = D.mesclar(p, {**p, "pontos_fixacao": saida[p["id"]]})
            elif "pontos_fixacao" in p and p["id"] != "bomba_oleo":  # a bomba de óleo leva os pontos do lote 23; o lote não gera mais pontos para esta peça
                del p["pontos_fixacao"]
                D.REMOVIDOS.append((sid, f"{p['id']}/pontos_fixacao", False))
    D.gravar_parts(parts)
    D.relatar_removidos(REMOCOES_ESPERADAS)


def main():
    saida, relatorio = gerar()
    sobe_fixador_sobre_arruela(saida)
    escrever(saida)
    total = sum(len(v) for v in saida.values())
    print(f"{total} pontos em {len(saida)} peças")
    print("\nconjunto | donos | qtd do catálogo | pontos | medida estimada")
    for nome, donos, qtd, n, est in relatorio:
        aviso = ""
        if qtd == "—":
            aviso = "  (sem item do catálogo)"
        elif qtd is None:
            aviso = "  (qtd AN: conforme necessário)"
        elif qtd != n:
            aviso = f"  <-- DIVERGE: catálogo {qtd}, pontos {n}"
        print(f"{nome:55} | {donos:30} | {str(qtd):4} | {n:3} | {'est' if est else 'ext'}{aviso}")


if __name__ == "__main__":
    main()
