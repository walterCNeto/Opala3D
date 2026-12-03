"""Gera o cenário da oficina (galpão, elevador de 2 colunas e mobiliário) e exporta o glb bruto em
blender/_check/brutos/oficina.glb; `npm run otimizar-glb` o publica em public/models/oficina.glb.

Uso:  blender -b -t 2 -P blender/gerar_oficina.py        (Blender 5.x)
      npm run otimizar-glb -- oficina

Tudo sai deste script (geometria e texturas procedurais), sem marcas nem nomes comerciais; licença
CC BY 4.0, como o resto do modelo. O texto do pôster usa a fonte embutida do Blender.

Referencial do app: mm, x frente do carro, y cima, +z direita. O interior do galpão tem
x = ±7500, z = ±7000 e paredes de 4500 (cumeeira a 5800). O mobiliário fica encostado nas paredes,
fora da área livre em volta do elevador (portas abertas no chão e peças espalhadas na montagem).

Nodes: galpao, mobiliario, coletor, coletor_funil (sobe com o carro), elev_fixo (colunas e
travessão), elev_carro (carros e braços, vão no grupo que o elevador ergue) e os repetidos
(pneu_N, cavalete_N, chave_N, luminaria_N, trelica_N), que o otimizador junta em instâncias.
A oclusão ambiente é calculada aqui: na textura do piso e nas cores de vértice do resto.
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_pecas import RAIZ, Malha, circulo  # noqa: E402

SAIDA = RAIZ / "blender" / "_check" / "brutos" / "oficina.glb"
LIMITE_TRIANGULOS = 70_000
MEIA_X, MEIA_Z = 7500.0, 7000.0
PAREDE, CUMEEIRA = 4500.0, 5800.0
BARRADO = 1100.0
BLOCO_MM = 1600.0  # lado de uma repetição da textura de blocos
COL_Z = 1450.0  # colunas do elevador
APOIOS = [(550.0, 470.0), (-620.0, 472.0)]  # (x, |z|) das sapatas, sob as longarinas
APOIO_Y = 235.0  # face de baixo das longarinas
FUNIL_X = 1050.0  # coletor sob o cárter

random.seed(89)
rng = np.random.default_rng(89)

# nome: (cor sRGB, metálico, rugosidade, emissão)
CORES = {
    "piso": ("#ffffff", 0.0, 0.38, 0), "bloco": ("#e4e2da", 0.0, 0.9, 0), "barrado": ("#6d7f8c", 0.0, 0.75, 0),
    "friso": ("#d9a400", 0.0, 0.6, 0), "estrutura": ("#4a5258", 0.55, 0.55, 0), "telha": ("#8d969c", 0.5, 0.55, 0),
    "telha_clara": ("#e9f2f4", 0.0, 0.5, 0.75), "porta": ("#9aa2a8", 0.65, 0.45, 0),
    "madeira": ("#8a6a45", 0.0, 0.7, 0), "aco": ("#8e969c", 0.8, 0.35, 0), "aco_escuro": ("#34383c", 0.6, 0.5, 0),
    "preto": ("#1a1b1d", 0.1, 0.6, 0), "borracha": ("#141415", 0.0, 0.92, 0), "vermelho": ("#b3231d", 0.35, 0.38, 0),
    "azul": ("#23527c", 0.35, 0.42, 0), "amarelo": ("#d9a400", 0.2, 0.5, 0), "verde": ("#2f7d45", 0.2, 0.5, 0),
    "laranja": ("#c8661f", 0.2, 0.55, 0), "painel": ("#c9b48f", 0.0, 0.85, 0), "papel": ("#f1eee2", 0.0, 0.9, 0),
    "tinta": ("#23272b", 0.0, 0.9, 0), "tubo_luz": ("#ffffff", 0.0, 0.5, 2.2),
    # elevador: materiais próprios, porque ele esmaece junto com o foco
    "col_azul": ("#2b4a6b", 0.45, 0.4, 0), "col_amarelo": ("#e0a800", 0.3, 0.45, 0),
    "col_aco": ("#9aa2a8", 0.85, 0.3, 0), "col_preto": ("#202225", 0.4, 0.55, 0),
    "col_borracha": ("#101011", 0.0, 0.92, 0), "col_vermelho": ("#c01f18", 0.2, 0.4, 0),
    "col_verde": ("#2f8c4a", 0.2, 0.4, 0),
}

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def para_blender(p):
    return Vector((p[0], -p[2], p[1])) / 1000.0


def linear(hexa):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return tuple(c(int(hexa[i:i + 2], 16)) for i in (1, 3, 5))


# ---------------------------------------------------------------- construtor


class Obra:
    """Sólidos (normais recalculadas) e painéis soltos (normal dada), em mm no referencial do app."""

    def __init__(self):
        self.s = Malha()
        self.p = Malha()

    def caixa(self, x, y, z, mat, bevel=6.0):
        """Caixa pelos intervalos."""
        dim = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
        self.s.caixa(dim, ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), mat, bevel)

    def barra(self, a, b, w, h, mat, bevel=3.0):
        """Perfil retangular de a até b: w na horizontal, h no outro lado."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        lado = d.cross(Y) if abs(d.dot(Y)) < 0.99 else Z.copy()
        lado.normalize()
        cima = lado.cross(d).normalized()
        m = Matrix((d, cima, lado)).transposed()
        self.s.caixa(((b - a).length, h, w), (a + b) / 2, mat, bevel, m)

    def cil(self, r, a, b, mat, seg=16):
        a, b = Vector(a), Vector(b)
        eixo = b - a
        giro = Y.rotation_difference(eixo.normalized()).to_matrix()
        aneis = [[a + eixo * t + giro @ Vector((r * math.cos(2 * math.pi * i / seg), 0,
                                                r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
                 for t in (0.0, 1.0)]
        self.s.grade(aneis, mat, tampas=True)

    def cano(self, pontos, r, mat, seg=8):
        self.s.tubo(pontos, r, mat, seg)

    def quad(self, pts, mat, normal):
        pts = [Vector(p) for p in pts]
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(Vector(normal)) < 0:
            pts = pts[::-1]
        self.p.add(pts, [tuple(range(len(pts)))], mat)

    def painel(self, o, u, v, nu, nv, mat, normal):
        """Retângulo o + u·[0,1] + v·[0,1], dividido para a oclusão de vértice ter onde variar."""
        o, u, v = Vector(o), Vector(u), Vector(v)
        for i in range(nu):
            for j in range(nv):
                self.quad([o + u * (a / nu) + v * (b / nv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))],
                          mat, normal)


materiais = {}


def material(nome, imagem=None):
    if nome in materiais:
        return materiais[nome]
    cor, metal, rug, emissao = CORES[nome]
    mat = bpy.data.materials.new(("elev_" if nome.startswith("col_") else "of_") + nome)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tom = (*linear(cor), 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rug
    if imagem is None:
        bsdf.inputs["Base Color"].default_value = tom
    else:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = imagem
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        ent = [s for s in mix.inputs if s.type == "RGBA"]
        mix.inputs[0].default_value = 1.0
        nt.links.new(tex.outputs["Color"], ent[0])
        ent[1].default_value = tom
        nt.links.new(next(s for s in mix.outputs if s.type == "RGBA"), bsdf.inputs["Base Color"])
    if emissao:
        bsdf.inputs["Emission Color"].default_value = tom
        bsdf.inputs["Emission Strength"].default_value = emissao
    materiais[nome] = mat
    return mat


def uv_de(nome, p, n):
    """UV (Blender) de um ponto do app; só o piso e as paredes têm textura."""
    if nome == "piso":
        return ((p.x + MEIA_X) / (2 * MEIA_X), (MEIA_Z - p.z) / (2 * MEIA_Z))
    return ((p.z if abs(n.x) > abs(n.z) else p.x) / BLOCO_MM, p.y / BLOCO_MM)


def malha_blender(nome, obra, origem=(0, 0, 0)):
    bm = bmesh.new()
    nomes = []
    for parte, recalcular in ((obra.s, True), (obra.p, False)):
        if not parte.faces:
            continue
        verts = [bm.verts.new(para_blender(v - Vector(origem))) for v in parte.verts]
        novas = []
        for indices, mat in parte.faces:
            if mat not in nomes:
                nomes.append(mat)
            try:
                f = bm.faces.new([verts[i] for i in indices])
            except ValueError:
                continue
            f.material_index = nomes.index(mat)
            novas.append(f)
        if recalcular:
            bmesh.ops.recalc_face_normals(bm, faces=novas)
        for v in verts:
            if not v.link_faces:
                bm.verts.remove(v)
    bm.normal_update()
    if any(n in ("piso", "bloco", "barrado") for n in nomes):
        camada = bm.loops.layers.uv.new("uv")
        for f in bm.faces:
            normal = Vector((f.normal.x, f.normal.z, -f.normal.y))
            for laco in f.loops:
                c = laco.vert.co
                p = Vector((c.x, c.z, -c.y)) * 1000 + Vector(origem)
                laco[camada].uv = uv_de(nomes[f.material_index], p, normal)
    me = bpy.data.meshes.new(nome + "_mesh")
    bm.to_mesh(me)
    bm.free()
    for n in nomes:
        me.materials.append(materiais.get(n) or material(n))
    me.set_sharp_from_angle(angle=math.radians(35))
    return me


def objeto(nome, me=None, pos=(0, 0, 0), pai=None, giro_y=0.0, escala=1.0):
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = para_blender(pos)
    ob.rotation_euler = (0, 0, giro_y)  # +y do app = +z do Blender
    ob.scale = (escala,) * 3
    if pai:
        ob.parent = pai
    assert ob.name == nome, f"nome alterado pelo Blender: {nome} -> {ob.name}"
    return ob


def peca(nome, obra, pai=None, origem=(0, 0, 0)):
    return objeto(nome, malha_blender(nome, obra, origem), origem, pai)


def repetir(prefixo, obra, lugares):
    """Objetos que dividem a mesma malha; lugares = [(pos, giro_y, escala)]."""
    me = malha_blender(prefixo, obra)
    return [objeto(f"{prefixo}_{i + 1}", me, pos, None, giro, escala) for i, (pos, giro, escala) in enumerate(lugares)]


# ---------------------------------------------------------------- texturas


def ruido(lado, celulas):
    """Ruído de valor que se repete sem emenda, de 0 a 1."""
    g = rng.random((celulas, celulas))
    t = np.arange(lado) * celulas / lado
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a, b = i % celulas, (i + 1) % celulas
    lin = g[a] * (1 - f)[:, None] + g[b] * f[:, None]
    return lin[:, a] * (1 - f) + lin[:, b] * f


def imagem(nome, rgb):
    """rgb: (linhas, colunas, 3) sRGB de 0 a 1, linha 0 = v 0."""
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(nome, w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = "PNG"
    img.pack()
    return img


def textura_blocos(lado=512):
    """Blocos de 400 × 200 com junta amarrada, pintados."""
    mm = np.arange(lado) * BLOCO_MM / lado
    x, y = np.meshgrid(mm, mm)
    fiada = (y // 200).astype(int)
    xd = x + (fiada % 2) * 200
    junta = ((y % 200) < 11) | ((xd % 400) < 11)
    tom = rng.uniform(0.94, 1.0, (8, 8))[fiada % 8, ((xd // 400).astype(int)) % 4]
    v = tom * (0.96 + 0.05 * ruido(lado, 64) + 0.03 * (ruido(lado, 256) - 0.5))
    v = np.where(junta, v * 0.8, v)
    return np.repeat(v[..., None], 3, axis=2)


def textura_piso(oclusao, lado=1024):
    """Concreto com epóxi cinza, manchas de óleo, faixas amarelas e a oclusão já multiplicada."""
    u = (np.arange(lado) + 0.5) / lado
    x = np.tile(u * 2 * MEIA_X - MEIA_X, (lado, 1))
    z = np.tile((MEIA_Z - u * 2 * MEIA_Z)[:, None], (1, lado))
    base = np.array([0.50, 0.52, 0.54])
    v = 0.93 + 0.09 * ruido(lado, 12) + 0.05 * ruido(lado, 48) + 0.05 * (ruido(lado, 384) - 0.5)
    rgb = base * v[..., None]

    def pintar(mascara, cor, forca=1.0):
        nonlocal rgb
        a = (mascara * forca)[..., None]
        rgb = rgb * (1 - a) + np.array(cor) * a

    # juntas de dilatação
    junta = (np.abs((x + 2500) % 5000 - 2500) < 12) | (np.abs((z + 3500) % 7000 - 3500) < 12)
    pintar(junta.astype(float), (0.33, 0.34, 0.35), 0.8)
    # faixas de segurança: retângulo em volta do elevador, zebrado junto das colunas e corredor
    ax, az = np.abs(x), np.abs(z)
    faixa = ((np.abs(ax - 3400) < 50) & (az < 2400)) | ((np.abs(az - 2350) < 50) & (ax < 3450))
    faixa |= (np.abs(az - 4700) < 45) & (ax < 6900)
    zebra = (ax < 420) & (az > 1700) & (az < 2300)
    pintar((zebra & ((x + z) % 240 < 120)).astype(float), (0.86, 0.68, 0.08), 0.92)
    pintar((zebra & ((x + z) % 240 >= 120)).astype(float), (0.12, 0.12, 0.12), 0.9)
    desgaste = 0.75 + 0.25 * ruido(lado, 96)
    pintar(faixa * desgaste, (0.86, 0.68, 0.08), 0.95)
    # manchas de óleo: debaixo do motor, do câmbio e do diferencial, junto da bancada e do tambor
    manchas = [(1100, 60, 330, 0.55), (700, -180, 130, 0.45), (380, 120, 190, 0.4), (-1330, -80, 210, 0.38),
               (-6200, -5600, 420, 0.6), (-2200, -5600, 260, 0.3), (5200, -4900, 300, 0.28), (-5200, 4600, 360, 0.35)]
    manchas += [(float(rng.uniform(-6500, 6500)), float(rng.uniform(-6000, 6000)), float(rng.uniform(40, 130)),
                 float(rng.uniform(0.15, 0.35))) for _ in range(16)]
    borda = ruido(lado, 80) - 0.5
    for cx, cz, r, forca in manchas:
        d = np.hypot(x - cx, z - cz) / r + borda * 0.9
        pintar(np.clip((1.15 - d) * 2.2, 0, 1), (0.13, 0.12, 0.10), forca)
    # oclusão: grade grossa ampliada por interpolação
    ny, nx = oclusao.shape
    iy = np.clip(u * ny - 0.5, 0, ny - 1)
    ix = np.clip(u * nx - 0.5, 0, nx - 1)
    linhas = np.array([np.interp(iy, np.arange(ny), oclusao[:, j]) for j in range(nx)]).T
    cheia = np.array([np.interp(ix, np.arange(nx), linhas[i]) for i in range(lado)])
    return rgb * cheia[..., None]


# ---------------------------------------------------------------- galpão


def galpao():
    o = Obra()
    # piso: um retângulo só, com textura própria
    o.quad([(-MEIA_X, 0, -MEIA_Z), (MEIA_X, 0, -MEIA_Z), (MEIA_X, 0, MEIA_Z), (-MEIA_X, 0, MEIA_Z)], "piso", Y)

    def parede(ponto, u, comprimento, normal, y0=0.0, y1=PAREDE):
        n = max(1, round(comprimento / 600))
        faixas = [(y0, min(y1, BARRADO), "barrado", 3), (max(y0, BARRADO), y1, "bloco", 6)]
        for a, b, mat, nv in faixas:
            if b - a > 1:
                o.painel(Vector(ponto) + Y * a, Vector(u) * comprimento, Y * (b - a), n, nv, mat, normal)
        if y0 < BARRADO:
            o.painel(Vector(ponto) + Y * BARRADO + Vector(normal) * 4, Vector(u) * comprimento, Y * 60, n, 1, "friso",
                     normal)

    parede((-MEIA_X, 0, -MEIA_Z), X, 2 * MEIA_X, Z)
    parede((-MEIA_X, 0, MEIA_Z), X, 2 * MEIA_X, -Z)
    parede((MEIA_X, 0, -MEIA_Z), Z, 2 * MEIA_Z, -X)
    # parede dos fundos, com o vão da porta de enrolar
    porta_meia, porta_h = 2400.0, 3600.0
    parede((-MEIA_X, 0, -MEIA_Z), Z, MEIA_Z - porta_meia, X)
    parede((-MEIA_X, 0, porta_meia), Z, MEIA_Z - porta_meia, X)
    o.painel((-MEIA_X, porta_h, -porta_meia), Z * (2 * porta_meia), Y * (PAREDE - porta_h), 8, 2, "bloco", X)
    # empenas triangulares
    for s in (-1, 1):
        n = 12
        for i in range(n):
            za, zb = -MEIA_Z + 2 * MEIA_Z * i / n, -MEIA_Z + 2 * MEIA_Z * (i + 1) / n
            ya, yb = (PAREDE + (CUMEEIRA - PAREDE) * (1 - abs(z) / MEIA_Z) for z in (za, zb))
            pts = [(s * MEIA_X, PAREDE, za), (s * MEIA_X, PAREDE, zb), (s * MEIA_X, yb, zb)]
            if ya > PAREDE + 1:
                pts.append((s * MEIA_X, ya, za))
            o.quad(pts, "bloco", -X * s)
    # porta de enrolar: lâminas onduladas, guias, caixa do rolo e fechadura
    x = -MEIA_X + 45
    passo = 100.0
    for i in range(int(porta_h / passo)):
        y = i * passo
        perfil = [(x - 22, y + 2), (x, y + 18), (x + 8, y + 50), (x, y + 82), (x - 22, y + 99)]
        for (xa, ya), (xb, yb) in zip(perfil, perfil[1:]):
            o.quad([(xa, ya, -porta_meia), (xa, ya, porta_meia), (xb, yb, porta_meia), (xb, yb, -porta_meia)],
                   "porta", X)
    for s in (-1, 1):
        o.caixa((-MEIA_X, -MEIA_X + 110), (0, porta_h), sorted((s * porta_meia, s * (porta_meia + 110))), "estrutura")
    o.caixa((-MEIA_X, -MEIA_X + 330), (porta_h, porta_h + 330), (-porta_meia - 110, porta_meia + 110), "porta", 40)
    o.caixa((-MEIA_X + 55, -MEIA_X + 75), (1050, 1110), (-90, 90), "aco_escuro")
    # pilares
    for px in (-3750, 0, 3750):
        for s in (-1, 1):
            o.caixa((px - 90, px + 90), (0, PAREDE), sorted((s * MEIA_Z, s * (MEIA_Z - 130))), "estrutura")
    for px in (-MEIA_X, MEIA_X):
        for pz in (-MEIA_Z, MEIA_Z):
            o.caixa(sorted((px, px - math.copysign(150, px))), (0, PAREDE),
                    sorted((pz, pz - math.copysign(150, pz))), "estrutura")
    # telhado: duas águas em faixas, uma translúcida a cada quatro, e terças
    n = 15
    for s in (-1, 1):
        for i in range(n):
            xa, xb = -MEIA_X + 2 * MEIA_X * i / n, -MEIA_X + 2 * MEIA_X * (i + 1) / n
            mat = "telha_clara" if i % 4 == 2 else "telha"
            u = Vector((0, CUMEEIRA - PAREDE + 40, -s * MEIA_Z))
            o.painel((xa, PAREDE + 40, s * MEIA_Z), (xb - xa, 0, 0), u, 1, 4, mat, -Y)
        for f in (0.2, 0.45, 0.7, 0.95):
            z, y = s * MEIA_Z * (1 - f), PAREDE + (CUMEEIRA - PAREDE) * f
            o.caixa((-MEIA_X, MEIA_X), (y - 55, y + 25), (z - 35, z + 35), "estrutura", 0)
    # rede de ar comprimido e eletrocalha
    o.cano([(-MEIA_X + 300, 2900, -MEIA_Z + 60), (MEIA_X - 300, 2900, -MEIA_Z + 60)], 22, "azul")
    for px in (-5200, -300, 5000):
        o.cano([(px, 2900, -MEIA_Z + 60), (px, 1500, -MEIA_Z + 60)], 16, "azul")
        o.caixa((px - 45, px + 45), (1400, 1500), (-MEIA_Z + 20, -MEIA_Z + 100), "amarelo")
    o.caixa((-MEIA_X + 200, MEIA_X - 200), (3500, 3560), (MEIA_Z - 110, MEIA_Z - 10), "aco", 0)
    return o


def trelica():
    o = Obra()
    y0, y1 = PAREDE - 40, CUMEEIRA - 90
    o.barra((0, y0, -MEIA_Z), (0, y0, MEIA_Z), 70, 90, "estrutura")
    for s in (-1, 1):
        o.barra((0, y0 + 60, s * MEIA_Z), (0, y1, 0), 70, 90, "estrutura")
    n = 8
    altura = lambda z: y0 + 60 + (y1 - y0 - 60) * (1 - abs(z) / MEIA_Z)
    zs = [-MEIA_Z + 2 * MEIA_Z * i / n for i in range(n + 1)]
    for i in range(1, n):
        o.barra((0, y0, zs[i]), (0, altura(zs[i]), zs[i]), 45, 45, "estrutura", 0)
    for i in range(n):
        a, b = (i, i + 1) if zs[i] + zs[i + 1] < 0 else (i + 1, i)
        o.barra((0, y0, zs[a]), (0, altura(zs[b]), zs[b]), 40, 40, "estrutura", 0)
    return o


def luminaria():
    """Calha com duas lâmpadas tubulares; origem no eixo da calha."""
    o = Obra()
    o.caixa((-660, 660), (-10, 55), (-140, 140), "aco", 18)
    for s in (-1, 1):
        o.cil(22, (-600, -34, s * 65), (600, -34, s * 65), "tubo_luz", 10)
        for px in (-625, 600):
            o.caixa((px, px + 25), (-60, -10), (s * 65 - 30, s * 65 + 30), "aco_escuro", 0)
    for px in (-450, 450):
        o.cil(6, (px, 55, 0), (px, 330, 0), "aco_escuro", 6)
    return o


# ---------------------------------------------------------------- mobiliário


def bancada(o, cx, z0):
    """Bancada encostada na parede de z0 (z0 = face da parede), com morsa e ferramentas em cima."""
    z1 = z0 + 750
    o.caixa((cx - 1200, cx + 1200), (850, 910), (z0 + 20, z1), "madeira", 8)
    for px in (cx - 1150, cx - 20, cx + 1110):
        for pz in (z0 + 50, z1 - 90):
            o.caixa((px, px + 60), (0, 850), (pz, pz + 60), "aco_escuro")
    o.caixa((cx - 1150, cx + 1170), (230, 260), (z0 + 60, z1 - 40), "aco_escuro")
    o.caixa((cx + 40, cx + 1100), (610, 845), (z0 + 60, z1 - 25), "azul")  # gaveteiro
    for i in (0, 1):
        o.caixa((cx + 330, cx + 810), (640 + i * 100, 662 + i * 100), (z1 - 30, z1 - 5), "aco")
    # morsa
    mx = cx - 850
    o.cil(95, (mx, 905, z1 - 190), (mx, 950, z1 - 190), "aco_escuro", 20)
    o.caixa((mx - 70, mx + 70), (950, 1030), (z1 - 330, z1 - 70), "azul", 18)
    for dz, w in ((z1 - 110, 55), (z1 + 20, 45)):
        o.caixa((mx - 105, mx + 105), (975, 1085), (dz - w / 2, dz + w / 2), "azul", 14)
        o.caixa((mx - 105, mx + 105), (1065, 1088), (dz - w / 2 - 6, dz + w / 2 + 6), "aco", 3)
    o.cil(16, (mx, 995, z1 - 100), (mx, 995, z1 + 90), "aco", 12)
    o.cil(8, (mx - 110, 995, z1 + 82), (mx + 110, 995, z1 + 82), "aco", 8)
    # ferramentas e latas
    for i, (dx, r, h, mat) in enumerate([(-250, 55, 170, "vermelho"), (-100, 45, 120, "aco"), (880, 70, 190, "amarelo"),
                                         (1040, 40, 230, "verde")]):
        o.cil(r, (cx + dx, 910, z0 + 200 + 30 * i), (cx + dx, 910 + h, z0 + 200 + 30 * i), mat, 18)
    o.caixa((cx + 180, cx + 620), (910, 1080), (z0 + 120, z0 + 330), "vermelho", 18)  # maleta
    o.cano([(cx + 290, 1080, z0 + 225), (cx + 310, 1135, z0 + 225), (cx + 490, 1135, z0 + 225),
            (cx + 510, 1080, z0 + 225)], 12, "preto")
    for i in range(5):
        px = cx - 560 + i * 95
        o.cil(11, (px, 922, z1 - 320), (px + 40, 922, z1 - 120), "aco", 8)
    o.cil(26, (cx + 100, 940, z1 - 150), (cx + 240, 940, z1 - 150), "preto", 12)  # parafusadeira
    o.caixa((cx + 115, cx + 160), (910, 940), (z1 - 190, z1 - 150), "preto")


def chave():
    """Chave de boca com anel, em pé no painel; origem no gancho (boca para cima)."""
    o = Obra()
    arco = [(26 * math.cos(a), 26 * math.sin(a)) for a in [math.radians(g) for g in range(130, 411, 28)]]
    o.cano([(u, v, 0) for u, v in arco], 10, "aco", 8)
    o.caixa((-11, 11), (-260, -22), (-7, 7), "aco", 4)
    o.cano([(u, v - 280, 0) for u, v in circulo(22, 14)] + [(22, -280, 0)], 9, "aco", 8)
    return o


def painel_ferramentas(o, cx, z0):
    face = z0 + 40
    o.caixa((cx - 1250, cx + 1250), (1280, 2420), (z0, face), "painel", 6)
    for a, b in (((cx - 1270, cx + 1270), (2420, 2460)), ((cx - 1270, cx + 1270), (1240, 1280))):
        o.caixa(a, b, (z0, face + 20), "aco_escuro")
    # martelos, serrote, chaves de fenda e rolo de mangueira
    for i, px in enumerate((cx + 330, cx + 480)):
        o.cil(14, (px, 1650, face + 25), (px, 2150, face + 25), "madeira", 10)
        o.caixa((px - 75, px + 75), (2130, 2200 - 8 * i), (face + 5, face + 55), "aco_escuro", 10)
    o.quad([(cx + 640, 2230, face + 12), (cx + 1120, 2180, face + 12), (cx + 1120, 2090, face + 12),
            (cx + 640, 2060, face + 12)], "aco", Z)
    o.caixa((cx + 520, cx + 650), (2050, 2245), (face, face + 30), "laranja", 20)
    for i in range(8):
        px = cx + 620 + i * 72
        o.cil(20, (px, 1760, face + 30), (px, 1890, face + 30), "vermelho" if i % 2 else "amarelo", 10)
        o.cil(6, (px, 1560 + (i % 3) * 30, face + 30), (px, 1760, face + 30), "aco", 8)
    anel = [(cx - 960 + 170 * math.cos(2 * math.pi * i / 28), 1560 + 170 * math.sin(2 * math.pi * i / 28), face + 45)
            for i in range(28)]
    o.s.tubo(anel, 24, "preto", 8, fechado=True)


def carrinho(o, cx, cz):
    """Carrinho de ferramentas vermelho, frente para +z."""
    o.caixa((cx - 380, cx + 380), (170, 940), (cz - 230, cz + 230), "vermelho", 22)
    o.caixa((cx - 400, cx + 400), (940, 975), (cz - 245, cz + 245), "preto", 8)
    y = 205.0
    for h in (210, 160, 120, 100, 100):
        o.caixa((cx - 345, cx + 345), (y, y + h - 14), (cz + 228, cz + 244), "vermelho", 5)
        o.caixa((cx - 300, cx + 300), (y + h - 52, y + h - 32), (cz + 242, cz + 264), "aco", 5)
        y += h
    o.cano([(cx + 378, 800, cz - 150), (cx + 450, 830, cz - 150), (cx + 450, 830, cz + 150),
            (cx + 378, 800, cz + 150)], 14, "aco")
    for dx in (-310, 310):
        for dz in (-170, 170):
            o.cil(62, (cx + dx - 22, 62, cz + dz), (cx + dx + 22, 62, cz + dz), "borracha", 18)
            o.caixa((cx + dx - 34, cx + dx + 34), (105, 175), (cz + dz - 30, cz + dz + 30), "aco_escuro")
    for i, mat in enumerate(("amarelo", "aco", "azul")):
        px = cx - 250 + i * 170
        o.cil(38, (px, 975, cz - 60), (px, 1080 + 30 * i, cz - 60), mat, 14)


def pneu():
    """Pneu deitado, eixo y, origem no centro."""
    o = Obra()
    perfil = [(205, -80), (258, -97), (300, -92), (318, -70), (322, -45), (312, -40), (312, -30), (323, -25),
              (323, 25), (312, 30), (312, 40), (322, 45), (318, 70), (300, 92), (258, 97), (205, 80), (196, 45),
              (196, -45)]
    o.s.revolver(perfil, "borracha", 28)
    return o


def macaco(o, cx, cz):
    """Macaco jacaré apontando para -x."""
    for s in (-1, 1):
        o.barra((cx - 420, 90, cz + s * 150), (cx + 380, 110, cz + s * 150), 28, 110, "vermelho", 8)
        o.cil(42, (cx - 400, 42, cz + s * 168), (cx - 400, 42, cz + s * 205), "aco_escuro", 14)
        o.cil(55, (cx + 360, 55, cz + s * 168), (cx + 360, 55, cz + s * 215), "aco_escuro", 14)
        o.barra((cx + 250, 150, cz + s * 70), (cx - 330, 250, cz + s * 70), 34, 55, "vermelho", 8)
    o.caixa((cx - 120, cx + 360), (60, 135), (cz - 135, cz + 135), "vermelho", 15)
    o.cil(62, (cx - 80, 150, cz), (cx + 270, 170, cz), "aco", 16)
    o.cil(78, (cx - 335, 255, cz), (cx - 335, 285, cz), "aco_escuro", 18)
    o.caixa((cx - 360, cx - 310), (235, 262), (cz - 80, cz + 80), "vermelho")
    o.cil(20, (cx + 330, 150, cz), (cx + 900, 760, cz), "aco", 10)
    o.cil(28, (cx + 730, 578, cz), (cx + 900, 760, cz), "borracha", 10)


def cavalete():
    o = Obra()
    for sx in (-1, 1):
        for sz in (-1, 1):
            o.barra((sx * 150, 8, sz * 150), (sx * 42, 270, sz * 42), 26, 34, "amarelo", 5)
        o.caixa(sorted((sx * 135, sx * 175)), (0, 18), (-175, 175), "amarelo")
    o.caixa((-55, 55), (250, 300), (-55, 55), "amarelo", 8)
    o.cil(26, (0, 240, 0), (0, 430, 0), "aco", 14)
    o.caixa((-60, 60), (420, 448), (-38, 38), "aco_escuro")
    for s in (-1, 1):
        o.caixa(sorted((s * 38, s * 60)), (440, 478), (-38, 38), "aco_escuro")
    o.cil(7, (-80, 280, 0), (80, 280, 0), "aco", 8)
    return o


def tambor(o, cx, cz, mat, y=0.0):
    perfil = [(0, 0), (292, 0), (300, 12), (290, 22), (290, 285), (302, 298), (290, 311), (290, 575), (302, 588),
              (290, 601), (290, 855), (300, 866), (292, 880), (270, 880), (265, 866), (0, 866)]
    o.s.revolver(perfil, mat, 28, "y", (cx, y, cz), fechado=False)
    o.cil(35, (cx + 150, y + 860, cz), (cx + 150, y + 885, cz), "aco", 12)


def compressor(o, cx, cz):
    """Tanque deitado ao longo de x com motor e cabeçote em cima."""
    perfil = [(0, -640), (150, -625), (230, -570), (245, -520), (245, 520), (230, 570), (150, 625), (0, 640)]
    o.s.revolver(perfil, "azul", 26, "x", (cx, 420, cz), fechado=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            o.caixa((cx + sx * 420 - 30, cx + sx * 420 + 30), (0, 240), (cz + sz * 140 - 22, cz + sz * 140 + 22),
                    "aco_escuro")
        o.cil(85, (cx + sx * 480, 85, cz - 235), (cx + sx * 480, 85, cz - 185), "borracha", 18)
    o.caixa((cx - 430, cx + 430), (655, 690), (cz - 170, cz + 170), "aco_escuro")
    o.cil(125, (cx - 330, 825, cz), (cx - 40, 825, cz), "aco_escuro", 22)  # motor
    o.caixa((cx + 110, cx + 330), (690, 830), (cz - 110, cz + 110), "aco", 12)
    for px in (cx + 150, cx + 270):
        for k in range(6):
            o.caixa((px - 55, px + 55), (840 + k * 28, 852 + k * 28), (cz - 85, cz + 85), "aco", 2)
        o.cil(34, (px, 830, cz), (px, 1010, cz), "aco_escuro", 12)
    o.caixa((cx - 190, cx + 330), (690, 1030), (cz + 130, cz + 175), "amarelo", 60)  # proteção da correia
    o.cano([(cx + 150, 1000, cz), (cx + 150, 1080, cz), (cx + 450, 1080, cz), (cx + 540, 700, cz)], 16, "aco")
    o.cil(55, (cx + 540, 700, cz - 20), (cx + 540, 700, cz + 40), "papel", 18)  # manômetro
    o.cano([(cx + 420, 640, cz), (cx + 560, 830, cz), (cx + 560, 940, cz)], 22, "preto")


def extintor(o, x, z):
    """Preso na parede de x (face em x), voltado para +x."""
    cx = x + 120
    o.cil(95, (cx, 900, z), (cx, 1400, z), "vermelho", 22)
    o.s.revolver([(95, 0), (88, 35), (55, 60), (28, 68), (28, 100), (0, 100)], "vermelho", 22, "y", (cx, 1400, z),
                 fechado=False)
    o.caixa((cx - 45, cx + 45), (1500, 1535), (z - 25, z + 25), "preto")
    o.caixa((cx - 10, cx + 110), (1540, 1560), (z - 18, z + 18), "aco_escuro")
    o.cano([(cx, 1520, z + 30), (cx + 40, 1480, z + 125), (cx + 90, 1200, z + 115), (cx + 95, 1030, z + 60)], 14,
           "preto")
    o.caixa((x, x + 30), (1150, 1230), (z - 110, z + 110), "aco_escuro")
    o.caixa((x, x + 8), (1700, 1940), (z - 120, z + 120), "vermelho", 2)  # placa
    o.caixa((x + 8, x + 12), (1730, 1910), (z - 90, z + 90), "papel", 0)
    o.caixa((x + 12, x + 16), (1750, 1850), (z - 35, z + 35), "vermelho", 0)


def estante(o, x, cz):
    """Estante com caixas, encostada na parede de x positivo."""
    for pz in (cz - 1100, cz - 30, cz + 1040):
        for px in (x - 560, x - 70):
            o.caixa((px, px + 50), (0, 2200), (pz, pz + 50), "azul")
    cores = ("laranja", "painel", "azul", "painel", "verde")
    for i, y in enumerate((300, 900, 1500, 2100)):
        o.caixa((x - 560, x - 20), (y, y + 35), (cz - 1100, cz + 1090), "aco")
        if i == 3:
            continue
        z = cz - 1060
        while z < cz + 800:
            w, h = random.uniform(230, 420), random.uniform(200, 440)
            o.caixa((x - random.uniform(450, 540), x - 80), (y + 35, y + 35 + h), (z, min(z + w, cz + 1030)),
                    random.choice(cores), 14)
            z += w + random.uniform(40, 120)


def texto(o, frase, centro, altura, z, mat="tinta"):
    """Frase na fonte embutida do Blender, virada para +z, centrada em centro = (x, y)."""
    curva = bpy.data.curves.new("txt", "FONT")
    curva.body = frase
    curva.align_x, curva.align_y = "CENTER", "CENTER"
    curva.size = altura
    curva.resolution_u = 1
    ob = bpy.data.objects.new("txt", curva)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for f in me.polygons:
        o.quad([(centro[0] + me.vertices[i].co.x, centro[1] + me.vertices[i].co.y, z) for i in f.vertices], mat, Z)
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(curva)


def poster(o, cx, z0):
    """Pôster genérico de esquema de motor: corte de um seis em linha desenhado com traços."""
    o.caixa((cx - 780, cx + 780), (1230, 2470), (z0, z0 + 14), "preto", 3)
    o.caixa((cx - 750, cx + 750), (1260, 2440), (z0 + 12, z0 + 18), "papel", 0)
    z = z0 + 21

    def traco(pontos, w=11, mat="tinta"):
        for (xa, ya), (xb, yb) in zip(pontos, pontos[1:]):
            d = Vector((xb - xa, yb - ya, 0)).normalized() * (w / 2)
            n = Vector((-d.y, d.x, 0))
            a, b = Vector((cx + xa, ya, z)) - d, Vector((cx + xb, yb, z)) + d
            o.quad([a + n, b + n, b - n, a - n], mat, Z)

    def ret(x0, y0, x1, y1, **k):
        traco([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], **k)

    def circ(x, y, r, **k):
        traco([(x + r * math.cos(2 * math.pi * i / 20), y + r * math.sin(2 * math.pi * i / 20)) for i in range(21)], **k)

    texto(o, "ESQUEMA DE MOTOR", (cx, 2340), 125, z)
    ret(-520, 1610, 400, 2050)  # bloco
    ret(-520, 2060, 400, 2160)  # cabeçote
    for i in range(6):
        x = -445 + i * 154
        h = (0, 90, 45)[i % 3]
        ret(x - 52, 1860 + h, x + 52, 1960 + h)  # pistão
        traco([(x, 1880 + h), (x + (0, 20, -20)[i % 3], 1690 + (0, 25, 12)[i % 3])], w=16, mat="azul")  # biela
        circ(x, 2110, 24, mat="vermelho")  # válvulas
        circ(x + (0, 20, -20)[i % 3], 1680 + (0, 25, 12)[i % 3], 24)
    traco([(-560, 1670), (440, 1670)], w=18, mat="vermelho")  # virabrequim
    traco([(-520, 2200), (400, 2200)], w=14, mat="azul")  # comando
    circ(530, 1670, 95)
    circ(530, 2000, 55)
    traco([(440, 1670), (530, 1765), (585, 2000), (530, 2055), (475, 2000), (440, 1670)], w=8)
    ret(-520, 1500, 400, 1600)  # cárter
    for frase, x, y in (("COMANDO", -610, 2230), ("PISTÃO", -640, 1950), ("BIELA", -640, 1780),
                        ("VIRABREQUIM", -370, 1420), ("CÁRTER", 220, 1420), ("POLIAS", 600, 1500)):
        texto(o, frase, (cx + x, y), 56, z)
    texto(o, "6 CILINDROS EM LINHA", (cx, 1325), 62, z, "azul")


def mobiliario():
    o = Obra()
    parede = -MEIA_Z + 130  # face dos pilares da parede da bancada
    bancada(o, -2300, parede - 100)
    painel_ferramentas(o, -2300, -MEIA_Z + 5)
    carrinho(o, 700, -6350)
    poster(o, 2250, -MEIA_Z + 5)
    macaco(o, 2300, 5700)
    tambor(o, -6650, -6100, "azul")
    tambor(o, -5950, -6350, "verde")
    tambor(o, -6700, -5350, "aco_escuro")
    compressor(o, -5800, 5900)
    extintor(o, -MEIA_X, -3500)
    estante(o, MEIA_X, 900)
    # lixeira, caixa de panos e mangueira enrolada
    o.s.revolver([(0, 0), (200, 0), (235, 620), (250, 640), (215, 650), (190, 30), (0, 30)], "aco", 20, "y",
                 (-4200, 0, -6500), fechado=False)
    o.caixa((3600, 4150), (0, 420), (-6750, -6300), "laranja", 30)
    return o


def pneus():
    lugares = []
    for cx, cz, n in ((5900, -6100, 4), (6750, -5300, 3), (4900, -6350, 2)):
        for i in range(n):
            lugares.append(((cx + random.uniform(-30, 30), 97 + i * 196, cz + random.uniform(-30, 30)),
                            random.uniform(0, 6.28), 1.0))
    return lugares


# ---------------------------------------------------------------- coletor de óleo


def coletor():
    """Base com rodízios, sob o cárter; o funil é outro node e sobe com o carro."""
    o = Obra()
    cx = FUNIL_X
    o.s.revolver([(0, 62), (255, 62), (275, 128), (262, 132), (240, 80), (0, 80)], "aco_escuro", 28, "y", (cx, 0, 0),
                 fechado=False)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, z = cx + 210 * math.cos(a), 210 * math.sin(a)
        o.cil(30, (x, 30, z - 14), (x, 30, z + 14), "borracha", 14)
        o.caixa((x - 20, x + 20), (50, 66), (z - 20, z + 20), "aco")
    o.s.anel(24, 34, 62, 125, "aco", "y", (cx, 0, 0), 16)
    f = Obra()
    f.cil(20, (cx, -1450, 0), (cx, 135, 0), "aco", 12)
    f.s.revolver([(24, 128), (60, 135), (150, 168), (160, 172), (146, 172), (58, 146), (20, 142)], "vermelho", 26,
                 "y", (cx, 0, 0))
    return o, f


# ---------------------------------------------------------------- elevador


def coluna(s):
    """Coluna do lado s (±1) com base, cabos, corrente, proteção e, na esquerda, o painel de comando."""
    o = Obra()
    z = s * COL_Z
    dentro, fora = z - s * 150, z + s * 150

    def faixa(a, b):
        return tuple(sorted((a, b)))

    o.caixa((-230, 230), (0, 28), faixa(z - 270, z + 270), "col_preto", 5)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, pz = sx * 180, z + sz * 220
            o.cil(26, (x, 26, pz), (x, 52, pz), "col_aco", 6)
        o.barra((sx * 110, 260, z), (sx * 220, 30, z), 18, 60, "col_azul")
    # perfil em C: alma por fora, abas e bordas viradas, aberto para dentro
    o.caixa((-110, 110), (28, 3800), faixa(fora, fora - s * 30), "col_azul")
    for sx in (-1, 1):
        o.caixa(faixa(sx * 110, sx * 82), (28, 3800), faixa(fora - s * 28, dentro), "col_azul")
        o.caixa(faixa(sx * 84, sx * 52), (28, 3800), faixa(dentro, dentro + s * 22), "col_azul")
    o.caixa((-82, 82), (28, 3800), faixa(z - s * 5, z + s * 12), "col_preto", 0)  # guia, no fundo do C
    # cabo de equalização e corrente na face da frente
    o.cil(8, (122, 70, z + s * 40), (122, 3725, z + s * 40), "col_aco", 8)
    o.cil(34, (112, 70, z + s * 40), (134, 70, z + s * 40), "col_preto", 14)
    for i in range(46):
        y = 520 + i * 68
        o.caixa((111, 121), (y, y + 54), faixa(z - s * 55, z - s * 33 if i % 2 else z - s * 40), "col_preto", 2)
    o.caixa((-125, 125), (3690, 3800), faixa(z - 160, z + 160), "col_azul", 16)
    for sx in (-1, 1):
        o.caixa(faixa(sx * 112, sx * 118), (60, 420), faixa(fora - s * 40, dentro + s * 60), "col_amarelo", 2)
    if s < 0:
        # painel de comando na face de fora
        o.caixa((-105, 105), (1100, 1500), faixa(fora, fora + s * 90), "col_preto", 14)
        o.cil(34, (-45, 1410, fora + s * 90), (-45, 1410, fora + s * 122), "col_vermelho", 18)
        o.cil(22, (50, 1410, fora + s * 90), (50, 1410, fora + s * 110), "col_verde", 14)
        o.cil(22, (50, 1320, fora + s * 90), (50, 1320, fora + s * 110), "col_aco", 14)
        o.cil(10, (-30, 1210, fora + s * 90), (-30, 1250, fora + s * 175), "col_aco", 10)
        o.cil(22, (-30, 1245, fora + s * 168), (-30, 1262, fora + s * 195), "col_vermelho", 12)
        o.caixa((-70, 70), (1120, 1160), faixa(fora + s * 90, fora + s * 94), "col_amarelo", 0)
        o.cano([(60, 1100, fora + s * 45), (60, 700, fora + s * 55), (40, 300, fora + s * 30), (40, 40, fora)], 14,
               "col_preto")
    else:
        # motor e bomba hidráulica
        o.cil(95, (0, 900, fora + s * 95), (0, 1220, fora + s * 95), "col_preto", 20)
        o.caixa((-120, 120), (620, 890), faixa(fora, fora + s * 190), "col_aco", 20)
        o.cano([(0, 620, fora + s * 120), (0, 450, fora + s * 70), (-60, 120, fora + s * 20)], 15, "col_preto")
    return o


def travessao():
    o = Obra()
    o.caixa((-60, 60), (3710, 3790), (-COL_Z + 150, COL_Z - 150), "col_azul", 10)
    o.cil(9, (35, 3700, -COL_Z + 120), (35, 3700, COL_Z - 120), "col_aco", 8)
    o.caixa((-18, 18), (3652, 3678), (-900, 900), "col_borracha", 8)  # barra de segurança
    for z in (-880, 880):
        o.cil(8, (0, 3665, z), (0, 3715, z), "col_aco", 8)
    return o


def carro_do_elevador(s):
    """Carro que corre dentro da coluna, com as chapas por fora e os dois olhais dos braços."""
    o = Obra()
    z = s * COL_Z
    dentro = z - s * 150
    faixa = lambda a, b: tuple(sorted((a, b)))
    o.caixa((-74, 74), (60, 480), faixa(dentro - s * 8, z - s * 14), "col_amarelo", 8)
    o.caixa((-150, 150), (80, 330), faixa(dentro - s * 40, dentro - s * 4), "col_amarelo", 12)
    for sx in (-1, 1):
        o.cil(34, (sx * 105, 70, dentro - s * 70), (sx * 105, 200, dentro - s * 70), "col_aco", 14)
        o.caixa(faixa(sx * 60, sx * 150), (176, 205), faixa(dentro - s * 115, dentro - s * 30), "col_amarelo")
    return o


def braco(s, apoio):
    """Braço telescópico do olhal até a sapata de borracha sob a longarina."""
    o = Obra()
    ax, az = apoio
    pivo = Vector((math.copysign(105, ax), 112, s * (COL_Z - 220)))
    ponta = Vector((ax, 112, s * az))
    meio = pivo.lerp(ponta, 0.6)
    d = (ponta - pivo).normalized()
    o.barra(pivo - d * 45, meio, 105, 76, "col_amarelo", 8)
    o.barra(meio - d * 60, ponta + d * 20, 78, 56, "col_preto", 6)
    o.cil(50, (ax, 76, s * az), (ax, 146, s * az), "col_preto", 20)
    o.cil(26, (ax, 140, s * az), (ax, APOIO_Y - 20, s * az), "col_aco", 14)
    o.cil(46, (ax, APOIO_Y - 28, s * az), (ax, APOIO_Y - 16, s * az), "col_aco", 20)
    o.cil(52, (ax, APOIO_Y - 17, s * az), (ax, APOIO_Y - 0.5, s * az), "col_borracha", 20)
    return o


# ---------------------------------------------------------------- oclusão ambiente


def direcoes(n):
    """Hemisfério em torno de +z, com densidade pelo cosseno."""
    out = []
    for i in range(n):
        r, a = math.sqrt((i + 0.5) / n), i * 2.399963
        out.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - r * r)))))
    return out


def arvore_da_cena():
    verts, tris = [], []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.name.startswith(("elev_", "carro_", "braco_", "coluna_", "coletor", "luminaria")):
            continue
        base = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        ob.data.calc_loop_triangles()
        tris += [tuple(base + i for i in t.vertices) for t in ob.data.loop_triangles]
    return BVHTree.FromPolygons(verts, tris)


def visibilidade(arvore, p, n, raios, alcance):
    giro = Vector((0, 0, 1)).rotation_difference(n).to_matrix()
    perto = 0.0
    for d in raios:
        _, _, _, dist = arvore.ray_cast(p, giro @ d, alcance)
        if dist is not None:
            perto += 1 - dist / alcance
    return 1 - perto / len(raios)


def oclusao_dos_vertices(arvore, objetos):
    raios, feitas = direcoes(20), set()
    for ob in objetos:
        me = ob.data
        if me.name in feitas:
            continue
        feitas.add(me.name)
        mundo = ob.matrix_world
        normais = mundo.to_3x3().normalized()
        cores = me.color_attributes.new("ao", "BYTE_COLOR", "CORNER")
        cache = {}
        for f in me.polygons:
            nome = me.materials[f.material_index].name
            centro = mundo @ f.center
            n = (normais @ f.normal).normalized()
            for li in f.loop_indices:
                vi = me.loops[li].vertex_index
                chave = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                valor = cache.get(chave)
                if valor is None:
                    if nome in ("of_piso", "of_tubo_luz", "of_telha_clara"):
                        valor = 1.0
                    else:
                        p = mundo @ me.vertices[vi].co
                        p = p + (centro - p) * 0.03 + n * 0.006
                        valor = 0.38 + 0.62 * max(0.0, visibilidade(arvore, p, n, raios, 0.7)) ** 1.4
                    cache[chave] = valor
                cores.data[li].color = (valor, valor, valor, 1.0)
        me.color_attributes.active_color = cores


def oclusao_do_piso(arvore, nx=200, ny=200):
    """Grade (linhas = v) da oclusão no piso."""
    raios = direcoes(24)
    out = np.ones((ny, nx), np.float32)
    cima = Vector((0, 0, 1))
    for i in range(ny):
        z = MEIA_Z - (i + 0.5) / ny * 2 * MEIA_Z
        for j in range(nx):
            x = -MEIA_X + (j + 0.5) / nx * 2 * MEIA_X
            out[i, j] = 0.35 + 0.65 * max(0.0, visibilidade(arvore, para_blender((x, 6, z)), cima, raios, 1.1)) ** 1.6
    return out


# ---------------------------------------------------------------- montagem do arquivo


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    blocos = textura_blocos()
    img_blocos = imagem("of_blocos", blocos)
    material("bloco", img_blocos)
    material("barrado", img_blocos)
    piso_img = bpy.data.images.new("of_piso", 1024, 1024, alpha=False)
    material("piso", piso_img)

    peca("galpao", galpao())
    peca("mobiliario", mobiliario())
    repetir("trelica", trelica(), [((x, 0, 0), 0.0, 1.0) for x in (-5600, -1875, 1875, 5600)])
    repetir("luminaria", luminaria(), [((x, 4130, z), 0.0, 1.0) for x in (-3800, 0, 3800) for z in (-3300, 3300)])
    repetir("pneu", pneu(), pneus())
    repetir("cavalete", cavalete(), [((x, 0, z), g, 1.0) for x, z, g in
                                     ((4400, 5300, 0.1), (5000, 5350, -0.2), (4450, 5950, 0.4), (5080, 6000, 0.0))])
    chaves = [((-3330 + i * 105, 2240 - i * 6, -MEIA_Z + 62), 0.0, 1.22 - i * 0.07) for i in range(9)]
    repetir("chave", chave(), chaves)
    base, funil = coletor()
    peca("coletor", base)
    peca("coletor_funil", funil)

    fixo = objeto("elev_fixo")
    peca("coluna_e", coluna(-1), fixo)
    peca("coluna_d", coluna(1), fixo)
    peca("elev_travessao", travessao(), fixo)
    movel = objeto("elev_carro")
    for s, lado in ((-1, "e"), (1, "d")):
        peca(f"carro_{lado}", carro_do_elevador(s), movel)
        for nome, (ax, az) in zip(("diant", "tras"), APOIOS):
            peca(f"braco_{nome}_{lado}", braco(s, (ax, az)), movel)

    bpy.context.view_layer.update()
    arvore = arvore_da_cena()
    malhas = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    piso = textura_piso(oclusao_do_piso(arvore))
    rgba = np.ones((1024, 1024, 4), np.float32)
    rgba[..., :3] = np.clip(piso, 0, 1)
    piso_img.pixels.foreach_set(rgba.ravel())
    piso_img.file_format = "PNG"
    piso_img.pack()
    oclusao_dos_vertices(arvore, malhas)

    total, desenhados = 0, set()
    for o in malhas:
        o.data.calc_loop_triangles()
        total += len(o.data.loop_triangles)
        desenhados.add(o.data.name)
    unicos = sum(len(bpy.data.meshes[n].loop_triangles) for n in desenhados)
    print(f"[total] {total} triângulos na cena, {unicos} em malhas distintas, {len(malhas)} objetos")
    if total > LIMITE_TRIANGULOS:
        sys.exit(f"ERRO: {total} triângulos, limite {LIMITE_TRIANGULOS}")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(SAIDA), export_format="GLB", export_yup=True, export_copyright="Opala3D, CC BY 4.0",
        export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
        export_draco_mesh_compression_enable=False,
    )
    print(f"[bruto] {SAIDA} ({SAIDA.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
