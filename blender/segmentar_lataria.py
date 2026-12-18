"""Lote 17: corta a lataria própria (public/models/lataria.glb) nos painéis de data/paineis.json, dá espessura de chapa e
flange de solda às bordas, junta a estrutura simples feita em build123d (pecas_cad/carroceria/gerar_estrutura.py) e
grava public/models/lataria_paineis.glb (carregado sob demanda) e data/paineis_medido.json.

Uso:  blender -b -t 2 -P blender/segmentar_lataria.py [-- --dump]
      --dump  também grava blender/_check/seg/paineis.npz (vértices e triângulos de cada painel, mm do carro)

Referencial do carro nos cálculos: mm, x frente, y cima, +z direita (o do app). Só na hora de criar os objetos a malha
passa ao do Blender: blender = (x, -z, y) / 1000; a exportação glTF com +Y up desfaz a troca, e cada node sai na
posição do centro da caixa do painel (glb_transform "node").

1. Cada malha de origem (a casca da lataria, o capô, a tampa, uma chapa de cada porta e as caixas de roda) é soldada,
   cortada por planos nas divisas dos painéis (bisect: a divisa cai na linha de junção, não no meio de um triângulo) e
   cada triângulo vai para o primeiro painel cuja região o aceita (blender/_seg_regras.py).
2. Os painéis "_e" saem do lado esquerdo e o "_d" é o espelho exato (z → -z, triângulos invertidos).
3. Dá espessura (a chapa externa cresce para dentro, a casca da malha original fica como face externa) e uma flange de
   solda de 10 mm nas bordas livres. A estrutura interna das portas, do capô e da tampa é a chapa externa recuada,
   com as paredes que ligam as duas (a forma segue a curvatura, não é simples).
"""
import json
import math
import struct
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.dont_write_bytecode = True
import _seg_regras as S  # noqa: E402

ENTRADA = RAIZ / "public" / "models" / "lataria.glb"
SAIDA = RAIZ / "public" / "models" / "lataria_paineis.glb"
DADOS = RAIZ / "data" / "paineis.json"
MEDIDO = RAIZ / "data" / "paineis_medido.json"
STL = RAIZ / "pecas_cad" / "out_carroceria"
CHECK = AQUI / "_check" / "seg"
MM = 1000.0
LIMITE_TRIANGULOS = 140_000

# ---------------------------------------------------------------- leitura


def do_blender_para_carro(v):
    """(n, 3) em metros do mundo do Blender → mm do carro."""
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1) * MM


def ler_fontes():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ENTRADA))
    dg = bpy.context.evaluated_depsgraph_get()
    malhas, pivos, materiais = {}, {}, {}
    for o in bpy.context.scene.objects:
        mw = np.array(o.matrix_world)
        if o.type != "MESH":
            pivos[o.name] = do_blender_para_carro(mw[:3, 3][None])[0]
            continue
        m = o.evaluated_get(dg).to_mesh()
        m.calc_loop_triangles()
        v = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3).astype(np.float64)
        v = v @ mw[:3, :3].T + mw[:3, 3]
        t = np.empty(len(m.loop_triangles) * 3, np.int32)
        m.loop_triangles.foreach_get("vertices", t)
        malhas[o.name.split(".")[0]] = (do_blender_para_carro(v), t.reshape(-1, 3))
        for slot in o.material_slots:
            materiais[slot.material.name] = slot.material
    return malhas, pivos, materiais


# ---------------------------------------------------------------- geometria (numpy)


def soldar(v, t, tol=0.01):
    """Junta vértices a menos de `tol` mm e tira triângulos degenerados."""
    chave = np.round(v / tol).astype(np.int64)
    _, idx, inv = np.unique(chave, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    t = inv[t]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return v[idx], t[ok]


def compactar(v, t):
    usados, inv = np.unique(t, return_inverse=True)
    return v[usados], inv.reshape(-1, 3)


def areas(v, t):
    P = v[t]
    return np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2


def normais_dos_vertices(v, t):
    P = v[t]
    nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])  # comprimento = 2 × área: o peso certo
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, t[:, k], nf)
    c = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(c > 1e-9, n / np.maximum(c, 1e-9), [0.0, 0.0, 1.0])
    return n


def arestas_de_borda(t):
    """Arestas orientadas (a, b) cujo par oposto (b, a) não existe: a borda aberta da chapa."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    chaves = {(int(a), int(b)) for a, b in e}
    return np.array([(a, b) for a, b in e if (int(b), int(a)) not in chaves], int).reshape(-1, 2)


def volume_assinado(v, t):
    P = v[t]
    return float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6)


def espelhar(v, t):
    return v * [1, 1, -1], t[:, ::-1]


def orientar(v, t, ref=None):
    """Deixa os triângulos de cada pedaço conexo com o mesmo sentido (a casca original tem alguns invertidos: a borda
    aberta acharia arestas onde não há). Com `ref`, cada pedaço fica com a maioria das normais para longe do ponto.
    Devolve os triângulos e a fração de normais para fora (ou 1 sem `ref`)."""
    n = len(t)
    viz = {}
    for i, (a, b, c) in enumerate(t):
        for p, q in ((a, b), (b, c), (c, a)):
            viz.setdefault((min(p, q), max(p, q)), []).append((i, p < q))
    giro = np.zeros(n, bool)
    visto = np.zeros(n, bool)
    comp = np.full(n, -1)
    k = 0
    for ini in range(n):
        if visto[ini]:
            continue
        visto[ini] = True
        comp[ini] = k
        pilha = [ini]
        while pilha:
            f = pilha.pop()
            a, b, c = t[f]
            for p, q in ((a, b), (b, c), (c, a)):
                for g, sentido_g in viz[(min(p, q), max(p, q))]:
                    if visto[g]:
                        continue
                    visto[g] = True
                    comp[g] = k
                    # na malha consistente, os dois triângulos percorrem a aresta em sentidos opostos
                    giro[g] = (sentido_g == (p < q)) != giro[f]
                    pilha.append(g)
        k += 1
    t = np.where(giro[:, None], t[:, ::-1], t)
    fora_total = 1.0
    if ref is not None:
        P = v[t]
        nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        fora = np.einsum("ij,ij->i", nrm, P.mean(1) - ref) > 0
        pesos = np.linalg.norm(nrm, axis=1)
        for j in range(k):
            m = comp == j
            if (pesos[m] * fora[m]).sum() < 0.5 * pesos[m].sum():
                t[m] = t[m][:, ::-1]
        P = v[t]
        nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        pesos = np.linalg.norm(nrm, axis=1)
        fora_total = float((pesos * (np.einsum("ij,ij->i", nrm, P.mean(1) - ref) > 0)).sum() / max(pesos.sum(), 1e-9))
    return t, fora_total, k


def solidificar(v, t, esp, flange, interno=True):
    """Chapa com espessura `esp` mm. `interno`: a face de fora é a original e a chapa cresce para dentro; senão fica centrada.
    A flange (10 mm, perpendicular à chapa, para dentro) sai ao longo da borda aberta. Devolve (v, t, area_pele)."""
    n = normais_dos_vertices(v, t)
    n_in = len(v)
    vi = v - n * (esp if interno else esp / 2)
    vo = v if interno else v + n * (esp / 2)
    V = [vo, vi]
    T = [t, t[:, ::-1] + n_in]
    borda = arestas_de_borda(t)
    paredes = []
    for a, b in borda:  # parede lateral: (a, a', b', b)
        paredes += [(a, a + n_in, b + n_in), (a, b + n_in, b)]
    if paredes:
        T.append(np.array(paredes))
    if flange and len(borda):
        # placa fina a flange mm para dentro: face de fora, face de dentro (deslocada esp no plano da chapa) e a base
        fo = vo - n * flange
        base = len(vo) * 2
        ids = {}
        for a, b in borda:
            ids.setdefault(int(a), len(ids))
            ids.setdefault(int(b), len(ids))
        ordem = sorted(ids, key=ids.get)
        # direção para o interior da chapa em cada vértice da borda: a perpendicular à borda no plano
        interior = np.zeros((len(ordem), 3))
        for a, b in borda:
            d = vo[b] - vo[a]
            d /= max(np.linalg.norm(d), 1e-9)
            u = np.cross(n[a], d)  # à esquerda de a→b, no plano: o lado da chapa
            interior[ids[int(a)]] += u
            interior[ids[int(b)]] += u
        interior /= np.maximum(np.linalg.norm(interior, axis=1, keepdims=True), 1e-9)
        sel = np.array(ordem)
        topo_f = vo[sel]
        # 4 conjuntos de vértices: topo/baixo da face de fora e de dentro da flange
        V += [topo_f, fo[sel], topo_f + interior * esp, fo[sel] + interior * esp]
        k = len(sel)
        o_top, o_bot, i_top, i_bot = (base + j * k for j in range(4))
        fl = []
        for a, b in borda:
            ia, ib = ids[int(a)], ids[int(b)]
            fl += [(o_top + ia, o_bot + ia, o_bot + ib), (o_top + ia, o_bot + ib, o_top + ib)]  # fora (à direita de a→b)
            fl += [(i_top + ia, i_bot + ib, i_bot + ia), (i_top + ia, i_top + ib, i_bot + ib)]  # dentro
            fl += [(o_bot + ia, i_bot + ia, i_bot + ib), (o_bot + ia, i_bot + ib, o_bot + ib)]  # base
            fl += [(o_top + ia, o_top + ib, i_top + ib), (o_top + ia, i_top + ib, i_top + ia)]  # topo, junto à chapa
        T.append(np.array(fl))
    area_pele = float(areas(v, t).sum())
    return np.concatenate(V), np.concatenate(T), area_pele


def balde(v, t, recuo):
    """Chapa externa recuada `recuo` mm para dentro, mais as paredes até a borda da externa. Devolve uma superfície aberta."""
    n = normais_dos_vertices(v, t)
    k = len(v)
    vi = v - n * recuo
    T = [t[:, ::-1] + k]
    for a, b in arestas_de_borda(t):
        T.append(np.array([(a, a + k, b + k), (a, b + k, b)]))
    return np.concatenate([v, vi]), np.concatenate(T)


def ler_stl(caminho):
    dados = caminho.read_bytes()
    n = struct.unpack_from("<I", dados, 80)[0]
    a = np.frombuffer(dados, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    v = a["v"].reshape(-1, 3).astype(np.float64)
    t = np.arange(len(v)).reshape(-1, 3)
    return soldar(v, t, 0.001)


# ---------------------------------------------------------------- máscaras


def mascara_portas(centros, malhas, cfg):
    """Quais centros (no lado esquerdo, z já espelhado) ficam atrás da chapa de uma porta, em projeção x-y."""
    cel = cfg["celula_mm"]
    x0, x1, y0, y1 = -1500.0, 900.0, 200.0, 1450.0
    nx, ny = int((x1 - x0) / cel) + 1, int((y1 - y0) / cel) + 1
    grade = np.zeros((nx, ny), bool)
    for f in cfg["fontes"]:
        v, t = malhas[f]
        P = v[t][:, :, :2]
        for tri in P:
            lo = np.floor((tri.min(0) - [x0, y0]) / cel).astype(int)
            hi = np.ceil((tri.max(0) - [x0, y0]) / cel).astype(int)
            gx, gy = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], nx - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], ny - 1) + 1), indexing="ij")
            p = np.stack([x0 + gx * cel, y0 + gy * cel], -1)
            a, b, c = tri
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-9:
                continue
            l1 = ((b[1] - c[1]) * (p[..., 0] - c[0]) + (c[0] - b[0]) * (p[..., 1] - c[1])) / d
            l2 = ((c[1] - a[1]) * (p[..., 0] - c[0]) + (a[0] - c[0]) * (p[..., 1] - c[1])) / d
            dentro = (l1 >= -0.01) & (l2 >= -0.01) & (1 - l1 - l2 >= -0.01)
            grade[gx[dentro], gy[dentro]] = True
    # engorda a máscara em 16 mm: fecha as frestas entre triângulos e pega a faixa de junta em volta da porta
    g = grade.copy()
    for _ in range(4):
        h = g.copy()
        h[1:] |= g[:-1]
        h[:-1] |= g[1:]
        h[:, 1:] |= g[:, :-1]
        h[:, :-1] |= g[:, 1:]
        g = h
    ix = np.clip(np.round((centros[:, 0] - x0) / cel).astype(int), 0, nx - 1)
    iy = np.clip(np.round((centros[:, 1] - y0) / cel).astype(int), 0, ny - 1)
    return g[ix, iy]


# ---------------------------------------------------------------- corte por planos (bmesh)


def cortar(v, t, planos):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    bm.verts.index_update()
    for a, b, c in t:
        try:
            bm.faces.new((vs[a], vs[b], vs[c]))
        except ValueError:
            pass
    for co, no in planos:
        geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geo, dist=0.001, plane_co=co, plane_no=no)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    out_v = np.array([tuple(x.co) for x in bm.verts])
    out_t = np.array([[x.index for x in f.verts] for f in bm.faces], int)
    bm.free()
    return soldar(out_v, out_t)


def furar(v, t, f, meio=8.0):
    """Furo redondo (raio `raio`, mm) na chapa a até `meio` mm de `centro` no eixo do furo. Só os triângulos em volta são
    cortados (n planos tangentes ao círculo) e os de dentro saem; o resto da chapa não muda."""
    k = "xyz".index(f["eixo"])
    u, w = [i for i in range(3) if i != k]
    c, r, n = np.array(f["centro"], float), f["raio"], 24
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    for a, b, d in t:
        try:
            bm.faces.new((vs[a], vs[b], vs[d]))
        except ValueError:
            pass

    def perto(face):
        p = np.array([tuple(x.co) for x in face.verts])
        return (p[:, k].min() <= c[k] + meio and p[:, k].max() >= c[k] - meio
                and all(p[:, i].min() <= c[i] + r and p[:, i].max() >= c[i] - r for i in (u, w)))

    normais = []
    for i in range(n):
        no = np.zeros(3)
        no[u], no[w] = math.cos(2 * math.pi * (i + 0.5) / n), math.sin(2 * math.pi * (i + 0.5) / n)
        normais.append(no)
    for no in normais:
        faces = [x for x in bm.faces if perto(x)]
        geo = faces + list({e for x in faces for e in x.edges}) + list({y for x in faces for y in x.verts})
        bmesh.ops.bisect_plane(bm, geom=geo, dist=0.001, plane_co=Vector(c + no * r), plane_no=Vector(no))

    def dentro(face):
        p = np.array(tuple(face.calc_center_median())) - c
        return abs(p[k]) <= meio and all(p @ no < r for no in normais)

    bmesh.ops.delete(bm, geom=[x for x in bm.faces if dentro(x)], context="FACES")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    out_v = np.array([tuple(x.co) for x in bm.verts])
    out_t = np.array([[x.index for x in face.verts] for face in bm.faces], int)
    bm.free()
    return out_v, out_t


# ---------------------------------------------------------------- principal


def main():
    t0 = time.time()
    cfg = json.loads(DADOS.read_text(encoding="utf-8"))
    paineis = cfg["paineis"]
    malhas, pivos, mats_orig = ler_fontes()
    fontes = {k: malhas[v] for k, v in cfg["fontes"].items()}
    # área original de cada fonte (antes de qualquer corte)
    area_fonte = {k: float(areas(*v).sum()) for k, v in fontes.items()}
    print(f"[fontes] {', '.join(f'{k} {a / 1e6:.3f} m²' for k, a in area_fonte.items())}")

    # ---- 1. cortar, segmentar
    saida = {}  # id → (v, t, área da pele, tipo)
    sobra = {}
    for nome_f, (v, t) in fontes.items():
        ps = [p for p in paineis if p["fonte"] == nome_f]
        if not ps:
            continue
        v, t = soldar(v, t)
        planos = S.planos_de_corte(ps, cfg["contornos"])
        v, t = cortar(v, t, planos)
        c = v[t].mean(1)
        mascaras = {}
        for nome_m, m in cfg["mascaras"].items():
            if any(nome_m == cond.get("mascara") for p in ps for cond in S._condicoes(p.get("regiao", []))):
                cm = c * [1, 1, 1]
                cm[:, 2] = -np.abs(cm[:, 2])
                mascaras[nome_m] = mascara_portas(cm, fontes, m)
        dono, ids = S.segmentar(c, ps, cfg["contornos"], nome_f, mascaras)
        A = areas(v, t)
        print(f"[{nome_f}] {len(planos)} planos; {len(t)} triângulos; sem painel: {(dono < 0).sum()} ({A[dono < 0].sum() / max(A.sum(), 1) * 100:.2f}% da área)")
        sobra[nome_f] = float(A[dono < 0].sum())
        if (dono < 0).any() and "--dump" in sys.argv:
            CHECK.mkdir(parents=True, exist_ok=True)
            sv, st = compactar(v, t[dono < 0])
            np.savez(CHECK / f"sem_painel_{nome_f}.npz", v=sv, t=st)
        par = {p["id"]: p.get("lado") == "e" for p in ps}
        for i, pid in enumerate(ids):
            sel = dono == i
            if par[pid]:
                print(f"  {pid}: {int((sel & (c[:, 2] < 0)).sum())} triângulos à esquerda, {int((sel & (c[:, 2] > 0)).sum())} à direita")
                sel &= c[:, 2] < 0
            if not sel.any():
                print(f"  [vazio] {pid}")
                continue
            pv, pt = compactar(v, t[sel])
            saida[pid] = [pv, pt, None, "malha"]
            print(f"  {pid}: {sel.sum()} triângulos, {A[sel].sum() / 1e6:.3f} m²")

    # ---- 2. orientação (face de fora = a da malha original) e derivados
    centro_carro = np.array([-250.0, 800.0, 0.0])
    for pid, (pv, pt, _, _) in saida.items():
        # forro interno (caixa de roda): sem "fora" definido, só a consistência; a chapa fica centrada
        pt2, fora, k = orientar(pv, pt, None if pid.startswith("caixa_roda") else centro_carro)
        saida[pid][1] = pt2
        print(f"  [sentido] {pid}: {k} pedaço(s) conexo(s), {fora * 100:.0f}% da área com a normal para fora")
    for p in paineis:
        if p["fonte"] == "derivado":
            bv, bt = saida[p["base"]][:2]
            dv, dt = balde(bv, bt, p["recuo_mm"])
            saida[p["id"]] = [dv, dt, None, "derivado"]

    # ---- 3. espessura e flange
    flange = cfg["flange_solda_mm"]
    por_id = {p["id"]: p for p in paineis}
    for pid, item in list(saida.items()):
        p = por_id[pid]
        v, t, _, tipo = item
        derivado = tipo == "derivado"
        usa_flange = (not derivado) and p["junta"] in ("soldado", "aparafusado") and not pid.startswith("caixa_roda")
        item[0], item[1], item[2] = solidificar(v, t, p["espessura_mm"], flange if usa_flange else 0, interno=not (derivado or pid.startswith("caixa_roda")))
        item.append(usa_flange)

    # furos de passagem (passa-fio do chicote da porta): data/paineis.json "furos"
    for pid, item in saida.items():
        for f in por_id[pid].get("furos", []):
            item[0], item[1] = furar(item[0], item[1], f)

    # ---- 4. estrutura em build123d
    for p in paineis:
        if p["fonte"] != "cad":
            continue
        arq = STL / f"{p['id']}.stl"
        if not arq.is_file():
            sys.exit(f"ERRO: falta {arq}; rode .venv-cad/Scripts/python pecas_cad/carroceria/gerar_estrutura.py")
        v, t = ler_stl(arq)
        saida[p["id"]] = [v, t, float(areas(v, t).sum()), "cad", False]

    # ---- 5. lado direito: espelho exato
    objetos = {}
    for p in paineis:
        pid = p["id"]
        v, t = saida[pid][0], saida[pid][1]
        objetos[pid] = (v, t, saida[pid])
        if p.get("lado") == "e":
            vd, td = espelhar(v, t)
            objetos[pid[:-2] + "_d"] = (vd, td, saida[pid])

    # ---- 6. medidas
    medido = {"painel": {}, "pivos": {}}
    total_tris = 0
    for pid, (v, t, info) in objetos.items():
        mn, mx = v.min(0), v.max(0)
        medido["painel"][pid] = {
            "pos": [round(float(x), 3) for x in (mn + mx) / 2], "dim": [round(float(x), 3) for x in mx - mn],
            "min": [round(float(x), 2) for x in mn], "max": [round(float(x), 2) for x in mx],
            "triangulos": int(len(t)), "area_pele_mm2": round(float(info[2]), 1), "volume_mm3": round(volume_assinado(v, t), 1),
            "tipo": info[3],
        }
        total_tris += len(t)
    for k in ("porta_diant_e", "porta_tras_e", "porta_diant_d", "porta_tras_d", "capo", "tampa_porta_malas"):
        medido["pivos"][k] = [round(float(x), 2) for x in pivos[k]]
    pele = sum(m["area_pele_mm2"] for pid, m in medido["painel"].items() if m["tipo"] == "malha")
    # área das fontes que viraram painéis de pele (as duas metades dos pares contam; a casca da lataria só no que ela dá)
    medido["resumo"] = {
        "triangulos": total_tris, "paineis": len(objetos),
        "area_original_mm2": {k: round(a, 1) for k, a in area_fonte.items()},
        "area_sem_painel_mm2": {k: round(a, 1) for k, a in sobra.items()},
        "area_pele_paineis_mm2": round(pele, 1),
        # as portas D são o espelho das E: a pele original conta cada uma duas vezes
        "area_pele_original_mm2": round(sum(area_fonte.values()) + area_fonte.get("porta_diant_e", 0) + area_fonte.get("porta_tras_e", 0), 1),
    }
    print(f"[total] {len(objetos)} painéis, {total_tris} triângulos; pele {pele / 1e6:.3f} m² de {sum(area_fonte.values()) / 1e6:.3f} m²")
    if total_tris > LIMITE_TRIANGULOS:
        sys.exit(f"ERRO: {total_tris} triângulos, limite {LIMITE_TRIANGULOS}")
    MEDIDO.write_text(json.dumps(medido, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if "--dump" in sys.argv:
        CHECK.mkdir(parents=True, exist_ok=True)
        np.savez(CHECK / "paineis.npz", **{f"{k}__v": v for k, (v, t, _) in objetos.items()}, **{f"{k}__t": t for k, (v, t, _) in objetos.items()})

    # ---- 7. cena de saída
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materiais_novos()
    for pid, (v, t, info) in objetos.items():
        p = por_id[pid if pid in por_id else pid[:-2] + "_e"]
        centro = (v.min(0) + v.max(0)) / 2
        mat = mats["zincado"] if info[3] == "cad" else mats["pintura"] if info[3] == "malha" and not pid.startswith("caixa_roda") else mats["chapa"]
        criar_objeto(pid, v - centro, t, centro, mat, 40 if info[3] != "cad" else 30)
    bpy.context.view_layer.update()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(SAIDA), export_format="GLB", export_yup=True, export_texcoords=False,
        export_copyright="Opala3D, CC BY 4.0",
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    )
    print(f"[ok] {SAIDA} ({SAIDA.stat().st_size / 1e3:.0f} kB) em {time.time() - t0:.0f} s")


def criar_material(nome, cor, metal, rug):
    mat = bpy.data.materials.new(nome)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*cor, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rug
    mat.diffuse_color = (*(min(1.0, c * 2 + 0.02) for c in cor), 1.0)
    return mat


def materiais_novos():
    return {
        "pintura": criar_material("pintura_preta_metalica", (0.012, 0.013, 0.017), 0.65, 0.28),
        "chapa": criar_material("chapa_estampada", (0.075, 0.08, 0.085), 0.55, 0.5),
        "zincado": criar_material("chapa_zincada", (0.42, 0.43, 0.45), 0.85, 0.38),
    }


def criar_objeto(nome, v, t, centro, mat, angulo):
    """v em mm do carro, relativo ao centro; o objeto fica na posição `centro` (mm do carro)."""
    vb = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) / MM
    me = bpy.data.meshes.new(nome + "_mesh")
    me.from_pydata(vb.tolist(), [], t.tolist())
    me.update()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(angulo))
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector((centro[0], -centro[2], centro[1])) / MM
    return ob


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
