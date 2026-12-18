"""Lote 21: elétrica completa (fusíveis, relés, chave, interruptores, chicote com conectores, limpador, lavador, bateria) e o
acumulador do A/C (correção do lote 20).

Uso:  python tools/lote21.py              formas (data/eletrica21.json), constantes (data/eletrica21_cfg.json), os sistemas novos em
                                          data/parts.json e o A/C (acumulador na sucção, tubo de orifício no líquido) em data/linhas.json
      node tools/lote21_exportar.mjs      mede cada forma e escreve blender/_check/eletrica21_ext.glb (para verificar_interferencias.py)
      python tools/lote21.py              de novo, com os limites

Tudo é procedural (nenhuma STL, nenhum glb novo): as formas são primitivas de src/acabamento_geom.ts, em mm, referencial do carro, só
o lado E quando a peça é "_e" (o D é o espelho z -> -z). O catálogo (data/catalogo_gm.json, privado) só confere os números: o JSON
gravado traz só números e itens; o número GM só é ligado quando, entre os itens que aplicam ao carro, a descrição dá UM número.
Nenhuma peça nova é "confirmada": todas `estimado`.
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lote18 as L  # noqa: E402

R = L.R
PARTS = L.PARTS
SAIDA = R / "data" / "eletrica21.json"
CFG_SAIDA = R / "data" / "eletrica21_cfg.json"
LINHAS = R / "data" / "linhas.json"
MECANICA20 = R / "data" / "mecanica20.json"
CIRCUITOS = json.loads((R / "data" / "circuitos.json").read_text(encoding="utf-8-sig"))
CHICOTE = json.loads((R / "data" / "chicote.json").read_text(encoding="utf-8-sig"))
ANT = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {"limites": {}}
LIMITES = ANT.get("limites", {})
_MEC = json.loads(MECANICA20.read_text(encoding="utf-8"))
if "acumulador_ac" in _MEC.get("limites", {}):
    LIMITES["acumulador_ac"] = _MEC["limites"]["acumulador_ac"]
caixa, cil, esfera, rev, ext, texto = L.caixa, L.cil, L.esfera, L.rev, L.ext, L.texto
pn_unico, item_ref, ponto = L.pn_unico, L.item_ref, L.ponto

FUS = "Fusíveis, relés e interruptores"
CHI = "Chicotes e fixações"
LIM = "Motor do limpador do pára-brisa e componentes"
LAV = "Lavador do pára-brisa elétrico e de pé"
BAT = "Bateria e cabos"
ACC = "Compressor e linha do ar condicionado"
ACM = "Montagem do evaporador e condensador do ar condicionado"

SISTEMA = "eletrica"  # o sistema que já existe em data/parts.json (as peças do lote 21 vão para o fim dele)
PECAS = []
RAD = math.pi / 180

# ---------------------------------------------------------------- vetores


def add(*vs):
    return [sum(c) for c in zip(*vs)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def mul(a, k):
    return [x * k for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cruz(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def norma(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = norma(a) or 1.0
    return [x / n for x in a]


def euler(ex, ey, ez):
    """Rotação XYZ em graus (a ordem de girar() em acabamento_geom.ts: x, depois y, depois z) que leva os eixos locais a (ex, ey, ez)."""
    r = [[ex[i], ey[i], ez[i]] for i in range(3)]
    b = -math.asin(max(-1.0, min(1.0, r[2][0])))
    a = math.atan2(r[2][1], r[2][2])
    c = math.atan2(r[1][0], r[0][0])
    return [round(v / RAD, 3) for v in (a, b, c)]


def caixa_o(c, d, ex, ey, m):
    """Caixa de dimensões d (ao longo de ex, ey, ez = ex x ey) centrada em c."""
    ez = cruz(ex, ey)
    p = L.caixa(c, d, m)
    p["r"] = euler(unit(ex), unit(ey), unit(ez))
    return p


def base_perp(w):
    w = unit(w)
    k = [0, 1, 0] if abs(w[1]) < 0.9 else [1, 0, 0]
    u = unit(cruz(k, w))
    return u, unit(cruz(w, u))


def g(prim, grupo):
    prim["g"] = grupo
    return prim


def grupo(prims, nome):
    return [g(p, nome) for p in prims]


def rot(c, eixo, de, ate, fonte):
    return {"fonte": fonte, "rot": {"c": [round(v, 2) for v in c], "eixo": [round(v, 5) for v in eixo], "de": de, "ate": ate}}


def desl(fonte, de, ate):
    return {"fonte": fonte, "desl": {"de": [round(v, 3) for v in de], "ate": [round(v, 3) for v in ate]}}


def montar(pid, nome, sistema, secao, pn, pn_d, itens, pontos, funcao, espelhar):
    lado_e = pid.endswith("_e")
    d = {"id": pid, "nome": nome, "sistema": sistema, "secao_gm": secao}
    if pn:
        d["pn_gm"] = [pn[0]]
        itens = [pn[1]] + [i for i in (itens or []) if i != pn[1]] if pn[1] else itens
    if lado_e and espelhar is not False:
        d["pn_gm_d"] = [pn_d[0]] if pn_d else []
        if pn_d and pn_d[1]:
            itens = (itens or []) + [i for i in [pn_d[1]] if i not in (itens or [])]
    itens = [i for i in (itens or []) if i]
    if itens:
        d["itens_gm"] = itens
    if pontos:
        d["pontos_fixacao"] = pontos
    if funcao:
        d["funcao"] = funcao
    d["espelhar"] = lado_e if espelhar is None else espelhar
    return d


def peca(pid, nome, sistema, secao, prims, *, pn=None, pn_d=None, itens=None, pontos=None, espelhar=None, funcao=None, anim=None):
    d = montar(pid, nome, sistema, secao, pn, pn_d, itens, pontos, funcao, espelhar)
    d["prims"] = prims
    if anim:
        d["anim"] = anim
    PECAS.append(d)
    return d


# ======================================================================= 1. Caixa de fusíveis (fig. 366)
# A caixa e as 9 lâminas já estão no opala_detalhe.glb (caixa_fusiveis, fusivel_N dentro dela): aqui entram a amperagem em relevo sobre cada
# lâmina, o filete do fusível (que "queima": some e aparece a marca escura), a tampa que abre e os relés.
SF = SISTEMA
Z0, PASSO_Z = -694.5, 15.1  # centro (z) da primeira lâmina e passo entre as lâminas do glb
FACE_X = 558.0  # a face das lâminas, voltada para o habitáculo (-x)
AMPERES = [15, 5, 15, 15, 10, 15, 15, 5, 5]
# A caixa dos circuitos (data/circuitos.json) traz duas amperagens nas posições 1, 4 e 5; o carro leva a buzina dupla (15 A) e não leva
# desembaçador traseiro (10 A no acendedor): a escolha fica registrada em AMPERES_NOTA.
PN_FUSIVEL = {10: "07345600", 15: "07362488", 25: "07362489"}  # o catálogo traz um número por amperagem; o de 5 A é só da partida a frio
LARGURA_DIGITO = {"1": 3, "0": 4, "5": 4, "2": 4}


def largura_texto(t, ponto_mm):
    pts = sum(LARGURA_DIGITO[c] + 1 for c in t) - 1
    return pts * ponto_mm


for i, amp in enumerate(AMPERES):
    n = i + 1
    z = Z0 + PASSO_Z * i
    alt = 5.4
    pt = alt / 7
    txt = str(amp)
    prims = [
        texto(txt, [FACE_X, 697.0, z - largura_texto(txt, pt) / 2], alt, -0.7, "etiqueta"),
        g(caixa([FACE_X - 0.2, 700, z], [0.4, 46, 1.8], "filete"), "filete"),
        g(caixa([FACE_X - 0.2, 686.5, z], [0.4, 12, 3.2], "carbonizado"), "queima"),
        g(caixa([FACE_X - 0.2, 677.5, z], [0.4, 8, 1.8], "filete"), "queima"),
        g(caixa([FACE_X - 0.2, 722.5, z], [0.4, 8, 1.8], "filete"), "queima"),
        g(caixa([FACE_X - 0.2, 701, z], [0.4, 12, 3.2], "carbonizado"), "queima"),
    ]
    # filete inteiro (a lâmina conduz) vs. queimado: o filete vai para dentro da lâmina e a marca escura (com as duas pontas) vem para fora
    f = f"queimado:{n}"
    anim = {"filete": {"transf": [desl(f, [0, 0, 0], [3, 0, 0])]}, "queima": {"transf": [desl(f, [3, 0, 0], [0, 0, 0])]}}
    pn = (PN_FUSIVEL[amp], item_ref(FUS, rf"FUS.VEL da instala.{{1,3}}o el.trica \({amp} amp", 4)) if amp in PN_FUSIVEL else None
    peca(f"marca_fusivel_{n}", f"Fusível {n} ({amp} A): amperagem e filete", SF, FUS, prims, pn=pn, anim=anim, espelhar=False,
         itens=[item_ref(FUS, r"FUS.VEL da instala", 4)],
         funcao=f"Lâmina {n} da caixa, de {amp} A, com a amperagem em relevo. Quando a corrente passa do valor, o filete derrete e o circuito dela fica sem corrente.")

# tampa: placa em L (a lâmina do pisca fica logo acima à direita da caixa e a tampa fecha por baixo dela), articulada na borda de baixo
HX = 553.5  # eixo da dobradiça (x) e y da borda de baixo
HY = 658.0
tampa = [
    caixa([HX - 0.5, HY + 34.0, -634], [6.0, 68.0, 140], "plastico"),  # placa principal y 658 a 726
    caixa([HX - 0.5, HY + 72.0, -655.0], [6.0, 8.0, 100], "plastico"),  # extensão que cobre o topo das lâminas, sem alcançar o pisca
    caixa([HX - 4.0, HY + 40.0, -634], [1.0, 40.0, 110], "cinza"),  # moldura em relevo
]
# a largura do texto FUSIVEIS (letras de 4 pontos, uma de 3)
LARG = {"F": 4, "U": 4, "S": 4, "I": 3, "V": 4, "E": 4}
LARG_FUS = (sum(LARG[c] + 1 for c in "FUSIVEIS") - 1) * (6.0 / 7)
tampa.append(texto("FUSIVEIS", [HX - 4.5, HY + 28, -634 - LARG_FUS / 2], 6.0, -0.6, "etiqueta"))
tampa += [cil([HX, HY, -702], [HX, HY, -566], 2.2, "metal")]  # pino da dobradiça
peca("tampa_caixa_fusiveis", "Tampa da caixa de fusíveis", SF, FUS, grupo(tampa, "tampa"), espelhar=False,
     anim={"tampa": {"transf": [rot([HX, HY, -634], [0, 0, 1], 0, 80, "caixa_aberta")]}},
     funcao="Fecha as lâminas; articulada na borda de baixo, abre para o lado do motorista. No catálogo a caixa vem com tampa (o número da caixa já a inclui).")

# relés: placa presa à caixa, sob ela, com dois relés (A/C e farol de neblina); o do pisca e o da buzina já são peças do lote 14
PLACA_X0, PLACA_X1 = 557.5, 563.0
peca("suporte_reles", "Suporte dos relés (sob a caixa de fusíveis)", SF, FUS,
     [caixa([(PLACA_X0 + PLACA_X1) / 2, 622.0, -652], [PLACA_X1 - PLACA_X0, 32, 80], "metal"),
      *[caixa([PLACA_X0 - 0.5, 622.0, zz], [1.0, 5, 3], "latao") for zz in (-683, -667, -637, -621)]], espelhar=False,
     funcao="Placa de chapa aparafusada sob a caixa de fusíveis, com os soquetes dos relés auxiliares.")


def rele(pid, nome, z, led_fonte, pn, texto_rele):
    x0 = PLACA_X0 - 0.5
    prims = [
        caixa([x0 - 11, 622.0, z], [22, 29, 26], "rele"),
        caixa([x0 - 22.2, 622.0, z], [0.4, 21, 18], "etiqueta"),
        *[caixa([x0 - 0.5, 622.0 + dy, z + dz], [1, 2, 1.5], "latao") for dy, dz in ((8, -8), (8, 8), (-8, -4), (-8, 4))],
        g(cil([x0 - 11, 637.0, z], [x0 - 11, 639.0, z], 3.0, "lente_verde", seg=12), "led"),
    ]
    peca(pid, nome, SF, FUS, prims, pn=pn, espelhar=False, anim={"led": {"luz": {"fonte": led_fonte, "cor": "#3cff7a", "forca": 2.0}}},
         funcao=texto_rele)


rele("rele_ar_condicionado", "Relé do ar-condicionado", -668, "rele:ac", pn_unico(FUS, r"REL. do ar condicionado", item=12),
     "Com o A/C ligado, a corrente pequena do termostato fecha este relé, que alimenta a bobina da embreagem do compressor (corrente maior que a de um interruptor aguentaria).")
rele("rele_farol_neblina", "Relé do farol de neblina", -636, "rele:neblina", pn_unico(FUS, r"REL. do farol de neblina", item=8),
     "Liga os faróis de neblina com a corrente que um interruptor pequeno não suportaria. O carro deste projeto não tem os faróis de neblina modelados: só o relé aparece.")

# vidro elétrico (T18): relé temporizador e disjuntor térmico, sob a placa dos relés
CHI_PN = pn_unico("Chicotes e fixações", r"DISJUNTOR t.rmico", item=28)
peca("rele_vidro_eletrico", "Relé temporizador dos vidros elétricos", SF, FUS,
     [caixa([548.0, 576.0, -652.0], [26, 30, 30], "rele"), caixa([560.5, 590.0, -652.0], [2.0, 24, 14], "metal")],
     pn=pn_unico(FUS, r"REL. tempor. lev. vidro", item=19), itens=[item_ref(FUS, r"REL. tempor. lev. vidro", 19)], espelhar=False,
     funcao="Alimenta os interruptores dos vidros com a chave em ignição.")
peca("disjuntor_vidro", "Disjuntor térmico dos vidros elétricos (par)", SF, "Chicotes e fixações",
     [*[caixa([556.0, 576.0, z], [20, 26, 16], "metal") for z in (-678.0, -696.0)], caixa([567.0, 590.0, -687.0], [2.0, 24, 36], "metal")],
     pn=CHI_PN, itens=[item_ref("Chicotes e fixações", r"DISJUNTOR t.rmico", 28)], espelhar=False,
     funcao="Abre o circuito dos motores quando a corrente passa do limite (vidro preso) e fecha de novo ao esfriar. São dois no catálogo, para o vidro e a trava.")

# ======================================================================= 2. Interruptores e comandos (fig. 366)
# chave de ignição: a chave (cabeça e lâmina) gira no cilindro do glb (eixo z, face para +z em z = -329,5, centro x 480, y 882)
LX, LY, LZ = 480.0, 882.0, -329.5
chave = [
    caixa([LX, LY, LZ + 3.5], [5, 17, 7.0], "metal"),  # lâmina
    caixa([LX, LY, LZ + 6.0], [3, 7, 1.0], "metal"),
    ext("xy", [[-9, -3], [9, -3], [9.5, 6], [8, 14], [0, 17], [-8, 14], [-9.5, 6]], [LX, LY, LZ + 7.0], 5.0, "plastico"),
    cil([LX, LY + 11, LZ + 7.0], [LX, LY + 11, LZ + 12.0], 3.0, "metal", seg=10),
]
peca("chave_ignicao_chave", "Chave de ignição (na posição)", SF, FUS, grupo(chave, "chave"), espelhar=False,
     anim={"chave": {"transf": [rot([LX, LY, LZ], [0, 0, 1], 0, 90, "chave_posicao")]}},
     funcao="Gira o cilindro: desligada, acessórios, ignição e partida (esta volta sozinha à ignição quando se solta). O cilindro e o número estão na peça Chave de ignição.")

# interruptor da luz de freio (no pedal): o pino é empurrado pelo braço do pedal
peca("atuador_luz_freio", "Pino do interruptor da luz de freio", SF, FUS,
     [g(cil([545.0, 768.0, -425.0], [537.0, 768.0, -425.0], 3.0, "metal", seg=10), "pino"), g(cil([537.0, 768.0, -425.0], [535.0, 768.0, -425.0], 4.5, "latao", seg=10), "pino")],
     espelhar=False,
     anim={"pino": {"transf": [desl("freio_pedal", [0, 0, 0], [-6, 0, 0])]}},
     funcao="O braço do pedal solta o pino do interruptor quando o pedal volta; ao pisar, o pino sai e o contato fecha, acendendo as lanternas de freio. O número GM é do interruptor inteiro (peça Interruptor da luz de freio).")
# interruptor da luz de ré: no câmbio, a garra da marcha à ré empurra o pino
peca("atuador_re", "Pino do interruptor da luz de ré", SF, FUS,
     [g(cil([430.0, 420.0, -93.0], [430.0, 420.0, -86.0], 3.5, "metal", seg=10), "pino")], espelhar=False,
     anim={"pino": {"transf": [desl("re_engatada", [0, 0, 0], [0, 0, -4])]}},
     funcao="Com a ré engatada o garfo empurra o pino para dentro do interruptor e o circuito dos faróis de ré fecha.")
# interruptor de porta (luz de cortesia): o pino sai com a porta aberta
peca("pino_interruptor_porta_e", "Pino do interruptor de porta E", SF, FUS,
     [g(cil([-367.0, 640.0, -830.0], [-367.0, 640.0, -836.0], 4.5, "borracha", seg=12), "pino"),
      g(cil([-367.0, 640.0, -836.0], [-367.0, 640.0, -838.0], 5.5, "metal", seg=12), "pino")],
     anim={"pino": {"transf": [desl("porta_aberta", [0, 0, 0], [0, 0, -6])]}},
     funcao="A porta fechada empurra o pino e o contato abre; com a porta aberta o pino sai, o contato fecha à massa e a luz do teto acende.")

# ======================================================================= 3. Chicote: conectores, passa-fios e presilhas (fig. 371)
SC = SISTEMA
LINHAS_J = json.loads(LINHAS.read_text(encoding="utf-8-sig"))
TRONCOS = {l["id"].split("_")[1]: l for l in LINHAS_J["linhas"] if l["sistema"] == "chicote"}
LEGENDA = CHICOTE["legenda"]
# o código do fio é de fato um fio (e não "bloco", "carcaça"…)
CODIGO = re.compile(r"^[A-Z]{2}(/[A-Z]{2})*$")


def codigos(circuito, componente):
    c = next(x for x in CIRCUITOS["circuitos"] if x["id"] == circuito)
    out = []
    for cadeia in c["trechos"]:
        for p in cadeia:
            if componente in (p["de"], p["para"]) and CODIGO.match(p["fio"]) and p["fio"] in LEGENDA and p["fio"] not in out:
                out.append(p["fio"])
    return out


def mat_fio(codigo):
    return "fio_" + codigo.replace("/", "_")


PN_CONECTOR = {"chave_ignicao": pn_unico(FUS, r"CONETOR do interruptor de igni", item=6)}
COMPONENTE_NOME = {c: v["nome"] for c, v in CIRCUITOS["componentes"].items()}


def conector(circuito, k, comp, ponto_fim, dir_fora):
    """Conector na ponta k (1 ou 2) do tronco: corpo plástico com a trava, pinos, e os fios saindo para trás com a cor do código."""
    d = unit(dir_fora)
    u, v = base_perp(d)
    corpo_c = sub(ponto_fim, mul(d, 11.0))
    prims = [
        caixa_o(corpo_c, [14, 13, 10], d, u, "conector"),
        caixa_o(add(corpo_c, mul(v, 5.5)), [10, 3, 4], d, u, "conector"),  # trava
        caixa_o(sub(ponto_fim, mul(d, 3.4)), [3, 11, 8], d, u, "latao"),  # pinos na boca
    ]
    cods = codigos(circuito, comp)[:4]
    for i, c in enumerate(cods):
        off = add(mul(u, (i - (len(cods) - 1) / 2) * 3.0), mul(v, 0.0))
        a = add(sub(ponto_fim, mul(d, 17)), off)
        b = add(sub(ponto_fim, mul(d, 29)), mul(off, 0.4))
        prims.append(cil(a, b, 1.45, mat_fio(c), seg=8))
    pid = f"conector_{circuito}_{k}"
    pn = PN_CONECTOR.get(comp)
    peca(pid, f"Conector do chicote {circuito} em {COMPONENTE_NOME.get(comp, comp)}", SC, CHI, prims, espelhar=False, pn=pn,
         itens=[item_ref(FUS, r"CONETOR", 6)] if pn else None,
         funcao=f"Plugue na ponta do tronco do circuito {circuito}, ligado a {COMPONENTE_NOME.get(comp, comp)}; os fios têm as cores do circuitos.json ({', '.join(cods) or 'massa'}).")


for circ, tr in sorted(TRONCOS.items()):
    p = tr["pontos"]
    conector(circ, 1, tr["origem"], p[0], sub(p[0], p[1]))
    conector(circ, 2, tr["destino"], p[-1], sub(p[-1], p[-2]))

# passa-fios: onde o tronco cruza uma chapa (corta-fogo, avental dianteiro, painel traseiro)
PLANOS = {"corta_fogo": (641.5, "painel_corta_fogo"), "avental": (2083.0, "avental_diant"), "traseiro": (-2555.0, "painel_traseiro")}
# o ponto onde o tronco cruza o plano (y, z) e a direção do tronco ali
PASSA = []
for circ, tr in sorted(TRONCOS.items()):
    p = tr["pontos"]
    for nome, (xp, _) in PLANOS.items():
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            if (a[0] - xp) * (b[0] - xp) < 0:
                t = (xp - a[0]) / (b[0] - a[0])
                q = [xp, a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])]
                PASSA.append((circ, nome, q, unit(sub(b, a))))
                break


def passa_fio(circ, nome, q, d):
    xp, painel = PLANOS[nome]
    u, v = base_perp(d)
    a, b = sub(q, mul(d, 6)), add(q, mul(d, 6))
    prims = [cil(a, b, 15.0, "borracha", ri=5.0, seg=20), cil(sub(q, mul(d, 8)), sub(q, mul(d, 6)), 19.0, "borracha", ri=5.0, seg=20),
             cil(add(q, mul(d, 6)), add(q, mul(d, 8)), 19.0, "borracha", ri=5.0, seg=20)]
    peca(f"passa_fio_{nome}_{circ}", f"Passa-fio de borracha ({nome.replace('_', '-')}), tronco «{circ}»", SC, CHI, prims, espelhar=False,
         funcao=f"Anel de borracha no furo da chapa ({painel.replace('_', ' ')}) por onde passa o tronco do circuito {circ}: protege os fios do corte e veda a água.")


for item in PASSA:
    passa_fio(*item)

# vedador de passagem (a coluna da porta, no catálogo traz um número só): o do interruptor de porta, com o chicote da luz do teto
# bateria: bandeja e presilhas do pé (a bateria tem uma aba de fixação no pé; os cabos e os terminais já são parte dos cabos do 15)
SA_ = SISTEMA
BX, BY, BZ = 1850.0, 640.0, 550.0  # centro da bateria (glb)
peca("bandeja_bateria", "Bandeja da bateria", SA_, BAT,
     [caixa([BX, BY - 101.5, BZ], [250, 5, 180], "ferro"), caixa([BX, BY - 96, BZ - 90], [250, 8, 4], "ferro"), caixa([BX, BY - 96, BZ + 90], [250, 8, 4], "ferro")],
     espelhar=False, pn=pn_unico(BAT, r"BANDEJA da bateria", item=4), itens=[item_ref(BAT, r"BANDEJA da bateria", 4)],
     funcao="Chapa sob a bateria, com abas que a impedem de deslizar para os lados. Fica presa à carroceria (a bateria é peça do lote 15).")
sz = 1
peca("retentor_bateria", "Retentor do pé da bateria", SA_, BAT,
     [caixa([BX, BY - 92, BZ + sz * 82.5], [60, 5, 14], "ferro"), cil([BX - 18, BY - 99, BZ + sz * 86], [BX - 18, BY - 89, BZ + sz * 86], 3.0, "metal", seg=10),
      cil([BX + 18, BY - 99, BZ + sz * 86], [BX + 18, BY - 89, BZ + sz * 86], 3.0, "metal", seg=10)],
     espelhar=False, pn=pn_unico(BAT, r"RETENTOR da bateria", item=5),
     pontos=[ponto("52272577", [BX - 18, BY - 92, BZ + sz * 86], [0, 1, 0], "5/16", 80.0), ponto("11036681", [BX + 18, BY - 92, BZ + sz * 86], [0, 1, 0], "5/16", None, "porca")],
     funcao="Presilha sobre a aba do pé da bateria: aperta a bateria contra a bandeja com parafuso e porca. O número do catálogo cobre o retentor.")

# ======================================================================= 4. Limpador de para-brisa (fig. 351)
NX, NY = 1.0, 1.2505  # o vidro (lado de baixo): x = -1,2505 y + 1956,4 - 0,000197 z²; N é a normal para fora do carro
_nn = math.hypot(NX, NY)
N = [NX / _nn, NY / _nn, 0.0]
S = [-N[1], N[0], 0.0]  # sentido de subida pelo vidro
Zv = [0.0, 0.0, 1.0]
ORIGEM = [775.2, 960.0, 0.0]  # ponto do plano do braço (12 mm acima do vidro em z = 0) em v = 0
H_VIDRO = -12.0  # o vidro, em z = 0, está 12 mm abaixo do plano do braço
H_MEC = -90.0  # plano do mecanismo (alavancas, hastes), embaixo do painel do cofre
PIV_V = 14.0  # os pivôs ficam abaixo da borda do vidro, sob o painel do curvão (a borda está em v = 39 a 49)
PIV_E, PIV_D = -340.0, 20.0  # z dos pivôs (E: motorista)
R_ALAV = 55.0
PSI_PARK, PSI_MAX = 25.0, 125.0
R_BRACO, R_PAL0, R_PAL1 = 230.0, 100.0, 385.0
CRANK = [300.0, 20.0]  # (u = z, v) do eixo da manivela no plano do mecanismo, sobre o motor


def P3(u, v, w):
    return add(ORIGEM, mul(Zv, u), mul(S, v), mul(N, w))


def pin_alav(u_piv, psi_deg):
    """Pino da alavanca (oposta ao braço): (u, v) no plano; psi do braço contado de +z para S."""
    p = psi_deg * RAD
    return [u_piv - R_ALAV * math.cos(p), PIV_V - R_ALAV * math.sin(p)]


Q_PARK, Q_MAX = pin_alav(PIV_D, PSI_PARK), pin_alav(PIV_D, PSI_MAX)
d_park, d_max = math.dist(CRANK, Q_PARK), math.dist(CRANK, Q_MAX)
L1 = (d_park + d_max) / 2
RC = (d_park - d_max) / 2
ALFA_PARK = math.atan2(Q_PARK[1] - CRANK[1], Q_PARK[0] - CRANK[0])  # no estacionamento o pino da manivela fica entre o eixo e a alavanca (haste mais curta em projeção)


def cinematica(fase):
    """(psi do braço em graus, pino da manivela, pino da alavanca D) para a fase de 0 a 1 (0 = parado)."""
    a = ALFA_PARK + 2 * math.pi * fase
    P = [CRANK[0] + RC * math.cos(a), CRANK[1] + RC * math.sin(a)]
    piv = [PIV_D, PIV_V]
    dx, dy = P[0] - piv[0], P[1] - piv[1]
    d = math.hypot(dx, dy)
    # interseção do círculo da alavanca (R_ALAV) com o da haste (L1) em torno de P
    aa = (R_ALAV ** 2 - L1 ** 2 + d ** 2) / (2 * d)
    h = math.sqrt(max(0.0, R_ALAV ** 2 - aa ** 2))
    base = [piv[0] + aa * dx / d, piv[1] + aa * dy / d]
    cands = [[base[0] + h * dy / d, base[1] - h * dx / d], [base[0] - h * dy / d, base[1] + h * dx / d]]
    best = None
    for Qc in cands:
        psi = math.atan2(-(Qc[1] - PIV_V), -(Qc[0] - PIV_D)) / RAD  # a alavanca aponta para o lado oposto ao braço
        if best is None or abs(psi - (PSI_PARK + PSI_MAX) / 2) < abs(best[0] - (PSI_PARK + PSI_MAX) / 2):
            best = (psi, Qc)
    return best[0], P, best[1]


AMOSTRA = [i / 720 for i in range(721)]
_cin = [cinematica(f) for f in AMOSTRA]
_psi = [c[0] for c in _cin]
FAIXAS = {
    "psi": [min(_psi), max(_psi)],
    "l1_du": [min(c[1][0] for c in _cin) - _cin[0][1][0], max(c[1][0] for c in _cin) - _cin[0][1][0]],
    "l1_dv": [min(c[1][1] for c in _cin) - _cin[0][1][1], max(c[1][1] for c in _cin) - _cin[0][1][1]],
    "l2_du": [min(c[2][0] for c in _cin) - _cin[0][2][0], max(c[2][0] for c in _cin) - _cin[0][2][0]],
    "l2_dv": [min(c[2][1] for c in _cin) - _cin[0][2][1], max(c[2][1] for c in _cin) - _cin[0][2][1]],
}
_beta0 = math.atan2(_cin[0][2][1] - _cin[0][1][1], _cin[0][2][0] - _cin[0][1][0])
_beta = []
for c in _cin:
    b = math.atan2(c[2][1] - c[1][1], c[2][0] - c[1][0]) - _beta0
    _beta.append(math.atan2(math.sin(b), math.cos(b)) / RAD)
FAIXAS["l1_rot"] = [min(_beta), max(_beta)]


def dir_braco(psi_deg):
    p = psi_deg * RAD
    return add(mul(Zv, math.cos(p)), mul(S, math.sin(p)))


def perp_braco(psi_deg):
    p = psi_deg * RAD
    return add(mul(Zv, -math.sin(p)), mul(S, math.cos(p)))


EIXO_GIRO = [-N[0], -N[1], 0.0]  # girar +psi leva +z para S


def barra(ponto_a, ponto_b, larg, esp, normal, m):
    """Barra de a a b (largura no plano, espessura ao longo de `normal`)."""
    d = unit(sub(ponto_b, ponto_a))
    n = unit(normal)
    pl = cruz(n, d)
    c = mul(add(ponto_a, ponto_b), 0.5)
    return caixa_o(c, [norma(sub(ponto_b, ponto_a)), larg, esp], d, pl, m)


def braco_e_palheta(u_piv, lado):
    pivo = P3(u_piv, PIV_V, 0.0)
    d = dir_braco(PSI_PARK)
    braco = [
        barra(add(pivo, mul(d, 0)), add(pivo, mul(d, R_BRACO)), 9.0, 3.0, N, "metal"),
        cil(add(pivo, mul(N, -4)), add(pivo, mul(N, 4)), 9.5, "metal", seg=16),
        cil(add(pivo, mul(N, 4)), add(pivo, mul(N, 8)), 6.5, "metal", seg=6),
        # mola e garra que prendem o braço à palheta
        cil(add(pivo, add(mul(d, R_BRACO - 4), mul(N, -2))), add(pivo, add(mul(d, R_BRACO - 4), mul(N, -3.5))), 4.0, "metal", seg=10),
    ]
    palheta = [
        barra(add(pivo, add(mul(d, R_PAL0), mul(N, -3.8))), add(pivo, add(mul(d, R_PAL1), mul(N, -3.8))), 11.0, 3.0, N, "metal"),
        barra(add(pivo, add(mul(d, R_PAL0 + 4), mul(N, -8.4))), add(pivo, add(mul(d, R_PAL1 - 4), mul(N, -8.4))), 5.0, 3.0, N, "borracha"),
        barra(add(pivo, add(mul(d, R_PAL0 + 4), mul(N, -6.2))), add(pivo, add(mul(d, R_PAL1 - 4), mul(N, -6.2))), 2.4, 2.4, N, "borracha"),
    ]
    return pivo, braco, palheta


def anim_psi(pivo):
    return {"transf": [rot(pivo, EIXO_GIRO, 0, round(FAIXAS["psi"][1] - FAIXAS["psi"][0], 4), "limp_psi")]}


GM_BRACO = "BRA.O do limpador"
for nome, u_piv, lado in (("e", PIV_E, "motorista"), ("d", PIV_D, "passageiro")):
    pivo, braco, palheta = braco_e_palheta(u_piv, lado)
    # mancal: carcaça fixa no furo do painel da cowl; o eixo, a alavanca e o pino giram com o braço
    d_alav = mul(dir_braco(PSI_PARK), -1)
    pino_a = P3(u_piv, PIV_V, H_MEC)
    pino_b = add(pino_a, mul(d_alav, R_ALAV))
    eixo_giro = [
        cil(P3(u_piv, PIV_V, H_MEC - 4), P3(u_piv, PIV_V, 5), 4.0, "metal", seg=12),
        barra(pino_a, pino_b, 9.0, 5.0, N, "ferro"),
        cil(P3(u_piv, PIV_V, H_MEC - 2.5), P3(u_piv, PIV_V, H_MEC + 2.5), 7.0, "ferro", seg=14),
        cil(add(pino_b, mul(N, -2.5)), add(pino_b, mul(N, 7.0)), 3.4, "metal", seg=10),
    ]
    fixo = [
        cil(P3(u_piv, PIV_V, -52), P3(u_piv, PIV_V, -26), 10.0, "ferro", ri=4.6, seg=18),
        cil(P3(u_piv, PIV_V, -34), P3(u_piv, PIV_V, -32), 20.0, "ferro", ri=4.6, seg=20),
    ]
    pn_m = pn_unico(LIM, rf"MANCAL do limpador completo L{nome.upper()}", item=17)
    peca(f"mancal_limpador_{nome}", f"Mancal do limpador do {'motorista' if nome == 'e' else 'passageiro'}", SA_, LIM, grupo(eixo_giro, "eixo") + fixo, espelhar=False, pn=pn_m,
         itens=[item_ref(LIM, r"MANCAL do limpador", 17)], anim={"eixo": anim_psi(pivo)},
         pontos=[ponto("07322500", P3(u_piv + dz, PIV_V + dv, -32), [-N[0], -N[1], 0], "1/4", 16.0) for dz, dv in ((15, -6), (-15, 6))],
         funcao=f"Suporte do eixo do braço, preso ao painel por baixo da tampa do cofre: o eixo atravessa o painel (com o furo vedado) e leva o braço em cima e a alavanca embaixo. Lado {'do motorista' if nome == 'e' else 'do passageiro'}.")
    peca(f"braco_limpador_{nome}", f"Braço do limpador do {'motorista' if nome == 'e' else 'passageiro'}", SA_, LIM, grupo(braco, "braco"), espelhar=False,
         anim={"braco": anim_psi(pivo)}, itens=[item_ref(LIM, GM_BRACO, 26)],
         funcao="Barra com mola que aperta a palheta contra o vidro; o catálogo traz dois números (separados por série), então o número não é ligado.")
    peca(f"palheta_limpador_{nome}", f"Palheta do limpador do {'motorista' if nome == 'e' else 'passageiro'}", SA_, LIM, grupo(palheta, "palheta"), espelhar=False,
         anim={"palheta": anim_psi(pivo)}, pn=pn_unico(LIM, r"PALHETA do limpador", item=27),
         funcao="Estrutura que acompanha o vidro com a borracha que o enxuga; o catálogo traz o mesmo número para as duas (quantidade 2).")

# manivela do motor e hastes
C0 = P3(CRANK[0], CRANK[1], H_MEC)
P0 = P3(_cin[0][1][0], _cin[0][1][1], H_MEC + 4.5)  # pino da manivela parada (uma camada acima: a haste fica sobre a alavanca)
Q0D = P3(_cin[0][2][0], _cin[0][2][1], H_MEC + 4.5)
manivela = [
    cil(add(C0, mul(N, -2.5)), add(C0, mul(N, 2.5)), 9.0, "ferro", seg=16),
    barra(C0, P3(_cin[0][1][0], _cin[0][1][1], H_MEC), 9.0, 5.0, N, "ferro"),
    cil(add(P3(_cin[0][1][0], _cin[0][1][1], H_MEC), mul(N, -2.5)), add(P3(_cin[0][1][0], _cin[0][1][1], H_MEC), mul(N, 7.0)), 3.4, "metal", seg=10),
    cil(add(C0, mul(N, -30.0)), add(C0, mul(N, -2.5)), 4.5, "metal", seg=12),
]
peca("manivela_limpador", "Manivela do motor do limpador", SA_, LIM, grupo(manivela, "giro"), espelhar=False,
     itens=[item_ref(LIM, r"ENGRENAGEM do motor do limpador", 6)], anim={"giro": {"transf": [rot(C0, EIXO_GIRO, 0, 360, "limp_fase")]}},
     funcao="Gira inteira a cada ciclo do limpador, presa ao eixo de saída do motor: o pino percorre um círculo e empurra a haste, que faz as alavancas oscilarem.")
haste1 = [barra(P0, Q0D, 8.0, 4.0, N, "ferro"), cil(add(P0, mul(N, -2.5)), add(P0, mul(N, 2.5)), 5.0, "ferro", seg=12), cil(add(Q0D, mul(N, -2.5)), add(Q0D, mul(N, 2.5)), 5.0, "ferro", seg=12)]
peca("liame_limpador_motor", "Haste do motor ao mancal", SA_, LIM, grupo(haste1, "haste"), espelhar=False,
     itens=[item_ref(LIM, r"LIAME acionador do limpador do motor", 16)],
     anim={"haste": {"transf": [rot(P0, EIXO_GIRO, round(FAIXAS["l1_rot"][0], 4), round(FAIXAS["l1_rot"][1], 4), "limp_l1_rot"),
                                desl("limp_l1_du", mul(Zv, FAIXAS["l1_du"][0]), mul(Zv, FAIXAS["l1_du"][1])),
                                desl("limp_l1_dv", mul(S, FAIXAS["l1_dv"][0]), mul(S, FAIXAS["l1_dv"][1]))]}},
     funcao="Liga o pino da manivela à alavanca do mancal do passageiro, transformando o giro contínuo em vai e vem. O catálogo traz dois números para as hastes, então o número não é ligado.")
Q0E = P3(PIV_E - R_ALAV * math.cos(PSI_PARK * RAD), PIV_V - R_ALAV * math.sin(PSI_PARK * RAD), H_MEC + 9.0)
Q0Dd = P3(_cin[0][2][0], _cin[0][2][1], H_MEC + 9.0)
haste2 = [barra(Q0Dd, Q0E, 8.0, 4.0, N, "ferro"), cil(add(Q0Dd, mul(N, -2.5)), add(Q0Dd, mul(N, 2.5)), 5.0, "ferro", seg=12), cil(add(Q0E, mul(N, -2.5)), add(Q0E, mul(N, 2.5)), 5.0, "ferro", seg=12)]
peca("liame_limpador_mancais", "Haste entre os mancais", SA_, LIM, grupo(haste2, "haste"), espelhar=False,
     itens=[item_ref(LIM, r"LIAME acionador do limpador do mancal", 16)],
     anim={"haste": {"transf": [desl("limp_l2_du", mul(Zv, FAIXAS["l2_du"][0]), mul(Zv, FAIXAS["l2_du"][1])),
                                desl("limp_l2_dv", mul(S, FAIXAS["l2_dv"][0]), mul(S, FAIXAS["l2_dv"][1]))]}},
     funcao="Leva o movimento do mancal do passageiro ao do motorista: as duas alavancas têm o mesmo comprimento, então a haste só se desloca e os dois braços andam juntos.")

# ======================================================================= 5. Lavador do pára-brisa (fig. 354)
TX, TY, TZ = 800.0, 680.0, 480.0  # reservatório, do lado do passageiro (o servo-freio ocupa o do motorista)
tanque = [
    rev([TX, TY - 75, TZ], [0, 1, 0], [[0, 0], [34, 0], [37, 4], [37, 140], [30, 148], [14, 150], [0, 150]], "translucido", seg=24),
    cil([TX, TY + 75, TZ], [TX, TY + 82, TZ], 15.0, "plastico", seg=16),  # tampa
    cil([TX, TY + 82, TZ], [TX, TY + 90, TZ], 4.0, "plastico", seg=8),
    cil([TX, TY - 73, TZ], [TX, TY + 20, TZ], 33.0, "agua", seg=24),  # a água (um pouco menor que o corpo: o nível)
]
peca("reservatorio_lavador", "Reservatório do lavador", SA_, LAV, tanque, espelhar=False,
     funcao="Guarda a água com detergente; a bomba elétrica fica na base e a tampa tem o respiro. O catálogo não traz um número para o reservatório (só o suporte e o vedador da bomba).")
peca("suporte_reservatorio_lavador", "Suporte do reservatório do lavador", SA_, LAV,
     [cil([TX, TY - 60, TZ], [TX, TY - 54, TZ], 40.0, "ferro", ri=36.5, seg=24), caixa([TX - 38, TY - 57, TZ], [10, 8, 30], "ferro"), caixa([TX - 46, TY - 40, TZ], [4, 70, 40], "ferro")],
     espelhar=False, pn=pn_unico(LAV, r"SUPORTE do reservat.rio de .gua do lavador", item=12), itens=[item_ref(LAV, r"SUPORTE do reservat.rio de .gua do lavador", 12)],
     pontos=[ponto("09411537", [TX - 48, TY - 40, TZ - 14], [-1, 0, 0], "1/4", 16.0), ponto("09411537", [TX - 48, TY - 40, TZ + 14], [-1, 0, 0], "1/4", 16.0),
             ponto("09411537", [TX - 48, TY - 10, TZ], [-1, 0, 0], "1/4", 16.0)],
     funcao="Cinta e chapa que prendem o reservatório à saia do paralama, por três parafusos.")
bomba = [
    cil([TX, TY - 84, TZ], [TX, TY - 75, TZ], 14.0, "plastico", seg=16),
    cil([TX + 14, TY - 82, TZ], [TX + 40, TY - 82, TZ], 13.0, "ferro", seg=16),
    g(cil([TX + 40, TY - 82, TZ], [TX + 52, TY - 82, TZ], 9.0, "metal", seg=12), "rotor"),
    g(caixa([TX + 50, TY - 82, TZ], [3, 16, 3], "metal"), "rotor"),
    cil([TX + 52, TY - 82, TZ], [TX + 54, TY - 82, TZ], 11.0, "plastico", seg=16),
]
peca("bomba_lavador", "Bomba elétrica do lavador", SA_, LAV, bomba, espelhar=False, anim={"rotor": {"transf": [rot([TX + 46, TY - 82, TZ], [1, 0, 0], 0, 360, "fase_lavador")]}},
     itens=[item_ref(LAV, r"VEDADOR da bomba el.trica", 8)],
     pontos=[ponto("09297640", [TX - 10, TY - 86, TZ - 14], [0, 1, 0], "1/4", 16.0), ponto("09297640", [TX - 10, TY - 86, TZ + 14], [0, 1, 0], "1/4", 16.0)],
     funcao="Motorzinho com uma pá que empurra a água do reservatório para os esguichos; só roda com o botão do lavador apertado e com o fusível do limpador. O catálogo só lista o vedador dela.")
# esguichos na cowl, apontados para o vidro; a mangueira sobe por baixo
ESG = [770.0, 957.0, 175.0]  # lado D; o E é o espelho
nn = N
esguicho = [
    cil(add(ESG, mul(nn, -8)), add(ESG, mul(nn, 6)), 5.0, "plastico", seg=12),
    cil(add(ESG, mul(nn, 6)), add(ESG, mul(nn, 10)), 3.2, "metal", seg=10),
]
peca("esguicho_lavador_e", "Esguicho do lavador (E)", SA_, LAV,
     [{**p, "c": [p["c"][0], p["c"][1], -p["c"][2]]} if "c" in p else {**p, "a": [p["a"][0], p["a"][1], -p["a"][2]], "b": [p["b"][0], p["b"][1], -p["b"][2]]} for p in esguicho],
     pn=pn_unico(LAV, r"ESGUICHO do lavador", item=15), pn_d=pn_unico(LAV, r"ESGUICHO do lavador", item=15), itens=[item_ref(LAV, r"ESGUICHO do lavador", 15)],
     pontos=[ponto("11038793", [ESG[0] - 7, ESG[1] - 8, -ESG[2] - 3.5], [-N[0], -N[1], 0], "1/4", 16.0), ponto("11038793", [ESG[0] - 7, ESG[1] - 8, -ESG[2] + 3.5], [-N[0], -N[1], 0], "1/4", 16.0)],
     funcao="Bico fixo na saia do pára-brisa que projeta a água sobre o vidro; o jato sai pelo furo de 0,8 mm. O catálogo traz o mesmo número para os dois lados (quantidade 2).")
# mangueira (tubos retos entre os pontos) da bomba aos esguichos, passando por baixo da cowl
MANGUEIRA = [[TX + 54, TY - 82, TZ], [TX + 58, TY - 80, TZ - 20], [830, 780, 440], [815, 860, 370], [800, 900, 300], [775, 936, 200], [770, 948, 175], [770, 948, -175]]
mang = []
for a, b in zip(MANGUEIRA, MANGUEIRA[1:]):
    mang.append(cil(a, b, 3.0, "borracha", seg=8))
mang += [cil([770, 948, -175], [770, 956, -175], 2.6, "borracha", seg=8), cil([770, 948, 175], [770, 956, 175], 2.6, "borracha", seg=8)]
peca("mangueira_lavador", "Mangueira do lavador", SA_, LAV, mang, espelhar=False,
     funcao="Do reservatório aos dois esguichos, por baixo do painel do cofre. O catálogo traz mangueiras de vários comprimentos (sem número único): o número não é ligado.")

# ======================================================================= 6. Acumulador do A/C (correção do lote 20)
SAC = "ar_condicionado"
AX, AZ, AY0 = 1618.0, 315.0, 640.0  # a lata, de pé, entre o compressor (x 1522 a 1565, z 114 a 263) e a bateria (z 465 a 635), na altura do compressor (y 640 a 760); folga de ~15 mm do compressor e do radiador e de ~25 mm dos cabos da bateria (foto do cofre); as bocas saem pelos lados
HA = 120.0  # altura da lata
SUCCAO_EVAP = [[682, 495, 425], [722, 510, 420], [800, 540, 400], [880, 600, 380], [960, 660, 365], [1050, 700, 350], [1160, 730, 345], [1300, 740, 335], [1440, 740, 325], [1562, 735, 315]]  # evaporador -> boca de entrada (AX - 56), por cima dos cabos da bateria
SUCCAO_COMP = [[1572.6, 735, 282.2], [1559.3, 735, 272.6], [1546, 735, 263]]  # boca de saída (AX - 45, AZ - 33) -> boca de sucção do compressor (face z = 263)
perfil = [[0, 0], [20, 2], [34, 7], [37.5, 15], [37.5, HA - 15], [34, HA - 7], [20, HA - 2], [14, HA], [0, HA]]
acum = [
    rev([AX, AY0, AZ], [0, 1, 0], perfil, "aluminio", seg=28),
    cil([AX - 36, AY0 + 95, AZ], [AX - 56, AY0 + 95, AZ], 8.0, "aluminio", seg=12),  # entrada (do evaporador, para o lado do painel corta-fogo)
    cil([AX - 29.2, AY0 + 95, AZ - 21.1], [AX - 45.4, AY0 + 95, AZ - 32.8], 8.0, "aluminio", seg=12),  # saída (a 36° da direção -x, apontando para a boca do compressor)
    cil([AX, AY0 + 45, AZ], [AX, AY0 + 55, AZ], 39.5, "ferro", ri=37.5, seg=28),  # cinta
    caixa([AX - 42, AY0 + 50, AZ], [8, 12, 30], "ferro"),  # orelha da cinta
]
peca("acumulador_ac", "Acumulador do evaporador (ar-condicionado)", SAC, ACM, acum, espelhar=False,
     pn=pn_unico(ACM, r"ACUMULADOR do evaporador", item=4), itens=[item_ref(ACM, r"ACUMULADOR do evaporador", 4), item_ref(ACC, r"ACUMULADOR do evaporador", 4)],
     funcao="Fica na linha de SUCÇÃO, entre a saída do evaporador e o compressor: separa o líquido que sobrou do gás, guarda o excesso e só deixa vapor chegar ao compressor, que não comprime líquido. Tem o secador (sílica) dentro. A cinta tem dois números no catálogo, então não é ligada.")

# ---------------------------------------------------------------- validação e escrita


def validar():
    ids = [p["id"] for p in PECAS]
    assert len(ids) == len(set(ids)), "ids repetidos: " + str({i for i in ids if ids.count(i) > 1})
    for p in PECAS:
        grupos = {pr.get("g") for pr in p["prims"]}
        for gname in list(p.get("anim", {})):
            assert gname in grupos, f"{p['id']}: anim do grupo {gname} sem primitiva"
    assert FAIXAS["psi"][0] > PSI_PARK - 0.5 and FAIXAS["psi"][1] < PSI_MAX + 0.5, FAIXAS["psi"]
    assert L1 > R_ALAV and RC > 5, (L1, RC)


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
    for k in ("pn_gm", "pn_gm_d", "itens_gm", "funcao"):
        if k in p:
            d[k] = p[k]
    d["geo"] = {"tipo": "box", "dim": dim, "pos": pos}
    d["espelhar"] = p["espelhar"]
    d["forma"] = pid
    d["estimado"] = True
    d["secao_gm"] = p["secao_gm"]
    return d


def _span(texto, sid):
    """(início, fim) do texto da lista "pecas" do sistema `sid` em parts.json."""
    ini = texto.index(f'      "id": "{sid}",')
    a_ = texto.index('      "pecas": [\n', ini) + len('      "pecas": [\n')
    return a_, texto.index("\n      ]\n    }", a_)


def _blocos(corpo):
    return re.findall(r"^        \{\n.*?^        \}(?=,\n|$)", corpo, flags=re.S | re.M)


def _id(bloco):
    return re.search(r'"id": "([^"]+)"', bloco).group(1)


def _trocar(texto, sid, tira, novas):
    """Tira do sistema as peças de `tira` (ids) e põe `novas` (dicts) no fim: idempotente, sem mexer no resto do arquivo."""
    a_, b_ = _span(texto, sid)
    mantidos = [x for x in _blocos(texto[a_:b_]) if _id(x) not in tira]
    inicio = L.bloco({"id": "x", "nome": "x"}, novas).split(f'      "pecas": [{chr(10)}', 1)[1].rsplit(f"{chr(10)}      ]{chr(10)}    }}", 1)[0] if novas else ""
    return texto[:a_] + ",\n".join(mantidos + ([inicio] if inicio else [])) + texto[b_:]


def escrever_parts(novas, ac):
    texto_ = PARTS.read_bytes().decode("utf-8")
    fim = "\r\n" if "\r\n" in texto_ else "\n"
    texto_ = texto_.replace("\r\n", "\n")
    # os sistemas "eletrica_*" de uma versão anterior deste script já não existem
    for sid in ("eletrica_fusiveis", "eletrica_chicote_fixacao", "eletrica_atuadores"):
        texto_ = re.sub(rf',\n    \{{\n      "id": "{sid}",\n.*?\n      \]\n    \}}(?=\n  \])', "", texto_, flags=re.S)
    ids = {p["id"] for p in novas} | {"retentor_bateria_1", "retentor_bateria_2"}  # os dois retentores de uma versão anterior viraram um
    texto_ = _trocar(texto_, SISTEMA, ids, novas)
    # o acumulador substitui o filtro secador do lote 20 (que o catálogo deste carro não traz)
    texto_ = _trocar(texto_, "ar_condicionado", {"filtro_secador", "acumulador_ac"}, [ac])
    # o condensador (lote 20) mandava o líquido ao filtro secador: no carro ele vai direto ao tubo de orifício, antes do evaporador
    texto_ = texto_.replace("sai líquido por cima, rumo ao filtro secador.", "sai líquido por cima, rumo ao tubo de orifício e ao evaporador.")
    json.loads(texto_)
    PARTS.write_bytes(texto_.replace("\n", fim).encode("utf-8"))


def ajustar_linhas():
    """A/C: o acumulador sai da linha de sucção; o tubo de orifício (tubo_expansao) fica no fim da linha de líquido, antes do evaporador."""
    raw = LINHAS.read_bytes()
    d = json.loads(raw.decode("utf-8-sig"))
    por = {l["id"]: l for l in d["linhas"]}
    nota = "; lote 21 (tools/lote21.py): acumulador na sucção, tubo de orifício no líquido"
    if "ac_succao_evaporador" in por:  # o lote 16c já gera as linhas sem filtro secador
        mudou = nota not in d["gerado_por"]
        for lid, pts in (("ac_succao_evaporador", SUCCAO_EVAP), ("ac_succao", SUCCAO_COMP)):  # a posição do acumulador sai sempre igual
            if por[lid]["pontos"] != pts:
                por[lid]["pontos"] = pts
                mudou = True
        if mudou:
            if nota not in d["gerado_por"]:
                d["gerado_por"] += nota
            out = json.dumps(d, ensure_ascii=False, indent=1) + "\n"
            LINHAS.write_bytes(out.replace("\n", "\r\n").encode("utf-8") if b"\r\n" in raw else out.encode("utf-8"))
        return
    liq_a, liq_b, succ = por["ac_liquido_secador"], por["ac_liquido_evaporador"], por["ac_succao"]
    # líquido: o condensador a o evaporador numa linha só (o filtro secador não existe neste carro)
    liq_b["nome"] = "Ar-condicionado: líquido (condensador ao evaporador, pelo tubo de orifício)"
    liq_b["origem"] = "condensador"
    liq_b["pontos"] = [[1771, 700, 285], [1766, 640, 352], [1745, 560, 364], [1715, 495, 376]] + liq_b["pontos"][2:]
    liq_b["presilhas"] = [liq_a["presilhas"][0] | {"s": 0.04}] + [dict(p, s=0.55) for p in liq_b["presilhas"]]
    liq_b["tipo"] = "mangueira"
    liq_b["isenta"] = ["tubo_expansao"]
    # sucção: evaporador -> acumulador -> compressor
    p = succ["pontos"]
    ac = dict(succ, id="ac_succao_evaporador", nome="Ar-condicionado: sucção (evaporador ao acumulador)", destino="acumulador_ac",
              pontos=SUCCAO_EVAP, presilhas=[], pn_gm=[])
    succ["nome"] = "Ar-condicionado: sucção (acumulador ao compressor)"
    succ["origem"] = "acumulador_ac"
    succ["pontos"] = SUCCAO_COMP
    d["linhas"] = [x for x in d["linhas"] if x["id"] != "ac_liquido_secador"]
    i = next(k for k, x in enumerate(d["linhas"]) if x["id"] == "ac_succao")
    d["linhas"].insert(i, ac)
    d["gerado_por"] = d["gerado_por"] + "; lote 21 (tools/lote21.py): acumulador na sucção, tubo de orifício no líquido"
    out = json.dumps(d, ensure_ascii=False, indent=1) + "\n"
    LINHAS.write_bytes(out.replace("\n", "\r\n").encode("utf-8") if b"\r\n" in raw else out.encode("utf-8"))


def ajustar_mecanica20(forma_ac):
    d = json.loads(MECANICA20.read_text(encoding="utf-8"))
    d["formas"].pop("filtro_secador", None)
    d["limites"].pop("filtro_secador", None)
    d["formas"]["acumulador_ac"] = forma_ac
    MECANICA20.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


IDS_OUTROS = {p["id"] for s in json.loads((R / "data" / "parts.json").read_text(encoding="utf-8"))["sistemas"] for p in s["pecas"]}


def por_circuito():
    """Peças do lote 21 que acendem junto de cada circuito do modo Circuitos (o que é do circuito, e não só de um componente)."""
    ids = {p["id"] for p in PECAS}
    out = {}
    for c in CIRCUITOS["circuitos"]:
        cid = c["id"]
        comps = {x for ch in c["trechos"] for p in ch for x in (p["de"], p["para"])}
        lista = [f"conector_{cid}_1", f"conector_{cid}_2"] + sorted(i for i in ids if i.startswith("passa_fio_") and i.endswith(f"_{cid}"))
        fus = c.get("fusiveis") or []
        if fus:
            lista += ["tampa_caixa_fusiveis"] + [f"marca_fusivel_{n}" for n in fus]
        if "chave_ignicao" in comps:
            lista.append("chave_ignicao_chave")
        extra = {
            "E": ["manivela_limpador", "liame_limpador_motor", "liame_limpador_mancais", "mancal_limpador_e", "mancal_limpador_d", "braco_limpador_e",
                  "braco_limpador_d", "palheta_limpador_e", "palheta_limpador_d", "reservatorio_lavador", "suporte_reservatorio_lavador", "bomba_lavador",
                  "esguicho_lavador_e", "esguicho_lavador_d", "mangueira_lavador"],
            "H": ["atuador_luz_freio", "atuador_re"],
            "G": ["pino_interruptor_porta_e", "pino_interruptor_porta_d"],
            "M": ["bandeja_bateria", "retentor_bateria"],
            "N": [f"{p}_{l}_{d}" for p in ("vidro_porta", "regulador_vidro", "chicote_porta", "passa_fio_porta", "presilhas_porta") for l in ("diant", "tras") for d in "ed"] + ["moldura_interruptores_vidro"],
            "L": ["bandeja_bateria", "retentor_bateria"],
        }.get(cid, [])
        lista += extra
        # a peça "_d" de uma "_e" espelhada nasce no app (data.ts)
        existe = lambda i: i in ids or (i.endswith("_d") and i[:-2] + "_e" in ids) or i in IDS_OUTROS or i[:-2] + "_e" in IDS_OUTROS  # noqa: E731
        assert all(existe(i) for i in lista), [i for i in lista if not existe(i)]
        out[cid] = lista
    return out


def cfg():
    return {
        "versao": 1,
        "descricao": "Constantes do lote 21 lidas pelo app (src/eletrica21.ts): cinemática do limpador e cores dos fios das peças. Geradas por tools/lote21.py.",
        "amperes": AMPERES,
        "por_circuito": por_circuito(),
        "cores_fio": {mat_fio(c): v["cor"] for c, v in LEGENDA.items()},
        "limpador": {
            "origem": ORIGEM, "normal": N, "sobe": S, "pivo_v": PIV_V, "pivo_e_u": PIV_E, "pivo_d_u": PIV_D, "alavanca": R_ALAV,
            "psi_park": PSI_PARK, "psi_max": PSI_MAX, "braco": R_BRACO, "palheta": [R_PAL0, R_PAL1], "largura_palheta": 11.0,
            "manivela": {"centro": CRANK, "raio": RC, "haste": L1, "alfa_park": ALFA_PARK},
            "faixas": FAIXAS, "plano_mm": H_MEC, "vidro_abaixo_do_plano_mm": H_VIDRO,
        },
    }


def main():
    validar()
    ac = next(p for p in PECAS if p["id"] == "acumulador_ac")
    formas = {}
    for p in PECAS:
        f = {"prims": p["prims"]}
        if p.get("anim"):
            f["anim"] = p["anim"]
        formas[p["id"]] = f
    novas = [peca_json(p) for p in PECAS if p["id"] != "acumulador_ac"]
    escrever_parts(novas, peca_json(ac))
    out = {
        "versao": 1,
        "descricao": "Formas da elétrica do lote 21: primitivas lidas por src/acabamento_geom.ts, em mm, só o lado E (o D é o espelho z -> -z), com a animação por grupo (fontes em src/eletrica21.ts e src/mecanica20.ts). Geradas por tools/lote21.py; os limites, por tools/lote21_exportar.mjs.",
        "formas": {k: v for k, v in formas.items() if k != "acumulador_ac"},
        "espelhadas": [p["id"] for p in PECAS if p["id"].endswith("_e") and p["espelhar"]],
        "limites": LIMITES,
    }
    SAIDA.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    CFG_SAIDA.write_text(json.dumps(cfg(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    ajustar_mecanica20(formas["acumulador_ac"])
    ajustar_linhas()
    com_pn = sum(1 for p in PECAS if p.get("pn_gm"))
    fix = sum(len(p.get("pontos_fixacao", [])) for p in PECAS)
    print(f"{len(PECAS)} peças procedurais; {com_pn} com PN; {fix} pontos de fixação; psi {FAIXAS['psi']}; haste {L1:.1f}; manivela {RC:.1f}; limites {len(LIMITES)}/{len(PECAS)}")
    print("passa-fios:", [(c, n) for c, n, *_ in PASSA])


if __name__ == "__main__":
    main()
