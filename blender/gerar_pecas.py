"""Gera as peças com forma real a partir de data/parts.json e exporta os glb brutos em blender/_check/;
`npm run otimizar-glb` os transforma em public/models/opala.glb e opala_detalhe.glb.

Cada peça sai, nesta ordem de precedência, de: blender/manual/<id>.blend, pecas_cad/out/<id>.stl,
um gerador procedural daqui ou o primitivo de geo.

Uso:  blender -b -t 2 -P blender/gerar_pecas.py        (Blender 5.x)
      npm run otimizar-glb

A geometria de cada gerador é escrita no referencial LOCAL DO APP (mm; y é o eixo dos
cilindros, igual a `geo`) e só é convertida para o Blender na criação da malha:
    blender = (x, -z, y) / 1000
A exportação glTF com +Y up desfaz essa troca, então o node no .glb volta a ter
posição = geo.pos (em m) e rotação = geo.rot.
"""
import json
import os
import math
import re
import struct
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pecas_cad"))
sys.dont_write_bytecode = True
from _estrutura import LONG_FACE_DIANT, LONG_MEIA_L, LONGARINA  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pecas_eletricas  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PARTS = RAIZ / "data" / "parts.json"
# as duas etapas do carregamento; os brutos saem em BRUTOS e o tools/otimizar_glb.mjs publica
PRINCIPAL, DETALHE = "opala.glb", "opala_detalhe.glb"
BRUTOS = RAIZ / "blender" / "_check" / "brutos"
# segunda etapa: internas do motor, fixações e peças pequenas
PECAS_DETALHE = re.compile(
    r"^(virabrequim|arvore_comando|engrenagem_(virabrequim|comando)|(pistao|biela)_[1-6]"
    r"|valvulas_(adm|esc)|molas_valvulas|balancins|tuchos|varetas|velas|cabos_vela"
    r"|bobina|bomba_combustivel|filtro_oleo|cabo_(bateria|terra|embreagem|freio_estac)"
    r"|pivo_(inf|sup)_e|limitador_e|cilindro_roda_tras_e|garfo_embreagem|pedal_embreagem"
    r"|braco_(pitman|intermediario|curvo_e)|suportes_escape"
    r"|disco_pressao|disco_embreagem|diafragma_embreagem|rolamento_encosto|eixo_(piloto|principal|satelites)"
    r"|engrenagem_(1a|2a|3a|re|intermediaria_re)|trem_secundario|sincronizador_(12|34)|haste_(12|34|re)"
    r"|setor_(12|34)|tampa_cambio|pinhao_diferencial|satelite_dif_[ab]|planetaria_e|rolamento_(dif_e|pinhao)"
    r"|(suporte_pinca|pistao_pinca|pastilha_int|pastilha_ext|pinos_guia|sangrador|flexivel_diant|flexivel_tras)_e"
    r"|(espelho_freio|sapata_prim|sapata_sec|pistao_cil_frente|pistao_cil_tras|coifa_cil_frente|coifa_cil_tras)_e"
    r"|(mola_retorno_sup|mola_retorno_inf|regulador_freio|alavanca_estac)_e|pedal_freio|haste_servo|reservatorio_freio"
    r"|pistao_(primario|secundario)|valvula_freio|tubo_freio_(diant|tras)"
    r"|(carb|dist|alt|partida)_\w+"
    r"|" + pecas_eletricas.PECAS_DETALHE + r")$")
TEXTURAS = RAIZ / "blender" / "textures"
MANUAL = RAIZ / "blender" / "manual"  # malhas feitas à mão: <id>.blend
CAD = RAIZ / "pecas_cad" / "out"  # malhas paramétricas: <id>.stl (pecas_cad/gerar_todas.py)
TOLERANCIA_ENVELOPE = 0.05

# ---------------------------------------------------------------- materiais

# Texturas CC0 1K do ambientCG. cor: None = cor chapada `tom`; senão a textura de cor × `tom`.
# rug: None = usa a textura de rugosidade; número = rugosidade constante.
MATERIAIS = {
    "ferro_fundido": dict(asset="Metal052C", cor=True, tom=(0.16, 0.155, 0.15), metal=0.75, rug=None, normal=0.8),
    "aco_pintado_preto": dict(asset="Metal027", cor=True, tom=(0.8, 0.8, 0.8), metal=0.3, rug=None, normal=0.5),
    "aco_zincado": dict(asset="Metal032", cor=True, tom=(1.0, 1.0, 1.0), metal=0.9, rug=None, normal=0.5),
    "borracha": dict(asset="Rubber004", cor=False, tom=(0.012, 0.012, 0.013), metal=0.0, rug=None, normal=0.4),
    "aluminio": dict(asset="Metal050A", cor=True, tom=(0.75, 0.76, 0.77), metal=0.9, rug=0.42, normal=0.6),
    "pintura_preta_metalica": dict(asset="Metal029", cor=False, tom=(0.012, 0.013, 0.016), metal=0.6, rug=None, normal=0.15),
    "cromado": dict(asset="Metal049A", cor=True, tom=(1.0, 1.0, 1.0), metal=1.0, rug=None, normal=0.2),
    "latao": dict(asset=None, cor=(0.71, 0.55, 0.25), metal=0.9, rug=0.35),  # anéis sincronizadores
    "lona_freio": dict(asset=None, cor=(0.09, 0.065, 0.045), metal=0.1, rug=0.9),  # pastilhas e sapatas
    # fundo anticorrosivo da estrutura: grafite fosco, para não se confundir com a lataria preta
    "fundo_grafite": dict(asset="Metal027", cor=False, tom=(0.15, 0.16, 0.172), metal=0.15, rug=0.85, normal=0.35),
    **pecas_eletricas.MATERIAIS,
}

# Material principal: primeiro por peça (id sem sufixo _e/_d ou id completo), senão por sistema.
MATERIAL_SISTEMA = {
    "estrutura": "aco_pintado_preto",
    "susp_diant": "aco_pintado_preto",
    "direcao": "aco_pintado_preto",
    "susp_tras": "aco_pintado_preto",
    "eixo_traseiro": "ferro_fundido",
    "freios": "ferro_fundido",
    "motor": "ferro_fundido",
    "transmissao": "aluminio",
    "escapamento": "aco_zincado",
    "rodas": "aluminio",
    "eletrica": "el_plastico",
    "chicote": "el_plastico",
    # lote 20
    "arrefecimento": "aluminio",
    "ar_condicionado": "aluminio",
    "direcao_hidraulica": "aluminio",
}
MATERIAL_PECA = {
    "polia_compressor_ar": "aco_pintado_preto",
    "embreagem_compressor_ar": "aco_zincado",
    "polia_bomba_direcao": "aco_pintado_preto",
    "valvula_termostatica": "latao",
    "camara_termostato": "ferro_fundido",
    "corpo_camara_termostato": "ferro_fundido",
    "reservatorio_expansao": "el_plastico",
    "monobloco": "pintura_preta_metalica",
    "tanque": "aco_zincado",
    "travessa_diant": "fundo_grafite",
    "assoalho": "fundo_grafite",
    "longarina": "fundo_grafite",
    "assoalho_tras": "fundo_grafite",
    "pivo_inf": "aco_zincado",
    "pivo_sup": "aco_zincado",
    "ponta_eixo": "ferro_fundido",
    "limitador": "borracha",
    "volante": "borracha",
    "braco_pitman": "ferro_fundido",
    "braco_intermediario": "ferro_fundido",
    "braco_curvo": "ferro_fundido",
    "tirante_ext": "aco_zincado",
    "filtro_oleo": "aco_zincado",
    "bobina": "aluminio",
    "correia": "borracha",
    "polia_virabrequim": "aco_pintado_preto",
    "garfo_embreagem": "aco_zincado",
    "pedal_embreagem": "aco_pintado_preto",
    "cabo_embreagem": "borracha",
    "cabos_vela": "borracha",
    "mangueiras": "borracha",
    "semi_arvore": "aco_zincado",
    "embreagem": "aco_pintado_preto",
    "diafragma_embreagem": "aco_zincado",
    "disco_pressao": "ferro_fundido",
    "disco_embreagem": "aco_zincado",
    "rolamento_encosto": "cromado",
    "eixo_piloto": "aco_zincado",
    "eixo_principal": "aco_zincado",
    "engrenagem_1a": "aco_zincado",
    "engrenagem_2a": "aco_zincado",
    "engrenagem_3a": "aco_zincado",
    "engrenagem_re": "aco_zincado",
    "engrenagem_intermediaria_re": "aco_zincado",
    "trem_secundario": "aco_zincado",
    "sincronizador_12": "latao",
    "sincronizador_34": "latao",
    "haste_12": "aco_zincado",
    "haste_34": "aco_zincado",
    "haste_re": "aco_zincado",
    "setor_12": "aco_zincado",
    "setor_34": "aco_zincado",
    "pinhao_diferencial": "aco_zincado",
    "satelite_dif_a": "aco_zincado",
    "satelite_dif_b": "aco_zincado",
    "planetaria_e": "aco_zincado",
    "eixo_satelites": "aco_zincado",
    "rolamento_dif_e": "cromado",
    "rolamento_pinhao": "cromado",
    "tampa_diferencial": "aco_pintado_preto",
    "pinca": "aco_zincado",
    "suporte_pinca": "ferro_fundido",
    "pistao_pinca": "cromado",
    "pastilha_int": "lona_freio",
    "pastilha_ext": "lona_freio",
    "pinos_guia": "aco_zincado",
    "sangrador": "aco_zincado",
    "flexivel_diant": "borracha",
    "flexivel_tras": "borracha",
    "espelho_freio": "aco_pintado_preto",
    "sapata_prim": "lona_freio",
    "sapata_sec": "lona_freio",
    "pistao_cil_frente": "cromado",
    "pistao_cil_tras": "cromado",
    "coifa_cil_frente": "borracha",
    "coifa_cil_tras": "borracha",
    "mola_retorno_sup": "aco_zincado",
    "mola_retorno_inf": "aco_zincado",
    "regulador_freio": "aco_zincado",
    "alavanca_estac": "aco_zincado",
    "pedal_freio": "aco_pintado_preto",
    "haste_servo": "cromado",
    "reservatorio_freio": "aluminio",
    "pistao_primario": "cromado",
    "pistao_secundario": "cromado",
    "valvula_freio": "latao",
    "tubo_freio_diant": "aco_zincado",
    "tubo_freio_tras": "aco_zincado",
    "carb_tampa": "aluminio",
    "carb_boia": "latao",
    "carb_agulha": "latao",
    "carb_venturis": "aco_zincado",
    "carb_borboleta_1": "latao",
    "carb_borboleta_2": "latao",
    "carb_eixo_acel": "aco_zincado",
    "carb_afogador": "latao",
    "carb_bomba": "borracha",
    "carb_gicles": "latao",
    "dist_tampa": "el_baquelite",
    "dist_rotor": "el_vermelho",
    "dist_eixo": "aco_zincado",
    "dist_came": "cromado",
    "dist_prato": "aco_zincado",
    "dist_contato": "el_latao",
    "dist_platinado": "el_latao",
    "dist_condensador": "cromado",
    "dist_contrapeso_1": "ferro_fundido",
    "dist_contrapeso_2": "ferro_fundido",
    "dist_mola_1": "aco_zincado",
    "dist_mola_2": "aco_zincado",
    "dist_vacuo": "aco_zincado",
    "dist_haste_vacuo": "cromado",
    "dist_engrenagem": "ferro_fundido",
    "alt_carcaca_tras": "aluminio",
    "alt_estator": "el_latao",
    "alt_rotor": "aco_zincado",
    "alt_ponte": "aluminio",
    "alt_regulador": "el_plastico",
    "alt_escovas": "el_plastico",
    "alt_ventilador": "aco_zincado",
    "alt_polia": "aco_zincado",
    "partida_tampa_coletor": "aco_pintado_preto",
    "partida_induzido": "el_latao",
    "partida_bobinas": "latao",
    "partida_escovas": "el_metal",
    "partida_solenoide": "aco_zincado",
    "partida_nucleo": "cromado",
    "partida_garfo": "aco_pintado_preto",
    "partida_bendix": "ferro_fundido",
    "partida_pinhao": "aco_zincado",
    "cilindro_roda_tras": "aluminio",
    "cilindro_mestre": "aluminio",
    "servo_freio": "aco_pintado_preto",
    "cabo_freio_estac": "aco_zincado",
    "tampa_valvulas": "aco_pintado_preto",
    "carter": "aco_pintado_preto",
    "virabrequim": "aco_zincado",
    "ventilador": "aco_pintado_preto",
    "radiador": "aco_pintado_preto",
    "carburador": "aluminio",
    "filtro_ar": "aco_pintado_preto",
    "distribuidor": "aluminio",
    "bomba_combustivel": "aluminio",
    "bomba_agua": "aluminio",
    "alternador": "aluminio",
    "pistao": "aluminio",
    "biela": "aco_zincado",
    "arvore_comando": "aco_zincado",
    "engrenagem_virabrequim": "aco_zincado",
    "engrenagem_comando": "aluminio",
    "valvulas_adm": "cromado",
    "valvulas_esc": "aco_zincado",
    "molas_valvulas": "aco_pintado_preto",
    "balancins": "aco_zincado",
    "tuchos": "cromado",
    "varetas": "cromado",
    "velas": "aluminio",
    "motor_partida": "aco_pintado_preto",
    "bateria": "borracha",
    "cabo_bateria": "borracha",
    "cabo_terra": "borracha",
    "ponteira": "cromado",
    "suportes_escape": "borracha",
    "barra_estab_diant": "aco_pintado_preto",
    "alavanca_cambio": "cromado",
    "cardan": "aco_pintado_preto",
    "coletor_admissao": "aluminio",
    "coletor_escape": "ferro_fundido",
}

TILE_MM = 250.0  # lado de uma repetição de textura


def arquivos_textura(asset):
    """Baixa (uma vez) o zip 1K-JPG do ambientCG e devolve os mapas usados."""
    pasta = TEXTURAS / asset
    mapas = {k: pasta / f"{asset}_1K-JPG_{k}.jpg" for k in ("Color", "Roughness", "NormalGL")}
    if not all(m.is_file() for m in mapas.values()):
        pasta.mkdir(parents=True, exist_ok=True)
        zpath = pasta / f"{asset}.zip"
        url = f"https://ambientcg.com/get?file={asset}_1K-JPG.zip"
        print(f"[texturas] baixando {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "gerar-pecas/1.0"})
        for tentativa in range(1, 5):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    zpath.write_bytes(r.read())
                break
            except OSError as e:
                if tentativa == 4:
                    raise
                print(f"[texturas] falhou ({e}); tentativa {tentativa + 1}/4")
                time.sleep(3 * tentativa)
        with zipfile.ZipFile(zpath) as z:
            for destino in mapas.values():  # extrai só os nomes esperados
                destino.write_bytes(z.read(destino.name))
        zpath.unlink()
    return mapas


def criar_material(nome):
    cfg = MATERIAIS[nome]
    mat = bpy.data.materials.new(nome)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if cfg["asset"] is None:  # liso, sem textura
        bsdf.inputs["Base Color"].default_value = (*cfg["cor"], 1.0)
        bsdf.inputs["Metallic"].default_value = cfg["metal"]
        bsdf.inputs["Roughness"].default_value = cfg["rug"]
        return mat
    mapas = arquivos_textura(cfg["asset"])

    def imagem(mapa, dados):
        no = nt.nodes.new("ShaderNodeTexImage")
        no.image = bpy.data.images.load(str(mapas[mapa]), check_existing=True)
        if dados:
            no.image.colorspace_settings.name = "Non-Color"
        return no

    tom = (*cfg["tom"], 1.0)
    if cfg["cor"]:
        tex = imagem("Color", False)
        if cfg["tom"] == (1.0, 1.0, 1.0):
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            ent = [s for s in mix.inputs if s.type == "RGBA"]
            mix.inputs[0].default_value = 1.0
            nt.links.new(tex.outputs["Color"], ent[0])
            ent[1].default_value = tom
            saida = next(s for s in mix.outputs if s.type == "RGBA")
            nt.links.new(saida, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tom
    bsdf.inputs["Metallic"].default_value = cfg["metal"]
    if cfg["rug"] is None:
        nt.links.new(imagem("Roughness", True).outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = cfg["rug"]
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = cfg["normal"]
    nt.links.new(imagem("NormalGL", True).outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------- malha (mm, referencial local do app)

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# base (u, eixo, v) com mão direita para cada eixo de revolução/extrusão
BASES = {"x": (Y, X, -Z), "y": (X, Y, Z), "z": (X, Z, -Y)}


def V(*a):
    return Vector(a)


class Malha:
    def __init__(self):
        self.verts = []
        self.faces = []  # (indices, material)
        self.filhos = {}  # sub-nodes: {nome: Malha}, na origem da peça

    def add(self, verts, faces, mat):
        n = len(self.verts)
        self.verts += [Vector(v) for v in verts]
        self.faces += [([n + i for i in f], mat) for f in faces]

    def grade(self, aneis, mat, fechar_u=True, fechar_v=False, tampas=False):
        """Liga anéis de mesmo tamanho. fechar_u: cada anel é fechado; fechar_v: último liga no primeiro."""
        nu, nv = len(aneis[0]), len(aneis)
        verts = [p for a in aneis for p in a]
        faces = []
        for j in range(nv if fechar_v else nv - 1):
            k = (j + 1) % nv
            for i in range(nu if fechar_u else nu - 1):
                m = (i + 1) % nu
                faces.append((j * nu + i, j * nu + m, k * nu + m, k * nu + i))
        if tampas and not fechar_v:
            faces.append(tuple(range(nu))[::-1])
            faces.append(tuple((nv - 1) * nu + i for i in range(nu)))
        self.add(verts, faces, mat)

    def revolver(self, perfil, mat, seg=32, eixo="y", centro=(0, 0, 0), raio_fn=None, fechado=True):
        """Revolve o perfil [(raio, altura)] em torno do eixo. raio_fn(seg_i, ponto_j, r) deforma o raio."""
        u, a, v = BASES[eixo]
        c = Vector(centro)
        aneis = []
        for j, (r, h) in enumerate(perfil):
            anel = []
            for i in range(seg):
                t = 2 * math.pi * i / seg
                rr = raio_fn(i, j, r) if raio_fn else r
                anel.append(c + a * h + (u * math.cos(t) + v * math.sin(t)) * rr)
            aneis.append(anel)
        self.grade(aneis, mat, fechar_v=fechado)

    def cilindro(self, r, h0, h1, mat, eixo="y", centro=(0, 0, 0), seg=24, chanfro=1.5):
        b = min(chanfro, r * 0.2, abs(h1 - h0) * 0.2)
        perfil = [(r - b, h0), (r, h0 + b), (r, h1 - b), (r - b, h1)]
        u, a, v = BASES[eixo]
        c = Vector(centro)
        aneis = [[c + a * h + (u * math.cos(2 * math.pi * i / seg) + v * math.sin(2 * math.pi * i / seg)) * rr
                  for i in range(seg)] for rr, h in perfil]
        self.grade(aneis, mat, tampas=True)

    def anel(self, ri, ro, h0, h1, mat, eixo="y", centro=(0, 0, 0), seg=32):
        self.revolver([(ri, h0), (ro, h0), (ro, h1), (ri, h1)], mat, seg, eixo, centro)

    def caixa(self, dim, centro, mat, bevel=3.0, matriz=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dim), verts=bm.verts)
        b = min(bevel, min(dim) * 0.3)
        if b > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=1, affect="EDGES", profile=0.5)
        bm.verts.index_update()
        m = matriz or Matrix.Identity(3)
        c = Vector(centro)
        self.add([c + m @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat)
        bm.free()

    def placa(self, contorno, furos, h0, h1, mat, eixo="y", centro=(0, 0, 0)):
        """Chapa extrudada ao longo do eixo; contorno e furos são listas de (u, v)."""
        u, a, v = BASES[eixo]
        c = Vector(centro)
        lacos = [contorno, *furos]
        plano = [p for laco in lacos for p in laco]
        tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in laco] for laco in lacos])
        n = len(plano)
        verts = [c + u * p[0] + v * p[1] + a * h for h in (h0, h1) for p in plano]
        faces = [tuple(t) for t in tris] + [tuple(n + i for i in t) for t in tris]
        ini = 0
        for laco in lacos:
            k = len(laco)
            for i in range(k):
                p, q = ini + i, ini + (i + 1) % k
                faces.append((p, q, n + q, n + p))
            ini += k
        self.add(verts, faces, mat)

    def tubo(self, pontos, r, mat, seg=12, fechado=False, secao=None):
        """Varre um círculo (ou elipse secao=(ra, rb)) ao longo da curva, com transporte paralelo."""
        pts = [Vector(p) for p in pontos]
        n = len(pts)
        tang = []
        for i in range(n):
            ant = pts[(i - 1) % n] if (fechado or i > 0) else pts[i]
            pro = pts[(i + 1) % n] if (fechado or i < n - 1) else pts[i]
            tang.append((pro - ant).normalized())
        ref = Y if abs(tang[0].dot(Y)) < 0.9 else X
        normal = (ref - tang[0] * ref.dot(tang[0])).normalized()
        ra, rb = secao or (r, r)
        aneis = []
        for i in range(n):
            if i:
                normal = tang[i - 1].rotation_difference(tang[i]) @ normal
                normal = (normal - tang[i] * normal.dot(tang[i])).normalized()
            bi = tang[i].cross(normal)
            aneis.append([pts[i] + normal * (ra * math.cos(2 * math.pi * k / seg))
                          + bi * (rb * math.sin(2 * math.pi * k / seg)) for k in range(seg)])
        self.grade(aneis, mat, fechar_v=fechado, tampas=not fechado)


def circulo(r, n=32, cu=0.0, cv=0.0):
    return [(cu + r * math.cos(2 * math.pi * i / n), cv + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def furos_em_circulo(qtd, raio_pcd, raio_furo, fase=0.0, n=12):
    return [circulo(raio_furo, n, raio_pcd * math.cos(fase + 2 * math.pi * i / qtd),
                    raio_pcd * math.sin(fase + 2 * math.pi * i / qtd)) for i in range(qtd)]


def arredondar(pontos, raio, passos=8):
    """Polilinha com os cantos arredondados (bezier quadrática)."""
    pts = [Vector(p) for p in pontos]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        d = min(raio, (a - b).length * 0.5, (c - b).length * 0.5)
        p0, p2 = b + (a - b).normalized() * d, b + (c - b).normalized() * d
        for i in range(passos + 1):
            t = i / passos
            out.append(p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p2 * t ** 2)
    out.append(pts[-1])
    limpo = [out[0]]
    for p in out[1:]:
        if (p - limpo[-1]).length > 0.01:
            limpo.append(p)
    return limpo


# ---------------------------------------------------------------- geradores
# Assinatura: gerador(malha, geo, mat, contexto). Em peças "_e" com rot [90,0,0]
# o lado de fora do carro é o -y local.

def mola(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    fio, espiras = r * 0.18, 7
    raio, alt = r - fio, h - 2 * fio
    n = espiras * 28
    pts = [V(raio * math.cos(2 * math.pi * espiras * i / n), -alt / 2 + alt * i / n,
             -raio * math.sin(2 * math.pi * espiras * i / n)) for i in range(n + 1)]
    m.tubo(pts, fio, mat, seg=10)


def amortecedor(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    olhal = r * 0.95
    base, topo = -h / 2 + olhal, h / 2 - olhal
    meio = h * 0.06
    m.cilindro(r, base + olhal * 0.6, meio, mat)
    m.cilindro(r * 0.75, meio, meio + 10, mat)
    m.cilindro(r * 0.36, meio, topo - olhal * 0.6, "cromado", seg=16)
    m.cilindro(r * 0.6, topo - olhal - 14, topo - olhal * 0.6, mat)
    for y in (base, topo):
        pts = [V(0, y + olhal * 0.7 * math.sin(2 * math.pi * i / 20), olhal * 0.7 * math.cos(2 * math.pi * i / 20))
               for i in range(20)]
        m.tubo(pts, olhal * 0.28, mat, seg=8, fechado=True)
        m.anel(olhal * 0.2, olhal * 0.48, -r * 0.65, r * 0.65, "borracha", "x", (0, y, 0), 14)


def roda(m, geo, mat, ctx):
    """Roda de liga 6x14 (opcional PD8), pneu 195/70 R14. y local negativo = face externa (lado esquerdo).

    O desenho segue as fotos do carro: disco quase plano, 8 janelas triangulares (4 grandes e 4 pequenas, alternadas,
    com o vértice para o centro), 5 furos no PCD 114,3 e a calota central lisa (sem logotipo). A face do disco fica em
    y = -34, onde as porcas do lote 16b assentam; o cubo encosta no disco de freio em y = +5.
    """
    r, w = geo["r"], geo["h"]
    k = r / 314.0
    aro, meia = 177.8 * k, 76.2 * k  # 14" de diâmetro, 6" de tala
    meia_p = w / 2
    # pneu: perfil de meia seção (raio, y) de um talão ao outro, com 3 sulcos circunferenciais
    lado = [(aro + 1, -meia + 2), (aro + 24 * k, -meia_p * 0.93), (r - 75 * k, -meia_p), (r - 30 * k, -meia_p * 0.94),
            (r - 9 * k, -meia_p * 0.83), (r - 1.5 * k, -meia_p * 0.70)]
    banda = [(r, -meia_p * 0.62)]
    for c in (-0.34, 0.0, 0.34):
        y = c * meia_p
        banda += [(r, y - 6), (r - 8, y - 3.5), (r - 8, y + 3.5), (r, y + 6)]
    banda.append((r, meia_p * 0.62))
    perfil = lado + banda + [(a, -y) for a, y in reversed(lado)]
    perfil += [(aro + 22 * k, meia_p * 0.74), (r - 28 * k, meia_p * 0.66),
               (r - 28 * k, -meia_p * 0.66), (aro + 22 * k, -meia_p * 0.74)]

    def sulcos(i, j, rr):  # sulcos transversais nos ombros
        y = abs(perfil[j][1])
        no_ombro = meia_p * 0.45 < y < meia_p * 0.86 and rr > r - 12 * k
        return rr - 7 * k if no_ombro and i % 4 == 0 else rr

    m.revolver(perfil, "borracha", seg=112, raio_fn=sulcos)
    # aro: canal + flanges
    ext = [(aro + 13 * k, -meia - 4), (aro + 11 * k, -meia), (aro, -meia + 3), (aro, -meia + 20),
           (aro - 20 * k, -meia + 36), (aro - 20 * k, meia - 62), (aro, meia - 20), (aro, meia - 3),
           (aro + 11 * k, meia), (aro + 13 * k, meia + 4)]
    interno = [(a - 5, y) for a, y in reversed(ext)]
    m.revolver(ext + interno, mat, seg=48)
    def janela(t, meia_ang, ri, ro):  # triângulo de cantos arredondados, base para fora
        def pt(r, a):
            return (r * k * math.cos(a), r * k * math.sin(a))
        cantos = [pt(ri, t), pt(ro, t + meia_ang), pt(ro + 4, t), pt(ro, t - meia_ang)]
        out = []
        for i, c in enumerate(cantos):
            if i == 2:  # o ponto do meio da base só a curva
                out.append(c)
                continue
            a_, b_ = cantos[i - 1], cantos[(i + 1) % 4]
            p0 = (c[0] + (a_[0] - c[0]) * 0.18, c[1] + (a_[1] - c[1]) * 0.18)
            p1 = (c[0] + (b_[0] - c[0]) * 0.18, c[1] + (b_[1] - c[1]) * 0.18)
            out += [p0, ((c[0] * 2 + p0[0] + p1[0]) / 4, (c[1] * 2 + p0[1] + p1[1]) / 4), p1]
        return out

    # furação na fase dos prisioneiros do 16b: o primeiro no alto (local z negativo = y do carro para cima)
    furos = furos_em_circulo(5, 57.15 * k, 9.0 * k, -math.pi / 2)
    janelas = [janela(math.pi / 8 + i * math.pi / 4, math.radians(13.0 if i % 2 else 10.0),
                      80 if i % 2 else 92, 142 if i % 2 else 140) for i in range(8)]
    m.placa(circulo(aro - 16 * k, 64), [circulo(24 * k, 24), *furos, *janelas], -34, -22, mat)
    m.placa(circulo(76 * k, 48), [circulo(34 * k, 24), *furos_em_circulo(5, 57.15 * k, 9.0 * k, -math.pi / 2)], -22, 5, mat)  # cubo
    m.anel(aro - 22 * k, aro - 13 * k, -34, -14, mat, seg=64)  # aba que liga o disco ao aro
    m.revolver([(0, -57), (20 * k, -56), (27 * k, -51), (29 * k, -33), (0, -33)], mat, seg=32, fechado=False)  # calota central: cobre a porca da ponta de eixo (até y = -52)


def cardan(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    ponta = 105
    m.cilindro(r * 0.9, -h / 2 + ponta, h / 2 - ponta, mat, seg=28)
    for s in (-1, 1):
        def y(d):  # distância a partir da ponta
            return s * (h / 2 - d)

        def cil(raio, d0, d1, material, seg=24):
            a, b = sorted((y(d0), y(d1)))
            m.cilindro(raio, a, b, material, seg=seg)

        cil(r * 1.35, 0, 14, "aco_zincado", 32)  # flange
        for i in range(4):
            t = math.pi / 4 + i * math.pi / 2
            m.cilindro(5.5, y(18) - 4, y(18) + 4, "ferro_fundido", "y",
                       (r * 1.05 * math.cos(t), 0, r * 1.05 * math.sin(t)), 6)
        cil(r * 0.55, 14, 28, mat)
        for q in (-1, 1):  # garfos: um par na flange (±x), outro no tubo (±z)
            m.caixa((13, 56, 30), (q * r * 0.82, y(46), 0), "ferro_fundido", 4)
            m.caixa((30, 56, 13), (0, y(78), q * r * 0.82), "ferro_fundido", 4)
        m.cilindro(9, -r * 0.98, r * 0.98, "aco_zincado", "x", (0, y(62), 0), 14)  # cruzeta
        m.cilindro(9, -r * 0.98, r * 0.98, "aco_zincado", "z", (0, y(62), 0), 14)
        m.cilindro(15, -15, 15, "aco_zincado", "x", (0, y(62), 0), 12)
        cil(r, 96, ponta + 6, mat)


def viga_u(m, a, b, largura, altura, mat, parede=4.5):
    """Perfil em U (alma em cima, duas abas) de a até b, no plano horizontal."""
    a, b = Vector(a), Vector(b)
    d = b - a
    comp = d.length
    ex = d / comp
    ez = ex.cross(Y).normalized()
    rot = Matrix((ex, Y, ez)).transposed()
    meio = (a + b) / 2
    m.caixa((comp, parede, largura), meio + Y * (altura - parede) / 2, mat, 1.5, rot)
    for s in (-1, 1):
        m.caixa((comp, altura, parede), meio + ez * s * (largura - parede) / 2, mat, 1.5, rot)


def bucha(m, centro, eixo, raio, comp, mat):
    m.anel(raio * 0.82, raio * 1.12, -comp * 0.42, comp * 0.42, mat, eixo, centro, 20)
    m.anel(raio * 0.38, raio * 0.82, -comp * 0.47, comp * 0.47, "borracha", eixo, centro, 20)
    m.anel(raio * 0.2, raio * 0.38, -comp / 2, comp / 2, "aco_zincado", eixo, centro, 14)


def bandeja(m, geo, mat, ctx):
    """Braço triangular: 2 buchas do lado de dentro (+z local no lado esquerdo) e ponta do pivô fora."""
    dx, dy, dz = geo["dim"]
    rb = dy * 0.45
    zb = dz / 2 - rb * 1.12
    xb = dx / 2 - 32
    ponta = V(0, 0, -dz / 2 + 28)
    for s in (-1, 1):
        c = V(s * xb, 0, zb)
        bucha(m, c, "x", rb, 60, mat)
        ini = c + (ponta - c).normalized() * rb * 0.9
        viga_u(m, ini, ponta, min(48, dx * 0.18), dy * 0.8, mat)
    viga_u(m, (-xb * 0.55, 0, zb * 0.3), (xb * 0.55, 0, zb * 0.3), 34, dy * 0.55, mat)
    m.anel(19, 34, -dy * 0.4, dy * 0.4, mat, "y", ponta, 24)


def braco_controle(m, geo, mat, ctx):
    dx, dy, dz = geo["dim"]
    rb = dy * 0.46
    xb = dx / 2 - rb * 1.12
    for s in (-1, 1):
        bucha(m, (s * xb, 0, 0), "z", rb, dz * 1.1, mat)
    viga_u(m, (-xb + rb, 0, 0), (xb - rb, 0, 0), dz * 0.85, dy * 0.82, mat)


def carcaca_eixo(m, geo, mat, ctx):
    """Tubos + bojo central (boca da frente aberta para ver o diferencial) + flange da tampa atrás."""
    r, h = geo["r"], geo["h"]
    for s in (-1, 1):
        a, b = sorted((s * 150, s * h / 2))
        m.cilindro(r, a, b, mat, seg=28)
        a, b = sorted((s * 150, s * 215))
        m.cilindro(r * 1.28, a, b, mat, seg=28, chanfro=8)
        a, b = sorted((s * (h / 2 - 14), s * h / 2))
        m.cilindro(r * 1.6, a, b, mat, seg=28)
    # (x, raio) — eixo local x = frente do carro
    casca = [(-142, 134), (-112, 154), (-62, 171), (0, 177), (55, 167), (98, 140), (120, 112)]
    perfil = [(rr, x) for x, rr in casca] + [(rr - 8, x) for x, rr in reversed(casca)]
    m.revolver(perfil, mat, seg=40, eixo="x")
    m.anel(104, 126, 116, 130, mat, "x", seg=40)
    m.placa(circulo(147, 40), [circulo(122, 40), *furos_em_circulo(10, 135, 4.5, 0.3, 8)], -150, -140, mat, "x")


def tampa(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]  # y local positivo = traseira
    m.cilindro(r, -h / 2, -h / 2 + 5, mat, seg=40)
    m.revolver([(r * 0.82, -h / 2 + 4), (r * 0.74, 1), (r * 0.55, h * 0.45), (r * 0.25, h * 0.85),
                (0, h * 0.95)], mat, seg=40, fechado=False)
    for i in range(10):
        t = 0.3 + 2 * math.pi * i / 10
        m.cilindro(6.5, -h / 2 + 5, -h / 2 + 11, "aco_zincado", "y",
                   (r * 0.91 * math.cos(t), 0, r * 0.91 * math.sin(t)), 6, 0.8)
    m.cilindro(12, h * 0.6, h * 1.2, "aco_zincado", "y", (r * 0.4, 0, 0), 6)  # bujão


def semi_arvore(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    m.cilindro(r, -h / 2 + 12, h / 2 - 55, mat, seg=20)
    m.cilindro(r * 1.5, -h / 2 + 12, -h / 2 + 40, mat, chanfro=6)
    m.placa(circulo(r * 4.1, 40), furos_em_circulo(5, 60.3, 6), -h / 2, -h / 2 + 12, mat)
    for i in range(5):  # prisioneiros
        t = 2 * math.pi * i / 5
        m.cilindro(5.5, -h / 2 - 22, -h / 2 + 18, "ferro_fundido", "y",
                   (60.3 * math.cos(t), 0, 60.3 * math.sin(t)), 10)
    perfil = [(0.5, h / 2 - 56), (r * 1.05, h / 2 - 56), (r * 1.05, h / 2), (0.5, h / 2)]
    m.revolver(perfil, mat, seg=40, raio_fn=lambda i, j, rr: rr * 0.88 if j in (1, 2) and i % 2 else rr)


def local_de(ctx, geo, p_app):
    """Ponto no referencial do carro (mm) → referencial local da peça."""
    return rot_app(geo).transposed() @ (Vector(p_app) - Vector(geo["pos"]))


def ventilador(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    cubo = r * 0.24
    m.cilindro(cubo, -h * 0.25, h * 0.3, mat, seg=32, chanfro=6)
    m.cilindro(cubo * 0.4, -h * 0.45, -h * 0.25, "aco_zincado", seg=20)
    for pa in range(6):
        base = 2 * math.pi * pa / 6
        faces = ([], [])
        for j in range(7):
            f = j / 6
            raio = cubo * 0.9 + (r - cubo * 0.9) * f
            larg = r * (0.24 + 0.20 * math.sin(math.pi * min(f * 0.8, 1)))
            passo = math.radians(34 - 16 * f)
            for i in range(5):
                s = i / 4 - 0.5
                t = base + s * larg * math.cos(passo) / raio
                y = s * min(larg * math.sin(passo), h * 0.85)
                for lado, esp in enumerate((-1.6, 1.6)):
                    faces[lado].append(V(raio * math.cos(t), y + esp, -raio * math.sin(t)))
        n = 35
        fs = []
        for j in range(6):
            for i in range(4):
                a = j * 5 + i
                for o in (0, n):
                    fs.append((o + a, o + a + 1, o + a + 6, o + a + 5))
        borda = [*range(5), *range(9, 35, 5), *range(33, 29, -1), *range(25, 0, -5)]
        for a, b in zip(borda, borda[1:] + borda[:1]):
            fs.append((a, b, n + b, n + a))
        m.add(faces[0] + faces[1], fs, mat)


def polia(m, r, y0, y1, mat, centro=(0, 0, 0)):
    """Polia com canal em V, eixo y."""
    w = y1 - y0
    perfil = [(r * 0.2, y0), (r, y0), (r, y0 + w * 0.2), (r * 0.76, y0 + w * 0.5), (r, y0 + w * 0.8),
              (r, y1), (r * 0.2, y1)]
    m.revolver(perfil, mat, seg=36, centro=centro)
    c = Vector(centro)
    m.cilindro(r * 0.24, y0 - 6, y1 + 6, "ferro_fundido", "y", c, 6)


def bomba_agua(m, geo, mat, ctx):  # frente = -y local
    r, h = geo["r"], geo["h"]
    polia(m, r, -h / 2, -h / 2 + 28, "aco_pintado_preto")
    m.cilindro(r * 0.28, -h / 2 + 26, -h / 2 + 46, "aco_zincado")
    m.cilindro(r * 0.72, -h / 2 + 44, h / 2, mat, seg=32, chanfro=9)
    m.tubo(arredondar([(0, h * 0.28, 0), (-r * 0.75, h * 0.28, r * 0.35), (-r, -2, r * 0.5)], 20),
           17, mat, seg=14)


def alternador(m, geo, mat, ctx):  # frente = -y local
    r, h = geo["r"], geo["h"]
    polia(m, r * 0.55, -h / 2, -h / 2 + 24, "aco_zincado")
    m.cilindro(r * 0.16, -h / 2 + 22, -h / 2 + 34, "aco_zincado")
    ini = -h / 2 + 32
    m.cilindro(r, ini, ini + 30, mat, seg=32, chanfro=8)
    m.cilindro(r * 0.88, ini + 30, h / 2 - 30, "ferro_fundido", seg=32)
    m.cilindro(r * 0.96, h / 2 - 30, h / 2, mat, seg=32, chanfro=10)
    for i in range(18):
        t = 2 * math.pi * i / 18
        m.caixa((6, h / 2 - 30 - ini - 30, 5), (r * 0.9 * math.cos(t), (ini + h / 2) / 2, r * 0.9 * math.sin(t)),
                mat, 1, Matrix.Rotation(-t, 3, "Y"))
    bloco = ctx["pecas"]["bloco"]["geo"]
    face = bloco["pos"][2] - bloco["dim"][2] / 2  # face esquerda do bloco
    x, y, z = geo["pos"]
    for dx, dy, esp in ((-30, -r * 0.7, 14), (25, r * 0.75, 7)):  # suporte (embaixo) e braço de fixação (em cima)
        a = local_de(ctx, geo, (x + dx, y + dy, z))
        b = local_de(ctx, geo, (x + dx, y + dy * 0.9, face + 4))
        m.tubo([a, b], esp, "aco_pintado_preto", seg=10)


def volante_motor(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    corpo = r * 0.915
    m.placa(circulo(corpo, 64), [circulo(24, 24), *furos_em_circulo(6, 52, 6),
                                 *furos_em_circulo(4, r * 0.56, 13, math.pi / 4)], -h * 0.22, h * 0.22, mat)
    m.anel(corpo * 0.74, corpo, -h * 0.5, h * 0.5, mat, seg=64)
    m.anel(24, 70, -h * 0.4, h * 0.4, mat, seg=36)
    perfil = [(corpo - 2, -h * 0.3), (r, -h * 0.3), (r, h * 0.1), (corpo - 2, h * 0.1)]
    m.revolver(perfil, "aco_zincado", seg=240,  # cremalheira simplificada (80 dentes)
               raio_fn=lambda i, j, rr: rr - 7 if j in (1, 2) and i % 3 == 2 else rr)


# assoalho: cotas no referencial do carro (mm)
CHAPA_Y, CHAPA_E = 300, 3.0
TUNEL_MEIA, TUNEL_TOPO = 150, 532
CHAPA_X = (-940, 650)  # do assoalho traseiro (pecas_cad/assoalho_tras.py) à parede corta-fogo
SOLEIRA_X = (-990, 650)
TUNEL_X = (-1160, 650)  # do câmbio até a frente do diferencial
SOLEIRA_Z, SOLEIRA_BASE = (650, 720), 230


def assoalho(m, geo, mat, ctx):
    """Chapa dos dois lados, túnel central aberto por baixo (com o furo da alavanca) e soleiras."""
    o = Vector(geo["pos"])

    def bloco(x, y, z, chanfro=1.0):
        dim = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
        centro = V((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2) - o
        m.caixa(dim, centro, mat, chanfro)

    for s in (-1, 1):
        bloco(CHAPA_X, (CHAPA_Y - CHAPA_E, CHAPA_Y), sorted((s * TUNEL_MEIA, s * SOLEIRA_Z[1])))
        bloco(TUNEL_X, (CHAPA_Y - CHAPA_E, TUNEL_TOPO - CHAPA_E), sorted((s * (TUNEL_MEIA - CHAPA_E), s * TUNEL_MEIA)))
        bloco(SOLEIRA_X, (SOLEIRA_BASE, CHAPA_Y - CHAPA_E), sorted((s * SOLEIRA_Z[0], s * SOLEIRA_Z[1])), 8.0)
    alavanca = ctx["pecas"]["alavanca_cambio"]["geo"]["pos"]
    x0, x1 = (x - o.x for x in TUNEL_X)
    contorno = [(x0, -TUNEL_MEIA), (x1, -TUNEL_MEIA), (x1, TUNEL_MEIA), (x0, TUNEL_MEIA)]
    m.placa(contorno, [circulo(34, 24, alavanca[0] - o.x, alavanca[2])],
            TUNEL_TOPO - CHAPA_E - o.y, TUNEL_TOPO - o.y, mat)


# travessa: (z, y do topo, y do fundo) da metade direita; o centro rebaixado dá lugar ao cárter
TRAVESSA_PERFIL = [(185, 214, 180), (300, 360, 240), (550, 360, 240)]


# em planta, as pontas estreitam: é o espaço do pneu, da pinça e do braço de direção esterçados
TRAVESSA_ESTREITA = (375.0, 455.0, 42.0)  # |z| onde começa e onde termina de estreitar, meia largura em x


def travessa(m, geo, mat, ctx):
    _, oy, _ = geo["pos"]
    meia = geo["dim"][0] / 2
    z0, z1, ponta = TRAVESSA_ESTREITA
    fim, topo_fim, fundo_fim = TRAVESSA_PERFIL[-1]
    perfil = [*TRAVESSA_PERFIL[:-1], (z0, topo_fim, fundo_fim), (z1, topo_fim, fundo_fim), (fim, topo_fim, fundo_fim)]
    metade = [(z, t, f, ponta if z >= z1 else meia) for z, t, f in perfil]
    secoes = [(-z, t, f, x) for z, t, f, x in reversed(metade)] + metade
    m.grade([[Vector((-x, f - oy, z)), Vector((x, f - oy, z)), Vector((x, t - oy, z)), Vector((-x, t - oy, z))]
             for z, t, f, x in secoes], mat, tampas=True)


# ---------------------------------------------------------------- direção (paralelogramo, figs. 347 e 349)
# As juntas saem da própria geo: o tirante vai de uma ponta à outra do seu eixo, os braços planos têm
# os pivôs nas extremidades da caixa e os terminais esféricos ficam no plano das barras, sob os braços.

RAIO_PIVO, RAIO_PONTA = 24.0, 20.0  # olhais do Pitman e do braço intermediário


def extremos_cyl(geo):
    """Pontas (-h/2, +h/2) do eixo de um cilindro, no referencial do carro."""
    eixo = rot_app(geo) @ V(0, geo["h"] / 2, 0)
    return Vector(geo["pos"]) - eixo, Vector(geo["pos"]) + eixo


def pivos_braco(geo):
    """(pivô, ponta) dos braços Pitman/intermediário no referencial do carro: o braço aponta para a frente."""
    x, y, z = geo["pos"]
    return V(x - geo["dim"][0] / 2 + RAIO_PIVO, y, z), V(x + geo["dim"][0] / 2 - RAIO_PONTA, y, z)


def chapa_pivos(m, controle, r0, r1, esp, mat):
    """Braço de perfil plano (plano xz local) ao longo de uma bezier, com olhal e furo nos dois pivôs."""
    c = [Vector((p[0], p[1])) for p in controle]

    def bezier(t):
        pts = c
        while len(pts) > 1:
            pts = [a.lerp(b, t) for a, b in zip(pts, pts[1:])]
        return pts[0]

    n = 24
    pts = [bezier(i / n) for i in range(n + 1)]
    esq, dir_ = [], []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        nl = Vector((-t.y, t.x))
        s = i / n
        w = (r0 + (r1 - r0) * s) * (1 - 0.35 * math.sin(math.pi * s))
        esq.append(p + nl * w)
        dir_.append(p - nl * w)

    def arco(centro, de, raio):  # meia volta no sentido horário a partir da direção `de`
        a0 = math.atan2(de.y, de.x)
        return [centro + Vector((math.cos(a0 - math.pi * k / 12), math.sin(a0 - math.pi * k / 12))) * raio
                for k in range(1, 12)]

    contorno = esq + arco(pts[-1], esq[-1] - pts[-1], r1) + dir_[::-1] + arco(pts[0], dir_[0] - pts[0], r0)
    furos = [circulo(r0 * 0.42, 16, *pts[0]), circulo(r1 * 0.42, 16, *pts[-1])]
    m.placa([(p.x, p.y) for p in contorno], furos, -esp / 2, esp / 2, mat)
    for p, r in zip((pts[0], pts[-1]), (r0, r1)):  # ressaltos dos olhais
        m.anel(r * 0.42, r * 0.72, -esp / 2 - 1.5, esp / 2 + 1.5, mat, "y", (p.x, 0, p.y), 20)


def terminal_esferico(m, ctx, geo, junta, topo):
    """Junta esférica centrada em `junta` (carro) com o pino subindo até y=`topo` e a porca."""
    j = Vector(junta)

    def p(y):
        return local_de(ctx, geo, (j.x, y, j.z))

    m.tubo([p(j.y - 15), p(j.y - 9), p(j.y + 9), p(j.y + 13)], 17, "ferro_fundido", seg=16)  # sede
    m.tubo([p(j.y + 13), p(j.y + 16)], 12, "borracha", seg=14)  # guarda-pó
    m.tubo([p(j.y), p(topo + 8)], 6.5, "aco_zincado", seg=10)
    m.tubo([p(topo), p(topo + 6)], 10.5, "aco_zincado", seg=6)


def topo_bracos(ctx):
    g = ctx["pecas"]["braco_pitman"]["geo"]
    return g["pos"][1] + g["dim"][1] / 2


def chapa_longitudinal(m, geo, ctx, mat):
    """Perfil do Pitman e do intermediário, com a curva para fora (um sai espelhado do outro)."""
    p0, p1 = (local_de(ctx, geo, p) for p in pivos_braco(geo))
    fora = math.copysign(22.0, geo["pos"][2])
    chapa_pivos(m, [(p0.x, p0.z), ((p0.x + p1.x) / 2, fora), (p1.x, p1.z)], RAIO_PIVO, RAIO_PONTA,
                geo["dim"][1], mat)
    return p0


def braco_pitman(m, geo, mat, ctx):
    p0 = chapa_longitudinal(m, geo, ctx, mat)
    meia = geo["dim"][1] / 2
    caixa = ctx["pecas"]["caixa_direcao"]["geo"]
    dim, centro = envelope_de(caixa)
    fundo = caixa["pos"][1] + centro.y - dim.y / 2 - geo["pos"][1]
    m.cilindro(15, meia, fundo + 6, "aco_zincado", "y", p0, 20)  # eixo do setor, entra na caixa
    m.cilindro(17, -meia - 14, -meia, "aco_zincado", "y", p0, 6)  # porca


def braco_intermediario(m, geo, mat, ctx):
    p0 = chapa_longitudinal(m, geo, ctx, mat)
    meia = geo["dim"][1] / 2
    m.cilindro(11, meia, meia + 20, "aco_zincado", "y", p0, 16)  # pino do pivô
    m.cilindro(17, -meia - 14, -meia, "aco_zincado", "y", p0, 6)
    # suporte: mancal em pé, braço para dentro e a chapa parafusada na face de fora da longarina
    m.cilindro(22, meia + 4, 83, "aco_pintado_preto", "y", p0, 24)
    y, z = geo["pos"][1], geo["pos"][2]
    face = math.copysign(LONG_FACE_DIANT, z) - z  # face da longarina, em z local
    lado = math.copysign(1.0, z)
    altura = LONGARINA[0][2] + 43 - y
    m.caixa((40, 24, abs(face)), (p0.x - 4, altura, face / 2), "fundo_grafite", 3)
    m.caixa((92, 36, 9), (p0.x - 11, altura, face + lado * 3.5), "fundo_grafite", 2)
    for dx in (-46, 24):
        a, b = sorted((face + lado * 7, face + lado * 15))
        m.cilindro(7, a, b, "aco_zincado", "z", (p0.x + dx, altura, 0), 6)


def barra_central(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    m.cilindro(r, -h / 2, h / 2, mat, seg=20)
    topo = topo_bracos(ctx)
    for junta in extremos_cyl(geo):  # terminais sob o Pitman e o braço intermediário
        terminal_esferico(m, ctx, geo, junta, topo)
    interno = extremos_cyl(ctx["pecas"]["tirante_ext_e"]["geo"])[1]
    for s in (-1, 1):  # olhais dos tirantes externos
        y = local_de(ctx, geo, (interno.x, interno.y, s * interno.z)).y
        m.cilindro(r * 1.5, y - 22, y + 22, mat, "y", seg=20, chanfro=6)


def tirante(m, geo, mat, ctx):
    """y local: -h/2 = junta no braço curvo; +h/2 = junta na barra central."""
    r, h = geo["r"], geo["h"]
    m.cilindro(r, -h / 2 + 12, h / 2 - 12, mat, seg=16)
    m.cilindro(r * 1.45, -h * 0.24, h * 0.24, "aco_pintado_preto", seg=20)  # luva de regulagem
    for y in (-h * 0.2, h * 0.2):  # grampos e parafusos
        m.cilindro(r * 1.85, y - 7, y + 7, "ferro_fundido", seg=20)
        m.cilindro(4.5, -r * 2.4, r * 2.4, "aco_zincado", "x", (0, y, r * 1.7), 6)
    externo, interno = extremos_cyl(geo)
    central = ctx["pecas"]["barra_central"]["geo"]
    terminal_esferico(m, ctx, geo, externo, topo_bracos(ctx))
    terminal_esferico(m, ctx, geo, interno, central["pos"][1] + central["r"] * 1.5)


def braco_curvo(m, geo, mat, ctx):
    """Da ponta de eixo (atrás, por dentro do disco) ao terminal externo do tirante (à frente)."""
    ponta = ctx["pecas"]["ponta_eixo_e"]["geo"]
    junta = extremos_cyl(ctx["pecas"]["tirante_ext_e"]["geo"])[0]
    y = geo["pos"][1]
    z0 = ponta["pos"][2] + 76  # olhal do braço, no ressalto da ponta de eixo
    pts = [(ponta["pos"][0], z0), (1405, z0 - 8), (1465, z0 + 16), (junta.x, junta.z)]
    loc = [local_de(ctx, geo, (x, y, z)) for x, z in pts]
    chapa_pivos(m, [(p.x, p.z) for p in loc], 22, RAIO_PONTA, geo["dim"][1], mat)
    m.cilindro(12, 0, geo["dim"][1] / 2 + 8, "aco_zincado", "y", loc[0], 6)  # porca só em cima: embaixo passa o braço inferior


# ---------------------------------------------------------------- motor: filtro de óleo e bobina

def filtro_oleo(m, geo, mat, ctx):  # +y local = fundo do filtro, para fora e para baixo
    r, h = geo["r"], geo["h"]
    m.cilindro(r * 0.62, -h / 2 - 32, -h / 2 + 2, "ferro_fundido", seg=24)  # adaptador no bloco
    m.cilindro(r, -h / 2, -h / 2 + 10, "aco_pintado_preto", seg=36)
    m.cilindro(r * 0.95, -h / 2 + 9, h / 2 - 8, mat, seg=36, chanfro=3)
    m.cilindro(r * 0.84, h / 2 - 9, h / 2, mat, seg=36, chanfro=5)
    m.cilindro(r * 0.24, h / 2 - 1, h / 2 + 10, "ferro_fundido", seg=6)


def bobina(m, geo, mat, ctx):
    r, h = geo["r"], geo["h"]
    m.cilindro(r, -h / 2, h / 2 - 18, mat, seg=32, chanfro=5)
    m.cilindro(r * 0.72, h / 2 - 19, h / 2, "borracha", seg=28, chanfro=4)  # torre
    m.cilindro(r * 0.26, h / 2 - 1, h / 2 + 18, "borracha", seg=16)  # saída de alta
    for s in (-1, 1):
        m.cilindro(4, h / 2 - 1, h / 2 + 12, "aco_zincado", "y", (s * r * 0.45, 0, 0), 8)
    bloco = ctx["pecas"]["bloco"]["geo"]
    face = bloco["pos"][2] + bloco["dim"][2] / 2 - geo["pos"][2]  # face direita do bloco (z local < 0)
    m.anel(r - 0.5, r + 3.5, -22, -4, "aco_pintado_preto", seg=32)  # braçadeira
    m.caixa((30, 18, -r - face + 6), (0, -13, (face - r) / 2), "aco_pintado_preto", 2)


# ---------------------------------------------------------------- embreagem: pedal, cabo e garfo (fig. 339)

def pontos_pedal(geo):
    """(pivô, presilha do cabo, sapata) no referencial do carro."""
    x, y, z = geo["pos"]
    dx, dy, _ = geo["dim"]
    pivo = V(x + dx / 2 - 18, y + dy / 2 - 18, z)
    return pivo, V(pivo.x, pivo.y - 55, z), V(x - dx / 2 + 15, y - dy / 2 + 35, z)


def ponta_garfo(geo):
    """Furo do cabo na ponta externa (esquerda) do garfo, no referencial do carro."""
    x, y, z = geo["pos"]
    return V(x, y, z - geo["dim"][2] / 2 + 14)


def pedal(m, geo, mat, ctx):
    pivo, presilha, sapata = pontos_pedal(geo)
    caminho = [pivo, presilha, V(pivo.x - 12, pivo.y - 150, pivo.z), V(sapata.x + 18, sapata.y + 45, sapata.z), sapata]
    curva = arredondar([local_de(ctx, geo, p) for p in caminho], 55)
    m.tubo(curva, 0, mat, seg=12, secao=(8, 14))
    cubo = local_de(ctx, geo, pivo)
    meia = geo["dim"][2] / 2
    m.cilindro(17, -meia, meia, mat, "z", (cubo.x, cubo.y, 0), 20)
    m.cilindro(7, -meia - 6, meia + 6, "aco_zincado", "z", (cubo.x, cubo.y, 0), 12)
    c = local_de(ctx, geo, presilha)
    m.cilindro(6, -18, 18, "aco_zincado", "z", (c.x, c.y, 0), 12)
    c = local_de(ctx, geo, sapata)
    giro = Matrix.Rotation(math.radians(-28), 3, "Z")
    m.caixa((20, 62, 78), c, mat, 4, giro)
    m.caixa((8, 66, 78), c + giro @ V(-13, 0, 0), "borracha", 3, giro)


# caminho do cabo entre o pedal e o garfo: atravessa a parede corta-fogo, contorna o servo por dentro
# e chega ao garfo pela frente
CABO_MEIO = [(690, 665, -497), (770, 645, -465), (850, 590, -385), (868, 470, -288), (790, 408, -234)]


def cabo_embreagem(m, geo, mat, ctx):
    ini = pontos_pedal(ctx["pecas"]["pedal_embreagem"]["geo"])[1]
    fim = ponta_garfo(ctx["pecas"]["garfo_embreagem"]["geo"])
    curva = arredondar([local_de(ctx, geo, p) for p in (ini, *CABO_MEIO, fim)], 60)
    m.tubo(curva, 6, mat, seg=10)
    for a, b in ((curva[0], curva[1]), (curva[-1], curva[-2])):  # terminais
        d = (b - a).normalized()
        m.tubo([a - d * 8, a + d * 26], 9, "aco_zincado", seg=12)


def garfo(m, geo, mat, ctx):
    """Chapa no plano yz: duas pontas abraçam o rolamento no eixo, haste até o cabo do lado esquerdo."""
    dx, dy, dz = geo["dim"]
    zi, ze, meia = dz / 2, -dz / 2, dy / 2  # z local: +zi no eixo, ze na ponta externa
    contorno = [(zi, meia), (zi - 120, meia * 0.8), (ze + 30, 17), (ze, 15), (ze, -15), (ze + 30, -17),
                (zi - 120, -meia * 0.8), (zi, -meia), (zi, -meia * 0.76), (zi - 75, -meia * 0.72),
                (zi - 86, 0), (zi - 75, meia * 0.72), (zi, meia * 0.76)]
    furo = ponta_garfo(geo).z - geo["pos"][2]
    # eixo "x": u = y local, v = -z local
    m.placa([(y, -z) for z, y in contorno], [circulo(7, 14, 0, -furo)], -dx / 2, dx / 2, mat, "x")
    m.cilindro(14, -dx / 2 - 3, dx / 2 + 3, "ferro_fundido", "x", (0, 0, zi - 100), 20)  # apoio no pivô


def primitivo(m, geo, mat, ctx):
    t = geo["tipo"]
    if t == "box":
        m.caixa(geo["dim"], (0, 0, 0), mat, min(14.0, min(geo["dim"]) * 0.18))
    elif t == "cyl":
        r, h = geo["r"], geo["h"]
        m.cilindro(r, -h / 2, h / 2, mat, seg=32, chanfro=min(6.0, r * 0.2))
    else:
        r = geo["r"]
        perfil = [(max(r * math.cos(a), 0.0), r * math.sin(a))
                  for a in (-math.pi / 2 + math.pi * j / 16 for j in range(17))]
        m.revolver(perfil, mat, seg=28, fechado=False)


# ---------------------------------------------------------------- malhas externas: manual e CAD paramétrico

def envelope_de(geo):
    """(dimensões, centro) da caixa local da peça: geo.envelope ou, na falta dele, a própria forma."""
    e = geo.get("envelope")
    if e:
        return Vector(e["dim"]), Vector(e.get("centro", (0, 0, 0)))
    if geo["tipo"] == "box":
        return Vector(geo["dim"]), V(0, 0, 0)
    d = 2 * geo["r"]
    return V(d, geo["h"] if geo["tipo"] == "cyl" else d, d), V(0, 0, 0)


def ler_stl(caminho):
    """(vértices, triângulos) de um STL binário, soldando os vértices repetidos."""
    dados = caminho.read_bytes()
    n = struct.unpack_from("<I", dados, 80)[0]
    if len(dados) != 84 + 50 * n:
        raise ValueError(f"{caminho}: não é um STL binário")
    indice, verts, faces = {}, [], []
    for t in range(n):
        f = []
        for k in range(3):
            p = struct.unpack_from("<3f", dados, 84 + 50 * t + 12 * (k + 1))
            chave = tuple(round(c, 3) for c in p)
            if chave not in indice:
                indice[chave] = len(verts)
                verts.append(Vector(p))
            f.append(indice[chave])
        if len(set(f)) == 3:
            faces.append(f)
    return verts, faces


def ajustar_ao_envelope(verts, geo):
    """Se algum lado da bbox diferir mais de TOLERANCIA_ENVELOPE do envelope, escala aquele eixo."""
    dim, centro = envelope_de(geo)
    mn = Vector([min(v[i] for v in verts) for i in range(3)])
    mx = Vector([max(v[i] for v in verts) for i in range(3)])
    fora = [i for i in range(3) if abs(mx[i] - mn[i] - dim[i]) > TOLERANCIA_ENVELOPE * dim[i]]
    for i in fora:
        escala, meio = dim[i] / (mx[i] - mn[i]), (mx[i] + mn[i]) / 2
        print(f"[cad] eixo {'xyz'[i]}: {mx[i] - mn[i]:.1f} mm → {dim[i]:.1f} mm")
        for v in verts:
            v[i] = centro[i] + (v[i] - meio) * escala
    return verts


# chapas de suporte presas às longarinas que vêm fundidas na malha CAD de outra peça: as faces com
# todos os vértices na região (referencial do carro, mm) saem em grafite. As cotas são as de pecas_cad.
FACE_LONG_SOB = -(LONGARINA[2][1] - LONG_MEIA_L)  # z da face de dentro da longarina esquerda, sob o assoalho
CHAPAS_SUPORTE = {
    # aba, haste e parafusos atrás das buchas da barra
    "barra_estab_diant": lambda p: p.x < 1572.5 and abs(abs(p.z) - LONGARINA[0][1]) < 24.5 and p.y > 194,
    # as duas chapas laterais e a do suporte traseiro, com os parafusos
    "suportes_escape": lambda p: p.z < FACE_LONG_SOB + 11.5 if p.x > -1500 else p.y > LONGARINA[-1][2] - 12,
}


def cad(caminho):
    """Gerador que importa a malha paramétrica (pecas_cad), já no referencial local de geo."""
    def gerar(m, geo, mat, ctx):
        verts, faces = ler_stl(caminho)
        # com instâncias o envelope é o do grupo todo: a malha de um elemento não é ajustada
        verts = verts if ctx.get("instancias") else ajustar_ao_envelope(verts, geo)
        chapa = CHAPAS_SUPORTE.get(caminho.stem)
        if not chapa:
            m.add(verts, faces, mat)
            return
        no_carro = [Vector(geo["pos"]) + rot_app(geo) @ v for v in verts]
        de_chapa = [all(chapa(no_carro[i]) for i in f) for f in faces]
        if not any(de_chapa):
            raise ValueError(f"{caminho}: nenhuma face na região da chapa de suporte")
        base = len(m.verts)
        m.add(verts, [], mat)
        m.faces += [([base + i for i in f], "fundo_grafite" if c else mat) for f, c in zip(faces, de_chapa)]
        print(f"[cad] {caminho.stem}: {sum(de_chapa)} faces de suporte em grafite")

    gerar.__name__ = f"pecas_cad/{caminho.name}"
    return gerar


def malha_manual(pid):
    """Malha do objeto <pid> em blender/manual/<pid>.blend (coordenadas locais em m, como no .glb),
    com os materiais do próprio arquivo; None se o arquivo não existe."""
    caminho = MANUAL / f"{pid}.blend"
    if not caminho.is_file():
        return None
    with bpy.data.libraries.load(str(caminho)) as (origem, destino):
        if pid not in origem.objects:
            raise ValueError(f"{caminho}: falta o objeto '{pid}'")
        destino.objects = [pid]
    ob = destino.objects[0]
    me = ob.data
    bpy.data.objects.remove(ob)
    me.name = pid + "_mesh"
    return me


def escolher_gerador(pid, malha=None):
    """Precedência (depois de blender/manual): pecas_cad > gerador procedural > primitivo.
    `malha`: nome do STL quando várias peças compartilham o mesmo (campo "malha" do parts.json)."""
    stl = CAD / f"{malha or pid}.stl"
    if stl.is_file():
        return cad(stl)
    return next((g for padrao, g in GERADORES if re.search(padrao, pid)), primitivo)


# (regex sobre o id, gerador). Sem correspondência → primitivo de geo com bevel.
GERADORES = [
    (r"^mola_", mola),
    (r"^amort_", amortecedor),
    (r"^roda_", roda),
    (r"^cardan$", cardan),
    (r"^bandeja_", bandeja),
    (r"^braco_ctrl_", braco_controle),
    (r"^carcaca_eixo$", carcaca_eixo),
    (r"^tampa_diferencial$", tampa),
    (r"^semi_arvore_", semi_arvore),
    (r"^ventilador$", ventilador),
    (r"^bomba_agua$", bomba_agua),  # corpo + polia
    (r"^alternador$", alternador),  # corpo + polia
    (r"^volante_motor$", volante_motor),
    (r"^assoalho$", assoalho),
    (r"^travessa_diant$", travessa),
    (r"^braco_pitman$", braco_pitman),
    (r"^braco_intermediario$", braco_intermediario),
    (r"^barra_central$", barra_central),
    (r"^tirante_ext_", tirante),
    (r"^braco_curvo_", braco_curvo),
    (r"^filtro_oleo$", filtro_oleo),
    (r"^bobina$", bobina),
    (r"^pedal_embreagem$", pedal),
    (r"^cabo_embreagem$", cabo_embreagem),
    (r"^garfo_embreagem$", garfo),
    *pecas_eletricas.GERADORES,
]


# ---------------------------------------------------------------- cena

# app (x frente, y cima, z direita) → Blender (X frente, Y esquerda, Z cima)
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
ESPELHO = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))  # Y do Blender


def rot_app(geo):
    """geo.rot (graus) com a ordem 'XYZ' do three.js: R = Rx·Ry·Rz."""
    rx, ry, rz = (math.radians(a) for a in geo.get("rot", (0, 0, 0)))
    return Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rz, 3, "Z")


def criar_malha(nome, malha, materiais):
    nomes = sorted({mat for _, mat in malha.faces})
    bm = bmesh.new()
    verts = [bm.verts.new((C @ v) / 1000.0) for v in malha.verts]
    for idx, mat in malha.faces:
        f = bm.faces.new([verts[i] for i in idx])
        f.material_index = nomes.index(mat)
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    tile = TILE_MM / 1000.0
    for f in bm.faces:  # projeção cúbica em escala real
        n = f.normal
        eixo = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != eixo]
        for laco in f.loops:
            laco[uv].uv = (laco.vert.co[a] / tile, laco.vert.co[b] / tile)
    me = bpy.data.meshes.new(nome + "_mesh")
    bm.to_mesh(me)
    bm.free()
    for n in nomes:
        if n not in materiais:
            materiais[n] = criar_material(n)
        me.materials.append(materiais[n])
    me.set_sharp_from_angle(angle=math.radians(38))
    return me


def criar_objeto(pid, me, pos_b, rot_b):
    ob = bpy.data.objects.new(pid, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = pos_b
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = rot_b.to_quaternion()
    assert ob.name == pid, f"nome de objeto alterado pelo Blender: {pid} -> {ob.name}"
    return ob


def espelhar_malha(me, nome):
    novo = me.copy()
    novo.name = nome + "_mesh"
    bm = bmesh.new()
    bm.from_mesh(novo)
    for v in bm.verts:
        v.co.y = -v.co.y
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(novo)
    bm.free()
    return novo


def main():
    bruto = PARTS.read_bytes()
    dados = json.loads(bruto.decode("utf-8-sig"))
    bpy.ops.wm.read_factory_settings(use_empty=True)

    lista = [(s["id"], p) for s in dados["sistemas"] for p in s["pecas"]]
    ctx = {"pecas": {p["id"]: p for _, p in lista}}
    materiais = {}
    total = 0
    etapas = {PRINCIPAL: [], DETALHE: []}
    for sistema, p in lista:
        pid, geo = p["id"], p["geo"]
        if p.get("forma") and not p.get("glb"):  # peça procedural (lotes 18 a 20): o app a monta, não há malha
            continue
        if p.get("glb") and p["glb"].split("#")[0] not in (PRINCIPAL, DETALHE):
            print(f"[pular] {pid}: usa modelo externo {p['glb']}")
            continue
        base = re.sub(r"_[ed]$", "", pid)
        mat = MATERIAL_PECA.get(pid) or MATERIAL_PECA.get(p.get("malha", base)) or MATERIAL_SISTEMA[sistema]
        instancias = p.get("instancias")
        me = malha_manual(pid)
        filhos = {}
        if me:
            origem = f"manual/{pid}.blend"
        else:
            gerador = escolher_gerador(pid, p.get("malha"))
            malha = Malha()
            gerador(malha, geo, mat, {**ctx, "instancias": instancias, "id": pid, "arredondar": arredondar})
            me = criar_malha(pid, malha, materiais)
            filhos = {n: criar_malha(n, f, materiais) for n, f in malha.filhos.items()}
            origem = gerador.__name__
        pos_b = (C @ Vector(geo["pos"])) / 1000.0
        rot_b = C @ rot_app(geo) @ C.transposed()
        if instancias:  # um vazio com um objeto por cópia, todos com a mesma malha: o app anima cada um
            pai = criar_objeto(pid, None, pos_b, rot_b)
            for k, inst in enumerate(instancias):
                filho = criar_objeto(f"{pid}__{k}", me, (C @ Vector(inst["pos"])) / 1000.0, Matrix.Identity(3))
                filho.parent = pai
        else:
            pai = criar_objeto(pid, me, pos_b, rot_b)
            for nome, malha_filho in filhos.items():
                criar_objeto(nome, malha_filho, Vector((0, 0, 0)), Matrix.Identity(3)).parent = pai
        feitos = [pid]
        if p.get("espelhar") is not False and pid.endswith("_e"):
            outro = pid[:-2] + "_d"
            criar_objeto(outro, espelhar_malha(me, outro), ESPELHO @ pos_b, ESPELHO @ rot_b @ ESPELHO)
            feitos.append(outro)
        total += len(feitos)
        print(f"[peça] {', '.join(feitos)}: {origem}, {len(me.polygons)} faces")
        arquivo = DETALHE if PECAS_DETALHE.match(pid) else PRINCIPAL
        p["glb"] = f"{arquivo}#{pid}"
        p["glb_transform"] = "node"
        for nome in feitos:
            ob = bpy.data.objects[nome]
            for o in (ob, *ob.children):
                etapas[arquivo].append(o)

    BRUTOS.mkdir(parents=True, exist_ok=True)
    for arquivo, objetos in etapas.items():
        saida = BRUTOS / arquivo
        bpy.ops.object.select_all(action="DESELECT")
        for o in objetos:
            o.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(saida),
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_image_format="JPEG",
            export_image_quality=80,
            export_jpeg_quality=80,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
        )
        cab = saida.read_bytes()
        gltf = json.loads(cab[20:20 + int.from_bytes(cab[12:16], "little")])
        if "KHR_draco_mesh_compression" not in gltf.get("extensionsUsed", []):
            sys.exit(f"ERRO: {arquivo} saiu sem compressão Draco")
        print(f"[bruto] {saida} ({saida.stat().st_size / 1e6:.1f} MB)")

    if os.environ.get("NAO_GRAVAR_PARTS"):  # o parts.json já traz o campo "glb" (tools/lote20.py): não reescreve o arquivo
        print(f"[ok] {total} objetos; parts.json intacto; agora: npm run otimizar-glb")
        return
    texto = json.dumps(dados, ensure_ascii=False, indent=1)
    if bruto.endswith(b"\n"):
        texto += "\n"
    if b"\r\n" in bruto:
        texto = texto.replace("\n", "\r\n")
    PARTS.write_bytes(texto.encode("utf-8"))
    print(f"[ok] {total} objetos; agora: npm run otimizar-glb")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
