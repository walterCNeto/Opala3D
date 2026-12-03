"""Renderiza 3 vistas de cada malha paramétrica em blender/_check/cad/<id>_<vista>.png,
para comparar com a figura do manual.

Uso:  blender -b -P blender/render_cad.py            (depois de python pecas_cad/gerar_todas.py)
      blender -b -P blender/render_cad.py -- cambio  (só as peças citadas)
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_pecas import C, CAD, PARTS, RAIZ, Malha, ajustar_ao_envelope, ler_stl, rot_app  # noqa: E402

SAIDA = RAIZ / "blender" / "_check" / "cad"
LARGURA, ALTURA = 1100, 800

# direção da peça até a câmera, no referencial do carro (x frente, y cima, z direita);
# a "figura" imita o ponto de vista do desenho do manual
VISTAS = {
    "bloco": {"figura": (0.65, 0.5, 1), "esquerdo": (0.2, 0.25, -1), "baixo": (0.35, -1, 0.6)},
    "cabecote": {"figura": (-0.5, 0.75, 0.9), "esquerdo": (0.25, 0.3, -1), "baixo": (0.25, -1, 0.5)},
    "carter": {"figura": (0.5, 0.75, 0.8), "lado": (0, 0, 1), "baixo": (-0.5, -0.8, 0.7)},
    "coletor_admissao": {"figura": (0.35, 0.6, -1), "cabecote": (0.2, 0.2, 1), "topo": (0, 1, 0)},
    "coletor_escape": {"figura": (0.35, 0.6, -1), "cabecote": (0.2, 0.2, 1), "lado": (0, 0, -1)},
    "correia": {"frente": (1, 0, 0), "figura": (1, 0.25, 0.7), "lado": (0, 0, 1)},
    "polia_virabrequim": {"figura": (1, 0.3, 0.7), "frente": (1, 0, 0), "lado": (0, 0, 1)},
    "tampa_valvulas": {"figura": (0.6, 0.65, 1), "lado": (0, 0, 1), "topo": (0, 1, 0)},
    "alternador": {"figura": (0.6, 0.45, -1), "lado": (0, 0, -1), "traseira": (-1, 0.25, -0.45)},
    "bomba_agua": {"figura": (1, 0.45, 0.65), "frente": (1, 0, 0), "lado": (0, 0, 1)},
    "caixa_direcao": {"figura": (0.85, 0.5, -0.75), "lado": (0, 0, -1), "frente": (1, 0.0, 0)},
    "motor_partida": {"figura": (-0.7, 0.45, 1), "lado": (0, 0, -1), "acionamento": (-1, 0.35, -0.55)},
    "pinca_e": {"figura": (0.35, 0.3, 1), "lado": (0, 0, 1), "radial": (-0.77, 0.63, 0.12)},
    "carcaca_eixo": {"figura": (-1, 0.55, 0.65), "traseira": (-1, 0, 0), "topo": (0, 1, 0)},
    "cambio": {"figura": (0.45, 0.45, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "carburador": {"figura": (0.6, 0.55, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "distribuidor": {"figura": (0.35, 0.45, 1), "lado": (0, 0, 1), "topo": (0, 1, 0)},
    "cabos_vela": {"figura": (0.35, 0.55, 1), "lado": (0, 0, 1), "topo": (0, 1, 0)},
    "radiador": {"figura": (-0.8, 0.35, 0.6), "traseira": (-1, 0, 0), "lado": (0, 0, 1)},
    "mangueiras": {"figura": (0.5, 0.45, 1), "frente": (1, 0, 0), "topo": (0, 1, 0)},
    "cilindro_mestre": {"figura": (0.55, 0.5, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "servo_freio": {"figura": (0.8, 0.4, -0.7), "lado": (0, 0, -1), "painel": (-1, 0.25, -0.4)},
    "bandeja_inf_e": {"figura": (0.6, 0.8, -0.7), "topo": (0, 1, 0), "baixo": (0.3, -1, -0.4)},
    "bandeja_sup_e": {"figura": (0.6, 0.75, -0.6), "topo": (0, 1, 0), "baixo": (0.3, -1, 0.4)},
    "ponta_eixo_e": {"figura": (0.7, 0.3, -0.75), "lado": (1, 0, 0), "traseira": (-0.7, 0.3, 0.75)},
    "braco_ctrl_inf_e": {"figura": (0.35, 0.6, -1), "lado": (0, 0, -1), "baixo": (0.3, -1, -0.5)},
    "braco_ctrl_sup_e": {"figura": (0.35, 0.5, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "barra_lateral": {"figura": (0.8, 0.5, -0.45), "frente": (1, 0, 0), "topo": (0, 1, 0)},
    "tanque": {"figura": (0.6, 0.7, -1), "lado": (1, 0, 0), "topo": (0, 1, 0)},
    "bateria": {"figura": (-0.6, 0.7, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "cabo_bateria": {"figura": (-0.3, 0.7, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "cabo_terra": {"figura": (-0.3, 0.7, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)},
    "barra_estab_diant": {"figura": (-0.7, 0.8, 0.7), "frente": (1, 0, 0), "topo": (0, 1, 0)},
    "tubo_escape_diant": {"figura": (0.5, 0.5, 1), "lado": (0, 0, 1), "topo": (0, 1, 0)},
    "silenciador": {"figura": (0.7, 0.5, 1), "lado": (0, 0, 1), "frente": (1, 0.15, 0)},
    "tubo_escape_tras": {"figura": (-0.5, 0.5, 1), "lado": (0, 0, 1), "topo": (0, 1, 0)},
    "ponteira": {"figura": (-0.7, 0.45, 1), "lado": (0, 0, 1), "topo": (0, 1, 0)},
    "suportes_escape": {"figura": (0.5, 0.4, 1), "lado": (0, 0, 1), "frente": (1, 0, 0)},
}
PADRAO = {"figura": (1, 0.6, -1), "lado": (0, 0, -1), "topo": (0, 1, 0)}


def cena():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.render.resolution_x, s.render.resolution_y = LARGURA, ALTURA
    s.world = bpy.data.worlds.new("fundo")
    s.view_settings.view_transform = "Standard"
    d = s.display.shading
    d.light, d.color_type = "STUDIO", "SINGLE"
    d.single_color = (0.62, 0.64, 0.67)
    d.background_type, d.background_color = "VIEWPORT", (1.0, 1.0, 1.0)
    d.show_cavity, d.cavity_type = True, "BOTH"
    d.curvature_ridge_factor, d.curvature_valley_factor = 1.0, 1.4
    d.show_object_outline = True
    return s


def main():
    pecas = {p["id"]: p for s in json.loads(PARTS.read_text(encoding="utf-8-sig"))["sistemas"] for p in s["pecas"]}
    pedidas = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    arquivos = [a for a in sorted(CAD.glob("*.stl")) if not pedidas or a.stem in pedidas]
    if not arquivos:
        sys.exit(f"ERRO: nada para renderizar em {CAD}")
    SAIDA.mkdir(parents=True, exist_ok=True)
    for arquivo in arquivos:
        pid, geo = arquivo.stem, pecas[arquivo.stem]["geo"]
        s = cena()
        m = Malha()
        verts, faces = ler_stl(arquivo)
        m.add(ajustar_ao_envelope(verts, geo), faces, "x")
        rot = rot_app(geo)
        pts = [(C @ (rot @ v)) / 1000.0 for v in m.verts]  # orientada como no carro
        me = bpy.data.meshes.new(pid)
        me.from_pydata(pts, [], [f for f, _ in m.faces])
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(38))
        s.collection.objects.link(bpy.data.objects.new(pid, me))
        cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        cam.data.type = "ORTHO"
        s.collection.objects.link(cam)
        s.camera = cam
        meio = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
        for nome, direcao in VISTAS.get(pid, PADRAO).items():
            d = (C @ Vector(direcao)).normalized()
            q = d.to_track_quat("Z", "Y")
            if nome == "topo":  # frente do carro para a esquerda, como nas figuras
                q = Quaternion((0, 0, 1), math.pi)
            cam.rotation_mode = "QUATERNION"
            cam.rotation_quaternion = q
            cam.location = meio + d * 10
            inv = q.to_matrix().transposed()
            vista = [inv @ (p - meio) for p in pts]
            larg = 2 * max(abs(v.x) for v in vista)
            alt = 2 * max(abs(v.y) for v in vista)
            cam.data.ortho_scale = 1.08 * max(larg, alt * LARGURA / ALTURA)
            s.render.filepath = str(SAIDA / f"{pid}_{nome}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[vista] {s.render.filepath}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc()
        sys.exit(1)
