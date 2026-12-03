"""Gera a lataria própria (sedã 4 portas, linha 88+, estilizada) e exporta public/models/lataria.glb.

Uso:  blender -b -P blender/gerar_lataria.py                  (Blender 5.x)
      blender -b -P blender/gerar_lataria.py -- --sem-renders

A geometria sai só das cotas de data/parts.json (veículo e rodas) e das curvas deste script; nenhuma
malha é lida de outro modelo. Licença CC BY 4.0, como o resto do modelo.

O corpo é um loft de seções transversais e a cabine uma gaiola de colunas, os dois alisados por
subdivisão (Catmull-Clark, com vincos); depois entram o recorte das caixas de roda, os paralamas
internos, os adornos e o interior simples.
O node "monobloco" tem um filho por grupo de material: lataria, janelas (translúcidas), vidros (fundos
escuros da grade, dos faróis, da placa e os espelhos), cromados, lanternas, setas, borrachas (protetor
lateral, juntas e ponteiras dos para-choques), caixas_roda e interior.

Tudo no referencial do app: mm, x frente, y cima, +z direita.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_pecas import CHAPA_X, CHAPA_Y, PARTS, RAIZ, TUNEL_MEIA, TUNEL_TOPO, TUNEL_X  # noqa: E402

SAIDA = RAIZ / "public" / "models" / "lataria.glb"
CHECK = RAIZ / "blender" / "_check"
LIMITE_TRIANGULOS = 45_000

DADOS = json.loads(PARTS.read_text(encoding="utf-8-sig"))
VEICULO = DADOS["veiculo"]
GEO = {p["id"]: p["geo"] for s in DADOS["sistemas"] for p in s["pecas"]}

# extremos do carro, tirados das cotas
FRENTE = VEICULO["entre_eixos_mm"] / 2 + VEICULO["balanco_diant_mm"]
TRAS = -(VEICULO["entre_eixos_mm"] / 2 + VEICULO["balanco_tras_mm"])
MEIA_LARGURA = VEICULO["largura_mm"] / 2
ALTURA = VEICULO["altura_mm"]
assert abs(FRENTE - TRAS - VEICULO["comprimento_mm"]) < 1, "balanços e entre-eixos não somam o comprimento"

# rodas atuais: as caixas de roda são recortadas em volta delas
RODA = GEO["roda_diant_e"]
RODA_Y = RODA["pos"][1]
ARCOS = (GEO["roda_diant_e"]["pos"][0], GEO["roda_tras_e"]["pos"][0])
ARCO_RX = RODA["r"] + 66.0
ARCO_RY = RODA["r"] + 60.0
ARCO_Z_MIN = 600.0  # por dentro disto não há chapa de arco
ARCO_ABA = 28.0
# paralama interno: túnel na curva do arco, da aba até CAIXA_Z (logo por dentro da face interna das
# rodas), e a parede do fundo com um vão que o próprio pneu esconde, por onde passam braços e eixo
CAIXA_Z = 594.0
CAIXA_VAO_RX, CAIXA_VAO_RY = 245.0, 295.0
assert max(CAIXA_VAO_RX, CAIXA_VAO_RY) < RODA["r"], "o vão da parede apareceria por fora do pneu"
assert all(CAIXA_Z < abs(GEO[i]["pos"][2]) - GEO[i]["h"] / 2 for i in ("roda_diant_e", "roda_tras_e")), \
    "o paralama interno entraria na roda"

# pontas da casca (os para-choques completam o comprimento)
X_BICO, X_RABO = FRENTE - 66.0, TRAS + 68.0
X_CORTA_FOGO, X_CHAPELEIRA = 640.0, -1700.0  # abertura da cabine no corpo

# ---------------------------------------------------------------- curvas do desenho (x → mm)

MEIA = [(X_RABO, 818), (-2540, 846), (-2350, 868), (-1700, 881), (-600, 883), (650, 883), (1700, 874),
        (1980, 862), (2070, 848), (X_BICO, 826)]
BASE = [(X_RABO, 405), (-2300, 375), (-1900, 300), (-1700, 258), (650, 250), (950, 254), (1750, 285), (X_BICO, 318)]
TOPO = [(X_RABO, 914), (-2480, 930), (-2200, 944), (-1700, 956), (-500, 955), (640, 951), (1000, 940),
        (1350, 922), (1700, 893), (1950, 860), (X_BICO, 822)]
CINTURA = [(X_RABO, 880), (-2200, 912), (-1700, 925), (640, 922), (1000, 912), (1350, 894), (1700, 864),
           (1950, 832), (X_BICO, 793)]
# vinco lateral: praticamente reto, caindo um pouco no bico
VINCO = [(X_RABO, 752), (-1700, 764), (650, 766), (1350, 750), (X_BICO, 702)]

ESTACOES = [X_RABO, -2570, -2490, -2370, -2230, -2080, -1930, -1810, X_CHAPELEIRA, -1560, -1420, -1250, -1080,
            -880, -660, -440, -220, 0, 220, 440, X_CORTA_FOGO, 780, 940, 1100, 1260, 1420, 1580, 1740, 1880,
            1990, 2060, 2100, X_BICO]


def curva(pontos):
    """Interpolação cúbica monotônica (PCHIP) pelos pontos (x, valor)."""
    xs, ys = [p[0] for p in pontos], [p[1] for p in pontos]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else 2 / (1 / d[i - 1] + 1 / d[i]) for i in range(1, len(d))] + [d[-1]]

    def f(x):
        x = min(max(x, xs[0]), xs[-1])
        i = max(0, min(len(d) - 1, next((k for k in range(len(d)) if x <= xs[k + 1]), len(d) - 1)))
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i]
                + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1])

    return f


meia, base, topo, cintura, vinco = (curva(c) for c in (MEIA, BASE, TOPO, CINTURA, VINCO))


def secao(x):
    """Meia seção direita do corpo, da saia (0) ao centro do capô/porta-malas (12): lista de (y, z)."""
    w, yb, t, c, v = meia(x), base(x), topo(x), cintura(x), vinco(x)
    baixa = max(545.0, yb + 90)
    return [(yb, w - 62), (yb + 32, w - 22), ((yb + 32 + baixa) / 2, w - 8), (baixa, w - 1), (baixa + 58, w),
            (v - 62, w - 9), (v, w - 1), (v + 13, w - 24), (c - 14, w - 37), (c + 4, w - 70),
            (c + (t - c) * 0.62 + 3, w - 150), (t - 5, w * 0.45), (t, 0.0)]


N = 13  # pontos da meia seção
VINCOS_LOFT = {0: 1.0, 5: 0.3, 6: 1.0, 7: 0.7, 9: 0.65}  # índice na meia seção → vinco da aresta longitudinal
OMBRO = 9


def para_blender(p):
    x, y, z = p
    return Vector((x, -z, y)) / 1000.0


def do_blender(co):
    return Vector((co.x, co.z, -co.y)) * 1000.0


# ---------------------------------------------------------------- gaiola → subdivisão

class Gaiola:
    """Vértices compartilhados por posição, faces com material e vincos por aresta."""

    def __init__(self):
        self.verts, self.indice, self.faces, self.vincos = [], {}, [], {}

    def v(self, p):
        chave = tuple(round(c, 2) for c in p)
        if chave not in self.indice:
            self.indice[chave] = len(self.verts)
            self.verts.append(p)
        return self.indice[chave]

    def face(self, pontos, mat=0):
        ids = []
        for p in pontos:
            i = self.v(p)
            if i not in ids:
                ids.append(i)
        if len(ids) >= 3:
            self.faces.append((ids, mat))

    def vinco(self, a, b, valor):
        i, j = self.v(a), self.v(b)
        if i != j:
            chave = (min(i, j), max(i, j))
            self.vincos[chave] = max(valor, self.vincos.get(chave, 0.0))

    def subdividir(self, nivel):
        bm = bmesh.new()
        vs = [bm.verts.new(para_blender(p)) for p in self.verts]
        for ids, mat in self.faces:
            f = bm.faces.new([vs[i] for i in ids])
            f.material_index = mat
        bm.edges.ensure_lookup_table()
        camada = bm.edges.layers.float.new("crease_edge")
        for (i, j), valor in self.vincos.items():
            e = bm.edges.get((vs[i], vs[j]))
            assert e, "vinco numa aresta que não existe"
            e[camada] = valor
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("gaiola")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("gaiola", me)
        bpy.context.scene.collection.objects.link(ob)
        mod = ob.modifiers.new("sub", "SUBSURF")
        mod.levels = mod.render_levels = nivel
        mod.boundary_smooth = "PRESERVE_CORNERS"
        dg = bpy.context.evaluated_depsgraph_get()
        nova = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob)
        bm = bmesh.new()
        bm.from_mesh(nova)
        bpy.data.meshes.remove(nova)
        return bm


def corpo():
    """Loft das seções, aberto por baixo e na cabine, fechado no bico e no rabo."""
    estacoes = []
    for a, b in zip(ESTACOES, ESTACOES[1:]):
        estacoes += [a, (a + b) / 2]
    estacoes.append(ESTACOES[-1])
    aneis = []
    for x in estacoes:
        meio = secao(x)
        aneis.append([(x, y, z) for y, z in meio] + [(x, y, -z) for y, z in reversed(meio[:-1])])
    total = len(aneis[0])

    def na_cabine(a, b, k):
        # entre os ombros, da parede corta-fogo à chapeleira, não há chapa
        return OMBRO <= k < total - 1 - OMBRO and X_CHAPELEIRA <= a and b <= X_CORTA_FOGO

    g = Gaiola()
    for i, (a, b) in enumerate(zip(aneis, aneis[1:])):
        for k in range(total - 1):
            if not na_cabine(estacoes[i], estacoes[i + 1], k):
                g.face([a[k], a[k + 1], b[k + 1], b[k]])
    for a, b in zip(aneis, aneis[1:]):
        for k, valor in VINCOS_LOFT.items():
            for j in (k, total - 1 - k):
                g.vinco(a[j], b[j], valor)
    for x in (X_CHAPELEIRA, X_CORTA_FOGO):
        anel = aneis[min(range(len(estacoes)), key=lambda i: abs(estacoes[i] - x))]
        for k in range(OMBRO, total - 1 - OMBRO):
            g.vinco(anel[k], anel[k + 1], 1.0)

    # painéis do bico e do rabo: cada linha liga um ponto da direita ao espelho dele; a última é o topo
    arco = total - 2 * OMBRO  # pontos do topo, de ombro a ombro
    for anel in (aneis[0], aneis[-1]):
        x = anel[0][0]
        crista = anel[OMBRO:total - OMBRO]
        linhas = []
        for i in range(OMBRO + 1):
            y, z = anel[i][1], anel[i][2]
            linha = [anel[i]]
            for j in range(1, arco - 1):
                f = 1 - 2 * j / (arco - 1)
                zc = crista[j][2] / crista[0][2] if crista[0][2] else f
                linha.append((x, y + (crista[j][1] - crista[0][1]) * (i / OMBRO) ** 2, z * zc))
            linha.append(anel[total - 1 - i])
            linhas.append(linha)
        linhas[-1] = list(crista)
        for a, b in zip(linhas, linhas[1:]):
            for j in range(arco - 1):
                g.face([a[j], a[j + 1], b[j + 1], b[j]])
        for k in range(total - 1):
            g.vinco(anel[k], anel[k + 1], 0.72)
        for j in range(arco - 1):
            g.vinco(linhas[0][j], linhas[0][j + 1], 1.0)
    return g.subdividir(1)


def dentro_do_arco(x, y):
    """< 1 dentro do recorte: semielipse em cima do centro da roda, lados verticais embaixo."""
    return min(math.hypot((x - cx) / ARCO_RX, max(y - RODA_Y, 0.0) / ARCO_RY) for cx in ARCOS)


def recortar_arcos(bm):
    """Corta a malha exatamente na curva do arco, apaga o miolo e dobra a borda para dentro."""

    def campo(co):
        p = do_blender(co)
        return max((dentro_do_arco(p.x, p.y) - 1) * ARCO_RY, ARCO_Z_MIN - abs(p.z))

    novos = []
    for e in list(bm.edges):
        a, b = e.verts
        fa, fb = campo(a.co), campo(b.co)
        if min(fa, fb) > -0.2 or max(fa, fb) < 0.2:
            continue
        lo, hi = 0.0, 1.0
        for _ in range(30):
            t = (lo + hi) / 2
            if (campo(a.co.lerp(b.co, t)) < 0) == (fa < 0):
                lo = t
            else:
                hi = t
        novos.append(bmesh.utils.edge_split(e, a, min(0.998, max(0.002, lo)))[1])
    bmesh.ops.connect_verts(bm, verts=novos)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if campo(f.calc_center_median()) < 0], context="FACES")

    def no_arco(v):
        p = do_blender(v.co)
        return abs(p.z) > ARCO_Z_MIN and abs(dentro_do_arco(p.x, p.y) - 1) * ARCO_RY < 6

    borda = [e for e in bm.edges if e.is_boundary and all(no_arco(v) for v in e.verts)]
    fim_da_aba = []  # arestas (mm) de onde o paralama interno continua
    for e in borda:
        a, b = (do_blender(v.co) for v in e.verts)
        for p in (a, b):
            p.z -= math.copysign(ARCO_ABA, p.z)
        fim_da_aba.append((tuple(a), tuple(b)))
    aba = bmesh.ops.extrude_edge_only(bm, edges=borda)["geom"]
    for v in (g for g in aba if isinstance(g, bmesh.types.BMVert)):
        v.co.y -= math.copysign(ARCO_ABA / 1000, v.co.y)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    assert borda, "o recorte das caixas de roda não achou borda"
    return fim_da_aba


def caixas_de_roda(fim_da_aba):
    """Paralamas internos: continuam a aba para dentro e fecham o fundo em volta do pneu."""
    m = Malha()

    def no_vao(x, y):
        cx = min(ARCOS, key=lambda c: abs(c - x))
        if y < RODA_Y:
            return cx + math.copysign(CAIXA_VAO_RX, x - cx), y
        a = math.atan2((y - RODA_Y) / ARCO_RY, (x - cx) / ARCO_RX)
        return cx + CAIXA_VAO_RX * math.cos(a), RODA_Y + CAIXA_VAO_RY * math.sin(a)

    piso = CHAPA_Y + 3.0  # abaixo da chapa do assoalho estão as soleiras: ali não há paralama
    for a, b in fim_da_aba:
        if max(a[1], b[1]) <= piso:
            continue
        a, b = ((x, max(y, piso), z) for x, y, z in (a, b))
        s = math.copysign(1.0, a[2])
        fa, fb = (a[0], a[1], s * CAIXA_Z), (b[0], b[1], s * CAIXA_Z)
        m.face([a, b, fb, fa])
        m.face([fa, fb, (*no_vao(*fb[:2]), s * CAIXA_Z), (*no_vao(*fa[:2]), s * CAIXA_Z)])
    return m


class Pele:
    """Consulta a superfície já gerada (para assentar vidros e adornos nela)."""

    def __init__(self, *bms):
        verts, tris = [], []
        for bm in bms:
            n = len(verts)
            bm.verts.index_update()
            verts += [do_blender(v.co) for v in bm.verts]
            for laco in bm.calc_loop_triangles():
                tris.append([n + l.vert.index for l in laco])
        self.arvore = BVHTree.FromPolygons(verts, tris)

    def altura(self, x, z):
        """y da chapa mais alta em (x, z)."""
        hit = self.arvore.ray_cast(Vector((x, 4000, z)), Vector((0, -1, 0)))[0]
        assert hit, f"sem chapa em x={x:.0f} z={z:.0f}"
        return hit.y

    def lado(self, x, y, s):
        """|z| da chapa mais externa em (x, y) no lado s (+1 direita)."""
        hit = self.arvore.ray_cast(Vector((x, y, s * 2000)), Vector((0, 0, -s)))[0]
        return abs(hit.z) if hit else None

    def ponta(self, y, z, s):
        """x do painel do bico (s=+1) ou do rabo (s=-1) em (y, z)."""
        hit = self.arvore.ray_cast(Vector((s * 4000, y, z)), Vector((-s, 0, 0)))[0]
        return hit.x if hit else None


# ---------------------------------------------------------------- cabine

# colunas da cabine, da frente para trás: (x na cintura, x no teto, |z| no teto, y da borda do teto)
COLUNAS = [
    (692, 205, 628, 1290),  # 0 frente da coluna A (moldura do para-brisa)
    (590, 125, 634, 1298),  # 1 início do vidro da porta dianteira
    (150, -105, 642, 1308),
    (-315, -330, 645, 1313),  # 3 fim do vidro dianteiro
    (-405, -415, 645, 1313),  # 4 início do vidro traseiro (coluna B entre 3 e 4)
    (-830, -735, 640, 1310),
    (-1230, -985, 632, 1302),  # 6 fim do vidro traseiro
    (-1755, -1150, 612, 1285),  # 7 traseira da coluna C (larga) e pé do vigia
]
Z_CINTURA = 820.0
VIDROS_LATERAIS = {1, 2, 4, 5}  # vãos entre colunas que levam vidro
LINHAS = [0.0, 0.085, 0.36, 0.66, 0.905, 1.0]  # fração da cintura ao teto
LINHAS_VIDRO = {1, 2, 3}
FRACOES = [1.0, 0.915, 0.68, 0.35, 0.0, -0.35, -0.68, -0.915, -1.0]  # através de z
BOJO_FRENTE, BOJO_TRAS = (92.0, 66.0), (-78.0, -52.0)  # curvatura do para-brisa e do vigia (base, topo)


def perfil_teto(f):
    """Quanto o teto sobe da borda (|f|=1) ao centro (f=0), em fração."""
    a = abs(f)
    return 1.0 if a == 0 else {0.35: 0.95, 0.68: 0.80, 0.915: 0.47, 1.0: 0.0}[round(a, 3)]


def cabine():
    ultima = len(COLUNAS) - 1

    def bojo(k, topo_):
        peso = {0: 1.0, 1: 0.45, ultima - 1: 0.0, ultima: 1.0}.get(k, 0.0)
        return (BOJO_FRENTE if k < 2 else BOJO_TRAS)[1 if topo_ else 0] * peso

    def ponto_base(k, f):
        x = COLUNAS[k][0] + bojo(k, False) * (1 - f * f)
        # logo abaixo da chapa: no ombro, sobre a borda da abertura; no meio, sob o capô e a tampa
        return (x, cintura(x) - 8.0 + (topo(x) - cintura(x)) * (1 - f * f), f * Z_CINTURA)

    def ponto_topo(k, f):
        _, x, zt, borda = COLUNAS[k]
        centro = ALTURA - {0: 34, 1: 24, ultima: 40, ultima - 1: 12}.get(k, 0)
        return (x + bojo(k, True) * (1 - f * f), borda + (centro - borda) * perfil_teto(f), f * zt)

    def parede(k, f, t):
        a, b = Vector(ponto_base(k, f)), Vector(ponto_topo(k, f))
        p = a.lerp(b, t)
        if abs(abs(f) - 1) < 1e-6:
            p.z += math.copysign(14 * math.sin(math.pi * t), f)  # leve bojo das portas
        return tuple(p)

    g = Gaiola()
    vidros = []  # contorno (na gaiola) de cada vidro, para as molduras

    def quad(a, b, c, d, vidro):
        g.face([a, b, c, d], 1 if vidro else 0)

    for s in (1, -1):  # laterais
        for k in range(ultima):
            for r in range(len(LINHAS) - 1):
                t0, t1 = LINHAS[r], LINHAS[r + 1]
                quad(parede(k, s, t0), parede(k + 1, s, t0), parede(k + 1, s, t1), parede(k, s, t1),
                     k in VIDROS_LATERAIS and r in LINHAS_VIDRO)
    for k in (0, ultima):  # para-brisa e vigia
        for j in range(len(FRACOES) - 1):
            f0, f1 = FRACOES[j], FRACOES[j + 1]
            for r in range(len(LINHAS) - 1):
                t0, t1 = LINHAS[r], LINHAS[r + 1]
                quad(parede(k, f0, t0), parede(k, f1, t0), parede(k, f1, t1), parede(k, f0, t1),
                     r in LINHAS_VIDRO and 0 < j < len(FRACOES) - 2)
    for k in range(ultima):  # teto
        for j in range(len(FRACOES) - 1):
            f0, f1 = FRACOES[j], FRACOES[j + 1]
            quad(ponto_topo(k, f0), ponto_topo(k, f1), ponto_topo(k + 1, f1), ponto_topo(k + 1, f0), False)

    # vincos: base, quinas das colunas A e C, beiral do teto e contorno dos vidros
    for s in (1, -1):
        for k in range(ultima):
            g.vinco(parede(k, s, 0), parede(k + 1, s, 0), 1.0)
            g.vinco(ponto_topo(k, s), ponto_topo(k + 1, s), 0.45)
        for k in (0, ultima):
            for r in range(len(LINHAS) - 1):
                g.vinco(parede(k, s, LINHAS[r]), parede(k, s, LINHAS[r + 1]), 0.4)
    for k in (0, ultima):
        for j in range(len(FRACOES) - 1):
            g.vinco(parede(k, FRACOES[j], 0), parede(k, FRACOES[j + 1], 0), 1.0)

    arestas = {}
    for ids, mat in g.faces:
        if mat == 1:
            for i, j in zip(ids, ids[1:] + ids[:1]):
                chave = (min(i, j), max(i, j))
                arestas[chave] = arestas.get(chave, 0) + 1
    for (i, j), n in arestas.items():
        if n == 1:
            g.vinco(g.verts[i], g.verts[j], 0.62)
            vidros.append((i, j))
    return g.subdividir(2)


def contornos(bm, material):
    """Laços (listas de pontos, mm, com a normal) na borda das faces de um material."""
    bm.normal_update()
    borda = {}
    for e in bm.edges:
        dentro = [f for f in e.link_faces if f.material_index == material]
        if len(dentro) == 1 and len(e.link_faces) == 2:
            a, b = e.verts
            borda.setdefault(a, []).append(b)
            borda.setdefault(b, []).append(a)
    lacos, vistos = [], set()
    for inicio in borda:
        if inicio in vistos:
            continue
        laco, ant, atual = [], None, inicio
        while atual not in vistos:
            vistos.add(atual)
            n = atual.normal
            laco.append((do_blender(atual.co), Vector((n.x, n.z, -n.y))))
            prox = [v for v in borda[atual] if v is not ant and v not in vistos]
            if not prox:
                break
            ant, atual = atual, prox[0]
        lacos.append(laco)
    return lacos


# ---------------------------------------------------------------- adornos

class Malha:
    def __init__(self):
        self.bm = bmesh.new()

    def face(self, pontos):
        vs = [self.bm.verts.new(para_blender(p)) for p in pontos]
        self.bm.faces.new(vs)

    def grade(self, linhas, fechada=False):
        """Faces entre linhas consecutivas de pontos (todas do mesmo tamanho)."""
        vs = [[self.bm.verts.new(para_blender(p)) for p in linha] for linha in linhas]
        pares = list(zip(vs, vs[1:])) + ([(vs[-1], vs[0])] if fechada else [])
        for a, b in pares:
            for j in range(len(a) - 1):
                self.bm.faces.new([a[j], a[j + 1], b[j + 1], b[j]])
        return vs

    def varrer(self, caminho, perfil, fechado=False, tampas=True):
        """Perfil [(fora, cima)] levado pelo caminho [(ponto, direção "para fora")]."""
        linhas = []
        n = len(caminho)
        for i, (p, fora) in enumerate(caminho):
            ant = caminho[i - 1][0] if (i or fechado) else p
            prox = caminho[(i + 1) % n][0] if (i < n - 1 or fechado) else p
            tang = (Vector(prox) - Vector(ant)).normalized()
            fora = Vector(fora)
            fora = (fora - tang * fora.dot(tang)).normalized()
            cima = tang.cross(fora).normalized()
            if cima.y < 0 and abs(tang.y) < 0.7:
                cima = -cima
            anel = [Vector(p) + fora * a + cima * b for a, b in perfil]
            linhas.append(anel + [anel[0]])
        vs = self.grade(linhas, fechado)
        if tampas and not fechado:
            for linha in (vs[0], vs[-1]):
                pontos = [do_blender(v.co) for v in linha[:-1]]
                self.face(pontos)

    def prisma(self, contorno, z, chanfro=0.0):
        """Contorno (x, y) de lado, extrudado entre z[0] e z[1]."""
        antes = set(self.bm.verts)
        lados = [[self.bm.verts.new(para_blender((x, y, zz))) for x, y in contorno] for zz in z]
        faces = [self.bm.faces.new(lado) for lado in lados]
        n = len(contorno)
        faces += [self.bm.faces.new([lados[0][i], lados[0][(i + 1) % n], lados[1][(i + 1) % n], lados[1][i]])
                  for i in range(n)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        if chanfro:
            arestas = [e for e in self.bm.edges if all(v not in antes for v in e.verts)]
            bmesh.ops.bevel(self.bm, geom=arestas, offset=chanfro / 1000, segments=2, affect="EDGES", profile=0.5)

    def caixa(self, x, y, z, chanfro=0.0):
        antes = set(self.bm.verts)
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        centro = para_blender(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2))
        tam = Vector((x[1] - x[0], z[1] - z[0], y[1] - y[0])) / 1000
        for v in r["verts"]:
            v.co = Vector((v.co.x * tam.x, v.co.y * tam.y, v.co.z * tam.z)) + centro
        if chanfro:
            arestas = [e for e in self.bm.edges if all(v not in antes for v in e.verts)]
            bmesh.ops.bevel(self.bm, geom=arestas, offset=chanfro / 1000, segments=2, affect="EDGES", profile=0.5)


def retangulo(a, b):
    """Perfil retangular centrado: a para fora, b para cima, com os cantos quebrados."""
    q = min(a, b) * 0.3
    return [(-a / 2, -b / 2), (a / 2 - q, -b / 2), (a / 2, -b / 2 + q), (a / 2, b / 2 - q), (a / 2 - q, b / 2),
            (-a / 2, b / 2)]


def passos(a, b, passo):
    n = max(1, math.ceil(abs(b - a) / passo))
    return [a + (b - a) * i / n for i in range(n + 1)]


def trechos_fora_dos_arcos(a, b, y, folga=22.0):
    """Divide [a, b] (x) tirando o que cai nas caixas de roda na altura y."""
    cortes = []
    for cx in sorted(ARCOS):
        if y - RODA_Y < ARCO_RY + folga:
            meia_ = (ARCO_RX + folga) * math.sqrt(max(0.0, 1 - (max(y - RODA_Y, 0) / (ARCO_RY + folga)) ** 2))
            cortes.append((cx - meia_, cx + meia_))
    saida, x = [], a
    for c0, c1 in cortes:
        if c0 > x:
            saida.append((x, min(c0, b)))
        x = max(x, c1)
    if x < b:
        saida.append((x, b))
    return saida


def friso_lateral(m, pele, a, b, y, alto, saliencia, passo=110):
    """Friso nos dois lados, acompanhando a chapa na altura y(x)."""
    yf = y if callable(y) else (lambda _: y)
    for s in (1, -1):
        for x0, x1 in trechos_fora_dos_arcos(a, b, yf((a + b) / 2)):
            caminho = []
            for x in passos(x0, x1, passo):
                z = pele.lado(x, yf(x), s)
                if z is not None:
                    caminho.append(((x, yf(x), s * (z + saliencia / 2 - 1.5)), (0, 0, s)))
            if len(caminho) > 1:
                m.varrer(caminho, retangulo(saliencia, alto))


def para_choque(m, borracha, pele, ponta, s, y, x_fim):
    """Lâmina cromada que atravessa a ponta e volta pelas laterais até x_fim, com ponteiras de
    borracha nas quinas e um friso no meio."""
    prof, alto = 36.0, 124.0  # das ponteiras, a parte mais saliente
    x_face = ponta - s * prof / 2  # o lado de fora delas define o comprimento do carro
    zq = MEIA_LARGURA - prof / 2 - 1
    x_canto = x_face - s * 150
    lado = []
    for x in passos(x_fim, x_canto, 90):
        z = pele.lado(x, y, 1) or meia(x)
        lado.append((x, min(z + prof / 2 - 6, zq)))
    z0 = lado[-1][1]
    canto = [(x_canto + s * 150 * math.sin(t), z0 - 150 * (1 - math.cos(t))) for t in
             (math.radians(a) for a in (18, 36, 54, 72, 90))]
    meio = [(x_face, z) for z in passos(canto[-1][1], 0, 170)[1:]]
    direita = lado + canto + meio
    plano = direita + [(x, -z) for x, z in reversed(direita[:-1])]
    caminho = []
    for i, (x, z) in enumerate(plano):
        ant, prox = plano[max(i - 1, 0)], plano[min(i + 1, len(plano) - 1)]
        tx, tz = prox[0] - ant[0], prox[1] - ant[1]
        fora = Vector((s * abs(tz), 0, -s * tx if z >= 0 else -s * tx))
        # perpendicular no plano, apontando para fora do carro
        n = Vector((tz, 0, -tx))
        if n.dot(Vector((x - (ponta - s * 600), 0, z))) < 0:
            n = -n
        fora = n.normalized()
        caminho.append(((x, y, z), fora))
    m.varrer(caminho, retangulo(26, 114))
    n = len(lado) + len(canto) + 1  # da ponta lateral até pouco depois da quina
    for trecho in (caminho[:n], caminho[-n:]):
        borracha.varrer(trecho, retangulo(prof, alto))
    borracha.varrer(caminho[n - 1:1 - n], [(a + 14, b) for a, b in retangulo(8, 28)])


def painel_da_ponta(m, pele, s, y, z, afastar, colunas=4):
    """Placa que acompanha o painel do bico/rabo, no retângulo (y, z), `afastar` mm para fora."""
    linhas = []
    for yy in y:
        linha = []
        for zz in passos(z[0], z[1], abs(z[1] - z[0]) / colunas):
            x = pele.ponta(yy, zz, s)
            assert x is not None, f"sem painel em y={yy:.0f} z={zz:.0f}"
            linha.append((x + s * afastar, yy, zz))
        linhas.append(linha)
    m.grade(linhas)


def moldura(m, pele, s, y, z, afastar, perfil):
    """Aro retangular assentado no painel da ponta."""
    cantos = [(y[0], z[0]), (y[0], z[1]), (y[1], z[1]), (y[1], z[0])]
    for (ya, za), (yb, zb) in zip(cantos, cantos[1:] + cantos[:1]):
        caminho = []
        for t in passos(0, 1, 1 / 4):
            yy, zz = ya + (yb - ya) * t, za + (zb - za) * t
            caminho.append(((pele.ponta(yy, zz, s) + s * afastar, yy, zz), (s, 0, 0)))
        m.varrer(caminho, perfil)


def adornos(pele, bm_cabine):
    cromo, vidro, vermelho, ambar, fresta = Malha(), Malha(), Malha(), Malha(), Malha()

    # para-choques: os extremos deles são os do carro
    para_choque(cromo, fresta, pele, FRENTE, 1, 462, 1765)
    para_choque(cromo, fresta, pele, TRAS, -1, 515, -1775)

    # protetor lateral (borracha com filete cromado), entre os para-choques
    friso_lateral(cromo, pele, -1735, 1735, 566, 14, 10)
    friso_lateral(fresta, pele, -1735, 1735, 540, 34, 12)
    friso_lateral(cromo, pele, -1700, 640, lambda x: cintura(x) + 1, 12, 10, 130)
    friso_lateral(cromo, pele, -990, 640, 292, 22, 8, 160)  # soleira

    # molduras dos vidros
    for laco in contornos(bm_cabine, 1):
        m = [(tuple(p + n * 1.5), tuple(n)) for p, n in laco]
        cromo.varrer(m, [(-4, -6), (5, -4), (5, 4), (-4, 6)], fechado=True)

    # frente 88+: faróis retangulares nas quinas, grade horizontal larga entre eles e setas embaixo
    y_farol = (590, 718)
    for s in (1, -1):
        z = sorted((s * 450, s * 756))
        painel_da_ponta(vidro, pele, 1, [y_farol[0], 654, y_farol[1]], z, 5, 6)
        painel_da_ponta(cromo, pele, 1, [606, 654, 702], sorted((s * 466, s * 740)), 9, 5)  # refletor
        moldura(cromo, pele, 1, y_farol, z, 12, retangulo(18, 14))
        for zz in (535, 603, 671):  # frisos verticais da lente
            cromo.varrer([((pele.ponta(yy, s * zz, 1) + 11, yy, s * zz), (1, 0, 0)) for yy in passos(604, 704, 33)],
                         retangulo(5, 4))
        painel_da_ponta(ambar, pele, 1, [535, 556, 577], sorted((s * 450, s * 752)), 8, 6)
        moldura(cromo, pele, 1, (532, 580), sorted((s * 446, s * 756)), 10, retangulo(9, 8))

    painel_da_ponta(vidro, pele, 1, [590, 654, 718], (-434, 434), 4, 10)
    for yy in (608, 631, 654, 677, 700):
        cromo.varrer([((pele.ponta(yy, z, 1) + 9, yy, z), (1, 0, 0)) for z in passos(-428, 428, 90)],
                     retangulo(7, 8))
    cromo.varrer([((pele.ponta(yy, 0, 1) + 14, yy, 0), (1, 0, 0)) for yy in passos(592, 716, 31)], retangulo(9, 30))
    moldura(cromo, pele, 1, (586, 722), (-438, 438), 10, retangulo(14, 12))

    # traseira 88+: lanternas horizontais até o recorte da placa, no centro (o bocal fica atrás dela)
    for s in (1, -1):
        painel_da_ponta(vermelho, pele, -1, [642, 690, 740, 788], sorted((s * 280, s * 764)), 12, 8)
        painel_da_ponta(cromo, pele, -1, [650, 686], sorted((s * 292, s * 400)), 14, 2)  # luz de ré
        moldura(cromo, pele, -1, (638, 792), sorted((s * 276, s * 768)), 12, retangulo(14, 10))
        for yy in (689, 739):
            cromo.varrer([((pele.ponta(yy, s * z, -1) - 14, yy, s * z), (-1, 0, 0)) for z in passos(284, 760, 80)],
                         retangulo(4, 4))
        cromo.varrer([((pele.ponta(yy, s * 400, -1) - 14, yy, s * 400), (-1, 0, 0)) for yy in passos(644, 786, 36)],
                     retangulo(4, 6))
    painel_da_ponta(vidro, pele, -1, [640, 715, 790], (-264, 264), 3, 6)
    moldura(cromo, pele, -1, (638, 792), (-266, 266), 14, retangulo(16, 18))  # ressalto: o recorte fica fundo
    moldura(cromo, pele, -1, (658, 772), (-215, 215), 5, retangulo(7, 4))  # a placa
    cromo.varrer([((pele.ponta(812, z, -1) - 6, 812, z), (-1, 0, 0)) for z in passos(-756, 756, 90)], retangulo(9, 10))

    # maçanetas
    for s in (1, -1):
        for x in (-235, -1065):
            z = pele.lado(x, 826, s)
            cromo.caixa((x - 62, x + 62), (816, 840), sorted((s * (z - 3), s * (z + 15))), 5)

    # juntas das portas, do capô e do porta-malas
    def junta_lateral(pontos):
        for s in (1, -1):
            caminho = []
            for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
                n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / 55))
                for i in range(n + (1 if (x1, y1) == pontos[-1] else 0)):
                    x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                    z = pele.lado(x, y, s)
                    if z is not None:
                        caminho.append(((x, y, s * (z + 0.8)), (0, 0, s)))
            fresta.varrer(caminho, retangulo(2.4, 6), tampas=False)

    yc = cintura(0) - 4
    junta_lateral([(655, yc), (668, 700), (668, 360), (630, 302), (-365, 302), (-365, yc)])
    arco = [(ARCOS[1] + (ARCO_RX + 48) * math.cos(a), RODA_Y + (ARCO_RY + 48) * math.sin(a))
            for a in (math.radians(g) for g in (22, 36, 50, 64, 76))]
    junta_lateral([(-365, 302), (-900, 302), *arco, (-1226, 800), (-1222, yc)])

    def junta_de_cima(x0, x1, z):
        for s in (1, -1):
            caminho = [((x, pele.altura(x, s * z) + 0.8, s * z), (0, 1, 0)) for x in passos(x0, x1, 80)]
            fresta.varrer(caminho, retangulo(2.4, 6), tampas=False)

    def junta_atravessada(x, z):
        caminho = [((x, pele.altura(x, zz) + 0.8, zz), (0, 1, 0)) for zz in passos(-z, z, 80)]
        fresta.varrer(caminho, retangulo(2.4, 6), tampas=False)

    junta_de_cima(765, 2050, 668)  # capô
    junta_atravessada(770, 668)
    junta_atravessada(2050, 668)
    junta_de_cima(-2535, -1850, 640)  # tampa do porta-malas
    junta_atravessada(-1850, 640)

    # retrovisores (ficam para fora da largura da lataria, como no carro)
    espelhos = Malha()
    for s in (1, -1):
        espelhos.caixa((528, 614), (958, 1058), sorted((s * 872, s * 986)), 30)
        espelhos.caixa((560, 606), (938, 972), sorted((s * 786, s * 900)), 8)
        vidro.caixa((524, 529), (972, 1044), sorted((s * 884, s * 972)))

    return cromo, vidro, vermelho, ambar, fresta, espelhos


# ---------------------------------------------------------------- interior

def interior():
    """Assoalho, painel e dois bancos inteiriços, só para a cabine não aparecer vazia. O volante é a
    peça "volante" do opala.glb; nada aqui pode encostar nas peças (verificar_interferencias.py)."""
    m = Malha()
    alavanca = GEO["alavanca_cambio"]["pos"]
    piso = (CHAPA_Y + 5, CHAPA_Y + 11)
    topo_tunel = (TUNEL_TOPO + 5, TUNEL_TOPO + 11)
    x0, x1 = CHAPA_X[0] + 12, CHAPA_X[1] - 20
    for s in (1, -1):
        m.caixa((x0, x1), piso, sorted((s * (TUNEL_MEIA + 8), s * 705)))
        m.caixa((x0, x1), (piso[0], topo_tunel[0]), sorted((s * (TUNEL_MEIA + 4), s * (TUNEL_MEIA + 8))))
    # tampo do túnel, aberto em volta da alavanca
    furo = 48.0
    for x in ((max(x0, TUNEL_X[0]), alavanca[0] - furo), (alavanca[0] + furo, x1)):
        m.caixa(x, topo_tunel, (-TUNEL_MEIA - 8, TUNEL_MEIA + 8))
    for s in (1, -1):
        m.caixa((alavanca[0] - furo, alavanca[0] + furo), topo_tunel, sorted((s * furo, s * (TUNEL_MEIA + 8))))

    # painel: dois blocos com a passagem da coluna de direção e a pala por cima dela
    coluna = GEO["coluna_direcao"]["pos"][2]
    perfil = [(630, 782), (525, 790), (470, 850), (484, 898), (560, 910), (630, 910)]
    for z in ((-760, coluna - 62), (coluna + 62, 760)):
        m.prisma(perfil, z, 8)
    m.prisma([(556, 892), (630, 892), (630, 910), (560, 910)], (coluna - 62, coluna + 62))

    # banco dianteiro: assento acima do túnel, sobre dois pés, e encosto inclinado
    for s in (1, -1):
        m.caixa((-250, 90), (piso[1], 556), sorted((s * 250, s * 640)), 10)
    m.prisma([(180, 556), (180, 628), (145, 648), (-250, 628), (-262, 556)], (-690, 690), 22)
    m.prisma([(-160, 634), (-285, 628), (-425, 1055), (-352, 1082), (-306, 1060)], (-690, 690), 24)

    # banco traseiro sobre o degrau do assoalho, encosto e chapeleira (tapam o porta-malas)
    m.prisma([(-770, 600), (-780, 690), (-815, 715), (-1175, 735), (-1195, 700), (-1150, 700), (-930, 575)],
             (-580, 580), 12)
    m.prisma([(-1180, 738), (-1285, 705), (-1465, 925), (-1430, 1000), (-1360, 1010)], (-580, 580), 22)
    m.caixa((-1715, -1440), (896, 912), (-690, 690))
    return m


# ---------------------------------------------------------------- materiais e export

def material(nome, cor, metal, rug, alfa=1.0):
    mat = bpy.data.materials.new(nome)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*cor, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Alpha"].default_value = alfa
    if alfa < 1:
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = (*(min(1.0, c * 2 + 0.02) for c in cor), alfa)
    return mat


def objeto(nome, bm, mat, pai, origem, angulo=40):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
        f.material_index = 0
    bm.transform(Matrix.Translation(-origem))
    me = bpy.data.meshes.new(nome + "_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.set_sharp_from_angle(angle=math.radians(angulo))
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = pai
    assert ob.name == nome
    return ob


def juntar(destino, *origens):
    for o in origens:
        me = bpy.data.meshes.new("tmp")
        o.to_mesh(me)
        o.free()
        destino.from_mesh(me)
        bpy.data.meshes.remove(me)


def separar(bm, indice):
    """Cópia só com as faces do material `indice`."""
    nova = bm.copy()
    bmesh.ops.delete(nova, geom=[f for f in nova.faces if f.material_index != indice], context="FACES")
    return nova


def acertar_cotas(bm_corpo, bm_cabine):
    """A subdivisão encolhe a gaiola: devolve a largura e a altura exatas da ficha."""
    largura = max(abs(do_blender(v.co).z) for v in bm_corpo.verts)
    for bm in (bm_corpo, bm_cabine):
        for v in bm.verts:
            v.co.y *= MEIA_LARGURA / largura
    teto = max(v.co.z for v in bm_cabine.verts) * 1000
    pivo = 960.0  # acima da cintura
    for v in bm_cabine.verts:
        y = v.co.z * 1000
        if y > pivo:
            v.co.z = (pivo + (y - pivo) * (ALTURA - pivo) / (teto - pivo)) / 1000
    print(f"[cotas] largura {2 * largura:.1f} → {2 * MEIA_LARGURA:.0f}; teto {teto:.1f} → {ALTURA}")


def renderizar():
    """Vistas ortográficas de conferência (só locais, em blender/_check/)."""
    CHECK.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type == "MESH"]
    # rodas como discos, só para a conferência
    for cx in ARCOS:
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=RODA["r"] / 1000, depth=RODA["h"] / 1000,
                                                location=para_blender((cx, RODA_Y, s * abs(RODA["pos"][2]))),
                                                rotation=(math.pi / 2, 0, 0))
            m = bpy.data.materials.new("roda_check")
            m.diffuse_color = (0.25, 0.25, 0.27, 1)
            bpy.context.object.data.materials.append(m)
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    centro, tam = (mn + mx) / 2, max(mx - mn)
    cam = bpy.data.cameras.new("check")
    cam.type, cam.ortho_scale = "ORTHO", tam * 1.1
    co = bpy.data.objects.new("check", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 1200, 700
    vistas = {"mais_x": (1, 0, 0), "menos_x": (-1, 0, 0), "lado": (0, -1, 0), "topo": (0, 0, 1),
              "tres_quartos": (0.8, -1, 0.45), "tras_quartos": (-0.8, -1, 0.45)}
    for nome, d in vistas.items():
        d = Vector(d).normalized()
        co.location = centro + d * tam * 3
        co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(CHECK / f"lataria_{nome}.png")
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bm_corpo = corpo()
    bm_cabine = cabine()
    acertar_cotas(bm_corpo, bm_cabine)
    fim_da_aba = recortar_arcos(bm_corpo)
    pele = Pele(bm_corpo, bm_cabine)
    cromo, vidro, vermelho, ambar, fresta, espelhos = adornos(pele, bm_cabine)

    vidros_cabine = separar(bm_cabine, 1)
    pintura_cabine = separar(bm_cabine, 0)
    bm_cabine.free()
    juntar(bm_corpo, pintura_cabine, espelhos.bm)

    geo = GEO["monobloco"]
    origem = para_blender(geo["pos"])
    pai = bpy.data.objects.new("monobloco", None)
    bpy.context.scene.collection.objects.link(pai)
    pai.location = origem
    grupos = [
        ("lataria", bm_corpo, material("pintura_preta_metalica", (0.012, 0.013, 0.017), 0.65, 0.28)),
        ("janelas", vidros_cabine, material("vidro_janela", (0.035, 0.065, 0.075), 0.4, 0.08, 0.55)),
        ("vidros", vidro.bm, material("vidro_escuro", (0.035, 0.055, 0.064), 0.4, 0.08)),
        ("cromados", cromo.bm, material("cromado", (0.78, 0.79, 0.81), 1.0, 0.18)),
        ("lanternas", vermelho.bm, material("lanterna_vermelha", (0.55, 0.008, 0.006), 0.1, 0.2, 0.82)),
        ("setas", ambar.bm, material("lanterna_ambar", (0.8, 0.27, 0.004), 0.1, 0.2)),
        ("borrachas", fresta.bm, material("borracha_preta", (0.004, 0.004, 0.004), 0.0, 0.8)),
        ("caixas_roda", caixas_de_roda(fim_da_aba).bm, material("fundo_caixa_roda", (0.012, 0.012, 0.012), 0.0, 0.95)),
        ("interior", interior().bm, material("interior_cinza_fosco", (0.12, 0.12, 0.125), 0.0, 0.92)),
    ]
    total = 0
    for nome, bm, mat in grupos:
        ob = objeto(nome, bm, mat, pai, origem)
        ob.data.calc_loop_triangles()
        n = len(ob.data.loop_triangles)
        total += n
        print(f"[{nome}] {n} triângulos")

    bpy.context.view_layer.update()
    pontos = [do_blender(o.matrix_world @ v.co) for o in pai.children for v in o.data.vertices]
    mn = [min(p[i] for p in pontos) for i in range(3)]
    mx = [max(p[i] for p in pontos) for i in range(3)]
    print(f"[caixa] x {mn[0]:.1f}..{mx[0]:.1f}  y {mn[1]:.1f}..{mx[1]:.1f}  z {mn[2]:.1f}..{mx[2]:.1f}")
    print(f"[total] {total} triângulos")
    if total > LIMITE_TRIANGULOS:
        sys.exit(f"ERRO: {total} triângulos, limite {LIMITE_TRIANGULOS}")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(SAIDA),
        export_format="GLB",
        export_yup=True,
        export_texcoords=False,
        export_copyright="Opala3D, CC BY 4.0",
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print(f"[ok] {SAIDA} ({SAIDA.stat().st_size / 1e3:.0f} kB)")
    if "--sem-renders" not in sys.argv:
        renderizar()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
