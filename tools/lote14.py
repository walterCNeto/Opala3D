"""Lote 14: peças elétricas e chicote.

Uso:  python tools/lote14.py        (só a biblioteca padrão; idempotente)

Grava os sistemas "eletrica" e "chicote" no data/parts.json, aponta o distribuidor para a fig. 363 e
gera data/chicote.json: um fio por trecho do data/circuitos.json (mais o ramal do lado direito das
peças "_e"), roteado pelas calhas abaixo. O gerar_pecas.py faz os tubos e o app anima a corrente
pelas mesmas polilinhas. Rodar antes do gerar_pecas.py.

Referencial do carro: mm, x frente, y cima, +z direita.
"""
import heapq
import json
import math
import pathlib

R = pathlib.Path(__file__).resolve().parents[1]
PARTS = R / "data" / "parts.json"
CIRCUITOS = R / "data" / "circuitos.json"
CHICOTE = R / "data" / "chicote.json"

FIO_R = 4.0

# ---------------------------------------------------------------- peças elétricas

# id: (nome, caixa (dx, dy, dz), pos, extras). Sem "ref" a forma é estimada.
PECAS = {
    "caixa_fusiveis": ("Caixa de fusíveis", (46, 96, 150), (578, 700, -634), {}),
    "chave_ignicao": ("Chave de ignição", (34, 34, 44), (480, 882, -351), {}),
    "painel_instrumentos": ("Painel de instrumentos", (55, 82, 300), (538, 936, -382), {}),
    "interruptor_luzes": ("Interruptor de luzes", (46, 34, 34), (462, 848, -585), {}),
    "interruptor_limpador": ("Interruptor do limpador e do farol de neblina", (46, 34, 34), (462, 848, -645),
                             {"ref_fig": "362A", "itens_ref": ["362A:16"]}),
    "acendedor": ("Acendedor de cigarros", (46, 30, 30), (462, 848, -90), {}),
    "comutador_farol": ("Comutador de luz alta e baixa", (52, 40, 52), (560, 334, -625), {}),
    "motor_limpador": ("Motor do limpador de para-brisa", (76, 76, 150), (690, 862, 300),
                       {"ref_fig": "362A", "itens_ref": ["362A:17"]}),
    "regulador": ("Regulador de voltagem", (44, 80, 112), (690, 712, 560), {}),
    "interruptor_pressao_oleo": ("Interruptor de pressão do óleo", (28, 28, 34), (1000, 540, 136), {}),
    "bulbo_temperatura": ("Bulbo do medidor de temperatura", (24, 24, 34), (1490, 712, -120), {}),
    "boia_combustivel": ("Medidor de gasolina (boia)", (40, 12, 40), (-2090, 493, -90), {}),
    "interruptor_luz_freio": ("Interruptor da luz de freio", (40, 30, 30), (565, 768, -425), {}),
    "interruptor_re": ("Interruptor da marcha à ré", (28, 28, 32), (430, 420, -109), {}),
    "pisca": ("Automático do pisca", (44, 54, 44), (550, 754, -575), {}),
    "chave_seta": ("Alavanca do indicador de direção", (22, 22, 112), (440, 902, -474),
                   {"ref_fig": "349", "itens_ref": ["349:11"]}),
    "rele_buzina": ("Relé da buzina", (60, 55, 50), (1850, 748, -568), {}),
    "botao_buzina": ("Botão da buzina", None, None, {}),
    "buzina_e": ("Buzina E", (60, 104, 104), (1940, 510, -330), {}),
    "luz_cofre": ("Luz do cofre do motor", (28, 30, 62), (672, 905, 120), {}),
    "luz_porta_malas": ("Luz do porta-malas", (40, 26, 70), (-1765, 876, -250), {}),
    "luz_teto": ("Luz do teto", (130, 20, 80), (-420, 1346, 0), {}),
    "interruptor_porta_e": ("Interruptor de porta E", (24, 24, 30), (-367, 640, -815), {}),
    "cabo_fusivel": ("Cabo-fusível", (60, 90, 55), (881, 505, 214), {}),
    # lâmpadas: na lataria própria são nodes dela; aqui a versão simples para a escaneada
    "farol_e": ("Farol E", (36, 140, 318), (2126, 654, -603), {"lampada": True}),
    "farolete_e": ("Farolete e seta dianteira E", (32, 50, 316), (2127, 556, -601), {"lampada": True}),
    "lanterna_tras_e": ("Lanterna traseira E", (28, 146, 362), (-2600, 715, -584), {"lampada": True}),
    "farol_re_e": ("Farol de marcha à ré E", (24, 38, 108), (-2603, 668, -346), {"lampada": True}),
    "luz_placa": ("Luz da placa", (22, 16, 72), (-2598, 783, 0), {"lampada": True}),
}
# ---------------------------------------------------------------- calhas do chicote

NOS = {
    # parede corta-fogo, por cima da coluna de direção
    "FE": (668, 856, -706), "FC": (668, 856, -230), "FM": (668, 856, 0), "FD": (668, 792, 300), "FDD": (668, 792, 648),
    # sob o painel
    "PE": (632, 764, -716), "PC": (630, 764, -330), "PM": (628, 764, -90),
    # para-lamas do cofre
    "AE0": (745, 884, -712), "AE1": (900, 884, -708), "AE2": (1500, 788, -668), "AE3": (1810, 778, -662), "AE4": (1965, 700, -610),
    "NE": (2030, 630, -565),
    "AD1": (840, 800, 668), "AD2": (1500, 796, 668), "AD3": (1745, 785, 652), "AD4": (1965, 700, 610),
    "ND": (2030, 630, 565),
    # motor: atrás dele, descendo para a partida
    "M1": (730, 786, 225), "M2": (775, 650, 238), "M3": (850, 540, 232),
    # soleira esquerda e a subida por cima do eixo traseiro
    "S0": (606, 600, -720), "S1": (600, 330, -706), "S2": (-367, 330, -706), "S3": (-850, 330, -668),
    "S4": (-916, 335, -540), "S5": (-916, 585, -540), "T1": (-1150, 702, -540), "T2": (-1560, 702, -540),
    "T3": (-1810, 505, -522), "T4": (-2420, 505, -522),
    "RE": (-2530, 600, -522), "RC": (-2540, 806, 0), "RD": (-2530, 600, 522),
    # vidro elétrico: console e batentes das portas (o trecho dentro da porta é a peça chicote_porta_*, que gira com ela)
    "CT": (200, 560, -70), "CF": (505, 565, -92), "PD": (632, 764, 716), "Q1": (600, 330, 706), "Q2": (-367, 330, 706), "BE": (-350, 560, -760), "BD": (-350, 560, 760), "DE": (680, 600, -760), "DD": (680, 600, 760),
    # coluna A e teto
    "A1": (600, 925, -760), "A2": (170, 1295, -592), "A3": (-100, 1344, -380),
}
CALHAS = [
    "FE FC FM FD FDD", "FE PE", "FC PC", "FM PM", "PE PC PM",
    "FE AE0 AE1 AE2 AE3 AE4 NE", "FDD AD1 AD2 AD3 AD4 ND", "FD M1 M2 M3",
    "PE S0 S1 S2 S3 S4 S5 T1 T2 T3 T4 RE RC RD", "PE A1 A2 A3",
    "PM CF CT", "PE DE", "PM PD DD", "PD Q1 Q2 BD", "S2 BE",
]

# componente: (nó da calha, [caminho do borne até perto do nó])
RAMAIS = {
    "disjuntor_vidro": ("PE", [(556, 576, -692), (600, 620, -700)]),
    "rele_vidro_eletrico": ("PE", [(548, 576, -652), (600, 640, -700)]),
    "interruptor_vidro_diant_e": ("CT", [(222, 622, -34), (222, 570, -66)]),
    "interruptor_vidro_tras_e": ("CT", [(178, 622, -34), (178, 570, -66)]),
    "motor_vidro_diant_e": ("DE", [(668, 600, -800)]),
    "motor_vidro_tras_e": ("BE", [(-362, 570, -790)]),
    "bateria": ("AD3", [(1766, 735, 502), (1760, 782, 590)]),
    "alternador": ("AE2", [(1478, 522, -268), (1478, 700, -420), (1490, 775, -590)]),
    "regulador": ("FDD", [(690, 754, 560)]),
    "motor_partida": ("M3", [(906, 455, 196)]),
    "cabo_fusivel": ("M3", [(866, 540, 232)]),
    "chave_ignicao": ("PC", [(480, 882, -340), (520, 850, -335), (585, 800, -330)]),
    "caixa_fusiveis": ("PE", [(598, 712, -680)]),
    "painel_instrumentos": ("PC", [(552, 925, -300), (572, 905, -290), (600, 800, -300)]),
    "bobina": ("M1", [(945, 712, 161), (870, 770, 180), (790, 800, 210)]),
    "distribuidor": ("M1", [(1050, 695, 236), (960, 770, 240), (820, 805, 235)]),
    "interruptor_pressao_oleo": ("M2", [(1000, 540, 154), (975, 528, 200), (880, 545, 232)]),
    "bulbo_temperatura": ("FM", [(1490, 712, -137), (1482, 790, -150), (1430, 836, -90), (800, 842, -50)]),
    "boia_combustivel": ("T3", [(-2090, 497, -108), (-2080, 497, -300), (-2060, 499, -505)]),
    "interruptor_luzes": ("PE", [(486, 848, -585), (560, 815, -600)]),
    "comutador_farol": ("S1", [(560, 330, -645), (580, 330, -690)]),
    "interruptor_limpador": ("PE", [(486, 848, -645), (560, 815, -650)]),
    "motor_limpador": ("FD", [(678, 856, 300)]),
    "farol_e": ("NE", [(2100, 654, -600), (2072, 654, -590)]),
    "farolete_e": ("NE", [(2104, 556, -598), (2062, 568, -572)]),
    "lanterna_tras_e": ("RE", [(-2584, 715, -560), (-2562, 660, -535)]),
    "luz_placa": ("RC", [(-2586, 783, -12), (-2562, 798, -12)]),
    "luz_teto": ("A3", [(-420, 1346, -40), (-330, 1354, -150)]),
    "interruptor_porta_e": ("S2", [(-367, 640, -800), (-367, 470, -792), (-367, 360, -730)]),
    "pisca": ("PE", [(550, 779, -580), (600, 775, -640)]),
    "chave_seta": ("PC", [(438, 893, -452), (470, 868, -440), (560, 805, -400)]),
    "interruptor_luz_freio": ("PC", [(586, 760, -425), (610, 745, -390)]),
    "interruptor_re": ("PC", [(430, 420, -127), (440, 500, -132), (500, 545, -150), (585, 660, -230)]),
    "farol_re_e": ("RE", [(-2590, 668, -350), (-2558, 640, -420), (-2548, 610, -495)]),
    "rele_buzina": ("AE3", [(1850, 774, -568)]),
    "botao_buzina": ("PC", [(333, 948, -401), (480, 881, -396), (585, 833, -393), (605, 790, -360)]),
    "buzina_e": ("AE4", [(1944, 562, -340), (1958, 640, -480)]),
    "acendedor": ("PM", [(486, 848, -90), (560, 815, -90)]),
    "luz_cofre": ("FM", [(668, 894, 105)]),
    "luz_porta_malas": ("T2", [(-1765, 866, -285), (-1740, 868, -430), (-1640, 790, -520)]),
}

# massa de cada componente que aterra: (borne, ponto de massa na chapa ou no motor ao lado)
MASSA = {
    "rele_vidro_eletrico": [(548, 562, -640), (575, 540, -650), (600, 520, -660)],
    "bateria": None,
    "interruptor_pressao_oleo": [(1000, 528, 150), (985, 515, 150), (975, 505, 134)],
    "boia_combustivel": [(-2072, 498, -90), (-2040, 500, -140), (-2030, 488, -180)],
    "bulbo_temperatura": [(1490, 700, -132), (1475, 680, -115), (1465, 672, -88)],
    "farol_e": [(2100, 626, -640), (2070, 600, -668), (2040, 600, -690)],
    "farolete_e": [(2104, 546, -650), (2070, 520, -668), (2040, 510, -680)],
    "acendedor": [(486, 840, -82), (540, 800, -50), (600, 790, -40)],
    "interruptor_porta_e": [(-367, 628, -815), (-367, 590, -825), (-367, 560, -830)],
    "botao_buzina": [(334, 945, -396), (350, 936, -392), (372, 925, -390)],
    "alternador": [(1470, 480, -230), (1440, 470, -170), (1420, 470, -128)],
}

# fios que são peças já modeladas: a corrente anima sobre elas e não se gera tubo
PRONTOS = {
    ("bateria", "motor_partida"): ("cabo_bateria", [
        (1766, 727, 502), (1722, 735, 455), (1668, 690, 412), (1604, 590, 385), (1520, 492, 360), (1380, 448, 322),
        (1200, 432, 298), (1050, 448, 288), (965, 458, 258), (936, 452, 205), (920, 449, 190)]),
    ("bateria", "terra"): ("cabo_terra", [
        (1934, 727, 502), (1880, 738, 436), (1790, 722, 408), (1690, 655, 405), (1590, 565, 405), (1480, 505, 365),
        (1385, 482, 270), (1322, 473, 175), (1300, 478, 112)]),
    ("bobina", "distribuidor"): ("cabos_vela", [
        (945, 704, 175), (959, 750, 183), (1005, 790, 212), (1045, 797, 204), (1050, 783, 200)]),
    ("distribuidor", "velas"): ("cabos_vela", [
        (1050, 772, 222), (1090, 775, 175), (1200, 762, 158), (1320, 755, 152), (1430, 748, 148), (1435, 690, 125),
        (1430, 660, 112)]),
}
# o primário é um fio curto entre a bobina e o terminal do distribuidor
DIRETOS = {("bobina", "distribuidor", "primário"): [
    (945, 712, 190), (975, 722, 232), (1020, 700, 246), (1048, 692, 238)]}

# ---------------------------------------------------------------- legenda

# cor de exibição de cada código (a legenda é do simulador: o manual dá os códigos, não estas cores)
CORES = {
    "SN": "#e53935", "RI": "#8e0000", "UO": "#fb8c00", "UO/ZG": "#ffb74d", "VC": "#43a047", "VC/VD": "#9ccc65",
    "VD": "#1b5e20", "VH": "#00bcd4", "VM": "#1e88e5", "VJ": "#8e24aa", "VI": "#6d4c41", "VI/VB/VC": "#ce93d8",
    "VP": "#fdd835", "VG": "#26a69a", "VA": "#f06292", "VB": "#90caf9", "VF": "#ad1457", "VL": "#eceff1",
    "VO": "#ff7043", "TB": "#c0ca33", "TP": "#ff8a65", "TI": "#795548", "UH": "#ffee58", "UL": "#80deea",
    "UG": "#7e57c2", "UM": "#d4e157", "XA": "#ff5252", "XJ": "#ffab91", "XL": "#5c6bc0", "XP": "#a1887f",
    "XG": "#66bb6a", "XD": "#b39ddb", "HX": "#4dd0e1", "primário": "#bdbdbd", "alta tensão": "#37474f",
    "cabos 1-5-3-6-2-4": "#455a64", "bloco": "#8d7b68", "carcaça": "#8d7b68", "cabeçote": "#8d7b68",
    "volante": "#8d7b68",
}
PELA_ESTRUTURA = {"bloco", "carcaça", "cabeçote", "volante"}


def espelhar(p):
    return (p[0], p[1], -p[2])


def no_direito(n):
    """Nó equivalente do lado direito: as calhas da direita passam pela dianteira e pela travessa de trás."""
    return {"NE": "ND", "AE4": "AD4", "AE3": "AD3", "RE": "RD"}.get(n, n)


def ramal(comp, lado_d):
    no, pts = RAMAIS[comp]
    if not lado_d:
        return no, list(pts)
    if comp.startswith("motor_vidro_"):  # o batente direito não passa pelas calhas da dianteira e da traseira
        return {"DE": "DD", "BE": "BD"}[no], [espelhar(p) for p in pts]
    if comp.startswith("interruptor_vidro_"):
        return no, [espelhar(p) for p in pts]
    if comp == "interruptor_porta_e":  # a direita sobe pelo teto e desce a coluna B
        return "A3", [espelhar((-367, 640, -815)), (-367, 900, 800), (-367, 1200, 690), (-340, 1330, 420)]
    return no_direito(no), [espelhar(p) for p in pts]


def grafo():
    viz = {n: set() for n in NOS}
    for calha in CALHAS:
        nos = calha.split()
        # "PE PC PM" e afins: nós consecutivos
        for a, b in zip(nos, nos[1:]):
            viz[a].add(b)
            viz[b].add(a)
    return viz


def caminho(viz, a, b):
    fila, vistos = [(0.0, a, [a])], set()
    while fila:
        d, n, trilha = heapq.heappop(fila)
        if n == b:
            return trilha
        if n in vistos:
            continue
        vistos.add(n)
        for m in sorted(viz[n]):
            if m not in vistos:
                heapq.heappush(fila, (d + math.dist(NOS[n], NOS[m]), m, trilha + [m]))
    raise ValueError(f"sem calha de {a} a {b}")


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def norma(a):
    n = math.hypot(*a) or 1.0
    return tuple(x / n for x in a)


def vetorial(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def no_feixe(pontos, i, desloc):
    """Ponto i deslocado dentro do feixe, no plano perpendicular ao fio (o mesmo nos dois sentidos)."""
    t = norma(sub(pontos[min(i + 1, len(pontos) - 1)], pontos[max(i - 1, 0)]))
    maior = max(range(3), key=lambda k: abs(t[k]))
    if t[maior] < 0:
        t = tuple(-x for x in t)
    cima = (1.0, 0.0, 0.0) if abs(t[1]) > 0.8 else (0.0, 1.0, 0.0)
    u = norma(vetorial(t, cima))
    v = vetorial(t, u)
    return tuple(p + u[k] * desloc[0] + v[k] * desloc[1] for k, p in enumerate(pontos[i]))


def vagas(n, passo):
    """n posições (u, v) num feixe redondo, do centro para fora."""
    pts = [(i * passo + (j % 2) * passo / 2, j * passo * 0.87) for i in range(-6, 7) for j in range(-6, 7)]
    return sorted(pts, key=lambda p: (round(math.hypot(*p), 3), math.atan2(p[1], p[0])))[:n]


def limpar(pontos):
    out = [pontos[0]]
    for p in pontos[1:]:
        if math.dist(p, out[-1]) > 12:
            out.append(p)
    if out[-1] != pontos[-1]:
        out[-1 if len(out) > 1 else 0:] = [out[-1], pontos[-1]] if len(out) == 1 else [pontos[-1]]
    return out


def fios_de(circuitos):
    """Um fio por passo de cada circuito, mais o do lado direito quando um dos extremos é "_e"."""
    viz = grafo()
    fios = []
    for c in circuitos["circuitos"]:
        for i, cadeia in enumerate(c["trechos"]):
            for j, passo in enumerate(cadeia):
                de, fio, para = passo["de"], passo["fio"], passo["para"]
                lados = [False, True] if de.endswith("_e") or para.endswith("_e") else [False]
                for lado_d in lados:
                    nome = lambda x: x[:-2] + "_d" if lado_d and x.endswith("_e") else x
                    f = {"id": f"{c['id']}{i}.{j}" + ("d" if lado_d else ""), "circuito": c["id"], "cadeia": i,
                         "passo": j, "de": nome(de), "fio": fio, "para": nome(para)}
                    pronto = PRONTOS.get((de, para))
                    if (de, para, fio) in DIRETOS:
                        f["pontos"] = DIRETOS[de, para, fio]
                    elif pronto:
                        f["peca"], f["pontos"] = pronto
                    elif para == "terra":
                        pts = MASSA[de]
                        f["pontos"] = [espelhar(p) for p in pts] if lado_d and de.endswith("_e") else pts
                    else:
                        na, pa = ramal(de, lado_d and de.endswith("_e"))
                        nb, pb = ramal(para, lado_d and para.endswith("_e"))
                        trilha = caminho(viz, na, nb)
                        f["pontos"] = pa + [NOS[n] for n in trilha] + pb[::-1]
                        f["_calha"], f["_nos"] = (len(pa), len(pa) + len(trilha)), trilha
                    fios.append(f)
    # onde as calhas coincidem, os fios correm lado a lado: cada um pega a menor vaga livre nos
    # trechos por onde passa, e o feixe só engrossa o quanto precisa
    roteados = [f for f in fios if "_calha" in f]
    posicoes = vagas(len(roteados), 2 * FIO_R + 0.4)  # as primeiras vagas não mudam quando a lista cresce
    ocupadas = {}
    for f in sorted(roteados, key=lambda f: (f["circuito"] == "N", f["_calha"][0] - f["_calha"][1])):  # o N entra por último: não move os fios dos outros
        nos = f.pop("_nos")
        trechos = {frozenset(par) for par in zip(nos, nos[1:])} or {frozenset(nos)}
        usadas = set().union(*(ocupadas.get(t, set()) for t in trechos))
        vaga = next(i for i in range(len(posicoes)) if i not in usadas)
        for t in trechos:
            ocupadas.setdefault(t, set()).add(vaga)
        a, b = f.pop("_calha")
        pts = f["pontos"]
        f["pontos"] = [no_feixe(pts, k, posicoes[vaga]) if a <= k < b else p for k, p in enumerate(pts)]
    print(f"[feixe] até {max(map(len, ocupadas.values()))} fios lado a lado")
    for f in fios:
        f["pontos"] = [[round(float(v), 1) for v in p] for p in limpar(list(f["pontos"]))]
    return fios


def caixa_de(fios):
    pts = [p for f in fios for p in f["pontos"]]
    mn = [min(p[k] for p in pts) - FIO_R for k in range(3)]
    mx = [max(p[k] for p in pts) + FIO_R for k in range(3)]
    return [round(b - a, 1) for a, b in zip(mn, mx)], [round((a + b) / 2, 1) for a, b in zip(mn, mx)]


def trocar_sistema(sid, pecas):
    """Troca só o texto da lista "pecas" do sistema `sid` (mesma indentação do resto do parts.json)."""
    bruto = PARTS.read_bytes()
    texto = bruto.decode("utf-8-sig").replace("\r\n", "\n")
    ini = texto.index('      "pecas": [\n', texto.index(f'      "id": "{sid}",\n      "nome"'))
    fim = texto.index("\n      ]\n    }", ini)
    corpo = ",\n".join("        " + json.dumps(p, ensure_ascii=False, indent=2).replace("\n", "\n        ") for p in pecas)
    texto = texto[:ini] + '      "pecas": [\n' + corpo + texto[fim:]
    json.loads(texto)
    if b"\r\n" in bruto:
        texto = texto.replace("\n", "\r\n")
    PARTS.write_bytes(texto.encode("utf-8"))


def main():
    circuitos = json.loads(CIRCUITOS.read_text(encoding="utf-8-sig"))
    fios = fios_de(circuitos)
    codigos = sorted({f["fio"] for f in fios})
    legenda = {c: {"cor": CORES[c], **({"massa": True} if c in PELA_ESTRUTURA else {})} for c in codigos}
    linhas = ",\n".join("  " + json.dumps(f, ensure_ascii=False) for f in fios)
    CHICOTE.write_text(
        '{\n "gerado_por": "tools/lote14.py",\n "raio_mm": %s,\n "legenda": %s,\n "fios": [\n%s\n ]\n}\n'
        % (FIO_R, json.dumps(legenda, ensure_ascii=False), linhas), encoding="utf-8")

    bruto = PARTS.read_bytes()
    dados = json.loads(bruto.decode("utf-8-sig"))
    antigos = {p["id"]: p for s in dados["sistemas"] for p in s["pecas"]}
    volante = antigos["volante"]["geo"]

    pecas = []
    for pid, (nome, dim, pos, extra) in PECAS.items():
        if pid == "botao_buzina":
            # no centro do volante, do lado do motorista, com a mesma inclinação
            u = (-0.9101, 0.4132, -0.0302)
            geo = {"tipo": "cyl", "r": 56, "h": 14,
                   "pos": [round(p + 22 * d, 1) for p, d in zip(volante["pos"], u)], "rot": volante["rot"]}
        else:
            geo = {"tipo": "box", "dim": list(dim), "pos": list(pos)}
        p = {"id": pid, "nome": nome, "geo": geo, "espelhar": pid.endswith("_e")}
        if "ref_fig" in extra:
            p["ref_fig"], p["itens_ref"] = extra["ref_fig"], extra["itens_ref"]
        else:
            p["estimado"] = True
        # o gerar_pecas.py regrava "glb" com o arquivo certo
        p["glb"] = antigos.get(pid, {}).get("glb", f"opala_detalhe.glb#{pid}")
        p["glb_transform"] = "node"
        if extra.get("lampada"):
            p["glb_proprio"] = f"lataria.glb#{pid}"
        pecas.append(p)

    chicotes = []
    for c in circuitos["circuitos"]:
        pid = f"chicote_{c['id']}"
        dim, pos = caixa_de([f for f in fios if f["circuito"] == c["id"] and "peca" not in f])
        chicotes.append({
            "id": pid, "nome": f"Chicote do circuito {c['id']} — {c['nome']}",
            "geo": {"tipo": "box", "dim": dim, "pos": pos}, "espelhar": False, "estimado": True,
            "funcao": (f"Fios do circuito {c['id']} (manual, p. {c['pag']}). O trajeto é estimado." if c["pag"] else f"Fios do circuito {c['id']} (opcional fora do manual). O trajeto é estimado."),
            "glb": antigos.get(pid, {}).get("glb", f"opala_detalhe.glb#{pid}"), "glb_transform": "node",
        })

    distribuidor = antigos["distribuidor"]
    print(f"[ok] {len(pecas)} peças elétricas, {len(chicotes)} chicotes, {len(fios)} fios, {len(codigos)} códigos")
    if "chicote" in {s["id"] for s in dados["sistemas"]} and distribuidor.get("ref_fig") == "363":
        # os lotes seguintes já escreveram no arquivo: só o sistema "chicote" é refeito, sem reformatar o resto
        atuais = next(s for s in dados["sistemas"] if s["id"] == "chicote")["pecas"]
        trocar_sistema("chicote", [{**antigos.get(c["id"], {}), **c} for c in chicotes]
                       + [p for p in atuais if p["id"] not in {c["id"] for c in chicotes}])
        return
    distribuidor["ref_fig"] = "363"
    if "363:1" not in distribuidor["itens_ref"]:
        distribuidor["itens_ref"].insert(0, "363:1")

    dados["sistemas"] = [s for s in dados["sistemas"] if s["id"] not in ("eletrica", "chicote")] + [
        {"id": "eletrica", "nome": "Parte elétrica", "pecas": pecas},
        {"id": "chicote", "nome": "Chicote elétrico", "pecas": chicotes},
    ]
    texto = json.dumps(dados, ensure_ascii=False, indent=1)
    if bruto.endswith(b"\n"):
        texto += "\n"
    if b"\r\n" in bruto:
        texto = texto.replace("\n", "\r\n")
    PARTS.write_bytes(texto.encode("utf-8"))


if __name__ == "__main__":
    main()
