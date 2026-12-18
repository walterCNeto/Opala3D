"""Lote 19: interior (painel de instrumentos, comandos, console, bancos, cintos, forrações) - peças procedurais.

Uso:  node tools/lote19_malhas.mjs      antes (altura de baixo do teto -> data/interior_malhas.json)
      python tools/lote19.py            formas (data/interior.json) e o sistema "interior" em data/parts.json
      node tools/lote19_exportar.mjs    mede cada forma (limites) e escreve blender/_check/interior_ext.glb
      python tools/lote19.py            de novo, com os limites

Mesma estrutura do lote 18 (tools/lote18.py): cada peça é uma lista de primitivas de src/acabamento_geom.ts, em mm, no
referencial do carro (x frente, y cima, +z direita), só o lado E; o D é o espelho. O que se mexe (ponteiros, banco, manivela,
porta-luvas, luzes-espia) tem `anim` por grupo: a fonte de cada um está em src/interior.ts e a conta em src/interior_transf.ts.
O catálogo (data/catalogo_gm.json, privado) só entra na conferência dos números: o JSON gravado traz só números e itens.
O número GM só é ligado quando o catálogo dá UM número para o item (e o lado); peça colorida (cinza/azul/marrom) fica sem número,
já que a cor do forro deste carro não está nos dados. Nada aqui reproduz logotipo de marca: só texto genérico.
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lote18 as L  # noqa: E402  (carrega o catálogo e as ferramentas de número GM; não escreve nada)

R = L.R
PARTS = L.PARTS
SAIDA = R / "data" / "interior.json"
MALHAS = json.loads((R / "data" / "interior_malhas.json").read_text(encoding="utf-8"))
ANT = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {"limites": {}}
LIMITES = ANT.get("limites", {})
SISTEMA = {"id": "interior", "nome": "Interior"}
caixa, cil, esfera, rev, ext, texto = L.caixa, L.cil, L.esfera, L.rev, L.ext, L.texto
pn_unico, item_ref, ponto, lados = L.pn_unico, L.item_ref, L.ponto, L.lados

PECAS = []
RAD = math.pi / 180


def peca(pid, nome, secao, prims, *, pn=None, pn_d=None, itens=None, abertura=None, pontos=None, espelhar=None,
         funcao=None, anim=None, hospedeiro=None, explode=None):
    lado_e = pid.endswith("_e")
    d = {"id": pid, "nome": nome, "secao_gm": secao, "prims": prims}
    if anim:
        d["anim"] = anim
    if pn:
        d["pn_gm"] = [pn[0]]
        itens = [pn[1]] + [i for i in (itens or []) if i != pn[1]] if pn[1] else itens
    if lado_e:
        d["pn_gm_d"] = [pn_d[0]] if pn_d else []
        if pn_d and pn_d[1]:
            itens = (itens or []) + [i for i in [pn_d[1]] if i not in (itens or [])]
    itens = [i for i in (itens or []) if i]
    if itens:
        d["itens_gm"] = itens
    if abertura:
        d["abertura"] = abertura
    if pontos:
        d["pontos_fixacao"] = pontos
    if funcao:
        d["funcao"] = funcao
    if hospedeiro:
        d["hospedeiro"] = hospedeiro
    if explode:
        d["explode"] = explode
    d["espelhar"] = lado_e if espelhar is None else espelhar
    PECAS.append(d)
    return d


def g(prim, grupo):
    prim["g"] = grupo
    return prim


# ---------------------------------------------------------------- animação
def rot(fonte, c, eixo, de, ate):
    return {"fonte": fonte, "rot": {"c": [round(v, 1) for v in c], "eixo": eixo, "de": de, "ate": ate}}


def desl(fonte, de, ate):
    return {"fonte": fonte, "desl": {"de": de, "ate": ate}}


def luz(fonte, cor, forca=1.6):
    return {"luz": {"fonte": fonte, "cor": cor, "forca": forca}}


SLIDE = 70.0  # mm de curso do banco para cada lado do meio
RECLINE = 30.0  # graus de reclinação do encosto
PIVO_CAMBIO = [350.0, 514.0, 0.0]  # transmissao.json: cambio.alavanca.pivo
LATERAL, FRENTE = 8.9, 11.3  # transmissao.json: cambio.alavanca.lateral_graus / frente_graus
ALAV = [  # a manopla e a coifa acompanham a alavanca (mesma conta de src/transmissao.ts)
    rot("cambio_lateral", PIVO_CAMBIO, [1, 0, 0], -LATERAL, LATERAL),
    rot("cambio_frente", PIVO_CAMBIO, [0, 0, 1], FRENTE, -FRENTE),
]

# ---------------------------------------------------------------- fontes de dados do carro
TUNEL_Z = 166.5  # meia largura externa da capa do túnel (tunel_assoalho)
TUNEL_TOPO = 534.5
PISO = 300.0
TRAVESSAS = [(540.0, 70.0), (240.0, 70.0), (20.0, 70.0), (-330.0, 90.0), (-840.0, 70.0)]
PAI = "painel_corta_fogo"

# ======================================================================= 1. Painel de instrumentos
PI = "Painel de instrumentos e indicadores"
RP = "Revestimento do painel de instrumentos"

# almofada do painel: casca de vinil em partes (não é um bloco): topo (com janela sobre o quadro), joelheira e frente,
# com a abertura da coluna de direção (z -430..-335) e sem passar do forro das portas (|z| <= 640)
Z_LUVAS = (240.0, 620.0)
Z_COL = (-430.0, -318.0)
PAD_E = [[506, 899], [506, 906], [560, 918], [630, 918], [630, 910], [560, 910]]  # topo, à esquerda do quadro
PAD_C = [[570, 911], [570, 918], [630, 918], [630, 910]]  # topo atrás do quadro
PAD_D = [[486, 890], [486, 902], [506, 908], [560, 918], [630, 918], [630, 910], [560, 910], [506, 900]]  # topo à direita
prims = [
    ext("xy", PAD_E, [0, 0, -640.0], 95.0, "vinil"),  # z -640..-545
    ext("xy", PAD_C, [0, 0, -545.0], 325.0, "vinil"),  # sobre o quadro (z -545..-220), só atrás dele
    ext("xy", PAD_D, [0, 0, -220.0], 860.0, "vinil"),  # z -220..640
    caixa([496.0, 806.0, -535.0], [8.0, 70.0, 210.0], "vinil"),  # joelheira e frente à esquerda da coluna (z -640..-430)
    caixa([496.0, 840.0, -535.0], [8.0, 70.0, 210.0], "vinil"),
    caixa([496.0, 806.0, -131.0], [8.0, 70.0, 374.0], "vinil"),  # frente entre a coluna e o porta-luvas (z -318..56)
    caixa([496.0, 840.0, -131.0], [8.0, 70.0, 374.0], "vinil"),
    caixa([496.0, 806.0, 133.0], [8.0, 70.0, 104.0], "vinil"),
    caixa([496.0, 840.0, 133.0], [8.0, 70.0, 104.0], "vinil"),
]
peca("almofada_painel", "Almofada do painel de instrumentos", RP, prims, espelhar=False, hospedeiro=PAI,
     itens=[item_ref(RP, r"ALMOFADA do painel de instrumentos", 1)],
     funcao="Revestimento acolchoado do painel, em casca (topo, frente e joelheira) com a janela do quadro e a passagem da coluna de direção; o catálogo dá dois números de cor, então o número não é ligado.")

# quadro de instrumentos: visor (capuz) sobre os mostradores; a face dos mostradores fica em x = 494, de frente para o motorista
X_FACE = 494.0
Z_QUADRO = -382.0
peca("moldura_instrumentos", "Moldura dos instrumentos (capuz do quadro)", PI, [
    caixa([525.0, 988.0, Z_QUADRO], [110.0, 6.0, 350.0], "vinil"),
    caixa([472.0, 976.0, Z_QUADRO], [6.0, 32.0, 350.0], "vinil"),
    caixa([525.0, 955.0, Z_QUADRO - 177.0], [110.0, 70.0, 6.0], "vinil"),
    caixa([525.0, 955.0, Z_QUADRO + 177.0], [110.0, 70.0, 6.0], "vinil"),
], pn=pn_unico(PI, r"MOLDURA dos instrumentos", item=3), itens=[item_ref(PI, r"MOLDURA dos instrumentos", 3)], espelhar=False, hospedeiro=PAI,
     pontos=[ponto("08940941", [490.0, 975.0, Z_QUADRO - 60.0], [-1, 0, 0], "M5", 14.0), ponto("08940941", [490.0, 975.0, Z_QUADRO + 60.0], [-1, 0, 0], "M5", 14.0)],
     funcao="Capuz de vinil sobre o quadro: protege os mostradores do sol; a moldura se prende ao aro por dois parafusos.")


def centrado(t, y_base, z_centro, alt, material="marca", x=X_FACE, relevo=-0.7):
    """Texto de bloco centrado em z_centro; a largura é a das letras (4 pontos + 1 de intervalo por letra, na média)."""
    ponto_ = alt / 7.0
    larg = sum((3 if ch in "1I" else 4) + 1 for ch in t.upper()) * ponto_ - ponto_
    return texto(t, [x, y_base, z_centro - larg / 2.0], alt, relevo, material)


def mostrador(cy, cz, r, rotulos, varredura, a0, marcas_finas=0, alt=5.0, raio_texto=None, texto_unico=None):
    """Disco do mostrador, marcas e rótulos. A posição do ponteiro em `a` graus (horário, visto do motorista, 0 = 12 horas):
    z = cz + r sen a, y = cy + r cos a. `rotulos`: [(texto, fração do curso)]."""
    p = [cil([X_FACE + 2.0, cy, cz], [X_FACE, cy, cz], r, "mostrador", seg=40)]
    rt = raio_texto if raio_texto is not None else r - 11.0
    for t, f in rotulos:
        a = (a0 + f * varredura) * RAD
        p.append(g(centrado(t, cy + rt * math.cos(a) - alt / 2.0, cz + rt * math.sin(a), alt), "marcas"))
    for k in range(marcas_finas + 1 if marcas_finas else 0):
        ang = a0 + (k / marcas_finas) * varredura
        a = ang * RAD
        r0, r1 = r - 5.0, r - 1.5
        p.append(g(caixa([X_FACE - 0.4, cy + (r0 + r1) / 2 * math.cos(a), cz + (r0 + r1) / 2 * math.sin(a)], [0.8, r1 - r0, 1.0], "marca", r=[ang, 0, 0]), "marcas"))
    return p


def ponteiro(cy, cz, r, a0, comprimento=None, largura=2.2):
    """Ponteiro na posição zero (`a0` graus); gira em torno do eixo x que passa pelo cubo."""
    c = comprimento if comprimento is not None else r - 6.0
    a = a0 * RAD
    meio = [X_FACE - 2.6, cy + c / 2.0 * math.cos(a), cz + c / 2.0 * math.sin(a)]
    return [
        g(caixa(meio, [1.2, c, largura], "ponteiro", r=[a0, 0, 0]), "ponteiro"),
        g(cil([X_FACE - 2.0, cy, cz], [X_FACE - 5.5, cy, cz], max(3.0, r * 0.1), "plastico", seg=16), "ponteiro"),
    ]


def anim_ponteiro(fonte, cy, cz, varredura):
    return {"ponteiro": {"transf": [rot(fonte, [X_FACE, cy, cz], [1, 0, 0], 0, varredura)]}, "marcas": luz("luz_iluminacao", "#7dffa0", 0.9)}  # iluminação verde, como no quadro do carro (vídeo)


def instrumento(pid, nome, cy, cz, r, rotulos, varredura, a0, fonte, pnpad, item, fina=0, alt=5.0, raio_texto=None, funcao=None, legenda=None, hodometro=False):
    prims = mostrador(cy, cz, r, rotulos, varredura, a0, fina, alt, raio_texto) + ponteiro(cy, cz, r, a0)
    prims.append(cil([X_FACE + 2.0, cy, cz], [X_FACE + 3.0, cy, cz], r, "plastico", seg=40))  # fundo, dentro do aro
    if legenda:
        prims.append(g(centrado(legenda[0], cy + legenda[1], cz, 3.2), "marcas"))
    if hodometro:  # janela do hodômetro abaixo do cubo do ponteiro: fundo escuro e seis dígitos em relevo
        prims.append(caixa([X_FACE - 0.2, cy - 21.0, cz], [0.5, 7.0, 22.0], "plastico"))
        prims.append(g(centrado("000000", cy - 23.4, cz, 4.2), "marcas"))
    peca(pid, nome, PI, prims, pn=pn_unico(PI, pnpad, item=item), itens=[item_ref(PI, pnpad, item)], espelhar=False, hospedeiro=PAI,
         anim=anim_ponteiro(fonte, cy, cz, varredura), funcao=funcao)


CY = 944.0  # o quadro cabe entre o topo da coluna de direção (~903) e a tampa do painel (985)
R_INST = 36.0
# da esquerda para a direita, como no quadro do carro (vídeo): temperatura, combustível, velocímetro (hodômetro) e conta-giros
Z_TEMP, Z_COMB, Z_VEL, Z_TAC = Z_QUADRO - 108.0, Z_QUADRO - 68.0, Z_QUADRO - 2.0, Z_QUADRO + 88.0
instrumento("velocimetro", "Velocímetro (0 a 220 km/h, com hodômetro)", CY, Z_VEL, R_INST,
            [(str(v), v / 220.0) for v in range(20, 221, 20)], 270.0, -135.0, "velocidade", r"VELOC.METRO completo", 8, fina=22,
            alt=4.0, legenda=("KM/H", -26.0), hodometro=True, funcao="A agulha anda com a velocidade estimada: rotação do motor ÷ (relação da marcha × diferencial) × perímetro da roda.")
instrumento("conta_giros", "Conta-giros (0 a 6000 rpm)", CY, Z_TAC, R_INST,
            [(str(v), v / 6.0) for v in range(0, 7)], 270.0, -135.0, "rpm", r"TAC.METRO \(r\.p\.m\. do motor\)$", 6, fina=24,
            legenda=("X1000", -24.0), funcao="A agulha anda com a rotação do motor do simulador (src/motor.ts), com o fundo de escala de 6000 rpm.")
instrumento("indicador_combustivel", "Indicador de combustível", CY + 15.0, Z_COMB, 15.0, [("E", 0.0), ("F", 1.0)], 120.0, -60.0, "combustivel",
            r"INDICADOR do combust.vel", 9, alt=3.4, raio_texto=9.0, funcao="Lê o nível do tanque (boia, circuito C) só com a chave ligada.")
instrumento("indicador_temperatura", "Indicador de temperatura da água", CY + 15.0, Z_TEMP, 15.0, [("C", 0.0), ("H", 1.0)], 120.0, -60.0,
            "temperatura", r"INDICADOR de temperatura", 10, alt=3.4, raio_texto=9.0,
            funcao="Lê a temperatura estimada do arrefecimento (16c) só com a chave ligada (circuito D).")

# aro intermediário: um anel ao redor de cada mostrador, entre o disco e a placa de circuito (x 510)
aros = []
for cy, cz, r in ((CY, Z_VEL, R_INST), (CY, Z_TAC, R_INST), (CY + 15.0, Z_COMB, 15.0), (CY + 15.0, Z_TEMP, 15.0)):
    aros.append(cil([X_FACE + 3.0, cy, cz], [X_FACE - 4.0, cy, cz], r + 3.0, "plastico", ri=r + 0.5, seg=40))
pn_aro = pn_unico(PI, r"ARO INTERMEDI.RIO dos instrumentos", item=2)
peca("aro_instrumentos", "Aro intermediário dos instrumentos", PI, aros, pn=pn_aro, itens=[item_ref(PI, r"ARO INTERMEDI.RIO dos instrumentos", 2)], espelhar=False,
     hospedeiro=PAI,
     pontos=[ponto("94615186", [X_FACE + 3.0, CY + dy, z + dz], [1, 0, 0], "M4", 12.0) for z, dz, dy in ((Z_VEL, -R_INST - 1.7, 0.0), (Z_VEL, 0.0, R_INST + 1.7), (Z_TAC, R_INST + 1.7, 0.0), (Z_TAC, 0.0, R_INST + 1.7))],
     funcao="Anel que separa e emoldura cada mostrador; os quatro parafusos prendem o aro na carcaça.")

# luzes-espia: cada lente liga-se a um passo de circuitos.json (src/interior.ts: LUZES_ESPIA)
POS_LUZES = {  # id -> (y, z, material)
    "oleo": (886.0, Z_TEMP - 5.0, "lente_vermelha"), "carga": (886.0, Z_COMB - 8.0, "lente_vermelha"),
    "farol_alto": (886.0, Z_TAC - 8.0, "lente_azul"), "seta_e": (962.0, Z_QUADRO - 137.0, "lente_verde"), "seta_d": (962.0, Z_QUADRO + 137.0, "lente_verde"),
}
COR_LUZ = {"oleo": "#ff2a1a", "carga": "#ff2a1a", "farol_alto": "#3d7bff", "seta_e": "#34e05a", "seta_d": "#34e05a"}
prims, anim = [], {}
for lid, (y, z, mat) in POS_LUZES.items():
    prims.append(g(cil([X_FACE + 2.0, y, z], [X_FACE - 1.0, y, z], 5.0, mat, seg=14), f"luz_{lid}"))
    anim[f"luz_{lid}"] = luz(f"luz_{lid}", COR_LUZ[lid], 2.2)
peca("luzes_espia_painel", "Luzes-espia do quadro (óleo, carga, luz alta, setas)", PI, prims, espelhar=False, hospedeiro=PAI, anim=anim,
     funcao="Cada lente acende pelo mesmo circuito do carro: óleo (A), carga (M), luz alta (F) e setas (H, piscando); a iluminação dos mostradores é o circuito E.")

# reostato da iluminação do painel (botão)
peca("botao_reostato", "Botão do reostato da luz do painel", PI, [cil([484.0, 890.0, -612.0], [474.0, 890.0, -612.0], 12.0, "vinil", seg=20),
                                                                  cil([474.0, 890.0, -612.0], [472.0, 890.0, -612.0], 9.0, "metal", seg=16)],
     pn=pn_unico(PI, r"REOSTATO da luz do painel", item=12), itens=[item_ref(PI, r"REOSTATO da luz do painel", 12)], espelhar=False, hospedeiro=PAI,
     pontos=[ponto("11049041", [484.0, 890.0, -612.0], [-1, 0, 0], "M4", 10.0, "parafuso_flangeado")])
# comando giratório das luzes (lanternas e faróis), ao lado do reostato e à esquerda do quadro (vídeo); forma genérica, sem símbolos de marca
peca("comando_luzes_giratorio", "Comando giratório das luzes (lanternas e faróis)", PI,
     [cil([486.0, 890.0, -662.0], [474.0, 890.0, -662.0], 15.0, "vinil", seg=24), cil([474.0, 890.0, -662.0], [471.0, 890.0, -662.0], 11.0, "metal", seg=20),
      caixa([472.5, 898.0, -662.0], [2.0, 9.0, 3.0], "marca")],  # o ressalto aponta a posição
     espelhar=False, hospedeiro=PAI,
     funcao="Botão giratório de plástico no painel, à esquerda do quadro: lanternas e faróis (circuito F). O catálogo consultado não traz um número só para ele, então não há número ligado.")

# ======================================================================= 2. Comandos: ar-condicionado, aquecedor, rádio, cinzeiro
DESEMB = "Sistema de desembaçador e aquecedor"
CO = "Console do assoalho"
SOM = "Sistema de som"
# comandos do ar-condicionado e do aquecedor (C64): placa com três alavancas deslizantes e o seletor do ventilador
comandos = [caixa([479.0, 858.0, 50.0], [10.0, 44.0, 200.0], "plastico")]
for k, z in enumerate((-20.0, 10.0, 40.0)):
    comandos.append(caixa([474.0, 858.0, z], [3.0, 30.0, 4.0], "mostrador"))
    comandos.append(caixa([471.0, 850.0 + 4 * k, z], [6.0, 8.0, 10.0], "vinil"))
for z in (95.0, 140.0):
    comandos.append(cil([474.0, 858.0, z], [467.0, 858.0, z], 11.0, "vinil", seg=20))
    comandos.append(cil([467.0, 858.0, z], [466.0, 858.0, z], 9.0, "metal", seg=16))
peca("comandos_climatizacao", "Comandos do ar-condicionado e do aquecedor", CO, comandos, espelhar=False, hospedeiro=PAI,
     pn=pn_unico(CO, r"ALOJAMENTO dos instrumentos do console do ar condicionado", item=3),
     itens=[item_ref(CO, r"ALOJAMENTO dos instrumentos do console do ar condicionado", 3), item_ref(DESEMB, r"ALAVANCA do controle do desemba", 26)],
     pontos=[ponto("11052351", [482.0, 858.0 + dy, 50.0 + dz], [-1, 0, 0], "M4", 12.0) for dy, dz in ((18, -90), (18, 0), (18, 90), (-18, -90), (-18, 0), (-18, 90))],
     funcao="Três alavancas (temperatura, distribuição, recirculação) e o seletor de velocidade do ventilador do evaporador do ar-condicionado.")

# rádio AM/FM com toca-fitas: forma genérica, sem marca nem logotipo
radio = [caixa([478.0, 806.0, 40.0], [14.0, 50.0, 180.0], "plastico"), caixa([470.5, 806.0, 40.0], [1.0, 44.0, 172.0], "mostrador"),
         caixa([470.0, 818.0, 70.0], [1.2, 12.0, 70.0], "lente_verde"),  # mostrador de frequência
         caixa([470.0, 794.0, 70.0], [1.0, 3.0, 70.0], "plastico")]  # entrada da fita
for z in (-30.0, 110.0):
    radio.append(cil([471.0, 806.0, z], [463.0, 806.0, z], 9.0, "vinil", seg=18))
    radio.append(cil([463.0, 806.0, z], [462.0, 806.0, z], 7.0, "metal", seg=14))
peca("radio_am_fm", "Rádio AM-FM com toca-fitas (forma genérica)", SOM, radio, pn=pn_unico(SOM, r"R.DIO AM-FM", item=1), itens=[item_ref(SOM, r"R.DIO AM-FM", 1)],
     espelhar=False, hospedeiro=PAI,
     pontos=[ponto("11052322", [484.0, 806.0 - 20.0, 40.0 + 80.0], [-1, 0, 0], "M5", 14.0)],
     funcao="Rádio e toca-fitas de forma genérica (caixa, mostrador, dois botões e a entrada da fita); sem marca nem logotipo.")

peca("cinzeiro_painel", "Cinzeiro do painel", RP, [caixa([478.0, 806.0, 200.0], [14.0, 44.0, 64.0], "plastico"), caixa([470.5, 806.0, 200.0], [1.0, 36.0, 56.0], "metal")],
     pn=pn_unico(RP, r"CINZEIRO do painel", item=19), itens=[item_ref(RP, r"CINZEIRO do painel", 19)], espelhar=False, hospedeiro=PAI)

# porta-luvas: a caixa fica sob a almofada; a tampa gira em torno da borda de baixo
Y_BAIXO_LUVAS, Y_CIMA_LUVAS = 786.0, 886.0
caixa_luvas = [
    caixa([555.0, Y_BAIXO_LUVAS, 430.0], [142.0, 4.0, 380.0], "vinil"),  # fundo
    caixa([624.0, 836.0, 430.0], [4.0, 100.0, 380.0], "vinil"),  # parede de trás
    caixa([555.0, 836.0, Z_LUVAS[0] + 6.0], [142.0, 100.0, 4.0], "vinil"),  # lados
    caixa([555.0, 836.0, Z_LUVAS[1] - 6.0], [142.0, 100.0, 4.0], "vinil"),
]
peca("caixa_porta_luvas", "Caixa do porta-luvas", RP, caixa_luvas, espelhar=False, hospedeiro=PAI, itens=[item_ref(RP, r"CAIXA do porta-luvas", 6)],
     pontos=[ponto("11038825", [624.0, 836.0 + dy, 430.0 + dz], [1, 0, 0], "M5", 16.0) for dy, dz in ((30, -150), (30, 150), (-30, -150), (-30, 150))],
     funcao="Caixa de vinil embutida sob a almofada, à direita do painel.")
Z_TAMPA = (Z_LUVAS[0] + 12.0, Z_LUVAS[1] - 12.0)
tampa = [caixa([481.0, (Y_BAIXO_LUVAS + 4.0 + Y_CIMA_LUVAS - 2.0) / 2.0, (Z_TAMPA[0] + Z_TAMPA[1]) / 2.0], [6.0, Y_CIMA_LUVAS - Y_BAIXO_LUVAS - 6.0, Z_TAMPA[1] - Z_TAMPA[0]], "vinil"),
         caixa([477.5, 868.0, (Z_TAMPA[0] + Z_TAMPA[1]) / 2.0], [1.5, 6.0, 90.0], "plastico"),  # puxador
         cil([479.0, 856.0, (Z_TAMPA[0] + Z_TAMPA[1]) / 2.0], [476.0, 856.0, (Z_TAMPA[0] + Z_TAMPA[1]) / 2.0], 7.0, "metal", seg=14)]  # fechadura
peca("tampa_porta_luvas", "Tampa do porta-luvas", RP, [g(p, "tampa") for p in tampa], espelhar=False, hospedeiro=PAI, itens=[item_ref(RP, r"TAMPA do porta-luvas", 7)],
     anim={"tampa": {"transf": [rot("portaluvas", [484.0, Y_BAIXO_LUVAS + 4.0, 430.0], [0, 0, 1], 0, 75.0)]}},
     funcao="Gira para baixo em torno da borda de baixo (o botão do painel abre e fecha). O catálogo traz tampas de três cores, então o número não é ligado.")

# ======================================================================= 3. Console, câmbio e freio de estacionamento
perfil_console_frente = [[484, 542], [484, 770], [452, 770], [412, 640], [412, 542]]
perfil_console_tras = [[288, 542], [288, 630], [80, 630], [40, 602], [40, 542]]
# console oco (cascas de 4 mm, aberto embaixo): o chicote dos vidros entra por baixo e sai pela abertura sob a moldura dos interruptores
def chapa(poly, z, h=4.0):
    return ext("xy", poly, [0, 0, z], h, "vinil")


console = [chapa(p, z) for p in (perfil_console_frente, perfil_console_tras) for z in (-105.0, 101.0)]
console += [
    chapa([[480, 620], [484, 620], [484, 770], [480, 770]], -101.0, 202.0),  # face da frente (aberta embaixo de y 620)
    chapa([[452, 766], [480, 766], [480, 770], [452, 770]], -101.0, 202.0),  # topo da frente
    chapa([[412, 640], [452, 770], [456, 770], [416, 640]], -101.0, 202.0),  # face inclinada
    chapa([[412, 620], [416, 620], [416, 640], [412, 640]], -101.0, 202.0),
    chapa([[284, 616], [288, 616], [288, 626], [284, 626]], -101.0, 202.0),  # borda da frente da caixa de trás
    chapa([[250, 626], [288, 626], [288, 630], [250, 630]], -101.0, 202.0),  # topo, à frente da abertura
    chapa([[80, 626], [150, 626], [150, 630], [80, 630]], -101.0, 202.0),  # topo, atrás da abertura
    chapa([[150, 626], [250, 626], [250, 630], [150, 630]], -101.0, 43.0),  # topo, dos lados da abertura
    chapa([[150, 626], [250, 626], [250, 630], [150, 630]], 58.0, 43.0),
    chapa([[40, 598], [80, 626], [80, 630], [40, 602]], -101.0, 202.0),  # rampa de trás
    chapa([[40, 542], [44, 542], [44, 598], [40, 598]], -101.0, 202.0),  # face de trás
    caixa([350.0, 628.0, -82.0], [124.0, 4.0, 46.0], "plastico"), caixa([350.0, 628.0, 82.0], [124.0, 4.0, 46.0], "plastico")]  # pratos da coifa (a abertura central deixa a coifa balançar com a alavanca)
peca("console_assoalho", "Console do assoalho", CO, console, pn=pn_unico(CO, r"CONSOLE no assoalho", item=1), itens=[item_ref(CO, r"CONSOLE no assoalho", 1)],
     espelhar=False, pontos=[ponto("11068913", [440.0, 560.0, dz], [0, 0, 1 if dz > 0 else -1], "M6", 16.0) for dz in (-95.0, 95.0)],
     funcao="Console sobre o túnel, do painel até o pé do banco; deixa a abertura da alavanca de câmbio, coberta pela coifa.")
Y_COIFA = 630.0
coifa = [g(rev([350.0, Y_COIFA, 0.0], [0, 1, 0], [[34, 0], [30, 14], [18, 52], [13, 78]], "vinil", seg=24), "alavanca")]
peca("coifa_alavanca_cambio", "Coifa da alavanca de câmbio", "Alavanca de mudanças da transmissão mecânica de 4 velocidades M20/MY6", coifa, espelhar=False,
     anim={"alavanca": {"transf": ALAV}}, pn=pn_unico("Alavanca de mudanças da transmissão mecânica de 4", r"VEDADOR externo do controle", item=5),
     itens=[item_ref("Alavanca de mudanças da transmissão mecânica de 4", r"VEDADOR externo do controle", 5)],
     funcao="Fole de vinil em torno da alavanca: acompanha o movimento da alavanca (a mesma pose da caixa de câmbio).")
manopla = [g(rev([350.0, 856.0, 0.0], [0, 1, 0], [[14, 0], [20, 10], [27, 30], [25, 52], [14, 66], [0, 68]], "vinil", seg=24), "alavanca")]
peca("manopla_alavanca_cambio", "Manopla da alavanca de câmbio (MY6)", "Alavanca de mudanças da transmissão mecânica de 4 velocidades M20/MY6", manopla,
     espelhar=False, anim={"alavanca": {"transf": ALAV}},
     pn=pn_unico("Alavanca de mudanças da transmissão mecânica de 4", r"MANOPLA da alavanca de mudan", item=2),
     itens=[item_ref("Alavanca de mudanças da transmissão mecânica de 4", r"MANOPLA da alavanca de mudan", 2)])

# vidro elétrico (T18): 4 interruptores no console, em 2 x 2 (fotos video_console_*): a coluna da frente é das portas dianteiras,
# cada linha é de um lado. A foto não diz qual tecla é de qual porta: a atribuição é estimada. Sem marca; o símbolo é genérico.
Y_TECLAS = 630.0
peca("moldura_interruptores_vidro", "Moldura dos interruptores dos vidros (console)", CO, [
    # placa com um furo sob cada coluna de teclas (x 160 a 240, |z| 20 a 48), por onde sobem os fios
    *[caixa([200.0, Y_TECLAS + 1.8, z], [104.0, 3.0, d], "plastico") for z, d in ((0.0, 40.0), (-55.0, 14.0), (55.0, 14.0))],
    *[caixa([x, Y_TECLAS + 1.8, z], [12.0, 3.0, 28.0], "plastico") for x in (154.0, 246.0) for z in (-34.0, 34.0)],
    caixa([200.0, Y_TECLAS + 4.0, 0.0], [18.0, 1.0, 18.0], "mostrador"),  # tampa cega do meio
], espelhar=False, hospedeiro="tunel_assoalho", funcao="Moldura com os quatro interruptores dos vidros, atrás da alavanca de câmbio. O catálogo não dá número para os interruptores de console.")
for pos, x, nome in (("diant", 224.0, "dianteiro"), ("tras", 176.0, "traseiro")):
    fonte = f"comando_vidro:porta_{pos}_e"
    zc = -34.0
    tecla = [g(caixa([x + dx, Y_TECLAS + 10.0, zc], [15.0, 8.0, 22.0], "vinil"), "tecla") for dx in (-8.0, 8.0)]
    # símbolo de janela (contorno) na tecla da frente
    tecla += [g(caixa([x + 8.0 + dx, Y_TECLAS + 14.3, zc + dz], d, "etiqueta"), "tecla")
              for dx, dz, d in ((0, -5, [9.0, 0.4, 1.0]), (0, 5, [9.0, 0.4, 1.0]), (-4.5, 0, [1.0, 0.4, 11.0]), (4.5, 0, [1.0, 0.4, 11.0]))]
    peca(f"interruptor_vidro_{pos}_e", f"Interruptor do vidro {nome} E (console)", CO, tecla, hospedeiro="tunel_assoalho",
         anim={"tecla": {"transf": [rot(fonte, [x, Y_TECLAS + 10.0, zc], [0, 0, 1], -8.0, 8.0)]}},
         funcao="Tecla de balancim: uma ponta sobe o vidro, a outra desce; só tem corrente com a chave em ignição.")

# freio de estacionamento com alavanca no assoalho (catálogo do 1989): sobre o túnel, atrás do console; pivô e catraca ATRÁS, entre os bancos,
# e a manopla aponta para a FRENTE (câmbio e console); puxar = a manopla sobe, em torno do eixo transversal (z) do pivô; o cabo sai da base para trás
FE = "Freio de estacionamento com alavanca no assoalho"
PIVO_FE = [-220.0, 586.0, 0.0]  # pivô atrás, sobre o túnel e à frente da travessa da caixa de câmbio: a manopla solta fica a ~75 mm da traseira do console (x = 40), puxada a ~140 mm
ang0 = 25.0  # graus acima da horizontal, apontando para a frente (+x), com a alavanca solta
CURSO_FE = 30.0  # puxada: gira em torno do eixo transversal (z) do pivô, a manopla sobe
d_fe = (math.cos(ang0 * RAD), math.sin(ang0 * RAD))
pt_fe = lambda t: [PIVO_FE[0] + d_fe[0] * t, PIVO_FE[1] + d_fe[1] * t, 0.0]
PX = PIVO_FE[0]
base_fe = [caixa([PX + 30.0, 548.0, 0.0], [110.0, 12.0, 70.0], "metal"), caixa([PX, 566.0, -26.0], [44.0, 30.0, 6.0], "metal"), caixa([PX, 566.0, 26.0], [44.0, 30.0, 6.0], "metal"),
           caixa([PX + 20.0, 574.0, 0.0], [46.0, 4.0, 40.0], "metal"),  # setor dentado (catraca)
           cil([PX - 20.0, 558.0, 0.0], [PX - 50.0, 555.0, 0.0], 3.5, "metal", seg=8)]  # o cabo sai da base para trás, rumo ao equilibrador
alav_fe = [g(cil(pt_fe(0), pt_fe(165.0), 6.0, "metal", seg=12), "alavanca"), g(caixa([PX, 586.0, 0.0], [30.0, 14.0, 40.0], "metal"), "alavanca")]
FE_ANIM = {"alavanca": {"transf": [rot("freio_mao", PIVO_FE, [0, 0, 1], 0.0, CURSO_FE)]}}  # eixo +z, sentido positivo: a ponta que aponta para a frente sobe
peca("alavanca_freio_estacionamento", "Alavanca do freio de estacionamento (assoalho)", FE, base_fe + alav_fe, espelhar=False, anim=FE_ANIM,
     pn=pn_unico(FE, r"ALAVANCA do freio c/haste", item=1), itens=[item_ref(FE, r"ALAVANCA do freio c/haste", 1), item_ref(FE, r"SETOR da alavanca do freio", 11)],
     pontos=[ponto("11073021", [PX + 30.0 + dx, 553.0, 0.0], [0, -1, 0], "M8", 18.0) for dx in (-40.0, 40.0)],
     funcao="Alavanca sobre o túnel, entre os bancos, com o pivô e o setor dentado atrás e a manopla para a frente: puxar a trava as sapatas pelo cabo equilibrador (cabo_freio_estac), que sai da base para trás.")
peca("manopla_freio_estacionamento", "Manopla da alavanca do freio de estacionamento", FE,
     [g(cil(pt_fe(165.0), pt_fe(205.0), 15.0, "vinil", seg=16), "alavanca"), g(cil(pt_fe(205.0), pt_fe(211.0), 11.0, "plastico", seg=16), "alavanca")],
     espelhar=False, anim=FE_ANIM, pn=pn_unico(FE, r"MANOPLA da alavanca do freio", item=2), itens=[item_ref(FE, r"MANOPLA da alavanca do freio", 2)])

# ======================================================================= 4. Bancos, cintos
BD = "Banco dianteiro"
BT = "Banco traseiro"
CB = "Cinto de segurança"
ZC = -380.0  # eixo do banco do motorista
Z0, Z1 = ZC - 200.0, ZC + 200.0  # largura do assento: 400 mm (o túnel, com o carpete, acaba em z = -162)
H = [-240.0, 520.0]  # dobradiça do encosto
RAKE = 12.0  # inclinação do encosto em repouso
u_enc = (-math.sin(RAKE * RAD), math.cos(RAKE * RAD))
pt_enc = lambda t, z=ZC: [H[0] + u_enc[0] * t, H[1] + u_enc[1] * t, z]
SLIDE_T = desl("banco_posicao", [-SLIDE, 0, 0], [SLIDE, 0, 0])
REC_T = rot("banco_reclinacao", [H[0], H[1], ZC], [0, 0, 1], 0.0, RECLINE)
perfil_assento = [[-240, 438], [135, 452], [165, 495], [160, 525], [70, 532], [-120, 520], [-240, 526]]
assento = [g(ext("xy", perfil_assento, [0, 0, Z0], Z1 - Z0, "tecido"), "assento")]
for x in (-160.0, 60.0):  # pés do assento, sobre o trilho
    for z in (ZC - 120.0, ZC + 95.0):
        assento.append(g(caixa([x, 410.0, z], [34.0, 56.0, 26.0], "metal"), "assento"))
encosto = [g(caixa(pt_enc(310.0), [96.0, 600.0, Z1 - Z0 - 20.0], "tecido", r=[0, 0, RAKE]), "encosto"),
           g(caixa(pt_enc(40.0), [110.0, 60.0, Z1 - Z0], "tecido", r=[0, 0, RAKE]), "encosto")]  # base do encosto, na dobradiça
for z in (Z0 + 14.0, Z1 - 14.0):  # abas laterais do encosto
    encosto.append(g(caixa(pt_enc(330.0, z), [118.0, 590.0, 26.0], "tecido", r=[0, 0, RAKE]), "encosto"))
peca("banco_dianteiro_e", "Banco dianteiro E (assento e encosto)", BD, assento + encosto, hospedeiro=None,
     itens=[item_ref(BD, r"ASSENTO do banco dianteiro", 1), item_ref(BD, r"ENCOSTO do banco dianteiro", 3)],
     anim={"assento": {"transf": [SLIDE_T]}, "encosto": {"transf": [REC_T, SLIDE_T]}},
     funcao="Assento e encosto; o assento corre ±70 mm nos trilhos e o encosto reclina até 30°. O catálogo traz o conjunto em cores, sem número único.")
cabeca = [g(caixa(pt_enc(690.0), [64.0, 110.0, 200.0], "tecido", r=[0, 0, RAKE]), "cabeca"),
          *[g(cil(pt_enc(600.0, ZC + dz), pt_enc(635.0, ZC + dz), 5.0, "cromo", seg=10), "cabeca") for dz in (-55.0, 55.0)]]
peca("apoio_cabeca_diant_e", "Apoio de cabeça do banco dianteiro E", BD, cabeca, itens=[item_ref(BD, r"CAPA do apoio para cabe.a no banco dianteiro", 11)],
     anim={"cabeca": {"transf": [REC_T, SLIDE_T]}},
     funcao="Apoio de cabeça em duas hastes; sobe e desce com o encosto. As capas do catálogo vêm em três cores, então o número não é ligado.")
YT = 336.0  # trilho: de 346 a 372
trilho = []
for z in (ZC - 120.0, ZC + 95.0):
    trilho.append(caixa([-60.0, 352.0, z], [420.0, 12.0, 28.0], "metal"))  # trilho de baixo (fixo)
    trilho.append(g(caixa([-60.0, 366.0, z], [330.0, 14.0, 22.0], "cromo"), "carro"))  # trilho de cima (anda com o assento)
    for x in (-250.0, 130.0):
        trilho.append(caixa([x, 330.0, z], [36.0, 44.0, 30.0], "metal"))  # pés no assoalho
pn_rg = lados(BD.replace("Banco dianteiro", "Regulador do banco dianteiro"), r"REGULADOR do assento do banco dianteiro", item=1)
peca("trilho_banco_diant_e", "Trilho (regulador) do banco dianteiro E", "Regulador do banco dianteiro", trilho, pn=pn_rg[0], pn_d=pn_rg[1],
     itens=[item_ref("Regulador do banco dianteiro", r"REGULADOR do assento do banco dianteiro", 1)], anim={"carro": {"transf": [SLIDE_T]}},
     pontos=[ponto("07329961", [x, 308.0, z], [0, -1, 0], "M8", 18.0) for x in (-250.0, 130.0) for z in (ZC - 120.0, ZC + 95.0)],
     funcao="Dois trilhos: o de baixo é parafusado no assoalho, o de cima anda com o assento (±70 mm).")

# banco traseiro (inteiriço) e porta-pacotes
perfil_rear_assento = [[-770, 615], [-775, 700], [-810, 725], [-1170, 745], [-1190, 712], [-1160, 708], [-1000, 640], [-930, 600]]
perfil_rear_encosto = [[-1180, 745], [-1290, 712], [-1470, 930], [-1435, 1005], [-1365, 1015]]
peca("banco_traseiro", "Banco traseiro (assento e encosto)", BT, [ext("xy", perfil_rear_assento, [0, 0, -565.0], 1130.0, "tecido"),
                                                             ext("xy", perfil_rear_encosto, [0, 0, -565.0], 1130.0, "tecido")],
     pn=pn_unico(BT, r"ENCHIMENTO da estrutura do assento do banco traseiro", item=3), itens=[item_ref(BT, r"ENCHIMENTO da estrutura do assento do banco traseiro", 3)],
     espelhar=False, funcao="Banco inteiriço sobre o degrau do assoalho; o catálogo só tem o enchimento da estrutura com número.")

# cinto de segurança retrátil do banco dianteiro (recolhido junto à coluna B) e o fecho no túnel
Z_PAREDE_B = -706.0
cinta_z = Z_PAREDE_B + 14.0
cinto = [
    caixa([-372.0, 1018.0, cinta_z - 2.0], [34.0, 30.0, 8.0], "cromo"),  # guia da altura (D-ring)
    caixa([-372.0, 405.0, Z_PAREDE_B + 30.0], [58.0, 110.0, 38.0], "plastico"),  # retrator
    caixa([-372.0, 705.0, cinta_z], [46.0, 640.0, 3.0], "cinto"),  # cinta recolhida, de cima a baixo
    caixa([-372.0, 560.0, cinta_z - 3.0], [42.0, 70.0, 5.0], "metal"),  # lingueta
]
peca("cinto_seguranca_e", "Cinto de segurança retrátil do banco dianteiro E", CB, cinto,
     pn=pn_unico(CB, r"CINTO de seguran.a do banco dianteiro retr.til", "e", 1), pn_d=pn_unico(CB, r"CINTO de seguran.a do banco dianteiro retr.til", "d", 1),
     itens=[item_ref(CB, r"CINTO de seguran.a do banco dianteiro retr.til", 1)],
     pontos=[ponto("09288603", [-372.0, 405.0, Z_PAREDE_B + 50.0], [0, 0, 1], "M12", 25.0)],
     funcao="Cinto de três pontos, aqui recolhido: cinta de 46 mm, guia na coluna B, retrator embaixo e lingueta na altura do quadril.")
fecho = [caixa([-200.0, 543.0, -110.0], [50.0, 4.0, 34.0], "metal"), cil([-200.0, 545.0, -110.0], [-206.0, 600.0, -110.0], 5.0, "cinto", seg=8),
         caixa([-208.0, 618.0, -110.0], [34.0, 36.0, 24.0], "plastico"), caixa([-208.0, 638.0, -110.0], [20.0, 3.0, 16.0], "lente_vermelha")]
peca("fecho_cinto_e", "Fecho (ejetor) do cinto de segurança E, no túnel", CB, fecho, itens=[item_ref(CB, r"FECHO ejetor", 17)],
     pontos=[ponto("90040525", [-200.0, 545.0, -110.0], [0, -1, 0], "M12", 22.0)],
     funcao="Fecho ejetor preso ao túnel por um espaçador; o botão vermelho solta a lingueta.")

# ======================================================================= 5. Forrações
EV = "Espelho retrovisor interno, pára-sol e alça do teto"
PD = "Painel de acabamento das portas dianteiras e traseiras"
TETO = MALHAS["teto"]
GX = TETO["x"]
GZ = [-560.0, -480.0, -320.0, -160.0, 0.0, 160.0, 320.0, 480.0, 560.0]
FOLGA_TETO = 14.0
ESP_FORRO = 8.0


def y_forro(i, k):
    """Topo do forro: a altura de baixo do teto menos a folga; nas bordas (z = ±560) o forro desce com a curvatura."""
    col = {-560.0: 1, 560.0: 7}  # as bordas usam a coluna vizinha da grade medida (z = ±480), mais baixa
    z_idx = {-640.0: 0, -480.0: 1, -320.0: 2, -160.0: 3, 0.0: 4, 160.0: 5, 320.0: 6, 480.0: 7, 640.0: 8}
    z = GZ[k]
    base = TETO["y_baixo"][i][z_idx[z] if z in z_idx else col[z]]
    return round(base - FOLGA_TETO - (40.0 if z in col else 0.0), 1)


def y_teto(x, z):
    """Topo do forro em (x, z), por interpolação bilinear da grade (para as peças que ficam sob o forro)."""
    xs = GX
    i = min(range(len(xs) - 1), key=lambda n: 0 if xs[n + 1] <= x <= xs[n] else 1)
    tx = (xs[i] - x) / (xs[i] - xs[i + 1])
    k = min(range(len(GZ) - 1), key=lambda n: 0 if GZ[n] <= z <= GZ[n + 1] else 1)
    tz = (z - GZ[k]) / (GZ[k + 1] - GZ[k])
    f = lambda a, b: y_forro(a, b)
    return (f(i, k) * (1 - tx) * (1 - tz) + f(i + 1, k) * tx * (1 - tz) + f(i, k + 1) * (1 - tx) * tz + f(i + 1, k + 1) * tx * tz)


peca("forro_teto", "Forro do teto", "Acabamento do teto", [{"p": "grade", "x": GX, "z": GZ, "y": [[y_forro(i, k) for k in range(len(GZ))] for i in range(len(GX))],
                                                          "esp": ESP_FORRO, "m": "forro"}],
     espelhar=False, hospedeiro="teto", funcao="Forro de tecido que segue a curvatura do teto, 14 mm abaixo da chapa (medida na lataria própria).")

# painel de porta (E; o D é o espelho): fica rente à estrutura interna da porta e gira com ela
X_PORTA = {"diant": (-310.0, 540.0), "tras": (-880.0, -420.0)}
Z_TRIM = -706.0  # face de dentro do painel da porta (a estrutura interna acaba em -721)
for pos, (x0, x1) in X_PORTA.items():
    xm, comp = (x0 + x1) / 2.0, x1 - x0
    prims = [
        caixa([xm, 640.0, Z_TRIM - 8.0], [comp, 500.0, 16.0], "vinil"),  # forro da porta, de 390 a 890
        caixa([xm, 905.0, Z_TRIM - 6.0], [comp, 30.0, 12.0], "plastico"),  # friso da soleira da janela
        caixa([x0 + comp * 0.62, 665.0, Z_TRIM + 28.0], [comp * 0.36, 46.0, 56.0], "vinil"),  # descansa-braço
        caixa([x0 + comp * 0.62, 696.0, Z_TRIM + 26.0], [comp * 0.30, 14.0, 40.0], "metal"),  # puxador (alça interna)
        caixa([xm, 470.0, Z_TRIM + 16.0], [comp * 0.55, 80.0, 32.0], "vinil"),  # porta-mapas
        caixa([xm, 408.0, Z_TRIM - 6.0], [comp, 22.0, 12.0], "tecido"),  # forração de baixo (carpete da porta)
        cil([x0 + 70.0, 905.0, Z_TRIM - 6.0], [x0 + 70.0, 926.0, Z_TRIM - 6.0], 5.0, "cromo", seg=10),  # pino da trava
        cil([x0 + 70.0, 926.0, Z_TRIM - 6.0], [x0 + 70.0, 936.0, Z_TRIM - 6.0], 7.0, "plastico", seg=10),
        caixa([x0 + 120.0, 765.0, Z_TRIM + 6.0], [70.0, 20.0, 14.0], "cromo"),  # maçaneta interna (alavanca de abrir)
    ]
    peca(f"painel_porta_{pos}_e", f"Painel de acabamento da porta {'dianteira' if pos == 'diant' else 'traseira'} E (com descansa-braço, puxador e trava)", PD, prims,
         abertura=f"porta_{pos}_e", hospedeiro=f"porta_{pos}_estrutura_e", explode=[380.0 if pos == "diant" else -380.0, 0.0, -400.0],
         itens=[item_ref(PD, r"DESCANSA-BRA.O da porta " + ("dianteira" if pos == "diant" else "traseira"), 2 if pos == "diant" else 16)],
         funcao="Forro da porta com descansa-braço, puxador, porta-mapas, pino de trava e a alça interna; as peças de cada cor têm números diferentes, então o número não é ligado.")

# colunas A, B e C: forro das colunas
peca("acabamento_coluna_a_e", "Acabamento da coluna A E", "Painel de acabamento lateral traseiro",
     [caixa([525.0, 1075.0, -622.0], [34.0, 430.0, 8.0], "vinil", r=[0, 0, 49.7])], hospedeiro="coluna_a_e",
     funcao="Forro da coluna do pára-brisa, uma faixa de vinil que segue a inclinação da coluna.")
peca("acabamento_coluna_b_e", "Acabamento da coluna B E", "Painel de acabamento lateral traseiro",
     [caixa([-372.0, 900.0, Z_PAREDE_B + 3.0], [60.0, 560.0, 6.0], "vinil")], hospedeiro="coluna_b_e",
     funcao="Forro da coluna central; o cinto fica preso sobre ele.")
peca("acabamento_coluna_c_e", "Acabamento da coluna C E", "Painel de acabamento lateral traseiro",
     [caixa([-1550.0, 1085.0, -640.0], [440.0, 120.0, 6.0], "vinil", r=[0, 0, 28.0])], hospedeiro="coluna_c_e",
     funcao="Forro da coluna traseira (para-lama traseiro), que segue o desenho da janela.")
peca("painel_lateral_tras_int_e", "Painel de acabamento lateral traseiro E (sobre a caixa de roda)", "Painel de acabamento lateral traseiro",
     [ext("xy", [[-960, 640], [-1700, 640], [-1700, 770], [-1560, 880], [-1250, 880], [-960, 770]], [0, 0, -587.0], 10.0, "vinil")], hospedeiro="painel_lateral_tras_e",
     funcao="Forro sobre a caixa de roda traseira, ao lado do banco.")
peca("porta_pacotes", "Painel de acabamento do porta-pacotes", "Painel de acabamento e isolantes",
     [caixa([-1585.0, 893.0, 0.0], [260.0, 12.0, 1180.0], "forro")], espelhar=False, hospedeiro="painel_superior_traseiro",
     itens=[item_ref("Painel de acabamento e isolantes", r"PAINEL de acabamento do porta-pacotes", 1)],
     funcao="Chapeleira sob o vidro traseiro. As cores marrom e azul têm números diferentes, então o número não é ligado.")

# carpete do assoalho: tiras entre as travessas, sobre o assoalho, as laterais e o topo do túnel
LIVRES = []
proibidos = sorted([(x - w / 2.0 - 8.0, x + w / 2.0 + 8.0) for x, w in TRAVESSAS] + [(-895.0, -770.0)])  # + o suporte traseiro do assoalho
fundidos = []
for a_, b_ in proibidos:
    if fundidos and a_ <= fundidos[-1][1]:
        fundidos[-1] = (fundidos[-1][0], max(fundidos[-1][1], b_))
    else:
        fundidos.append((a_, b_))
lim_sup = 628.0
for a_, b_ in fundidos[::-1]:
    if lim_sup - b_ > 20.0:
        LIVRES.append((b_, lim_sup))
    lim_sup = a_
carpete = []
for (xa, xb) in LIVRES:
    xm, c = (xa + xb) / 2.0, xb - xa
    for s in (-1, 1):
        carpete.append(caixa([xm, PISO + 4.5, s * 346.0], [c, 5.0, 348.0], "carpete"))  # assoalho, entre o túnel e a armação
        carpete.append(caixa([xm, (PISO + TUNEL_TOPO) / 2.0 + 3.0, s * (TUNEL_Z + 4.0)], [c, TUNEL_TOPO - PISO, 5.0], "carpete"))  # lateral do túnel
    if xb < 25.0 or xa > 495.0:
        carpete.append(caixa([xm, TUNEL_TOPO + 3.5, 0.0], [c, 5.0, 2 * (TUNEL_Z + 6.5)], "carpete"))  # topo do túnel (o console cobre o trecho do câmbio)
peca("carpete_assoalho", "Carpete do assoalho (acompanha o túnel)", "Tapetes", carpete, espelhar=False, hospedeiro="tunel_assoalho",
     itens=[item_ref("Tapetes", r"TAPETE do assoalho", 3)],
     funcao="Carpete em tiras entre as travessas: no assoalho, nas laterais e por cima do túnel. O catálogo traz o tapete azul e o preto, então o número não é ligado.")

# para-sóis, retrovisor interno, alças e luz de cortesia
ps_n = lados(EV, r"P.RA-SOL conjunto", item=3)
yv = min(y_teto(x_, z_) for x_ in (150.0, 230.0, 310.0) for z_ in (-570.0, -380.0, -190.0)) - ESP_FORRO - 2.0
peca("para_sol_e", "Pára-sol E", EV, [caixa([230.0, yv - 7.0, -380.0], [160.0, 14.0, 380.0], "forro"), caixa([230.0, yv - 15.0, -380.0], [162.0, 2.0, 382.0], "plastico")],
     pn=ps_n[0], pn_d=ps_n[1], itens=[item_ref(EV, r"P.RA-SOL conjunto", 3)], hospedeiro="teto",
     funcao="Pára-sol rebatido contra o forro; o botão do catálogo não traz o mecanismo, só o conjunto.")
ym = y_teto(318.0, 0.0) - ESP_FORRO
peca("retrovisor_interno", "Espelho retrovisor interno", EV, [cil([326.0, ym, 0.0], [322.0, ym - 40.0, 0.0], 4.0, "metal", seg=8), caixa([316.0, ym - 62.0, 0.0], [18.0, 56.0, 250.0], "plastico"),
                                                           caixa([306.5, ym - 62.0, 0.0], [1.0, 48.0, 238.0], "refletor")],
     espelhar=False, pn=pn_unico(EV, r"ESPELHO retrovisor interno", item=1), itens=[item_ref(EV, r"ESPELHO retrovisor interno", 1)], hospedeiro="teto",
     pontos=[ponto("11037481", [326.0, ym - 1.0, dz], [0, 1, 0], "M5", 12.0) for dz in (-100.0, 0.0, 100.0)],
     funcao="Espelho com haste ao alto do pára-brisa, sob o forro.")
for pos, x, n in (("diant", -120.0, 10), ("tras", -1000.0, 10)):
    yh = min(y_teto(x_, -520.0) for x_ in (x - 90.0, x, x + 90.0)) - ESP_FORRO - 1.0
    peca(f"alca_teto_{pos}_e", f"Alça do teto {'dianteira' if pos == 'diant' else 'traseira'} E", EV,
         [caixa([x - 80.0, yh - 11.0, -520.0], [20.0, 22.0, 18.0], "plastico"), caixa([x + 80.0, yh - 11.0, -520.0], [20.0, 22.0, 18.0], "plastico"),
          caixa([x, yh - 28.0, -520.0], [180.0, 12.0, 16.0], "cinto")], itens=[item_ref(EV, r"AL.A do teto", n)], hospedeiro="teto",
         funcao="Alça de segurança sobre a porta; as cores têm números diferentes, então o número não é ligado.")
peca("lente_luz_cortesia", "Lente da luz de cortesia (luz do teto)", "Fusíveis, relés e interruptores",
     [g(caixa([-420.0, 1332.0, 0.0], [134.0, 4.0, 84.0], "lente_clara"), "lente"), g(caixa([-420.0, 1334.5, 0.0], [140.0, 2.0, 90.0], "plastico"), "moldura")],
     espelhar=False, hospedeiro="teto", anim={"lente": luz("luz_cortesia", "#fff3c4", 1.4)},
     funcao="Lente sob a lâmpada da luz do teto (luz_teto); acende pelo circuito G com uma porta aberta.")


# ---------------------------------------------------------------- escrita
def peca_json(p):
    pid = p["id"]
    d = {"id": pid, "nome": p["nome"]}
    pontos = p.get("pontos_fixacao")
    lim = LIMITES.get(pid)
    if lim:
        mn, mx = lim["min"], lim["max"]
        pos = [round((a_ + b_) / 2, 3) for a_, b_ in zip(mn, mx)]
        dim = [round(max(b_ - a_, 1.0), 3) for a_, b_ in zip(mn, mx)]
    else:
        pos, dim = [0.0, 700.0, 0.0], [100.0, 100.0, 100.0]
    if pontos:
        d["pontos_fixacao"] = [dict(q, pos=[round(c - o, 1) for c, o in zip(q["pos"], pos)]) for q in pontos]
    for k in ("pn_gm", "pn_gm_d", "itens_gm", "funcao", "abertura", "hospedeiro", "explode"):
        if k in p:
            d[k] = p[k]
    d["geo"] = {"tipo": "box", "dim": dim, "pos": pos}
    d["espelhar"] = p["espelhar"]
    d["forma"] = pid
    d["estimado"] = True
    d["secao_gm"] = p["secao_gm"]
    return d


def escrever_parts(novas):
    texto_ = PARTS.read_bytes().decode("utf-8")
    fim = "\r\n" if "\r\n" in texto_ else "\n"
    texto_ = texto_.replace("\r\n", "\n")
    texto_ = re.sub(r',\n    \{\n      "id": "interior",\n.*?\n      \]\n    \}(?=\n  \])', "", texto_, flags=re.S)
    marca = '\n  ],\n  "schema_peca"'
    i = texto_.index(marca)
    texto_ = texto_[:i] + ",\n" + L.bloco(SISTEMA, novas) + texto_[i:]
    json.loads(texto_)
    PARTS.write_bytes(texto_.replace("\n", fim).encode("utf-8"))


# peças que se apoiam em outra e vão com ela no explodido e no Desmontar (campo "hospedeiro")
HOSPEDEIRO = {
    "console_assoalho": "tunel_assoalho", "coifa_alavanca_cambio": "tunel_assoalho", "manopla_alavanca_cambio": "tunel_assoalho",
    "alavanca_freio_estacionamento": "tunel_assoalho", "manopla_freio_estacionamento": "tunel_assoalho", "fecho_cinto_e": "tunel_assoalho",
    "banco_dianteiro_e": "travessa_assoalho_central", "apoio_cabeca_diant_e": "travessa_assoalho_central",
    "trilho_banco_diant_e": "travessa_assoalho_central", "banco_traseiro": "travessa_assoalho_tras",
    "cinto_seguranca_e": "estrutura_abertura_portas_e",
}


def validar():
    for p in PECAS:
        if p["id"] in HOSPEDEIRO and not p.get("hospedeiro"):
            p["hospedeiro"] = HOSPEDEIRO[p["id"]]
    ids = [p["id"] for p in PECAS]
    assert len(ids) == len(set(ids)), "ids repetidos: " + str({i for i in ids if ids.count(i) > 1})
    for p in PECAS:
        grupos = {pr.get("g") for pr in p["prims"]}
        for gname in p.get("anim", {}):
            assert gname in grupos, f"{p['id']}: anim do grupo {gname} sem primitiva"


def main():
    validar()
    formas = {}
    for p in PECAS:
        f = {"prims": p["prims"]}
        if p.get("anim"):
            f["anim"] = p["anim"]
        formas[p["id"]] = f
    novas = [peca_json(p) for p in PECAS]
    escrever_parts(novas)
    out = {
        "versao": 1,
        "descricao": "Formas do interior (lote 19): primitivas lidas por src/acabamento_geom.ts, em mm, só o lado E (o D é o espelho z -> -z), com a animação por grupo (src/interior_transf.ts). Geradas por tools/lote19.py; os limites, por tools/lote19_exportar.mjs.",
        "formas": formas,
        "limites": LIMITES,
    }
    SAIDA.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    com_pn = sum(1 for p in PECAS if p.get("pn_gm"))
    com_pn_d = sum(1 for p in PECAS if p.get("pn_gm_d"))
    fix = sum(len(p.get("pontos_fixacao", [])) for p in PECAS)
    print(f"{len(novas)} peças do interior; {com_pn} com PN (E/central), {com_pn_d} com PN do lado D; {fix} pontos de fixação; limites: {len(LIMITES)}/{len(PECAS)}")


if __name__ == "__main__":
    main()
