"""Lote 23: motor por dentro — lubrificação, juntas e retentores, cabeçote completo e ventilação do cárter (250, 1989).

Uso:  python tools/lote23.py              formas (entram em data/mecanica20.json) e peças no sistema "motor"
      node tools/lote20_exportar.mjs      mede as formas e escreve blender/_check/mecanica20_ext.glb
      python tools/lote23.py              de novo, com os limites

As posições saem das peças que já existem (válvulas, molas, balancins, bloco, cárter) e são estimadas. O número GM só é
ligado quando o catálogo dá um só para o carro. O lote 20 preserva as formas deste gerador (IDS_DE_OUTROS_LOTES).
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import _dados as D  # noqa: E402
import lote18 as L  # noqa: E402

R = L.R
FORMAS = R / "data" / "mecanica20.json"
MOTOR = json.loads((R / "data" / "parts.json").read_text(encoding="utf-8-sig"))["veiculo"]["motor"]

CAB, BOMBA, CARTER = "Cabeçote do motor", "Bomba - filtro e vareta de óleo do motor", "Carter de óleo do motor"
VENT, COLETOR, BLOCO = "Ventilação do carter do óleo do motor", "Coletor de admissão e escape", "Bloco do motor e árvore comando das válvulas"

Y_VIRA = 403.4  # eixo do virabrequim
Y_JUNTA_CAB, Y_JUNTA_TAMPA, Y_JUNTA_CARTER = 639.4, 729.4, 373.4
Y_PIVO, Z_PIVO = 750.0, MOTOR["balancim_pivo_z_mm"]
Y_MOLA, H_MOLA = MOTOR["mola_base_y_mm"], MOTOR["mola_altura_mm"]
LEVANTE = MOTOR["levante_valvula_mm"]
R_HASTE = 4.4
# x de cada válvula (relativo a 1150) e o cilindro/tipo: os mesmos das instâncias de molas_valvulas
VALVULAS = [(303.4, 1, "esc"), (255.4, 1, "adm"), (191.64, 2, "adm"), (143.64, 2, "esc"), (79.88, 3, "esc"), (31.88, 3, "adm"),
            (-31.88, 4, "adm"), (-79.88, 4, "esc"), (-143.64, 5, "esc"), (-191.64, 5, "adm"), (-255.4, 6, "adm"), (-303.4, 6, "esc")]
VALVULAS = [(round(1150 + x, 2), c, t) for x, c, t in VALVULAS]
X_CIL = [round((VALVULAS[2 * i][0] + VALVULAS[2 * i + 1][0]) / 2, 2) for i in range(6)]


def cil(a, b, r, m, ri=None, r2=None, seg=16, g=None):
    p = {"p": "cil", "a": [round(v, 2) for v in a], "b": [round(v, 2) for v in b], "r": r, "seg": seg, "m": m}
    if ri:
        p["ri"] = ri
    if r2:
        p["r2"] = r2
    if g:
        p["g"] = g
    return p


def caixa(c, d, m, g=None):
    p = {"p": "caixa", "c": [round(v, 2) for v in c], "d": [round(v, 2) for v in d], "m": m}
    if g:
        p["g"] = g
    return p


def tubo(pontos, r, m, seg=10):
    """Tubo por pontos: cilindros encadeados com uma esfera em cada cotovelo."""
    s = [cil(a, b, r, m, seg=seg) for a, b in zip(pontos, pontos[1:])]
    return s + [{"p": "esfera", "c": list(p), "r": r, "m": m} for p in pontos[1:-1]]


def moldura(x0, x1, z0, z1, y, larg, esp, m):
    """Quadro retangular chato (junta) no plano horizontal."""
    xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
    return [caixa([xm, y, z0 + larg / 2], [x1 - x0, esp, larg], m), caixa([xm, y, z1 - larg / 2], [x1 - x0, esp, larg], m),
            caixa([x0 + larg / 2, y, zm], [larg, esp, z1 - z0 - 2 * larg], m), caixa([x1 - larg / 2, y, zm], [larg, esp, z1 - z0 - 2 * larg], m)]


PECAS = []


def peca(pid, nome, secao, prims, funcao, *, pn=None, item=None, anim=None, pontos=None, hospedeiro=None):
    PECAS.append({"id": pid, "nome": nome, "secao": secao, "prims": prims, "funcao": funcao, "pn": pn, "item": item,
                  "anim": anim or {}, "pontos": pontos or [], "hospedeiro": hospedeiro})


def por_valvula(fn):
    """Primitivas de um jogo de 12, cada uma no grupo da sua válvula."""
    return [p for x, c, t in VALVULAS for p in fn(x, f"valv_{c}_{t}")]


def anim_valvulas():
    return {f"valv_{c}_{t}": {"transf": [{"fonte": f"valv_{c}_{t}", "desl": {"de": [0, 0, 0], "ate": [0, -LEVANTE, 0]}}]}
            for _, c, t in VALVULAS}


# ------------------------------------------------------------------ lubrificação
XB, YB, ZB = 1050.0, 322.0, 66.0  # bomba de engrenagens, sob o eixo do distribuidor
RE = 13.0  # raio das engrenagens


def engrenagem(cx, cz, grupo, fase):
    n = 9
    pts = []
    for k in range(n * 4):
        a = fase + 2 * math.pi * k / (n * 4)
        r = RE + (2.6 if k % 4 in (1, 2) else -1.0)
        pts.append([round(cx + r * math.cos(a), 2), round(cz + r * math.sin(a), 2)])
    # extrusão no plano xz (altura em y)
    return [{"p": "ext", "plano": "xz", "poly": [[p[0] - cx, p[1] - cz] for p in pts], "c": [cx, YB, cz], "h": 16, "m": "metal", "g": grupo},
            cil([cx, YB - 14, cz], [cx, YB + 14, cz], 4.5, "ferro", g=grupo), caixa([cx + 6, YB + 9, cz], [6, 2, 3], "latao", g=grupo)]


Z_E1, Z_E2 = ZB - 14.5, ZB + 14.5
giro = lambda cz, s: {"transf": [{"fonte": "bomba_oleo", "rot": {"c": [XB, YB, cz], "eixo": [0, 1, 0], "de": 0, "ate": 360 * s}}]}
parede = [cil([XB, YB - 9, Z_E1], [XB, YB + 9, Z_E1], 21, "ferro", ri=17), cil([XB, YB - 9, Z_E2], [XB, YB + 9, Z_E2], 21, "ferro", ri=17),
          caixa([XB, YB - 12, ZB], [44, 6, 62], "ferro"), cil([XB, YB + 9, Z_E1], [XB, YB + 30, Z_E1], 8, "ferro", ri=5.5)]
peca("bomba_oleo", "Bomba de óleo (engrenagens)", BOMBA, parede + engrenagem(XB, Z_E1, "engr_a", 0) + engrenagem(XB, Z_E2, "engr_b", math.pi / 9),
     "Duas engrenagens dentro da carcaça levam o óleo do pescador até o filtro, pelo lado de fora dos dentes. Gira na metade da rotação do virabrequim, pelo eixo do distribuidor.",
     pn=r"BOMBA de .leo s/tubo", hospedeiro="carter", anim={"engr_a": giro(Z_E1, 1), "engr_b": giro(Z_E2, -1)},
     pontos=[{"pos": [XB + dx, YB - 15, ZB], "normal": [0, -1, 0], "tipo": "parafuso_sextavado", "rosca": "5/16", "comprimento": 25.4, "pns_re": r"PARAFUSO da bomba de .leo no bloco"} for dx in (-17, 17)])

XS, YS, ZS = 1150.0, 250.0, 40.0
peca("pescador_oleo", "Pescador de óleo com tela", BOMBA,
     tubo([[XB + 18, YB - 6, ZB], [XB + 62, YB - 8, ZB - 8], [XS, YS + 16, ZS]], 7.5, "metal")
     + [cil([XS, YS + 8, ZS], [XS, YS + 16, ZS], 14, "metal", r2=9), cil([XS, YS, ZS], [XS, YS + 8, ZS], 30, "ferro", ri=26),
        *[caixa([XS + k, YS + 1, ZS], [1.6, 1.2, 2 * math.sqrt(26 ** 2 - k ** 2)], "metal") for k in range(-21, 22, 7)],
        *[caixa([XS, YS + 2.2, ZS + k], [2 * math.sqrt(26 ** 2 - k ** 2), 1.2, 1.6], "metal") for k in range(-21, 22, 7)]],
     "Fica no fundo do cárter e só deixa passar óleo sem partículas grandes para a bomba.", pn=r"TUBO de suc..o da bomba", item=9, hospedeiro="carter")

peca("valvula_alivio_oleo", "Válvula reguladora da pressão de óleo", BOMBA,
     [cil([XB - 24, YB, Z_E2], [XB - 34, YB, Z_E2], 5.5, "metal")]
     + [cil([XB - 36 - 4 * k, YB, Z_E2], [XB - 37.6 - 4 * k, YB, Z_E2], 5.5, "ferro", ri=3.5) for k in range(5)]
     + [cil([XB - 55, YB, Z_E2], [XB - 61, YB, Z_E2], 8, "latao", seg=6)],
     "Um pistão com mola abre um desvio quando a pressão passa do limite, devolvendo o excesso ao cárter.",
     pn=r"V.LVULA regulagem da press.o")

XF, YF, ZF = 1010.0, 440.0, 193.3  # centro do filtro, deitado 120° em x
EIXO_F = [0.0, -0.5, 0.866]
base_f = [XF - 0, YF - EIXO_F[1] * 58, ZF - EIXO_F[2] * 58]
peca("conexao_filtro_oleo", "Base e conexão do filtro de óleo", BOMBA,
     [cil([base_f[0], base_f[1] + 4, base_f[2] - 7], base_f, 30, "ferro", ri=11),
      cil(base_f, [base_f[0], base_f[1] - 9, base_f[2] + 15.6], 9, "metal", ri=6)],
     "Rosqueada no bloco, é onde o filtro atarraxa: o óleo entra pelos furos de fora e volta limpo pelo centro.",
     pn=r"CONEX.O do filtro de .leo")

vareta_pts = [[1233, 388, 128], [1240, 400, 160], [1240, 520, 186], [1240, 690, 196], [1240, 752, 204]]
peca("tubo_vareta_oleo", "Tubo da vareta de óleo", BOMBA, [cil(a, b, 5.5, "ferro", ri=3.4, seg=10) for a, b in zip(vareta_pts, vareta_pts[1:])],
     "Guia a vareta do lado do motor até o óleo dentro do cárter.", pn=r"TUBO da vareta")
peca("vareta_oleo", "Vareta de nível do óleo", BOMBA,
     tubo([[1227, 300, 84], [1230, 345, 94], [1232, 380, 104]] + vareta_pts + [[1240, 772, 209]], 2.2, "metal", seg=6)
     + [{"p": "rev", "a": [1240, 783, 212], "eixo": [1, 0, 0], "perfil": [[9, -2], [14, -2], [14, 2], [9, 2], [9, -2]], "seg": 16, "m": "latao"}],
     "Mostra o nível do óleo entre as marcas de mínimo e máximo, com o motor parado e frio.", pn=r"VARETA de n.vel", hospedeiro="tubo_vareta_oleo")

XG, ZG = [787 + 6, 1500], 96.0
galerias = [cil([800, 470, ZG], [1495, 470, ZG], 5, "latao", seg=8)]
galerias += tubo([[XB, YB + 4, ZB + 20], [XB, 380, 118], [base_f[0], base_f[1], base_f[2] - 9], [1010, 470, ZG]], 4.5, "latao", seg=8)
for i in range(7):  # um duto por mancal principal
    x = round(1486 - i * (1486 - 814) / 6, 1)
    galerias += tubo([[x, 470, ZG], [x, 448, 60], [x, 437, 34]], 3, "latao", seg=6)
galerias += tubo([[1480, 470, ZG], [1480, 498, 78]], 3, "latao", seg=6)  # comando (ponta dianteira)
galerias += tubo([[830, 470, ZG], [830, 560, 92], [830, 634, 70]], 3, "latao", seg=6)  # sobe ao cabeçote
peca("galerias_oleo", "Galerias de óleo do bloco", BLOCO, galerias,
     "Canais furados no ferro: do filtro o óleo segue pela galeria principal aos sete mancais, ao comando, aos tuchos e sobe aos balancins.", hospedeiro="bloco")

# ------------------------------------------------------------------ vedação
junta_cab = moldura(805, 1495, -105, 90, Y_JUNTA_CAB, 9, 1.4, "latao")
for x in X_CIL:
    junta_cab.append(cil([x, Y_JUNTA_CAB - 0.7, 0], [x, Y_JUNTA_CAB + 0.7, 0], 55, "latao", ri=49.6, seg=32))
peca("junta_cabecote", "Junta do cabeçote", CAB, junta_cab,
     "Sela a compressão de cada cilindro e separa as passagens de água e óleo entre o bloco e o cabeçote. Queimada, mistura água com óleo ou perde compressão.",
     pn=r"^JUNTA do cabe.ote", item=2)
peca("junta_tampa_valvulas", "Junta da tampa de válvulas", CAB, moldura(820, 1481, -99, 99, Y_JUNTA_TAMPA, 9, 3, "borracha"),
     "Veda o óleo que os balancins espalham. Ressecada, é o vazamento mais comum no topo do 250.", pn=r"JUNTA da tampa de v.lvulas", item=4)
peca("junta_carter", "Junta do cárter", CARTER, [caixa([1147, Y_JUNTA_CARTER, s * 116.5], [670, 3, 11], "borracha") for s in (-1, 1)]
     + [caixa([x, Y_JUNTA_CARTER, s * 93], [11, 3, 36], "borracha") for x in (817.5, 1476.5) for s in (-1, 1)],
     "Fica entre o cárter e o bloco, presa pelos parafusos em toda a volta.", pn=r"JUNTA do c.rter", item=2, hospedeiro="carter")
portas = []
for x, y, r in [(1352, 668, 20), (1248, 668, 20), (1150, 668, 20), (1052, 668, 20), (948, 668, 20)]:
    portas.append(cil([x, y, -126], [x, y, -127.6], r + 7, "latao", ri=r, seg=20))
portas.append(caixa([1150, 668, -126.8], [356, 6, 1.6], "latao"))
peca("junta_coletores", "Junta dos coletores", COLETOR, portas,
     "Uma só junta entre o cabeçote e os coletores de admissão e escape. Vazando, entra ar falso e a marcha lenta oscila.",
     pn=r"JUNTA do coletor admiss.o e escape", item=12)
peca("retentor_dianteiro", "Retentor dianteiro do virabrequim", BLOCO,
     [cil([1508, Y_VIRA, 0], [1514, Y_VIRA, 0], 42, "ferro", ri=36, seg=32), cil([1508, Y_VIRA, 0], [1514, Y_VIRA, 0], 36, "borracha", ri=30, seg=32)],
     "Anel de lábio na tampa da distribuição: deixa o virabrequim sair para a polia sem o óleo acompanhar.", pn=r"RETENTOR.*(dianteir|tampa)")
peca("retentor_traseiro", "Retentor traseiro do virabrequim", BLOCO,
     [cil([782, Y_VIRA, 0], [791, Y_VIRA, 0], 62, "ferro", ri=55, seg=32), cil([782, Y_VIRA, 0], [791, Y_VIRA, 0], 55, "borracha", ri=47, seg=32)],
     "Veda a saída do virabrequim no lado do volante. Se vaza, o óleo chega à embreagem.", pn=r"RETENTOR.*(traseir|virabrequim|manivelas)")

# ------------------------------------------------------------------ cabeçote
Y_PRATO = Y_MOLA + H_MOLA
peca("guias_valvulas", "Guias de válvula (jogo de 12)", CAB,
     por_valvula(lambda x, g: [cil([x, 662, 0], [x, Y_MOLA, 0], 7.5, "latao", ri=R_HASTE, seg=12)]),
     "Buchas prensadas no cabeçote que mantêm cada válvula alinhada com a sede.", pn=r"^GUIA.*v.lvula")
peca("pratos_mola_valvula", "Pratos das molas (jogo de 12)", CAB,
     por_valvula(lambda x, g: [cil([x, Y_PRATO, 0], [x, Y_PRATO + 3.2, 0], 15.5, "metal", ri=7, seg=18, g=g)]),
     "Cada prato segura o topo da mola e desce junto com a válvula.", pn=r"PRATO da mola", item=17, anim=anim_valvulas())
peca("travas_valvula", "Travas das válvulas (jogo de 12)", CAB,
     por_valvula(lambda x, g: [cil([x, Y_PRATO + 0.4, 0], [x, Y_PRATO + 6.4, 0], 5.4, "ferro", ri=R_HASTE, r2=7, seg=12, g=g)]),
     "Duas meias-luas cônicas encaixadas num rebaixo da haste; a força da mola as aperta contra o prato.", pn=r"(TRAVA|CHAVETA) d[ao] (haste d[ae] )?v.lvula", anim=anim_valvulas())
peca("prisioneiros_balancim", "Prisioneiros dos balancins (jogo de 12)", CAB,
     [cil([x, 722, Z_PIVO], [x, 769, Z_PIVO], 4.5, "ferro", seg=10) for x, _, _ in VALVULAS],
     "Prendem os balancins ao cabeçote; são o eixo em torno do qual cada um oscila.", pn=r"PRISIONEIRO.*balancim")
peca("porcas_balancim", "Porcas e esferas dos balancins (jogo de 12)", CAB,
     [p for x, _, _ in VALVULAS for p in ({"p": "esfera", "c": [x, Y_PIVO + 8, Z_PIVO], "r": 7.5, "esc": [1, 0.5, 1], "m": "metal"},
                                          cil([x, Y_PIVO + 11, Z_PIVO], [x, Y_PIVO + 18, Z_PIVO], 8.5, "ferro", ri=4.5, seg=6))],
     "A altura da porca regula a folga de cada válvula; a esfera sob ela é o apoio do balancim.", pn=r"PORCA.*balancim")

# ------------------------------------------------------------------ ventilação do cárter
XP, ZP = 960.0, 45.0
peca("valvula_pcv", "Válvula de ventilação do cárter (PCV)", VENT,
     [cil([XP, 789, ZP], [XP, 801, ZP], 11, "borracha"), cil([XP, 801, ZP], [XP, 822, ZP], 9, "metal"), cil([XP, 822, ZP], [XP, 830, ZP], 5, "metal")],
     "Deixa o vácuo do coletor puxar os vapores do cárter, em quantidade pequena na marcha lenta, para queimá-los.", pn=r"V.LVULA do sistema de ventila..o", item=3)
peca("mangueira_pcv", "Mangueira de ventilação do cárter", VENT,
     tubo([[XP, 830, ZP], [XP, 834, 30], [XP, 826, -20], [XP - 6, 815, -80], [1000, 772, -150], [1040, 704, -190]], 7, "borracha"),
     "Leva os vapores da válvula PCV ao coletor de admissão.", pn=r"MANGUEIRA de ventila..o do c.rter do cole", item=4)


# ------------------------------------------------------------------ gravação
def numero(secao, padrao, item):
    r = L.pn_unico(secao, padrao, item=item)
    ref = (r and r[1]) or L.item_ref(secao, padrao, item)
    return (r and r[0]), ref


def main():
    dados = json.loads(FORMAS.read_text(encoding="utf-8"))
    limites = dados["limites"]
    novas, com_pn = [], 0
    for p in PECAS:
        forma = {"prims": p["prims"]}
        if p["anim"]:
            forma["anim"] = p["anim"]
        dados["formas"][p["id"]] = forma
        lim = limites.get(p["id"])
        dim = [round(b - a, 3) for a, b in zip(lim["min"], lim["max"])] if lim else [10.0, 10.0, 10.0]
        pos = [round((a + b) / 2, 3) for a, b in zip(lim["min"], lim["max"])] if lim else [1150.0, 500.0, 0.0]
        pn, ref = numero(p["secao"], p["pn"], p["item"]) if p["pn"] else (None, None)
        d = {"id": p["id"], "nome": p["nome"]}
        if pn:
            d["pn_gm"] = [pn]
            com_pn += 1
        if ref:
            d["itens_gm"] = [ref]
        if p["pontos"]:
            pontos = []
            for q in p["pontos"]:
                q = dict(q)
                par, _ = numero(p["secao"], q.pop("pns_re"), None)
                q["pos"] = [round(c - o, 1) for c, o in zip(q["pos"], pos)]
                if par:
                    q["pns"] = [par]
                q["estimado"] = True
                pontos.append(q)
            d["pontos_fixacao"] = pontos
        d["funcao"] = p["funcao"]
        if p["hospedeiro"]:
            d["hospedeiro"] = p["hospedeiro"]
        d["geo"] = {"tipo": "box", "dim": dim, "pos": pos}
        d["espelhar"] = False
        d["forma"] = p["id"]
        d["estimado"] = True
        d["secao_gm"] = p["secao"]
        novas.append(d)
    parts = D.ler_parts()
    D.trocar_pecas(parts, "motor", D.sistema(parts, "motor")["nome"], novas)
    D.gravar_parts(parts)
    D.gravar(FORMAS, dados, "compacto", final=True)
    print(f"lote 23: {len(PECAS)} peças do motor; {com_pn} com PN; limites: {sum(p['id'] in limites for p in PECAS)}/{len(PECAS)}")


IDS = [p["id"] for p in PECAS]

if __name__ == "__main__":
    main()
