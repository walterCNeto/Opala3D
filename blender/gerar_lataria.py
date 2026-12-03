"""Gera a lataria própria (sedã 4 portas, linha 88+, estilizada) e exporta public/models/lataria.glb.

Uso:  blender -b -t 2 -P blender/gerar_lataria.py                  (Blender 5.x)
      blender -b -t 2 -P blender/gerar_lataria.py -- --sem-renders

A geometria sai só das cotas de data/parts.json (veículo e rodas) e das curvas deste script; nenhuma
malha é lida de outro modelo. Licença CC BY 4.0, como o resto do modelo.

O corpo é um loft de seções transversais e a cabine uma gaiola de colunas, os dois alisados por
subdivisão (Catmull-Clark, com vincos); depois entram o recorte das caixas de roda, os paralamas
internos, os adornos e o interior simples.
O node "monobloco" tem um filho por grupo de material: lataria, janelas (translúcidas), vidros (fundos
escuros da grade, da placa e os espelhos), cromados, borrachas (protetor lateral, juntas e ponteiras
dos para-choques), caixas_roda e interior. Faróis, faroletes, lanternas, faróis de ré e luz da placa são
nodes próprios fora do monobloco, com o id da peça.
Capô, tampa do porta-malas e as quatro portas (data/aberturas.json) são filhos vazios do monobloco,
com a origem na dobradiça e uma malha por grupo ("<abertura>__<grupo>").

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
ABERTURAS = json.loads((RAIZ / "data" / "aberturas.json").read_text(encoding="utf-8-sig"))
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
# Por arco (dianteiro, traseiro): o túnel abre além da aba para o pneu esterçado e no fim do curso
# (verificar_interferencias.py, item "movimento"); (|z| do fundo, raios do túnel, raios do vão)
CAIXAS = {
    ARCOS[0]: (430.0, (348.0, 436.0), (296.0, 306.0)),
    ARCOS[1]: (590.0, (348.0, 436.0), (262.0, 306.0)),
}
CAIXA_DEGRAU = 18.0  # quanto o túnel entra em z, depois da aba, antes de atingir os raios maiores
for cx, (fundo, _, vao) in CAIXAS.items():
    assert max(vao) < RODA["r"], "o vão da parede apareceria por fora do pneu"
    assert fundo < abs(GEO["roda_diant_e"]["pos"][2]) - RODA["h"] / 2, "o paralama interno entraria na roda"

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
    """Paralamas internos: continuam a aba para dentro, abrem-se num túnel maior que o arco (o pneu
    esterça e sobe lá dentro) e fecham o fundo em volta do vão dos braços."""
    m = Malha()

    def na_elipse(x, y, raios):
        cx = min(ARCOS, key=lambda c: abs(c - x))
        rx, ry = raios(CAIXAS[cx])
        if y < RODA_Y:
            return cx + math.copysign(rx, x - cx), y
        a = math.atan2((y - RODA_Y) / ARCO_RY, (x - cx) / ARCO_RX)
        return cx + rx * math.cos(a), RODA_Y + ry * math.sin(a)

    piso = CHAPA_Y + 3.0  # abaixo da chapa do assoalho estão as soleiras: ali não há paralama
    for a, b in fim_da_aba:
        if max(a[1], b[1]) <= piso:
            continue
        a, b = ((x, max(y, piso), z) for x, y, z in (a, b))
        s = math.copysign(1.0, a[2])
        fundo = s * CAIXAS[min(ARCOS, key=lambda c: abs(c - a[0]))][0]
        degrau = a[2] - s * CAIXA_DEGRAU, b[2] - s * CAIXA_DEGRAU
        tunel = [(*na_elipse(p[0], p[1], lambda c: c[1]), z) for p, z in zip((a, b), degrau)]
        tunel = [(x, max(y, piso), z) for x, y, z in tunel]
        no_fundo = [(x, y, fundo) for x, y, _ in tunel]
        vao = [(*na_elipse(p[0], p[1], lambda c: c[2]), fundo) for p in (a, b)]
        vao = [(x, max(y, piso), z) for x, y, z in vao]
        m.face([a, b, tunel[1], tunel[0]])
        m.face([tunel[0], tunel[1], no_fundo[1], no_fundo[0]])
        m.face([no_fundo[0], no_fundo[1], vao[1], vao[0]])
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


def adornos(pele, bm_cabine, portas):
    """Adornos da parte fixa. O que anda com uma porta (molduras, maçaneta, retrovisor) vai direto para
    as malhas dela; os frisos laterais saem inteiros, à parte, para serem cortados nas frestas."""
    cromo, vidro, fresta = Malha(), Malha(), Malha()
    lampadas = {i: {g: Malha() for g in GRUPOS_LAMPADA} for i in LAMPADAS}
    frisos_cromo, frisos_borracha = Malha(), Malha()

    # para-choques: os extremos deles são os do carro
    para_choque(cromo, fresta, pele, FRENTE, 1, 462, 1765)
    para_choque(cromo, fresta, pele, TRAS, -1, 515, -1775)

    # protetor lateral (borracha com filete cromado), entre os para-choques
    friso_lateral(frisos_cromo, pele, -1735, 1735, 566, 14, 10)
    friso_lateral(frisos_borracha, pele, -1735, 1735, 540, 34, 12)
    friso_lateral(frisos_cromo, pele, -1700, 640, lambda x: cintura(x) + 1, 12, 10, 130)
    friso_lateral(cromo, pele, -990, 640, 292, 22, 8, 160)  # soleira

    # molduras dos vidros
    for laco in contornos(bm_cabine, 1):
        m = [(tuple(p + n * 1.5), tuple(n)) for p, n in laco]
        centro = sum((p for p, _ in laco), Vector()) / len(laco)
        porta = porta_em(portas, centro)
        (porta["cromados"] if porta else cromo).varrer(m, [(-4, -6), (5, -4), (5, 4), (-4, 6)], fechado=True)

    # frente 88+: faróis retangulares nas quinas, grade horizontal larga entre eles e setas embaixo
    y_farol = (590, 718)
    for s in (1, -1):
        lado = "d" if s > 0 else "e"
        farol, farolete = lampadas[f"farol_{lado}"], lampadas[f"farolete_{lado}"]
        z = sorted((s * 450, s * 756))
        painel_da_ponta(farol["vidros"], pele, 1, [y_farol[0], 654, y_farol[1]], z, 5, 6)
        painel_da_ponta(farol["cromados"], pele, 1, [606, 654, 702], sorted((s * 466, s * 740)), 9, 5)  # refletor
        moldura(farol["cromados"], pele, 1, y_farol, z, 12, retangulo(18, 14))
        for zz in (535, 603, 671):  # frisos verticais da lente
            farol["cromados"].varrer([((pele.ponta(yy, s * zz, 1) + 11, yy, s * zz), (1, 0, 0)) for yy in passos(604, 704, 33)],
                         retangulo(5, 4))
        painel_da_ponta(farolete["setas"], pele, 1, [535, 556, 577], sorted((s * 450, s * 752)), 8, 6)
        moldura(farolete["cromados"], pele, 1, (532, 580), sorted((s * 446, s * 756)), 10, retangulo(9, 8))

    painel_da_ponta(vidro, pele, 1, [590, 654, 718], (-434, 434), 4, 10)
    for yy in (608, 631, 654, 677, 700):
        cromo.varrer([((pele.ponta(yy, z, 1) + 9, yy, z), (1, 0, 0)) for z in passos(-428, 428, 90)],
                     retangulo(7, 8))
    cromo.varrer([((pele.ponta(yy, 0, 1) + 14, yy, 0), (1, 0, 0)) for yy in passos(592, 716, 31)], retangulo(9, 30))
    moldura(cromo, pele, 1, (586, 722), (-438, 438), 10, retangulo(14, 12))

    # traseira 88+: lanternas horizontais até o recorte da placa, no centro (o bocal fica atrás dela)
    for s in (1, -1):
        lado = "d" if s > 0 else "e"
        lanterna, re_ = lampadas[f"lanterna_tras_{lado}"], lampadas[f"farol_re_{lado}"]
        painel_da_ponta(lanterna["lanternas"], pele, -1, [642, 690, 740, 788], sorted((s * 280, s * 764)), 12, 8)
        painel_da_ponta(re_["cromados"], pele, -1, [650, 686], sorted((s * 292, s * 400)), 14, 2)  # luz de ré
        moldura(lanterna["cromados"], pele, -1, (638, 792), sorted((s * 276, s * 768)), 12, retangulo(14, 10))
        for yy in (689, 739):
            lanterna["cromados"].varrer([((pele.ponta(yy, s * z, -1) - 14, yy, s * z), (-1, 0, 0)) for z in passos(284, 760, 80)],
                         retangulo(4, 4))
        lanterna["cromados"].varrer(
            [((pele.ponta(yy, s * 400, -1) - 14, yy, s * 400), (-1, 0, 0)) for yy in passos(644, 786, 36)],
            retangulo(4, 6))
    painel_da_ponta(vidro, pele, -1, [640, 715, 790], (-264, 264), 3, 6)
    moldura(cromo, pele, -1, (638, 792), (-266, 266), 14, retangulo(16, 18))  # ressalto: o recorte fica fundo
    moldura(cromo, pele, -1, (658, 772), (-215, 215), 5, retangulo(7, 4))  # a placa
    cromo.varrer([((pele.ponta(812, z, -1) - 6, 812, z), (-1, 0, 0)) for z in passos(-756, 756, 90)], retangulo(9, 10))

    # luz da placa, no alto do recorte
    x = pele.ponta(783, 0, -1)
    lampadas["luz_placa"]["cromados"].caixa((x - 14, x + 1), (776, 790), (-36, 36), 3)
    lampadas["luz_placa"]["vidros"].caixa((x - 12, x - 4), (772, 777), (-28, 28))

    # maçanetas
    for s in (1, -1):
        for x in (-235, -1065):
            z = pele.lado(x, 826, s)
            porta = porta_em(portas, Vector((x, 826, s * z)))
            porta["cromados"].caixa((x - 62, x + 62), (816, 840), sorted((s * (z - 3), s * (z + 15))), 5)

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

    for porta in portas:
        if porta["lado"] == 1:  # o contorno é o mesmo dos dois lados
            junta_lateral(porta["contorno"] + porta["contorno"][:1])

    def junta_de_cima(x0, x1, z):
        for s in (1, -1):
            caminho = [((x, pele.altura(x, s * z) + 0.8, s * z), (0, 1, 0)) for x in passos(x0, x1, 80)]
            fresta.varrer(caminho, retangulo(2.4, 6), tampas=False)

    def junta_atravessada(x, z):
        caminho = [((x, pele.altura(x, zz) + 0.8, zz), (0, 1, 0)) for zz in passos(-z, z, 80)]
        fresta.varrer(caminho, retangulo(2.4, 6), tampas=False)

    for x0, x1, z in (CAPO, TAMPA):
        junta_de_cima(x0, x1, z)
        junta_atravessada(x0, z)
        junta_atravessada(x1, z)

    # retrovisores (ficam para fora da largura da lataria, como no carro)
    for s in (1, -1):
        porta = next(p for p in portas if p["id"] == f"porta_diant_{'d' if s > 0 else 'e'}")
        porta["lataria"].caixa((528, 614), (958, 1058), sorted((s * 872, s * 986)), 30)
        porta["lataria"].caixa((560, 606), (938, 972), sorted((s * 786, s * 900)), 8)
        porta["vidros"].caixa((524, 529), (972, 1044), sorted((s * 884, s * 972)))

    # colunas B: ficam no carro quando as portas abrem
    colunas = Malha()
    for s in (1, -1):
        caminho = []
        topo_b = coluna(3, 1.0)[1]
        for y in passos(300, topo_b - 12, 60):
            z = pele.lado(-367, y, s)
            if z is not None:
                caminho.append(((-367, y, s * (z - 32)), (0, 0, s)))
        colunas.varrer(caminho, retangulo(24, 62))

    return cromo, vidro, lampadas, fresta, colunas, frisos_cromo, frisos_borracha


# ---------------------------------------------------------------- aberturas

# (x de trás, x da frente, meia largura) do capô e da tampa do porta-malas, em planta
CAPO = (800.0, 2050.0, 668.0)
TAMPA = (-2535.0, -1850.0, 640.0)
GRUPOS_ABERTURA = ("lataria", "janelas", "vidros", "cromados", "borrachas")
# lâmpadas separadas do monobloco (ids das peças): o app acende cada uma
LAMPADAS = (*(f"{n}_{s}" for n in ("farol", "farolete", "lanterna_tras", "farol_re") for s in "ed"), "luz_placa")
GRUPOS_LAMPADA = ("cromados", "vidros", "lanternas", "setas")
# |z| mínimo do que pertence à porta, na chapa do corpo, na cabine e nos frisos
PORTA_Z = {"corpo": 785.0, "cabine": 590.0, "frisos": 700.0}
FRACAO_TETO = 0.945  # altura (fração cintura → teto) do contorno de cima das portas


def coluna(k, t):
    """(x, y) da coluna k da cabine na fração t, já com o acerto de altura (ESCALA_TETO)."""
    xb, xt, _, borda = COLUNAS[k]
    yb = cintura(xb) - 8.0
    y = yb + (borda - yb) * t
    if y > PIVO_TETO:
        y = PIVO_TETO + (y - PIVO_TETO) * ESCALA_TETO[0]
    return xb + (xt - xb) * t, y


def contornos_das_portas():
    """Contorno (x, y) de lado das portas dianteira e traseira, da saia ao beiral do teto."""
    yc = cintura(0) - 4
    a, meio, c = (coluna(k, FRACAO_TETO) for k in (1, 2, 5))
    b3, b4, fim = (coluna(k, FRACAO_TETO) for k in (3, 4, 6))
    b = ((b3[0] + b4[0]) / 2, (b3[1] + b4[1]) / 2)
    diant = [(668, 360), (668, 700), (655, yc), (a[0] + 38, a[1]), meio, b, (-365, yc), (-365, 302), (630, 302)]
    arco = [(ARCOS[1] + (ARCO_RX + 48) * math.cos(g), RODA_Y + (ARCO_RY + 48) * math.sin(g))
            for g in (math.radians(v) for v in (22, 36, 50, 64, 76))]
    tras = [(-365, 302), (-900, 302), *arco, (-1226, 800), (-1262, yc), (fim[0] - 38, fim[1]), c, b, (-365, yc)]
    return diant, tras


def dentro_do_contorno(contorno, x, y):
    dentro = False
    for (x0, y0), (x1, y1) in zip(contorno, contorno[1:] + contorno[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            dentro = not dentro
    return dentro


def porta_em(portas, p):
    return next((q for q in portas if q["lado"] * p.z > PORTA_Z["cabine"] and dentro_do_contorno(q["contorno"], p.x, p.y)),
                None)


def novas_portas():
    return [{"id": f"porta_{nome}_{'d' if s > 0 else 'e'}", "lado": s, "contorno": contorno,
             **{g: Malha() for g in GRUPOS_ABERTURA}}
            for nome, contorno in zip(("diant", "tras"), contornos_das_portas()) for s in (1, -1)]


def riscar(bm, ponto, normal, perto):
    """Corta pelo plano (mm, referencial do app) só as faces cujos vértices passam no filtro `perto`."""
    faces = [f for f in bm.faces if perto([do_blender(v.co) for v in f.verts])]
    if not faces:
        return
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, dist=0.00002, plane_co=para_blender(ponto),
                           plane_no=para_blender(normal) * 1000)


def cruza(pontos, eixo, lo, hi):
    vals = [getattr(p, eixo) for p in pontos]
    return min(vals) <= hi and max(vals) >= lo


def mover(origem, destino, escolhe):
    """Passa de `origem` para a Malha `destino` as faces cujo centro (mm) passa em `escolhe`."""
    ids = {f.index for f in origem.faces if escolhe(do_blender(f.calc_center_median()))}
    if not ids:
        return 0
    copia = origem.copy()
    copia.faces.ensure_lookup_table()
    origem.faces.ensure_lookup_table()
    bmesh.ops.delete(copia, geom=[f for f in copia.faces if f.index not in ids], context="FACES")
    bmesh.ops.delete(origem, geom=[f for f in origem.faces if f.index in ids], context="FACES")
    juntar(destino.bm, copia)
    return len(ids)


def cortar_portas(bm, portas, grupo, onde):
    z_min = PORTA_Z[onde]
    for porta in portas:
        s, contorno = porta["lado"], porta["contorno"]
        for (x0, y0), (x1, y1) in zip(contorno, contorno[1:] + contorno[:1]):
            riscar(bm, (x0, y0, 0), (y1 - y0, x0 - x1, 0), lambda ps: (
                all(s * p.z > z_min - 40 for p in ps)
                and cruza(ps, "x", min(x0, x1) - 2, max(x0, x1) + 2)
                and cruza(ps, "y", min(y0, y1) - 2, max(y0, y1) + 2)))
        bm.faces.index_update()
        mover(bm, porta[grupo], lambda c: s * c.z > z_min and dentro_do_contorno(contorno, c.x, c.y))


def cortar_tampa(bm, limites):
    """Recorta do corpo o retângulo (em planta) do capô ou da tampa do porta-malas."""
    x0, x1, z = limites
    alto = lambda ps: all(p.y > 650 for p in ps)
    for x in (x0, x1):
        riscar(bm, (x, 0, 0), (1, 0, 0), lambda ps: alto(ps) and cruza(ps, "x", x - 1, x + 1) and cruza(ps, "z", -z, z))
    for s in (1, -1):
        riscar(bm, (0, 0, s * z), (0, 0, 1),
               lambda ps: alto(ps) and cruza(ps, "z", s * z - 1, s * z + 1) and cruza(ps, "x", x0, x1))
    tampa = Malha()
    bm.faces.index_update()
    n = mover(bm, tampa, lambda c: c.y > 700 and x0 < c.x < x1 and abs(c.z) < z)
    assert n, "recorte vazio"
    return tampa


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

    # painel: dois blocos, o nicho do quadro de instrumentos com a passagem da coluna, e a pala
    coluna = GEO["coluna_direcao"]["pos"][2]
    perfil = [(630, 782), (525, 790), (470, 850), (484, 898), (560, 910), (630, 910)]
    for z in ((-760, coluna - 165), (coluna + 165, 760)):
        m.prisma(perfil, z, 8)
    nicho = [(630, 782), (525, 790), (470, 850), (480, 886), (560, 892), (630, 892)]
    for z in ((coluna - 165, coluna - 62), (coluna + 62, coluna + 165)):
        m.prisma(nicho, z, 6)
    m.prisma([(566, 892), (630, 892), (630, 910), (572, 910)], (coluna - 165, coluna + 165))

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


PIVO_TETO = 960.0  # acima da cintura
ESCALA_TETO = [1.0]  # fator de altura acima do pivô, definido em acertar_cotas


def acertar_cotas(bm_corpo, bm_cabine):
    """A subdivisão encolhe a gaiola: devolve a largura e a altura exatas da ficha."""
    largura = max(abs(do_blender(v.co).z) for v in bm_corpo.verts)
    for bm in (bm_corpo, bm_cabine):
        for v in bm.verts:
            v.co.y *= MEIA_LARGURA / largura
    teto = max(v.co.z for v in bm_cabine.verts) * 1000
    ESCALA_TETO[0] = (ALTURA - PIVO_TETO) / (teto - PIVO_TETO)
    for v in bm_cabine.verts:
        y = v.co.z * 1000
        if y > PIVO_TETO:
            v.co.z = (PIVO_TETO + (y - PIVO_TETO) * ESCALA_TETO[0]) / 1000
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
    portas = novas_portas()
    cromo, vidro, lampadas, fresta, colunas, frisos_cromo, frisos_borracha = adornos(pele, bm_cabine, portas)

    # dobradiças: portas na coluna da frente de cada uma; capô e tampa na base do para-brisa e do vigia
    pivos = {"capo": (CAPO[0], pele.altura(CAPO[0] + 5, 600), 0.0),
             "tampa_porta_malas": (TAMPA[1], pele.altura(TAMPA[1] - 5, 600), 0.0)}
    for porta in portas:
        x = max(p[0] for p in porta["contorno"])
        pivos[porta["id"]] = (x, 600.0, porta["lado"] * pele.lado(x - 8, 600, porta["lado"]))

    vidros_cabine = separar(bm_cabine, 1)
    pintura_cabine = separar(bm_cabine, 0)
    bm_cabine.free()
    capo, tampa = cortar_tampa(bm_corpo, CAPO), cortar_tampa(bm_corpo, TAMPA)
    cortar_portas(bm_corpo, portas, "lataria", "corpo")
    cortar_portas(pintura_cabine, portas, "lataria", "cabine")
    cortar_portas(vidros_cabine, portas, "janelas", "cabine")
    cortar_portas(frisos_cromo.bm, portas, "cromados", "frisos")
    cortar_portas(frisos_borracha.bm, portas, "borrachas", "frisos")
    juntar(bm_corpo, pintura_cabine, colunas.bm)
    juntar(cromo.bm, frisos_cromo.bm)
    juntar(fresta.bm, frisos_borracha.bm)
    pecas_moveis = {"capo": {"lataria": capo}, "tampa_porta_malas": {"lataria": tampa},
                    **{p["id"]: {g: p[g] for g in GRUPOS_ABERTURA} for p in portas}}
    assert set(pecas_moveis) == {a["id"] for a in ABERTURAS}, "aberturas.json não bate com o script"

    geo = GEO["monobloco"]
    origem = para_blender(geo["pos"])

    def vazio(nome, local, pai=None):
        ob = bpy.data.objects.new(nome, None)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = pai
        ob.location = local
        assert ob.name == nome
        return ob

    pai = vazio("monobloco", origem)
    mats = {
        "lataria": material("pintura_preta_metalica", (0.012, 0.013, 0.017), 0.65, 0.28),
        "janelas": material("vidro_janela", (0.035, 0.065, 0.075), 0.4, 0.08, 0.55),
        "vidros": material("vidro_escuro", (0.035, 0.055, 0.064), 0.4, 0.08),
        "cromados": material("cromado", (0.78, 0.79, 0.81), 1.0, 0.18),
        "lanternas": material("lanterna_vermelha", (0.55, 0.008, 0.006), 0.1, 0.2, 0.82),
        "setas": material("lanterna_ambar", (0.8, 0.27, 0.004), 0.1, 0.2),
        "borrachas": material("borracha_preta", (0.004, 0.004, 0.004), 0.0, 0.8),
        "caixas_roda": material("fundo_caixa_roda", (0.012, 0.012, 0.012), 0.0, 0.95),
        "interior": material("interior_cinza_fosco", (0.12, 0.12, 0.125), 0.0, 0.92),
    }
    fixas = {"lataria": bm_corpo, "janelas": vidros_cabine, "vidros": vidro.bm, "cromados": cromo.bm,
             "borrachas": fresta.bm,
             "caixas_roda": caixas_de_roda(fim_da_aba).bm, "interior": interior().bm}
    grupos = [(nome, bm, mats[nome], pai, origem) for nome, bm in fixas.items()]
    for ident, malhas in pecas_moveis.items():
        pivo = para_blender(pivos[ident])
        no = vazio(ident, pivo - origem, pai)
        grupos += [(f"{ident}__{g}", m.bm, mats[g], no, pivo) for g, m in malhas.items() if m.bm.faces]
    # lâmpadas: nodes próprios, fora do monobloco, na posição da peça de mesmo id (a "_d" espelha a "_e")
    for ident, malhas in lampadas.items():
        x, y, z = GEO[ident if ident in GEO else ident[:-2] + "_e"]["pos"]
        centro = para_blender((x, y, -z if ident not in GEO else z))
        no = vazio(ident, centro)
        grupos += [(f"{ident}__{g}", m.bm, mats[g], no, centro) for g, m in malhas.items() if m.bm.faces]
    total = 0
    for nome, bm, mat, dono, centro in grupos:
        ob = objeto(nome, bm, mat, dono, centro)
        ob.data.calc_loop_triangles()
        n = len(ob.data.loop_triangles)
        total += n
        print(f"[{nome}] {n} triângulos")

    bpy.context.view_layer.update()
    pontos = [do_blender(o.matrix_world @ v.co) for o in bpy.context.scene.objects if o.type == "MESH"
              for v in o.data.vertices]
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
