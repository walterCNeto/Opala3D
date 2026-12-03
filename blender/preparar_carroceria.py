"""Prepara a carroceria a partir de blender/fontes/Opala92.glb e exporta public/models/carroceria.glb.

Uso:  blender -b -P blender/preparar_carroceria.py                  (Blender 5.x)
      blender -b -P blender/preparar_carroceria.py -- --frente=-x   (força o lado da frente na fonte)

Passos: importar, orientar (comprimento em X, frente em +X), centrar e escalar para as dimensões
de data/parts.json, separar os vidros pela cor da textura original, remover as rodas e o fundo
fechado do scan (o simulador tem rodas e mecânica próprias), reduzir para ~120 mil triângulos,
suavizar a ondulação dos painéis grandes, recortar as caixas de roda numa curva contínua com aba,
aplicar os materiais e exportar o node "monobloco". Renders de conferência em blender/_check/.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_pecas import PARTS, RAIZ, TILE_MM, criar_material  # noqa: E402

FONTE = RAIZ / "blender" / "fontes" / "Opala92.glb"  # fora de public/: não vai para o build
SAIDA = RAIZ / "public" / "models" / "carroceria.glb"
CHECK = RAIZ / "blender" / "_check"
TRIANGULOS = 120_000

# caixas de roda (m, já escalado): contorno do arco = semielipse em cima, lados verticais embaixo,
# esticada entre o centro da roda do scan e o da ficha (uma curva só, sem o bico das duas elipses)
ARCO_RAIO_X = 0.365
ARCO_CENTRO_Z = 0.305
ARCO_RAIO_Z = 0.345
ARCO_Y_MIN = 0.45  # por dentro disto não há chapa de arco
ARCO_Y_PELE = 0.795  # na faixa em volta do arco, o que fica por dentro disto é resto do paralama do scan
ARCO_FAIXA = 1.2
ARCO_ABA = 0.022  # dobra da borda para dentro
# antes da redução sai só o miolo (com folga): a borda final é cortada depois, na malha já reduzida
ARCO_FOLGA_MIOLO = 0.04

# suavização dos painéis (m)
VINCO_GRAUS = 28.0  # diedro acima disto pode ser vinco, friso ou fresta
VINCO_COMPRIMENTO = 0.18  # só conta se as arestas vivas encadeadas se estendem por mais que isto (m)
VINCO_FOLGA = (0.006, 0.032)  # peso 0 → 1 conforme se afasta do vinco
# faixa do friso lateral (relevo baixo demais para o critério do diedro): (altura, meia largura mínima)
FRISO_Z = (0.485, 0.605)
FRISO_Y = 0.80
ALISAR_FORCA = 150.0  # peso da curvatura contra a fidelidade ao scan (bi-laplaciano)
ALISAR_PASSOS = 400  # gradiente conjugado
ALISAR_LIMITE = 0.010  # deslocamento máximo
ALISAR_LIMITE_CAPO = 0.002  # quanto o capô pode descer: o motor passa 30 mm abaixo dele

# fundo fechado do scan: tudo abaixo de FUNDO_Z, por dentro das soleiras e entre os para-choques
FUNDO_Z = 0.50
FUNDO_Y = 0.74
FUNDO_FOLGA_FRENTE = 0.19
FUNDO_FOLGA_TRAS = 0.22


def coords(me):
    a = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def renderizar(prefixo):
    """Quatro vistas ortográficas (frente, traseira, lado, topo) e a de baixo."""
    CHECK.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type == "MESH"]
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
    sc.display.shading.color_type = "TEXTURE" if prefixo == "fonte" else "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 1200, 700
    vistas = {"mais_x": (1, 0, 0), "menos_x": (-1, 0, 0), "lado": (0, -1, 0), "topo": (0, 0, 1), "baixo": (0, 0, -1)}
    for nome, d in vistas.items():
        d = Vector(d)
        co.location = centro + d * tam * 3
        co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(CHECK / f"{prefixo}_{nome}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)


def importar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(FONTE))
    malhas = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if len(malhas) != 1:
        sys.exit(f"ERRO: esperava uma malha única em {FONTE.name}, achei {len(malhas)}")
    ob = malhas[0]
    mundo = ob.matrix_world.copy()
    ob.parent = None
    ob.data.transform(mundo)
    ob.matrix_world = Matrix.Identity(4)
    return ob


def sinal_da_frente(co):
    """+1 se a frente está em +X da fonte, -1 se em -X, 0 se não dá para afirmar.

    Num sedã de três volumes o teto fica atrás do meio do carro (capô mais longo que o
    porta-malas), então a frente é o lado oposto ao do teto.
    """
    mn, mx = co.min(axis=0), co.max(axis=0)
    teto = co[co[:, 2] > mn[2] + 0.85 * (mx[2] - mn[2])]
    desvio = ((teto[:, 0].min() + teto[:, 0].max()) / 2 - (mn[0] + mx[0]) / 2) / (mx[0] - mn[0])
    print(f"[orientação] teto deslocado {desvio:+.3f} do comprimento em relação ao meio")
    return 0 if abs(desvio) < 0.03 else (-1 if desvio > 0 else 1)


def orientar(ob):
    me = ob.data
    dim = np.ptp(coords(me), axis=0)
    if dim[2] >= max(dim[0], dim[1]):
        sys.exit(f"ERRO: o maior eixo é o vertical, orientação inesperada: {dim}")
    if dim[1] > dim[0]:
        me.transform(Matrix.Rotation(-math.pi / 2, 4, "Z"))
    forcado = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--frente=")), None)
    sinal = {"+x": 1, "-x": -1}[forcado] if forcado else sinal_da_frente(coords(me))
    if sinal == 0:
        renderizar("fonte")
        sys.exit(f"ERRO: frente ambígua. Veja {CHECK} e rode com -- --frente=+x ou --frente=-x")
    print(f"[orientação] frente da fonte em {'+X' if sinal > 0 else '-X'}")
    if sinal < 0:
        me.transform(Matrix.Rotation(math.pi, 4, "Z"))


def escalar(ob, v):
    """Leva a malha às dimensões do veículo: x pelos para-choques, z do chão ao teto,
    y pela largura da lataria (os retrovisores ficam para fora, como na ficha técnica)."""
    me = ob.data
    co = coords(me)
    mn, mx = co.min(axis=0), co.max(axis=0)
    frente = (v["entre_eixos_mm"] / 2 + v["balanco_diant_mm"]) / 1000
    tras = frente - v["comprimento_mm"] / 1000
    altura, largura = v["altura_mm"] / 1000, v["largura_mm"] / 1000
    ez = altura / (mx[2] - mn[2])
    lataria = co[(co[:, 2] - mn[2]) * ez < 0.85]  # abaixo dos retrovisores
    y0, y1 = lataria[:, 1].min(), lataria[:, 1].max()
    ex, ey = (frente - tras) / (mx[0] - mn[0]), largura / (y1 - y0)
    m = Matrix.Diagonal((ex, ey, ez, 1))
    m.translation = (tras - mn[0] * ex, -(y0 + y1) / 2 * ey, -mn[2] * ez)
    me.transform(m)
    co = coords(me)
    print(f"[escala] fatores x={ex:.4f} y={ey:.4f} z={ez:.4f}")
    print(f"[escala] x {co[:, 0].min():.4f}..{co[:, 0].max():.4f}  z {co[:, 2].min():.4f}..{co[:, 2].max():.4f}"
          f"  largura com retrovisores {np.ptp(co[:, 1]):.3f} m")
    return frente, tras


def soldar(ob):
    """O glTF separa os vértices em cada costura de UV, o que picotaria a vidraça em ilhas."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data)
    bm.free()


def marcar_vidros(ob):
    """Índice de material 1 nas faces cuja cor na textura original é o cinza-esverdeado do vidro."""
    me = ob.data
    bsdf = next(n for n in me.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    img = bsdf.inputs["Base Color"].links[0].from_node.image
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    # cópia das UVs: o ponteiro de uv_layers.data não sobrevive às operações seguintes na malha
    uvs = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers.active.uv.foreach_get("vector", uvs)
    n = len(me.polygons)
    inicio = np.empty(n, dtype=np.int32)
    me.polygons.foreach_get("loop_start", inicio)
    assert len(me.loops) == 3 * n, "a classificação espera uma malha só de triângulos"
    cantos = uvs.reshape(-1, 2)[inicio[:, None] + np.arange(3)]  # (faces, 3 cantos, uv)
    # três amostras dentro de cada triângulo, entre o centro e cada canto
    amostras = (cantos + cantos.mean(axis=1, keepdims=True)) / 2 % 1
    cor = px[(amostras[..., 1] * (h - 1)).astype(int), (amostras[..., 0] * (w - 1)).astype(int), :3].mean(axis=1)
    r, g, b = cor.T
    centros = np.empty(n * 3, dtype=np.float32)
    me.polygons.foreach_get("center", centros)
    vidro = ((centros[2::3] > 0.85) & (g - r > 0.012) & (b - r > 0.012)
             & (g > 0.28) & (g < 0.65) & (np.abs(g - b) < 0.08))
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    vizinhas = [[o.index for e in f.edges for o in e.link_faces if o != f] for f in bm.faces]
    for _ in range(4):  # maioria entre vizinhas: fecha adesivos e apaga pontos soltos
        novo = vidro.copy()
        for i, vz in enumerate(vizinhas):
            if vz:
                votos = vidro[vz].sum()
                if votos * 2 > len(vz):
                    novo[i] = True
                elif votos * 2 < len(vz):
                    novo[i] = False
        vidro = novo
    # ilhas pequenas não são vidraça
    visto = np.zeros(len(vidro), dtype=bool)
    for i in np.flatnonzero(vidro):
        if visto[i]:
            continue
        ilha, pilha = [], [i]
        visto[i] = True
        while pilha:
            j = pilha.pop()
            ilha.append(j)
            for k in vizinhas[j]:
                if vidro[k] and not visto[k]:
                    visto[k] = True
                    pilha.append(k)
        if sum(bm.faces[j].calc_area() for j in ilha) < 0.03:
            vidro[ilha] = False
    for f in bm.faces:
        f.material_index = int(vidro[f.index])
    area = sum(bm.faces[i].calc_area() for i in np.flatnonzero(vidro))
    print(f"[vidros] {vidro.sum()} faces, {area:.2f} m²")
    bm.to_mesh(me)
    bm.free()
    return area > 0.5


def centros_dos_arcos(me, entre_eixos):
    """[(xa, xb)] por eixo: do centro da roda do scan (pelo contato com o chão) ao centro da ficha,
    onde ficam as rodas do simulador."""
    co = coords(me)
    chao = co[co[:, 2] < 0.015]
    arcos = []
    for nome, lado in (("dianteira", 1), ("traseira", -1)):
        xs = chao[chao[:, 0] * lado > 0, 0]
        if not len(xs):
            sys.exit(f"ERRO: não achei o pneu da roda {nome} no chão")
        scan = (xs.min() + xs.max()) / 2
        print(f"[rodas] {nome} do scan em x = {scan:+.3f} m")
        arcos.append(tuple(sorted((float(scan), lado * entre_eixos / 2))))
    return arcos


def dentro_do_arco(c, arcos):
    """Raio normalizado do ponto em relação ao contorno do arco mais próximo (< 1 = dentro)."""
    dz = max(0.0, c[2] - ARCO_CENTRO_Z) / ARCO_RAIO_Z
    return min(math.hypot(max(0.0, xa - c[0], c[0] - xb) / ARCO_RAIO_X, dz) for xa, xb in arcos)


def limpar(ob, frente, tras, arcos):
    """Remove o miolo das rodas, o fundo fechado e fragmentos soltos."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    centros = [(xa + xb) / 2 for xa, xb in arcos]

    def roda(c):
        return abs(c.y) > ARCO_Y_MIN and dentro_do_arco(c, arcos) < 1 - ARCO_FOLGA_MIOLO / ARCO_RAIO_Z

    def fundo(c):
        if any(abs(c.x - x) < 0.42 and abs(c.y) < 0.60 and c.z < 0.69 for x in centros):
            return True  # miolo das caixas de roda
        return c.z < FUNDO_Z and abs(c.y) < FUNDO_Y and tras + FUNDO_FOLGA_TRAS < c.x < frente - FUNDO_FOLGA_FRENTE

    fora = [f for f in bm.faces if roda(f.calc_center_median()) or fundo(f.calc_center_median())]
    print(f"[limpeza] removendo {len(fora)} faces de rodas e fundo")
    bmesh.ops.delete(bm, geom=fora, context="FACES")

    # fragmentos soltos (sobras de pneu, suspensão e escapamento do scan)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    visto, soltos = set(), []
    for f in bm.faces:
        if f.index in visto:
            continue
        ilha, pilha = [], [f]
        visto.add(f.index)
        while pilha:
            g = pilha.pop()
            ilha.append(g)
            for v in g.verts:
                for k in v.link_faces:
                    if k.index not in visto:
                        visto.add(k.index)
                        pilha.append(k)
        baixa = max(v.co.z for g in ilha for v in g.verts) < 0.62
        if len(ilha) < 200 or (baixa and len(ilha) < 5000):
            soltos += ilha
    print(f"[limpeza] removendo {len(soltos)} faces em fragmentos soltos")
    bmesh.ops.delete(bm, geom=soltos, context="FACES")
    bm.to_mesh(me)
    bm.free()


def reduzir(ob):
    me = ob.data
    while me.uv_layers:  # o atlas picotado do scan travaria a redução; as UVs são refeitas depois
        me.uv_layers.remove(me.uv_layers[0])
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if me.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    me.calc_loop_triangles()
    antes = len(me.loop_triangles)
    mod = ob.modifiers.new("reduzir", "DECIMATE")
    mod.ratio = min(1.0, TRIANGULOS / antes)
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.data.validate()
    ob.data.calc_loop_triangles()
    print(f"[decimate] {antes} → {len(ob.data.loop_triangles)} triângulos")


def suavizar(ob):
    """Tira a ondulação do scan só nos painéis grandes. Arestas com diedro de vinco (frisos, frestas,
    molduras), troca de material e bordas abertas ficam paradas e separam os painéis; nos vértices
    livres minimiza |x − x0|² + força·|L x|² (L = laplaciano), o que apaga as ondas curtas sem
    achatar a curvatura larga."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.normal_update()
    n = len(bm.verts)
    fixo = np.zeros(n, dtype=bool)
    barreira = set()
    limite = math.radians(VINCO_GRAUS)
    vivas = set()
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.link_faces[0].material_index != e.link_faces[1].material_index:
            barreira.add(e)
        elif e.calc_face_angle(0.0) > limite:
            vivas.add(e)
    # aresta viva solta é amassado do scan; vinco e friso formam correntes compridas
    resto = set(vivas)
    while resto:
        cadeia, pilha = [], [resto.pop()]
        while pilha:
            e = pilha.pop()
            cadeia.append(e)
            for v in e.verts:
                for o in v.link_edges:
                    if o in resto:
                        resto.remove(o)
                        pilha.append(o)
        pts = np.array([v.co for e in cadeia for v in e.verts])
        if np.linalg.norm(np.ptp(pts, axis=0)) > VINCO_COMPRIMENTO:
            barreira.update(cadeia)
    for e in barreira:
        for v in e.verts:
            fixo[v.index] = True
    for v in bm.verts:
        if abs(v.co.y) > FRISO_Y and FRISO_Z[0] < v.co.z < FRISO_Z[1]:
            fixo[v.index] = True

    def aspereza():
        """Diedro médio (graus) nas arestas fora dos vincos."""
        bm.normal_update()
        a = [e.calc_face_angle(0.0) for e in bm.edges if e not in barreira and len(e.link_faces) == 2]
        return math.degrees(sum(a) / len(a))

    antes = aspereza()
    # painéis: componentes dos vértices livres
    painel = np.full(n, -1)
    area = []
    for v in bm.verts:
        if fixo[v.index] or painel[v.index] >= 0:
            continue
        k, pilha = len(area), [v]
        painel[v.index], soma = k, 0.0
        while pilha:
            w = pilha.pop()
            soma += sum(f.calc_area() / 3 for f in w.link_faces)
            for e in w.link_edges:
                o = e.other_vert(w)
                if not fixo[o.index] and painel[o.index] < 0:
                    painel[o.index] = k
                    pilha.append(o)
        area.append(soma)
    grandes = {k for k, a in enumerate(area) if a > 0.04}
    parados = np.flatnonzero(fixo)
    arvore_fixos = KDTree(len(parados))
    for i in parados:
        arvore_fixos.insert(bm.verts[i].co, int(i))
    arvore_fixos.balance()
    d0, d1 = VINCO_FOLGA
    peso = np.zeros(n)
    for v in bm.verts:
        if painel[v.index] in grandes:
            t = min(1.0, max(0.0, (arvore_fixos.find(v.co)[2] - d0) / (d1 - d0)))
            peso[v.index] = t * t * (3 - 2 * t)
    original = np.array([v.co for v in bm.verts])
    normais = np.array([v.normal for v in bm.verts])
    arestas = np.array([[v.index for v in e.verts] for e in bm.edges])
    de = np.concatenate([arestas[:, 0], arestas[:, 1]])
    para = np.concatenate([arestas[:, 1], arestas[:, 0]])
    grau = np.maximum(np.bincount(de, minlength=n), 1)
    livre = peso > 0

    def lap(x):
        media = np.stack([np.bincount(de, x[para, k], n) for k in range(3)], axis=1) / grau[:, None]
        return (x - media) * livre[:, None]

    def lap_t(r):
        r = r * livre[:, None]
        soma = np.stack([np.bincount(para, (r[:, k] / grau)[de], n) for k in range(3)], axis=1)
        return r - soma

    def matriz(d):
        return (d + ALISAR_FORCA * lap_t(lap(d))) * livre[:, None]

    # incógnita: o deslocamento (zero nos vértices parados)
    d = np.zeros_like(original)
    r = -ALISAR_FORCA * lap_t(lap(original)) * livre[:, None]
    q = r.copy()
    rr = (r * r).sum()
    for _ in range(ALISAR_PASSOS):
        aq = matriz(q)
        passo = rr / max((q * aq).sum(), 1e-30)
        d += passo * q
        r -= passo * aq
        novo = (r * r).sum()
        q = r + novo / max(rr, 1e-30) * q
        rr = novo
    norma = np.linalg.norm(d, axis=1)
    d *= (np.minimum(norma, ALISAR_LIMITE) / np.maximum(norma, 1e-12) * peso)[:, None]
    capo = (original[:, 0] > 0.6) & (original[:, 2] > 0.75) & (normais[:, 2] > 0.5)
    d[capo, 2] = np.maximum(d[capo, 2], -ALISAR_LIMITE_CAPO)
    pos = original + d
    ativos = np.flatnonzero(livre)
    for v in bm.verts:
        v.co = pos[v.index]
    d = np.linalg.norm(pos - original, axis=1)[ativos]
    print(f"[suavizar] {len(grandes)} painéis, {len(ativos)} de {n} vértices; deslocamento médio "
          f"{d.mean() * 1000:.2f} mm, máximo {d.max() * 1000:.2f} mm; diedro médio fora dos vincos "
          f"{antes:.2f}° → {aspereza():.2f}°")
    bm.to_mesh(ob.data)
    bm.free()


def recortar_arcos(ob, arcos):
    """Corta a malha exatamente na curva do arco (as arestas que a cruzam são divididas nela), tira o
    resto do paralama do scan por dentro da pele e dobra a borda para dentro."""

    def campo(c):
        """Negativo = removido."""
        d = (dentro_do_arco(c, arcos) - 1) * ARCO_RAIO_Z
        resto = max(d - (ARCO_FAIXA - 1) * ARCO_RAIO_Z, abs(c[1]) - ARCO_Y_PELE)
        return max(min(d, resto), ARCO_Y_MIN - abs(c[1]))

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    novos = []
    for e in list(bm.edges):
        a, b = e.verts
        fa, fb = campo(a.co), campo(b.co)
        if min(fa, fb) > -1e-4 or max(fa, fb) < 1e-4:
            continue
        lo, hi = 0.0, 1.0
        for _ in range(30):
            t = (lo + hi) / 2
            if (campo(a.co.lerp(b.co, t)) < 0) == (fa < 0):
                lo = t
            else:
                hi = t
        novos.append(bmesh.utils.edge_split(e, a, min(0.999, max(0.001, lo)))[1])
    bmesh.ops.connect_verts(bm, verts=novos)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    fora = [f for f in bm.faces if campo(f.calc_center_median()) < 0]
    bmesh.ops.delete(bm, geom=fora, context="FACES")

    # lascas soltas que o corte deixou
    bm.faces.index_update()
    visto, soltas = set(), []
    for f in bm.faces:
        if f.index in visto:
            continue
        ilha, pilha = [], [f]
        visto.add(f.index)
        while pilha:
            g = pilha.pop()
            ilha.append(g)
            for e in g.edges:
                for k in e.link_faces:
                    if k.index not in visto:
                        visto.add(k.index)
                        pilha.append(k)
        if len(ilha) < 60 and dentro_do_arco(ilha[0].calc_center_median(), arcos) < 1.4:
            soltas += ilha
    bmesh.ops.delete(bm, geom=soltas, context="FACES")

    def no_arco(v):
        return abs(v.co.y) > ARCO_Y_PELE - 0.02 and abs(dentro_do_arco(v.co, arcos) - 1) * ARCO_RAIO_Z < 0.0015

    borda = [e for e in bm.edges if e.is_boundary and all(no_arco(v) for v in e.verts)]
    vizinhos = {}
    for e in borda:
        a, b = e.verts
        vizinhos.setdefault(a, []).append(b)
        vizinhos.setdefault(b, []).append(a)
    for _ in range(12):  # a profundidade da borda segue a pele, sem os dentes do scan
        y = {v: (v.co.y + sum(o.co.y for o in vz) / len(vz)) / 2 for v, vz in vizinhos.items() if len(vz) == 2}
        for v, valor in y.items():
            v.co.y = valor
    aba = bmesh.ops.extrude_edge_only(bm, edges=borda)["geom"]
    for v in (g for g in aba if isinstance(g, bmesh.types.BMVert)):
        v.co.y -= math.copysign(ARCO_ABA, v.co.y)
    faces = [g for g in aba if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.triangulate(bm, faces=faces)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    print(f"[arcos] {len(novos)} arestas divididas, {len(fora)} faces removidas, {len(soltas)} em lascas, "
          f"aba em {len(borda)} arestas")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.calc_loop_triangles()
    print(f"[ok] {len(ob.data.loop_triangles)} triângulos na carroceria")


def vidro_escuro():
    mat = bpy.data.materials.new("vidro_escuro")
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.035, 0.055, 0.062, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.4
    bsdf.inputs["Roughness"].default_value = 0.08
    mat.diffuse_color = (0.12, 0.2, 0.23, 1.0)
    return mat


def vestir(ob, tem_vidro):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    tile = TILE_MM / 1000.0
    for f in bm.faces:  # projeção cúbica em escala real, como em gerar_pecas.py
        eixo = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = [i for i in range(3) if i != eixo]
        for laco in f.loops:
            laco[uv].uv = (laco.vert.co[a] / tile, laco.vert.co[b] / tile)
        f.smooth = True
        if not tem_vidro:
            f.material_index = 0
    bm.to_mesh(me)
    bm.free()
    pintura = criar_material("pintura_preta_metalica")
    pintura.diffuse_color = (0.03, 0.033, 0.04, 1.0)
    indices = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("material_index", indices)
    me.materials.clear()
    me.materials.append(pintura)
    if tem_vidro:
        me.materials.append(vidro_escuro())
    me.polygons.foreach_set("material_index", indices)
    me.set_sharp_from_angle(angle=math.radians(50))


def main():
    if not FONTE.is_file():
        sys.exit(f"ERRO: falta {FONTE} (modelo licenciado, fora do git)")
    dados = json.loads(PARTS.read_text(encoding="utf-8-sig"))
    veiculo = dados["veiculo"]
    geo = next(p for s in dados["sistemas"] for p in s["pecas"] if p["id"] == "monobloco")["geo"]

    ob = importar()
    orientar(ob)
    frente, tras = escalar(ob, veiculo)
    soldar(ob)
    tem_vidro = marcar_vidros(ob)
    arcos = centros_dos_arcos(ob.data, veiculo["entre_eixos_mm"] / 1000)
    limpar(ob, frente, tras, arcos)
    reduzir(ob)
    suavizar(ob)
    recortar_arcos(ob, arcos)
    vestir(ob, tem_vidro)

    # origem do node em geo.pos: blender = (x, -z, y) / 1000
    x, y, z = geo["pos"]
    origem = Vector((x, -z, y)) / 1000.0
    ob.data.transform(Matrix.Translation(-origem))
    ob.location = origem
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (1, 0, 0, 0)
    ob.scale = (1, 1, 1)
    ob.name = "monobloco"
    ob.data.name = "monobloco_mesh"
    assert ob.name == "monobloco"
    for o in list(bpy.context.scene.objects):
        if o != ob:
            bpy.data.objects.remove(o)

    bpy.ops.export_scene.gltf(
        filepath=str(SAIDA),
        export_format="GLB",
        export_yup=True,
        export_image_format="JPEG",
        export_image_quality=80,
        export_jpeg_quality=80,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print(f"[ok] {SAIDA} ({SAIDA.stat().st_size / 1e6:.1f} MB)")
    renderizar("carroceria")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
