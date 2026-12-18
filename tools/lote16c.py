"""Lote 16c: linhas (tubos, mangueiras, cabos e chicote) em data/linhas.json.

Uso:  python tools/lote16c.py      (só a biblioteca padrão; idempotente)

Cada linha leva os pontos de passagem (mm, referencial do carro: x frente, y cima, +z direita), o diâmetro externo,
o raio mínimo de curva, as peças de origem e destino, as presilhas (tipo do 16b e posição ao longo da linha, de 0 a 1),
os números GM e o estimado. Os componentes que o parts.json ainda não tem (compressor, condensador, bomba da direção...)
saem em "componentes", com forma e posição estimadas, e só servem de ponta para as linhas.

Os números GM são conferidos no catálogo (data/catalogo_gm.json, fora do git): têm de aplicar ao carro e ser
modeláveis. O build público não tem o catálogo: o JSON só leva os números, nunca a transcrição.
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from catalogo_regras import carregar_config, situacao  # noqa: E402

R = pathlib.Path(__file__).resolve().parents[1]
SAIDA = R / "data" / "linhas.json"
FREIOS = json.loads((R / "data" / "freios.json").read_text(encoding="utf-8"))
CHICOTE = json.loads((R / "data" / "chicote.json").read_text(encoding="utf-8"))
PARTS = json.loads((R / "data" / "parts.json").read_text(encoding="utf-8"))
IDS = {p["id"] for s in PARTS["sistemas"] for p in s["pecas"]}
IDS |= {i[:-2] + "_d" for i in IDS if i.endswith("_e")}

COR = {
    "freio": "#b8bcc2", "combustivel": "#c7a24a", "arrefecimento": "#222629", "aquecimento": "#2c2f33",
    "direcao_hidraulica": "#1e2124", "ar_condicionado": "#2b2e33", "vacuo": "#3a3f45", "respiro": "#2f3338",
    "cabos": "#7d8288", "chicote": "#16181b",
}

COMPONENTES = {
    "bomba_direcao": dict(nome="Bomba da direção hidráulica", sistema="direcao_hidraulica", cor="#6e7378",
                          geo=dict(tipo="box", dim=[90, 100, 90], pos=[1495, 560, -355])),
    "reservatorio_direcao": dict(nome="Reservatório da direção hidráulica", sistema="direcao_hidraulica", cor="#8a8f94",
                                 geo=dict(tipo="cyl", r=35, h=80, pos=[1495, 650, -355])),
    "compressor_ar": dict(nome="Compressor do ar-condicionado", sistema="ar_condicionado", cor="#5b6066",
                          geo=dict(tipo="box", dim=[68, 120, 140], pos=[1546, 690, 190])),
    "condensador": dict(nome="Condensador do ar-condicionado", sistema="ar_condicionado", cor="#4a4f55",
                        geo=dict(tipo="box", dim=[36, 380, 600], pos=[1771, 590, 0])),
    "evaporador": dict(nome="Evaporador do ar-condicionado", sistema="ar_condicionado", cor="#4a4f55",
                       geo=dict(tipo="box", dim=[100, 160, 170], pos=[630, 560, 360])),
    "aquecedor": dict(nome="Aquecedor (radiador de calefação)", sistema="aquecimento", cor="#4a4f55",
                      geo=dict(tipo="box", dim=[100, 150, 160], pos=[640, 650, 150])),
    "reservatorio_expansao": dict(nome="Reservatório de expansão", sistema="arrefecimento", cor="#d8d2b8",
                                  geo=dict(tipo="box", dim=[100, 140, 80], pos=[1660, 830, -440])),
    "filtro_combustivel": dict(nome="Filtro de combustível", sistema="combustivel", cor="#c9a227",
                               geo=dict(tipo="cyl", r=15, h=70, pos=[880, 560, 290], rot=[90, 0, 0])),
    "pedal_acelerador": dict(nome="Pedal do acelerador", sistema="cabos", cor="#3a3d41",
                             geo=dict(tipo="box", dim=[60, 200, 90], pos=[520, 430, -330])),
    "valvula_marcha_lenta": dict(nome="Válvula da marcha lenta (ar-condicionado)", sistema="vacuo", cor="#8d8f93",
                                 geo=dict(tipo="cyl", r=25, h=60, pos=[1260, 700, -300], rot=[90, 0, 0])),
}

catalogo = json.loads((R / "data" / "catalogo_gm.json").read_text(encoding="utf-8"))
CFG = carregar_config(R / "data")
APLICAM = {i["pn"]: i for i in catalogo["itens"]
           if i["pn"] and i.get("classe") == "modelavel" and situacao(i, CFG) == "aplica"}


def espelhar(pts):
    return [[x, y, -z] for x, y, z in pts]


def linha(id, nome, sistema, tipo, d, origem, destino, pontos, raio, fluxo, modo="curva", material=None, cor=None,
          pn=(), presilhas=(), estimado=True, segue=None, substitui=None, conectores=True, circuito=None, pontas_em=(), **extra):
    l = dict(id=id, nome=nome, sistema=sistema, tipo=tipo, diametro_mm=d, material=material, cor=cor or COR[sistema],
             modo=modo, raio_min_mm=raio, origem=origem, destino=destino, pontos=pontos, fluxo=fluxo,
             presilhas=list(presilhas), pn_gm=list(pn), estimado=estimado, conectores=conectores)
    if segue:
        l["segue"] = segue
    if substitui:
        l["substitui"] = substitui
    if circuito:
        l["circuito"] = circuito
    if pontas_em:
        l["pontas_em"] = list(pontas_em)
    l.update(extra)
    return l


def clip(s, peca, n=(0, 1, 0), pns=(), rosca="M6", estimado=True):
    """Presilha do 16b a s (0..1) do comprimento; n aponta do apoio para a linha."""
    p = dict(s=s, peca=peca, n=list(n), tipo="presilha", rosca=rosca)
    if pns:
        p["pns"] = list(pns)
    if estimado:
        p["estimado"] = True
    return p


EMBAIXO = (0, -1, 0)  # a linha corre sob a chapa: o apoio fica acima
L = []

# ---------------------------------------------------------------- freio
T = FREIOS["tubos"]
FL = FREIOS["flexiveis"]
FREIO_RIGIDO = dict(tipo="tubo_rigido", d=4.75, raio=15, modo="canto", material="aço zincado (tubo duplo-parede 3/16\")")
L += [
    linha("freio_dia_mestre_valvula", "Freio: cilindro-mestre à válvula (dianteiro)", "freio", "tubo_rigido", 4.75, "cilindro_mestre",
          "valvula_freio", [[1034, 722, -588], [1032, 700, -592], [1030, 672, -590]], 15, dict(tipo="freio", circuito="dianteiro"),
          material=FREIO_RIGIDO["material"]),
    linha("freio_tras_mestre_valvula", "Freio: cilindro-mestre à válvula (traseiro)", "freio", "tubo_rigido", 4.75, "cilindro_mestre",
          "valvula_freio", [[1102, 722, -588], [1090, 700, -596], [1060, 672, -588]], 15, dict(tipo="freio", circuito="traseiro"),
          material=FREIO_RIGIDO["material"]),
    linha("freio_dia_valvula_e", "Freio: válvula ao flexível dianteiro E", "freio", "tubo_rigido", 4.75, "valvula_freio", "flexivel_diant_e",
          T["tubo_freio_diant"][1], 14, dict(tipo="freio", circuito="dianteiro"), modo="canto", material=FREIO_RIGIDO["material"],
          pn=["94607753"], presilhas=[clip(0.45, "monobloco", EMBAIXO, estimado=True), clip(0.8, "monobloco", EMBAIXO)], substitui="tubo_freio_diant"),
    linha("freio_dia_valvula_d", "Freio: válvula ao flexível dianteiro D", "freio", "tubo_rigido", 4.75, "valvula_freio", "flexivel_diant_d",
          [[1037, 668, -590], [1055, 694, -560], [1110, 700, -500], [1160, 740, -450], [1300, 830, -430]] + T["tubo_freio_diant"][2][4:], 14, dict(tipo="freio", circuito="dianteiro"), modo="canto", material=FREIO_RIGIDO["material"],
          pn=["94607748"], presilhas=[clip(0.1, "monobloco", EMBAIXO), clip(0.5, "travessa_diant", (0, -1, 0))], substitui="tubo_freio_diant"),
    linha("freio_tras_valvula_eixo", "Freio: válvula à junção traseira E", "freio", "tubo_rigido", 4.75, "valvula_freio", "flexivel_tras_e",
          T["tubo_freio_tras"][1], 14, dict(tipo="freio", circuito="traseiro"), modo="canto", material=FREIO_RIGIDO["material"],
          presilhas=[clip(0.3, "longarina_e", EMBAIXO), clip(0.55, "assoalho", EMBAIXO), clip(0.8, "assoalho_tras", EMBAIXO)], substitui="tubo_freio_tras"),
    linha("freio_tras_cruzado", "Freio: junção traseira E à D (sobre o eixo)", "freio", "tubo_rigido", 4.75, "flexivel_tras_e", "flexivel_tras_d",
          T["tubo_freio_tras"][2], 14, dict(tipo="freio", circuito="traseiro"), modo="canto", material=FREIO_RIGIDO["material"],
          presilhas=[clip(0.25, "assoalho_tras", EMBAIXO), clip(0.75, "assoalho_tras", EMBAIXO)], substitui="tubo_freio_tras"),
]
for lado in ("e", "d"):
    # traçado do lote 17: a ponta da roda sobe para o topo da pinça (y 436) e o caminho acompanha, de modo que o flexível
    # fica a mais de 3 mm da travessa em todas as poses extremas de volante e de curso (tools/lote17_flex.mjs)
    pe = [[x, y, (z if lado == "e" else -z)] for x, y, z in [[1209, 546, -492], [1204, 508, -522], [1208, 477, -552], [1223, 436, -604]]]
    pt = [[x, y, (z if lado == "e" else -z)] for x, y, z in [[-1247, 560, -509], [-1250, 522, -540], [-1270, 466, -574], [-1298, 424, -588], [-1333.5, 394, -588]]]
    L.append(linha(f"freio_flex_dia_{lado}", f"Freio: flexível dianteiro {lado.upper()}", "freio", "mangueira", 10, "flexivel_diant_" + lado,
                   "pinca_" + lado, pe, 20, dict(tipo="freio", circuito="dianteiro"), material="borracha com trama têxtil (SAE J1401)",
                   pn=["94609698"] if lado == "e" else [], presilhas=[clip(0.06, "monobloco", (0, 1, 0), pns=["07330730"], estimado=False)],
                   segue=f"flexivel_diant_{lado}", substitui=f"flexivel_diant_{lado}", cor="#1c1d1f",
                   isenta=[f"pinca_{lado}", f"suporte_pinca_{lado}"]))
    L.append(linha(f"freio_flex_tras_{lado}", f"Freio: flexível traseiro {lado.upper()}", "freio", "mangueira", 9, "flexivel_tras_" + lado,
                   "cilindro_roda_tras_" + lado, pt, 22, dict(tipo="freio", circuito="traseiro"), material="borracha com trama têxtil (SAE J1401)",
                   pn=["94607730"] if lado == "e" else [], presilhas=[clip(0.05, "monobloco", (0, 1, 0))], segue=f"flexivel_tras_{lado}",
                   substitui=f"flexivel_tras_{lado}", cor="#1c1d1f", pontas_em=[f"tambor_tras_{lado}", f"mola_tras_{lado}"]))

# ---------------------------------------------------------------- combustível
INOX = "aço revestido (tubo 8 mm)"
L += [
    linha("comb_tanque_bomba", "Combustível: tanque à bomba mecânica (alimentação)", "combustivel", "tubo_rigido", 8, "tanque", "bomba_combustivel",
          [[-2000, 285, 330], [-1900, 256, 340], [-1500, 252, 342], [-1000, 252, 342], [-500, 252, 346], [0, 252, 346], [500, 262, 342],
           [950, 290, 330], [1080, 335, 290], [1150, 392, 236]], 30, dict(tipo="combustivel", sentido=1), material=INOX, pontas_em=["bloco"],
          pn=["94617178", "94603875", "07333733", "08932046"], presilhas=[clip(s, "monobloco", EMBAIXO, estimado=True) for s in (0.08, 0.2, 0.34, 0.5, 0.64, 0.78)]),
    linha("comb_bomba_filtro", "Combustível: bomba ao filtro", "combustivel", "mangueira", 8, "bomba_combustivel", "filtro_combustivel",
          [[1150, 448, 205], [1150, 490, 284], [1100, 540, 290], [960, 556, 292], [900, 560, 290]], 25, dict(tipo="combustivel", sentido=1),
          material="borracha para álcool (SAE J30R9)", pontas_em=["bloco"], pn=["94609480"], presilhas=[clip(0.5, "bloco", (0, 0, -1), estimado=True)], cor="#2a2c2f"),
    linha("comb_filtro_carburador", "Combustível: filtro ao carburador", "combustivel", "tubo_rigido", 8, "filtro_combustivel", "carburador",
          [[868, 560, 290], [835, 640, 285], [790, 730, 200], [775, 772, 90], [775, 775, -100], [790, 775, -250], [900, 760, -292],
           [1060, 740, -285], [1135, 735, -268]], 30, dict(tipo="combustivel", sentido=1), material=INOX,
          pn=["09299420", "09302336", "09302170"], presilhas=[clip(0.3, "volante_motor", (0, 1, 0)), clip(0.62, "bloco", (0, 1, 0)), clip(0.84, "coletor_admissao", (0, 1, 0), estimado=True)]),
    linha("comb_retorno", "Combustível: retorno do carburador ao tanque", "combustivel", "tubo_rigido", 6, "carburador", "tanque",
          [[1190, 735, -268], [1100, 750, -300], [1000, 758, -315], [920, 780, -308], [790, 795, -255], [760, 798, -100], [760, 798, 100], [775, 790, 200],
           [800, 700, 290], [850, 560, 350], [900, 420, 362], [930, 300, 364], [800, 266, 364], [500, 264, 364], [0, 262, 364],
           [-600, 260, 364], [-1200, 260, 364], [-1700, 262, 364], [-1885, 278, 358]], 25, dict(tipo="combustivel", sentido=-1), material=INOX,
          presilhas=[clip(s, "monobloco", EMBAIXO) for s in (0.5, 0.7, 0.9)]),
]

# ---------------------------------------------------------------- arrefecimento
HOSE = "borracha EPDM com reforço têxtil"
L += [
    linha("arref_superior", "Arrefecimento: mangueira superior do radiador", "arrefecimento", "mangueira", 38, "cabecote", "radiador",
          [[1508, 705, 10], [1556, 724, -35], [1568, 752, -110], [1572, 785, -170], [1604, 792, -195], [1640, 790, -218], [1690, 792, -240]], 40,
          dict(tipo="arref", ramo="superior"), material=HOSE, pn=["94650297"], cor="#1b1d20", substitui="mangueiras",
          presilhas=[]),
    linha("arref_inferior", "Arrefecimento: mangueira inferior do radiador", "arrefecimento", "mangueira", 38, "bomba_agua", "radiador",
          [[1560, 545, 118], [1568, 535, 195], [1574, 505, 270], [1596, 465, 318], [1640, 420, 322], [1672, 378, 300]], 45,
          dict(tipo="arref", ramo="inferior"), material=HOSE, pn=["94609771", "52286931"], cor="#1b1d20", substitui="mangueiras"),
    linha("arref_bypass", "Arrefecimento: by-pass da válvula termostática", "arrefecimento", "mangueira", 19, "cabecote", "bomba_agua",
          [[1500, 690, -35], [1522, 722, -60], [1556, 742, -48], [1574, 712, -5], [1566, 672, 35], [1545, 655, 60]], 15,
          dict(tipo="arref", ramo="bypass"), material=HOSE, pn=["94632377"], cor="#1b1d20"),
    linha("arref_reservatorio", "Arrefecimento: radiador ao reservatório de expansão", "arrefecimento", "mangueira", 10, "radiador", "reservatorio_expansao",
          [[1705, 790, -300], [1700, 778, -322], [1694, 772, -352], [1688, 764, -384]], 25, dict(tipo="arref", ramo="reservatorio"), material=HOSE, cor="#202326"),
]

# ---------------------------------------------------------------- aquecimento
L += [
    linha("aq_entrada", "Aquecimento: entrada de água quente no aquecedor", "aquecimento", "mangueira", 16, "cabecote", "aquecedor",
          [[802, 690, 40], [765, 695, 100], [725, 690, 160], [690, 668, 200]], 40, dict(tipo="aquec", ramo="entrada"), material=HOSE,
          pn=["94647369", "94630943", "94630408"]),
    linha("aq_saida", "Aquecimento: retorno do aquecedor à bomba de água", "aquecimento", "mangueira", 16, "aquecedor", "bomba_agua",
          [[690, 600, 215], [760, 612, 290], [900, 622, 305], [1300, 622, 300], [1450, 620, 300], [1535, 598, 285], [1562, 585, 190], [1560, 577, 125]], 35,
          dict(tipo="aquec", ramo="saida"), material=HOSE, pn=["07330302"], presilhas=[clip(0.45, "bloco", (0, 0, -1))]),
]

# ---------------------------------------------------------------- direção hidráulica
L += [
    linha("dh_pressao", "Direção hidráulica: pressão (bomba à caixa)", "direcao_hidraulica", "mangueira", 14, "bomba_direcao", "caixa_direcao",
          [[1520, 522, -398], [1556, 522, -440], [1578, 495, -497], [1552, 450, -502], [1530, 425, -480]], 15, dict(tipo="direcao", ramo="pressao"),
          material="borracha de alta pressão (SAE 100R4)", pn=["09305554", "94644480"], cor="#1c1e21"),
    linha("dh_retorno", "Direção hidráulica: retorno (caixa ao reservatório)", "direcao_hidraulica", "mangueira", 14, "caixa_direcao", "reservatorio_direcao",
          [[1456, 445, -482], [1457, 475, -502], [1476, 545, -482], [1482, 612, -432], [1486, 652, -385], [1488, 664, -372]], 25,
          dict(tipo="direcao", ramo="retorno"), material="borracha de baixa pressão (SAE 100R4)", pn=["09301210"], cor="#1c1e21"),
    linha("dh_succao", "Direção hidráulica: reservatório à bomba", "direcao_hidraulica", "mangueira", 18, "reservatorio_direcao", "bomba_direcao",
          [[1470, 632, -320], [1440, 600, -330], [1445, 560, -345]], 22, dict(tipo="direcao", ramo="succao"), material="borracha de baixa pressão", cor="#1c1e21"),
]

# ---------------------------------------------------------------- ar-condicionado
L += [
    linha("ac_descarga", "Ar-condicionado: descarga (compressor ao condensador)", "ar_condicionado", "mangueira", 16, "compressor_ar", "condensador",
          [[1562, 648, 262], [1566, 618, 264], [1573, 582, 280], [1588, 540, 308], [1608, 492, 342], [1632, 448, 380], [1660, 418, 398], [1730, 410, 402], [1768, 420, 350], [1771, 432, 298]], 30,
          dict(tipo="ac", ramo="alta"), material="borracha barreira (SAE J2064 tipo C)"),
    # acumulador do lado do passageiro, de pé, entre o compressor e a bateria e na altura do compressor (x 1618, z 315, y 640 a 760), por cima dos cabos da bateria (foto do cofre); a entrada em x 1562 e a saída rumo à boca do compressor (tools/lote21.py)
    # o carro não tem filtro secador: o líquido vai do condensador ao evaporador pelo tubo de orifício, e o acumulador fica na sucção
    linha("ac_liquido_evaporador", "Ar-condicionado: líquido (condensador ao evaporador, pelo tubo de orifício)", "ar_condicionado", "mangueira", 10, "condensador", "evaporador",
          [[1771, 700, 285], [1766, 640, 352], [1745, 560, 364], [1715, 495, 376], [1620, 442, 405], [900, 450, 395], [700, 480, 390], [682, 520, 385]], 30,
          dict(tipo="ac", ramo="liquido"), material="borracha barreira", pn=["94607099", "03033879"],
          presilhas=[clip(0.04, "condensador", (-1, 0, 0), pns=["94651485"], estimado=False), clip(0.55, "monobloco", EMBAIXO)], isenta=["tubo_expansao"]),
    linha("ac_succao_evaporador", "Ar-condicionado: sucção (evaporador ao acumulador)", "ar_condicionado", "mangueira", 22, "evaporador", "acumulador_ac",
          [[682, 495, 425], [722, 510, 420], [800, 540, 400], [880, 600, 380], [960, 660, 365], [1050, 700, 350], [1160, 730, 345], [1300, 740, 335], [1440, 740, 325], [1562, 735, 315]], 50, dict(tipo="ac", ramo="baixa"), material="borracha barreira", isenta=["bloco"]),  # a caixa do bloco engole o fim da rota (a lata está no vão ao lado do bloco): a folga foi medida na malha, >= 20 mm
    linha("ac_succao", "Ar-condicionado: sucção (acumulador ao compressor)", "ar_condicionado", "mangueira", 22, "acumulador_ac", "compressor_ar",
          [[1572.6, 735, 282.2], [1559.3, 735, 272.6], [1546, 735, 263]], 35,
          dict(tipo="ac", ramo="baixa"), material="borracha barreira", pn=["94654208", "03035192"], pontas_em=["cabecote"]),  # trecho curto com a ponta pré-moldada: o gancho em volta da face do compressor fecha em ~35 mm (a caixa do bloco engole a lata, por isso pontas_em)
]

# ---------------------------------------------------------------- vácuo e respiro
L += [
    linha("vacuo_servo", "Vácuo: coletor ao servo-freio", "vacuo", "mangueira", 10, "servo_freio", "coletor_admissao",
          [[975, 700, -470], [1000, 712, -430], [1005, 725, -340], [1005, 712, -262], [1005, 702, -242]], 30,
          dict(tipo="vacuo", ramo="servo"), material="borracha de vácuo (SAE J1403)", pn=["94618219"], cor="#1a1b1d"),
    linha("vacuo_avanco", "Vácuo: carburador ao avanço do distribuidor", "vacuo", "tubo_rigido", 6, "carburador", "distribuidor",
          [[1100, 752, -266], [1000, 762, -292], [880, 766, -292], [790, 800, -200], [775, 808, 0], [790, 790, 150], [900, 720, 255],
           [1000, 690, 262], [1050, 682, 246]], 30, dict(tipo="vacuo", ramo="avanco"), material="nylon (tubo de vácuo 6 mm)",
          pn=["94646295", "94648816", "03890454", "93258822"], cor="#3d4147"),
    linha("vacuo_marcha_lenta_carb", "Vácuo: carburador à válvula da marcha lenta (amarelo)", "vacuo", "tubo_rigido", 5, "carburador", "valvula_marcha_lenta",
          [[1180, 745, -266], [1200, 760, -300], [1240, 745, -320], [1255, 715, -305]], 15, dict(tipo="vacuo", ramo="marcha_lenta"),
          material="nylon (tubo de vácuo 5 mm)", pn=["94628839"], cor="#d9b52e"),
    linha("vacuo_marcha_lenta_coletor", "Vácuo: coletor à válvula da marcha lenta (azul)", "vacuo", "tubo_rigido", 5, "coletor_admissao", "valvula_marcha_lenta",
          [[1300, 702, -200], [1320, 722, -232], [1305, 738, -265], [1282, 726, -288]], 15, dict(tipo="vacuo", ramo="marcha_lenta"),
          material="nylon (tubo de vácuo 5 mm)", pn=["94644669"], cor="#2f6fd0"),
    linha("respiro_carter_coletor", "Respiro do cárter: tampa de válvulas ao coletor", "respiro", "mangueira", 19, "tampa_valvulas", "coletor_admissao",
          [[1300, 780, -98], [1300, 792, -122], [1300, 772, -152], [1300, 735, -176], [1300, 702, -190]], 14, dict(tipo="respiro", ramo="coletor"),
          material="borracha resistente a óleo", pn=["03735754", "93257241"], cor="#17181a"),
    linha("respiro_carter_filtro", "Respiro do cárter: tampa de válvulas ao filtro de ar", "respiro", "mangueira", 19, "tampa_valvulas", "filtro_ar",
          [[1250, 789, -50], [1262, 815, -70], [1262, 828, -110], [1255, 826, -150]], 30, dict(tipo="respiro", ramo="filtro"),
          material="borracha resistente a óleo", pn=["03726425"], cor="#17181a"),
    linha("respiro_diferencial", "Respiro do diferencial", "respiro", "mangueira", 8, "diferencial", "assoalho_tras",
          [[-1333, 438, -20], [-1333, 500, -40], [-1320, 540, -60], [-1300, 580, -60]], 30, dict(tipo="respiro", ramo="diferencial"),
          material="borracha", pn=["09297861", "03889578"], cor="#202326", presilhas=[clip(0.8, "assoalho_tras", (0, -1, 0), pns=["00120525"], estimado=False)]),
]

# ---------------------------------------------------------------- cabos
CABO = "cabo de aço com capa de náilon"
L += [
    linha("cabo_acelerador", "Cabo do acelerador", "cabos", "cabo_aco", 6, "pedal_acelerador", "carburador",
          [[535, 495, -330], [600, 535, -328], [700, 640, -312], [800, 715, -305], [950, 735, -296], [1100, 740, -272]], 80,
          dict(tipo="cabo", ramo="acelerador"), material=CABO, pn=["94618864"], cor="#b22a24", presilhas=[clip(0.5, "bloco", (0, 0, 1))]),
    linha("cabo_afogador", "Cabo do afogador", "cabos", "cabo_aco", 5, "painel_instrumentos", "carburador",
          [[540, 892, -300], [610, 850, -318], [760, 800, -318], [880, 770, -312], [1000, 745, -300], [1150, 745, -268]], 80,
          dict(tipo="cabo", ramo="afogador"), material=CABO, pn=["52281214", "11026291", "93271368", "52281249"], cor="#d9d9d9"),
    linha("cabo_velocimetro", "Cabo do velocímetro", "cabos", "cabo_aco", 6, "cambio", "painel_instrumentos",
          [[200, 410, -112], [250, 450, -200], [340, 540, -250], [450, 700, -250], [520, 850, -250], [538, 893, -250]], 70,
          dict(tipo="cabo", ramo="velocimetro"), material="cabo flexível com capa", pn=["94649350"], cor="#202326"),
    linha("cabo_embreagem", "Cabo da embreagem", "cabos", "cabo_aco", 6, "pedal_embreagem", "garfo_embreagem",
          [[548, 625, -500], [575, 600, -430], [630, 540, -380], [655, 500, -290], [657, 445, -215]], 55,
          dict(tipo="cabo", ramo="embreagem"), material=CABO, pn=["07324606"], substitui="cabo_embreagem", cor="#303236"),
    linha("cabo_estac_e", "Cabo do freio de estacionamento E", "cabos", "cabo_aco", 6, "cabo_freio_estac", "alavanca_estac_e",
          [[-1240, 232, -150], [-1300, 236, -200], [-1395, 262, -270], [-1395, 272, -400], [-1392, 285, -540], [-1388, 290, -590]], 30,
          dict(tipo="cabo", ramo="estacionamento"), material=CABO, cor="#2c2e31", presilhas=[clip(0.5, "monobloco", EMBAIXO)]),
    linha("cabo_estac_d", "Cabo do freio de estacionamento D", "cabos", "cabo_aco", 6, "cabo_freio_estac", "alavanca_estac_d",
          [[-1240, 232, -150], [-1195, 236, -120], [-1190, 240, 0], [-1198, 242, 120], [-1235, 240, 230], [-1290, 226, 300], [-1350, 224, 345], [-1395, 240, 395],
           [-1395, 272, 460], [-1392, 285, 545], [-1388, 290, 590]], 30,
          dict(tipo="cabo", ramo="estacionamento"), material=CABO, cor="#2c2e31", presilhas=[clip(0.5, "monobloco", EMBAIXO)]),
]


# ---------------------------------------------------------------- chicote (um tronco por circuito)
def comprimento(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def simplificar(pts, tol):
    """Ramer-Douglas-Peucker em 3D."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = [b[i] - a[i] for i in range(3)]
    n2 = sum(v * v for v in ab) or 1e-9
    melhor, idx = -1.0, 0
    for i in range(1, len(pts) - 1):
        ap = [pts[i][j] - a[j] for j in range(3)]
        t = max(0.0, min(1.0, sum(ap[j] * ab[j] for j in range(3)) / n2))
        d = math.dist(pts[i], [a[j] + t * ab[j] for j in range(3)])
        if d > melhor:
            melhor, idx = d, i
    if melhor <= tol:
        return [a, b]
    return simplificar(pts[: idx + 1], tol)[:-1] + simplificar(pts[idx:], tol)


# o tronco que termina no tanque, no motor de partida ou no interruptor da ré fica dentro da caixa dessas peças
EXTRA_CHICOTE = {"C": {"isenta": ["tanque"]}, "G": {"isenta": ["tanque"]}, "H": {"isenta": ["tanque"], "pontas_em": ["cambio"]},
                 "L": {"isenta": ["bloco"]}}
PN_CHICOTE = {"E": ["52274960"], "F": ["94649293"], "G": ["52274947"], "D": ["94603335"], "H": ["07325886"]}
por_circuito = {}
for f in CHICOTE["fios"]:
    por_circuito.setdefault(f["circuito"], []).append(f)
for c, fios in sorted(por_circuito.items()):
    # nos vidros o fio do motor vai até o batente (o resto é o chicote da porta): o tronco é o da alimentação
    f = max((f for f in fios if not f["para"].startswith("motor_vidro_")), key=lambda f: comprimento(f["pontos"]))
    pts = [[round(v, 1) for v in p] for p in simplificar([list(p) for p in f["pontos"]], 110)]
    if f"chicote_{c}" not in IDS:
        continue
    L.append(linha(f"chicote_{c}", f"Chicote: tronco do circuito {c}", "chicote", "chicote", 8, f["de"], f["para"], pts, 12, modo="canto", fluxo=
                   dict(tipo="chicote", circuito=c), material="fios de cobre em fita e corrugado", pn=PN_CHICOTE.get(c, []),
                   circuito=c, cor="#16181b", conectores=False, presilhas=[], **EXTRA_CHICOTE.get(c, {})))

# pontos afastados dos obstáculos pelo tools/lote16c_ajustar.mjs (só os troncos do chicote)
AJUSTES = R / "data" / "linhas_ajustes.json"
if AJUSTES.exists():
    ajustes = json.loads(AJUSTES.read_text(encoding="utf-8"))["linhas"]
    for l in L:
        if l["id"] in ajustes:
            l["pontos"] = ajustes[l["id"]]

# ---------------------------------------------------------------- validação
ids_ok = IDS | set(COMPONENTES)
erros = []
vistos = set()
for l in L:
    if l["id"] in vistos:
        erros.append(f"id repetido {l['id']}")
    vistos.add(l["id"])
    for ponta in ("origem", "destino"):
        if l[ponta] not in ids_ok:
            erros.append(f"{l['id']}: {ponta} {l[ponta]} não existe")
    for pn in l["pn_gm"]:
        if pn not in APLICAM:
            erros.append(f"{l['id']}: pn {pn} não é modelável/aplicável")
    for p in l["presilhas"]:
        if p["peca"] not in ids_ok:
            erros.append(f"{l['id']}: presilha em peça {p['peca']} que não existe")
        for pn in p.get("pns", []):
            if pn not in APLICAM:
                erros.append(f"{l['id']}: pn de presilha {pn} não é modelável/aplicável")
if erros:
    print("\n".join(erros))
    sys.exit(1)

SAIDA.write_text(json.dumps(dict(
    gerado_por="tools/lote16c.py",
    _comentario="Linhas (tubos, mangueiras, cabos e chicote). mm, referencial do carro (x frente, y cima, +z direita). Posições e "
                "traçados estimados a partir das caixas das peças; os componentes ausentes do parts.json estão em 'componentes'.",
    folga_mm=3, amostra_mm=10, ponta_mm=40,
    nao_se_aplicam=["canister", "separador de vapor"],
    componentes=COMPONENTES,
    linhas=L,
), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
total = sum(comprimento(l["pontos"]) for l in L)
pns = sorted({pn for l in L for pn in l["pn_gm"]} | {pn for l in L for p in l["presilhas"] for pn in p.get("pns", [])})
print(f"{len(L)} linhas, {len(COMPONENTES)} componentes, {total/1000:.1f} m de pontos, {len(pns)} números GM")
