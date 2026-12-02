"""Prepara a carroceria a partir de blender/fontes/Opala92.glb e exporta public/models/carroceria.glb.

Uso:  blender -b -P blender/preparar_carroceria.py                  (Blender 5.x)
      blender -b -P blender/preparar_carroceria.py -- --frente=-x   (força o lado da frente na fonte)

Passos: importar, orientar (comprimento em X, frente em +X), centrar e escalar para as dimensões
de data/parts.json, separar os vidros pela cor da textura original, remover as rodas e o fundo
fechado do scan (o simulador tem rodas e mecânica próprias), reduzir para ~120 mil triângulos,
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_pecas import PARTS, RAIZ, TILE_MM, criar_material  # noqa: E402

FONTE = RAIZ / "public" / "models" / "Opala92.glb"
SAIDA = RAIZ / "public" / "models" / "carroceria.glb"
CHECK = RAIZ / "blender" / "_check"
TRIANGULOS = 120_000

# rodas fundidas no scan (m, já escalado)
RODA_RAIO_X = 0.350
RODA_CENTRO_Z = 0.305
RODA_RAIO_Z = 0.340
RODA_Y_MIN = 0.48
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


def limpar(ob, frente, tras, entre_eixos):
    """Remove rodas, fundo fechado e fragmentos soltos."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)

    # centros das rodas do scan (não coincidem ao milímetro com a ficha), pelo contato com o chão
    chao = [v.co for v in bm.verts if v.co.z < 0.015]
    centros = []
    for nome, lado in (("dianteira", 1), ("traseira", -1)):
        xs = [c.x for c in chao if c.x * lado > 0]
        if not xs:
            sys.exit(f"ERRO: não achei o pneu da roda {nome} no chão")
        centros.append((min(xs) + max(xs)) / 2)
        print(f"[rodas] {nome} do scan em x = {centros[-1]:+.3f} m")

    # os arcos são abertos nos centros do scan e também nos da ficha, onde ficam as rodas do simulador
    centros_arco = centros + [entre_eixos / 2, -entre_eixos / 2]

    def roda(c):
        if abs(c.y) < RODA_Y_MIN:
            return False
        return any(((c.x - x) / RODA_RAIO_X) ** 2 + ((c.z - RODA_CENTRO_Z) / RODA_RAIO_Z) ** 2 < 1
                   for x in centros_arco)

    def fundo(c):
        if any(abs(c.x - x) < 0.42 and abs(c.y) < 0.60 and c.z < 0.69 for x in centros_arco):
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
    limpar(ob, frente, tras, veiculo["entre_eixos_mm"] / 1000)
    reduzir(ob)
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
