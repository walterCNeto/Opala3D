"""Lote 18: acabamento externo (vidros, borrachas, frisos, grade, para-choques, faróis, lanternas, maçanetas, retrovisores, emblemas).

Uso:  python tools/lote18.py      (só a biblioteca padrão; idempotente)
      node tools/lote18_malhas.mjs     antes (contornos e superfícies da lataria -> data/acabamento_malhas.json)
      node tools/lote18_exportar.mjs   depois (mede cada forma e grava os limites em data/acabamento.json; roda este script de novo)

O que faz:
  1. define cada peça do acabamento: a forma (primitivas de src/acabamento_geom.ts, em mm, só o lado E; o D é o espelho),
     a seção do catálogo, os itens do manual e o número GM;
  2. confere cada número GM no catálogo (data/catalogo_gm.json, privado): o número só é ligado quando, entre os itens que
     aplicam ao carro, a descrição e o lado dão UM único número; do contrário a peça fica sem pn_gm (e estimado = true);
  3. grava data/acabamento.json (as formas, lidas pelo app) e o sistema "acabamento" em data/parts.json; nas luminárias que
     já existiam (eletrica) só acrescenta o campo "forma".
O catálogo fica fora do git: no JSON entram só os números e os itens.
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from catalogo_regras import carregar_config, situacao  # noqa: E402
import _dados as D  # noqa: E402

R = pathlib.Path(__file__).resolve().parents[1]
PARTS = R / "data" / "parts.json"
SAIDA = R / "data" / "acabamento.json"
MAL = json.loads((R / "data" / "acabamento_malhas.json").read_text(encoding="utf-8"))
FUROS = json.loads((R / "data" / "corta_fogo_furos.json").read_text(encoding="utf-8"))
CATFIG = {f["fig"] for f in json.loads((R / "data" / "catalogo_pecas.json").read_text(encoding="utf-8"))["figuras"]}
CAT = json.loads((R / "data" / "catalogo_gm.json").read_text(encoding="utf-8"))
EXTRACAO = json.loads((R / "data" / "fixadores_gm.json").read_text(encoding="utf-8"))["fixadores"]
CFG = carregar_config(R / "data")
# ids que este gerador pode tirar do parts.json sem erro; nenhum
REMOCOES_ESPERADAS = set()
SISTEMA = {"id": "acabamento", "nome": "Acabamento externo"}
ANT = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {"limites": {}}
LIMITES = ANT.get("limites", {})
POL = 25.4

# ---------------------------------------------------------------- catálogo


def normaliza(s):
    return re.sub(r"\W", "", s.lower())


_APLICAM_POR_SECAO = {}


def itens_da_secao(secao):
    # (guardado por seção: o catálogo tem milhares de itens e os lotes 18-21 perguntam a mesma seção centenas de vezes)
    if secao not in _APLICAM_POR_SECAO:
        alvo = normaliza(secao)
        _APLICAM_POR_SECAO[secao] = [i for i in CAT["itens"] if normaliza(i["secao"]).startswith(alvo) and situacao(i, CFG) == "aplica"]
    return _APLICAM_POR_SECAO[secao]


def pn_unico(secao, descricao, lado=None, item=None):
    """(pn, 'fig:item') se, entre os itens que aplicam ao carro, a descrição (e o lado, LE/LD) dão um número só; senão None."""
    c = [i for i in itens_da_secao(secao) if i["pn"] and re.search(descricao, i["descricao"], re.I) and (item is None or i["item"] == item)]
    if lado:
        c = [i for i in c if re.search(rf"\bL{lado.upper()}\b", i["descricao"])]
    pns = {i["pn"] for i in c}
    if len(pns) != 1:
        return None
    i = c[0]
    return i["pn"], f"{i['figura']}:{i['item']}" if i["figura"] and i["item"] else None


def item_ref(secao, descricao, item=None):
    """'fig:item' do primeiro item que casa (mesmo sem número) e que existe nas figuras do manual."""
    c = [i for i in itens_da_secao(secao) if re.search(descricao, i["descricao"], re.I) and (item is None or i["item"] == item)]
    for i in c:
        if i["figura"] and i["item"]:
            return f"{i['figura']}:{i['item']}"
    return None


MEDIDA_DO_PN = {}
for _f in EXTRACAO:
    if _f["pn"] and _f["rosca"]:
        MEDIDA_DO_PN.setdefault(_f["pn"], _f)


def ponto(pn, pos, normal, rosca, comp, tipo="parafuso_sextavado"):
    """Ponto de fixação (lote 16b); a medida vem da extração do catálogo quando existe, senão é estimada."""
    f = MEDIDA_DO_PN.get(pn)
    est = True
    if f:
        pol = f["unidade"] == "pol"
        c = f["comprimento"] * (POL if pol else 1) if f["comprimento"] else None
        if c or tipo in ("porca", "porca_trava", "arruela_lisa", "arruela_pressao", "presilha"):
            rosca, comp, est = f["rosca"], round(c, 1) if c else None, False
    d = {"pos": [round(x, 1) for x in pos], "normal": normal, "tipo": tipo, "rosca": rosca}
    if tipo in ("parafuso_sextavado", "parafuso_flangeado", "prisioneiro"):
        d["comprimento"] = comp or 20.0
    d["pns"] = [pn]
    if est:
        d["estimado"] = True
    return d


# ---------------------------------------------------------------- primitivas (JSON de src/acabamento_geom.ts)


def caixa(c, d, m, r=None):
    p = {"p": "caixa", "c": [round(x, 1) for x in c], "d": [round(x, 1) for x in d], "m": m}
    if r:
        p["r"] = r
    return p


def cil(a, b, r, m, r2=None, ri=None, seg=None):
    p = {"p": "cil", "a": [round(x, 1) for x in a], "b": [round(x, 1) for x in b], "r": r, "m": m}
    if r2 is not None:
        p["r2"] = r2
    if ri is not None:
        p["ri"] = ri
    if seg:
        p["seg"] = seg
    return p


def esfera(c, r, m, esc=None):
    p = {"p": "esfera", "c": [round(x, 1) for x in c], "r": r, "m": m}
    if esc:
        p["esc"] = esc
    return p


def rev(a, eixo, perfil, m, seg=24):
    return {"p": "rev", "a": [round(x, 1) for x in a], "eixo": eixo, "perfil": perfil, "seg": seg, "m": m}


def ext(plano, poly, c, h, m):
    return {"p": "ext", "plano": plano, "poly": poly, "c": [round(x, 1) for x in c], "h": h, "m": m}


def varrer(caminho, secao, m, esc=1.0, u0=0.0, v0=0.0, lado=1, normal=None, trecho=None):
    p = {"p": "varrer", "caminho": caminho, "secao": secao, "m": m}
    if esc != 1.0:
        p["esc"] = esc
    if u0:
        p["u0"] = u0
    if v0:
        p["v0"] = v0
    if lado != 1:
        p["lado"] = lado
    if normal:
        p["normal"] = normal
    if trecho:
        p["trecho"] = trecho
    return p


def vidro(fonte, esp, m="vidro"):
    return {"p": "vidro", "fonte": fonte, "esp": esp, "m": m}


def texto(t, c, alt, relevo, m, sentido=1, plano="yz"):
    return {"p": "texto", "texto": t, "c": [round(x, 1) for x in c], "alt": alt, "plano": plano, "relevo": relevo, "sentido": sentido, "m": m}


def sobre(ancora, dx=0.0, dy=0.0, saliencia=0.0):
    """Ponto na chapa (plano tangente da âncora) deslocado dx em x e dy em y, e `saliencia` mm para fora, ao longo da normal."""
    p, n = ancora["p"], ancora["n"]
    # n . (r - p) = 0 -> resolve z
    z = p[2] - (n[0] * dx + n[1] * dy) / n[2]
    return [p[0] + dx + n[0] * saliencia, p[1] + dy + n[1] * saliencia, z + n[2] * saliencia]


# ---------------------------------------------------------------- peças
PECAS = []


def peca(pid, nome, secao, prims, *, grupo=None, pn=None, pn_d=None, itens=None, abertura=None, curso=None, pontos=None,
         espelhar=None, glow=False, existente=False, funcao=None, ref_fig=None):
    """grupo: seção do catálogo (para o texto do painel). pn/pn_d: (pn, 'fig:item') de pn_unico, ou None."""
    lado_e = pid.endswith("_e")
    d = {"id": pid, "nome": nome, "secao_gm": grupo or secao, "prims": prims}
    if curso:
        d["curso"] = curso
    if pn:
        d["pn_gm"] = [pn[0]]
        itens = [pn[1]] + [i for i in (itens or []) if i != pn[1]] if pn[1] else itens
    if lado_e:
        d["pn_gm_d"] = [pn_d[0]] if pn_d else []
        if pn_d and pn_d[1]:
            itens = (itens or []) + [i for i in [pn_d[1]] if i not in (itens or [])]
    # itens do catálogo GM ("figura:item"); itens_ref é só das figuras do manual do proprietário
    itens = [i for i in (itens or []) if i]
    if itens:
        d["itens_gm"] = itens
    if abertura:
        d["abertura"] = abertura
    if pontos:
        d["pontos_fixacao"] = pontos
    if funcao:
        d["funcao"] = funcao
    d["existente"] = existente
    d["espelhar"] = lado_e if espelhar is None else espelhar
    PECAS.append(d)
    return d


def lados(secao, descricao, item=None):
    return pn_unico(secao, descricao, "e", item), pn_unico(secao, descricao, "d", item)


# ======================================================================= 1. Vidros (fig. 327)
V = "Vidros"
ESP_LAMINADO, ESP_TEMPERADO = 5.4, 3.5
peca("vidro_parabrisa", "Vidro do pára-brisa (laminado)", V, [vidro("parabrisa", ESP_LAMINADO)],
     pn=pn_unico(V, r"VIDRO do p.ra-brisa", item=1), itens=[item_ref(V, r"VIDRO do p.ra-brisa", 1)],
     funcao="Vidro laminado colado na moldura de guarnição; espessura estimada de 5,4 mm (duas lâminas e o filme).")
peca("vidro_traseiro", "Vidro traseiro (vigia)", V, [vidro("vigia", ESP_TEMPERADO)], itens=[item_ref(V, r"VIDRO traseiro", 5)],
     funcao="Vidro temperado; o catálogo traz três números (incolor, verde e a substituição), então o número não é ligado.")
CURSO_DIANT = [0.0, -335.0, -48.0]
CURSO_TRAS = [0.0, -335.0, -48.0]
peca("vidro_porta_diant_e", "Vidro da porta dianteira E", V, [vidro("porta_diant_e", ESP_TEMPERADO)], abertura="porta_diant_e",
     curso=CURSO_DIANT, itens=[item_ref(V, r"VIDRO da porta dianteira", 11)],
     funcao="Desce para dentro da porta pela máquina de vidro elétrica (interruptores do console, com a chave em ignição).")
peca("quebra_vento_diant_e", "Quebra-vento (vidro do ventilador) da porta dianteira E", V, [vidro("quebravento_e", ESP_TEMPERADO)],
     abertura="porta_diant_e", itens=[item_ref(V, r"VIDRO do ventilador", 10)],
     funcao="Vidro fixo à frente do vidro da porta; não desce.")
peca("vidro_porta_tras_e", "Vidro da porta traseira E", V, [vidro("porta_tras_e", ESP_TEMPERADO)], abertura="porta_tras_e",
     curso=CURSO_TRAS, itens=[item_ref(V, r"VIDRO lateral e porta traseira", 12)],
     funcao="Desce para dentro da porta pela máquina de vidro.")
peca("vidro_fixo_porta_tras_e", "Vidro fixo da porta traseira E", V, [vidro("fixo_tras_e", ESP_TEMPERADO)], abertura="porta_tras_e",
     itens=[item_ref(V, r"VIDRO fixo da porta traseira", 13)])

# máquina de vidro (braços em tesoura, fig. 320), motor, chicote e fixações: tudo no vão entre a chapa de dentro e a de fora,
# abaixo do reforço da porta (y 600) e do ponto mais baixo do vidro (y 614), com 5 mm ou mais de cada chapa. Esquemático: os
# braços não chegam à borda do vidro. A chapa de dentro fica em z -807 a -813 nessa altura.
CONT = MAL["contornos"]
PAINEIS = {p["id"]: p for p in json.loads((R / "data" / "paineis.json").read_text(encoding="utf-8"))["paineis"]}
FURO = {pos: PAINEIS[f"porta_{pos}_estrutura_e"]["furos"][0]["centro"] for pos in ("diant", "tras")}
Y_MEC, Z_MOTOR, Z_FIO = 540.0, -856.0, -846.0


def regulador(x0, x1):
    xm = (x0 + x1) / 2
    base = [
        caixa([xm, 515.0, -821.0], [150.0, 130.0, 3.0], "metal"),  # placa de fixação, sobre os espaçadores
        cil([x0 + 60, 432.0, -828.0], [x1 - 60, 432.0, -828.0], 5.0, "metal"),  # trilho de baixo
        # braços em tesoura
        cil([x0 + 50, 470.0, -832.0], [x1 - 50, 590.0, -832.0], 5.0, "metal"),
        cil([x1 - 50, 470.0, -832.0], [x0 + 50, 590.0, -832.0], 5.0, "metal"),
        cil([xm, 530.0, -834.0], [xm, 530.0, -844.0], 9.0, "metal"),  # pivô central
        # setor dentado e o eixo do pinhão do motor
        cil([xm - 60, Y_MEC, -824.0], [xm - 60, Y_MEC, -830.0], 22.0, "metal", seg=24),
        cil([xm - 60, Y_MEC, -822.0], [xm - 60, Y_MEC, -840.0], 6.0, "metal"),
    ]
    # a placa, o trilho, o setor e o eixo ficam; os braços e o pivô andam com o vidro (um quarto do curso)
    for i, p in enumerate(base):
        p["g"] = "fixo" if i in (0, 1, 5, 6) else "carro"
    return base


for pos, x0, x1, nome, curso in (("diant", -250.0, 200.0, "dianteira", CURSO_DIANT), ("tras", -950.0, -500.0, "traseira", CURSO_TRAS)):
    peca(f"regulador_vidro_{pos}_e", f"Máquina de vidro elétrica da porta {nome} E", "Maçaneta externa e regulador manual do vidro",
         regulador(x0, x1), abertura=f"porta_{pos}_e", curso=[c / 4 for c in curso],
         funcao="Regulador com braços em tesoura movido pelo motor da porta (opcional T18). Os reguladores com número no catálogo são os de manivela, que não valem para este carro.")

# motor do vidro (opcional T18): com o redutor no eixo do setor
MT = "Mecanismo e trava da porta dianteira"


def motor_vidro(xm):
    xc = xm - 60
    return [
        cil([xc, Y_MEC, -839.0], [xc, Y_MEC, -855.0], 27.0, "metal", seg=24),  # redutor, no eixo do setor
        cil([xc + 18, Y_MEC, Z_MOTOR], [xc + 98, Y_MEC, Z_MOTOR], 19.0, "plastico", seg=20),  # motor
        cil([xc + 98, Y_MEC, Z_MOTOR], [xc + 106, Y_MEC, Z_MOTOR], 12.0, "metal", seg=14),
        caixa([xc + 112, Y_MEC, Z_MOTOR], [14.0, 16.0, 20.0], "plastico"),  # conector
    ]


def chicote_porta(pos, xm):
    """Do conector do motor, pelo vão, até o passa-fio da chapa de dentro, junto da dobradiça (gira com a porta)."""
    xf = FURO[pos][0]
    pts = [[xm + 66.0, Y_MEC, Z_MOTOR], [xm + 90.0, Y_MEC, Z_FIO], [xf - 30.0, Y_MEC, Z_FIO], [xf, Y_MEC, -838.0], [xf, Y_MEC, -795.0]]
    return [cil(a_, b_, 5.0, "borracha", seg=10) for a_, b_ in zip(pts, pts[1:])]


def passa_fio_porta(pos):
    x, y, z = FURO[pos]
    return [cil([x, y, z - 7.0], [x, y, z + 7.0], 12.0, "borracha", ri=6.0, seg=24),
            cil([x, y, z - 8.0], [x, y, z - 6.0], 16.0, "borracha", ri=6.0, seg=24),
            cil([x, y, z + 6.0], [x, y, z + 8.0], 16.0, "borracha", ri=6.0, seg=24)]


def presilhas_porta(pos, xm):
    """Espaçadores da placa da máquina e presilhas do chicote, encostados na chapa de dentro."""
    prims = [cil([xm + dx, y, -812.5], [xm + dx, y, -820.0], 8.0, "metal", seg=12) for dx, y in ((-60, 565.0), (60, 565.0), (0, 465.0))]
    xf = FURO[pos][0]
    for x in (xm + 130.0, (xm + 130.0 + xf - 60.0) / 2, xf - 60.0):
        prims += [cil([x - 4, Y_MEC, Z_FIO], [x + 4, Y_MEC, Z_FIO], 8.0, "plastico", ri=5.5, seg=16),
                  cil([x, Y_MEC, -839.0], [x, Y_MEC, -812.5], 3.0, "plastico", seg=8)]
    return prims


CF = "Chicotes e fixações"
for pos, xm, nome in (("diant", -25.0, "dianteira"), ("tras", -725.0, "traseira")):
    peca(f"motor_vidro_{pos}_e", f"Motor do vidro elétrico da porta {nome} E", MT, motor_vidro(xm), abertura=f"porta_{pos}_e",
         pn=pn_unico(MT, r"MOTOR de acionamento do vidro", item=2), pn_d=pn_unico(MT, r"MOTOR de acionamento do vidro", item=2) if pos == "diant" else None,
         itens=[item_ref(MT, r"MOTOR de acionamento do vidro", 2)],
         funcao="Motor com redutor sem-fim no eixo do setor dentado: gira num sentido ou no outro conforme o interruptor do console e não deixa o vidro descer sozinho."
                + ("" if pos == "diant" else " O catálogo lista três motores (dianteiros e traseiro esquerdo): o da porta traseira direita fica sem número."))
    peca(f"chicote_porta_{pos}_e", f"Chicote do vidro elétrico da porta {nome} E", CF, chicote_porta(pos, xm), abertura=f"porta_{pos}_e",
         funcao="Trecho do chicote que corre dentro da porta, do motor do vidro até o passa-fio junto da dobradiça, preso por presilhas.")
    peca(f"passa_fio_porta_{pos}_e", f"Passa-fio do chicote da porta {nome} E", CF, passa_fio_porta(pos), abertura=f"porta_{pos}_e",
         funcao="Anel de borracha no furo da chapa de dentro da porta, por onde o chicote sai para a coluna.")
    peca(f"presilhas_porta_{pos}_e", f"Presilhas e espaçadores da porta {nome} E", CF, presilhas_porta(pos, xm), abertura=f"porta_{pos}_e",
         funcao="Espaçadores que prendem a máquina do vidro à chapa de dentro e presilhas que seguram o chicote da porta.")

# ======================================================================= 2. Vedações e borrachas
VG = "Vidros"
VD = "Vedadores da carroceria"
GP = "Guarnição das portas"
peca("guarnicao_parabrisa", "Guarnição do vidro do pára-brisa", VG,
     [varrer({"ref": "vidro_parabrisa"}, "U", "borracha", esc=0.9)], pn=pn_unico(VG, r"GUARNI..O do vidro do p.ra-brisa", item=2),
     itens=[item_ref(VG, r"GUARNI..O do vidro do p.ra-brisa", 2)], funcao="Perfil em U: abraça a borda do vão e o vidro, vedando a água.")
peca("guarnicao_vidro_traseiro", "Guarnição do vidro traseiro", VG,
     [varrer({"ref": "vidro_vigia"}, "U", "borracha", esc=0.9)], pn=pn_unico(VG, r"GUARNI..O do vidro traseiro", item=6),
     itens=[item_ref(VG, r"GUARNI..O do vidro traseiro", 6)])
peca("vedador_capo", "Vedador do capô (borracha da borda)", VD,
     [varrer({"ref": "borda_capo"}, "bulbo", "borracha", esc=0.8, u0=-14.0, v0=-12.0)], funcao="Bulbo de borracha ao longo da borda do vão do capô; o catálogo não dá número para ele.")
peca("guarnicao_tampa_porta_malas", "Guarnição da tampa do porta-malas", "Tampa do porta-malas",
     [varrer({"ref": "borda_tampa"}, "bulbo", "borracha", esc=0.8, u0=-14.0, v0=-12.0)], pn=pn_unico("Tampa do porta-malas", r"GUARNI..O da tampa do porta-malas", item=4),
     itens=[item_ref("Tampa do porta-malas", r"GUARNI..O da tampa do porta-malas", 4)])
pn_gt = pn_unico(GP, r"GUARNI..O da porta traseiro c/ retentor", "e", 7)
pn_gt_d = pn_unico(GP, r"GUARNI..O da porta traseiro c/ retentor", "d", 7)
peca("guarnicao_porta_diant_e", "Guarnição da porta dianteira E (com retentor)", GP,
     [varrer({"ref": "borda_porta_diant_e"}, "bulbo", "borracha", esc=0.8, u0=-10.0, v0=-6.0)],
     pn=pn_unico(GP, r"GUARNI..O c/ retentor da porta dianteira", "e", 3), pn_d=pn_unico(GP, r"GUARNI..O c/ retentor da porta dianteira", "d", 3),
     itens=[item_ref(GP, r"GUARNI..O c/ retentor da porta dianteira", 3)], abertura="porta_diant_e")
peca("guarnicao_porta_tras_e", "Guarnição da porta traseira E (com retentor)", GP,
     [varrer({"ref": "borda_porta_tras_e"}, "bulbo", "borracha", esc=0.8, u0=-10.0, v0=-6.0)], pn=pn_gt, pn_d=pn_gt_d,
     itens=[item_ref(GP, r"GUARNI..O da porta traseiro c/ retentor", 7)], abertura="porta_tras_e")


def borda_inferior(nome, folga_y=3.0):
    """Trecho da borda de baixo de um vidro (a soleira da janela), de trás para a frente, como pontos."""
    c = CONT[nome]
    ymin = min(p[1] for p in c)
    t = sorted([p for p in c if p[1] <= ymin + folga_y], key=lambda p: p[0])
    return [[p[0], p[1] - 4.0, p[2]] for p in t]


peca("raspador_vidro_porta_diant_e", "Vedador do vidro da porta dianteira E (raspador)", GP,
     [varrer({"pontos": borda_inferior("vidro_porta_diant_e"), "fechado": False}, "labio", "borracha", esc=0.9, lado=-1, normal=[0, 1, 0])],
     abertura="porta_diant_e", itens=[item_ref(GP, r"VEDADOR do vidro da janela da porta dianteira", 4)],
     funcao="Raspador de borracha na soleira da janela: limpa o vidro quando ele sobe e desce.")
peca("raspador_vidro_porta_tras_e", "Vedador do vidro da porta traseira E (raspador)", GP,
     [varrer({"pontos": borda_inferior("vidro_porta_tras_e"), "fechado": False}, "labio", "borracha", esc=0.9, lado=-1, normal=[0, 1, 0])],
     abertura="porta_tras_e", itens=[item_ref(GP, r"GUARNI..O do do vidro da porta", 8)])

# coifas do painel corta-fogo (furos de data/corta_fogo_furos.json; o painel é feito em pecas_cad/carroceria/gerar_estrutura.py)
X_CF = 641.5
for f in FUROS["furos"]:
    cy, cz = f["centro_yz"]
    sy, sz = f["semi_furo_yz"]
    py, pz = f["semi_peca_yz"]
    if sy - py > 20:  # furo oblongo (pedal de freio): a coifa acompanha a borda do furo
        r = sz - 4.0
        ex = max(0.0, sy - sz)
        n = 10
        pts = [[X_CF, cy - ex + r * math.sin(a), cz + r * math.cos(a)] for a in [math.pi * k / n for k in range(n + 1)]]
        pts += [[X_CF, cy + ex - r * math.sin(a), cz - r * math.cos(a)] for a in [math.pi * k / n for k in range(n + 1)]]
        cam = {"pontos": [[round(c, 1) for c in p] for p in pts], "fechado": True}
    else:
        cam = {"elipse": {"c": [X_CF, cy, cz], "semi": [round(py + 4.5, 1), round(pz + 4.5, 1)], "plano": "x", "n": 28}}
    peca(f"coifa_{f['peca']}", f"Coifa do painel corta-fogo ({f['nome']})", "Painel dianteiro",
         [varrer(cam, "coifa", "borracha", esc=1.0)], funcao=f"Borracha que veda o furo do corta-fogo por onde passa a {f['nome']}; sem número no catálogo.",
         espelhar=False)

# vedadores de drenagem do assoalho (fig. 280): tampões de borracha nos furos de dreno
drenos = [cil([x, 293.0, s * 620.0], [x, 300.4, s * 620.0], 13.0, "borracha", seg=16) for x in (380.0, -150.0, -600.0) for s in (-1, 1)]
peca("vedadores_dreno_assoalho", "Vedadores de drenagem do assoalho", VD, drenos, itens=[item_ref(VD, r"VEDADOR de drenagem", 5)],
     espelhar=False, funcao="Tampões de borracha dos furos de dreno do assoalho (o catálogo traz dez números diferentes, então o número não é ligado).")

# ======================================================================= 3. Frisos, grade e para-choques
GR = "Grade do radiador"
x_g = 2124.0
prims = []
for s in (0, 1):  # moldura cromada: duas barras horizontais e duas laterais
    prims.append(caixa([x_g, 575.0 + s * 150.0, 0.0], [30.0, 12.0, 884.0], "cromo"))
for s in (-1, 1):
    prims.append(caixa([x_g, 650.0, s * 436.0], [30.0, 162.0, 12.0], "cromo"))
for k in range(7):
    prims.append(caixa([x_g - 2.0, 596.0 + k * 21.0, 0.0], [20.0, 6.0, 860.0], "plastico"))
prims.append(caixa([x_g - 2.0, 650.0, 0.0], [20.0, 140.0, 8.0], "plastico"))  # montante central
# ferragens que o catálogo lista para a grade (as 3 porcas de pressão e os 4 parafusos da extensão do capuz); o parafuso da
# grade em si (11041732) já é o do retentor da alavanca em outra seção e conta lá
fix_grade = [ponto("11073181", [x_g, 574.0 + 150.0 * (k // 2), -400.0 + 800.0 * (k % 2)], [0, 1, 0] if k // 2 else [0, -1, 0], "M6", 16.0) for k in range(4)]
fix_grade += [ponto("09300722", [x_g - 10.0, 650.0 + dy, dz], [-1, 0, 0], "M6", None, "porca_trava") for dy, dz in ((60, -300), (-60, 0), (60, 300))]
peca("grade_radiador", "Grade do radiador (Diplomata SE)", GR, prims, itens=[item_ref(GR, r"PARAFUSO da grade do radiador", 7)], espelhar=False, pontos=fix_grade,
     funcao="Moldura cromada com aletas pretas, presa ao painel dianteiro por três parafusos e porcas de pressão; o catálogo só lista as ferragens, a forma é estimada.")
a_cv = MAL["ancoras"].get("grade_curvao")
if a_cv:
    prims = [caixa([a_cv["p"][0], a_cv["p"][1] + 3.0, 0.0], [60.0, 6.0, 780.0], "plastico")] + [
        caixa([a_cv["p"][0], a_cv["p"][1] + 7.0, z], [50.0, 3.0, 6.0], "plastico") for z in range(-360, 361, 40)]
    peca("grade_ventilacao_curvao", "Grade de ventilação do curvão", "Painel dianteiro", prims, pn=pn_unico("Painel dianteiro", r"GRADE de ventila", item=4),
         itens=[item_ref("Painel dianteiro", r"GRADE de ventila", 4)], espelhar=False)


def pc_caminho(frente):
    # plano (x, z), do lado E para o D; y constante no centro do para-choque
    if frente:
        ptos = [(2102, -812), (2127, -760), (2150, -650), (2158, -500), (2158, 500), (2150, 650), (2127, 760), (2102, 812)]
        y = 465.0
    else:
        ptos = [(-2570, -812), (-2595, -760), (-2618, -650), (-2628, -500), (-2628, 500), (-2618, 650), (-2595, 760), (-2570, 812)]
        y = 515.0
    return y, ptos


def interpola(ptos, n_por_trecho=4):
    out = []
    for (a, b) in zip(ptos, ptos[1:]):
        for k in range(n_por_trecho):
            t = k / n_por_trecho
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    out.append(ptos[-1])
    return out


def pc_pecas(frente):
    sufixo = "diant" if frente else "tras"
    sec = "Pára-choque dianteiro" if frente else "Pára-choque traseiro"
    y, ptos = pc_caminho(frente)
    lado = 1 if frente else -1  # u para fora = +x na frente, -x atrás
    pts = [[round(x, 1), y, round(z, 1)] for x, z in interpola(ptos)]
    centro = [p for p in pts if abs(p[2]) <= 700.0]
    ponta_e = [p for p in pts if p[2] <= -700.0 or p is pts[0]]
    ponta_e = [p for p in pts if p[2] <= -690.0]
    # barra: de -700 a +700 (o ponto de corte cai num ponto do caminho: z = ±650/±760 não; usa 650 e 760 interpolado)
    pts_barra = [p for p in pts if abs(p[2]) <= 760.0]
    sinal = 1 if frente else -1
    desc = "cinza" if frente else "primer"
    peca(f"para_choque_{sufixo}", f"Pára-choque {'dianteiro' if frente else 'traseiro'} ({desc})", sec,
         [varrer({"pontos": [p for p in pts_barra], "fechado": False}, "pc", "cinza", lado=lado)], pn=pn_unico(sec, r"P.RA-CHOQUE (dianteiro|traseiro)", item=1),
         itens=[item_ref(sec, r"P.RA-CHOQUE (dianteiro|traseiro)", 1)], espelhar=False,
         funcao="Chapa de aço estampada em C; o catálogo diz cinza (dianteiro) e primer (traseiro), sem cromado nesta versão.")
    # tira protetora (borracha) na face, do lado E
    tira = [p for p in pts if -690.0 <= p[2] <= -60.0]
    pn_t = lados(sec, r"TIRA PROTETORA", item=2)
    peca(f"tira_protetora_{sufixo}_e", f"Tira protetora do pára-choque {'dianteiro' if frente else 'traseiro'} E", sec,
         [varrer({"pontos": tira, "fechado": False}, "tira", "borracha", u0=22.0 + 1.5, lado=lado)], pn=pn_t[0], pn_d=pn_t[1], itens=[item_ref(sec, r"TIRA PROTETORA", 2)])
    ter = [p for p in pts if p[2] <= -650.0]
    pn_x = lados(sec, r"TERMINAL", item=6)
    peca(f"terminal_{sufixo}_e", f"Terminal do pára-choque {'dianteiro' if frente else 'traseiro'} E", sec,
         [varrer({"pontos": ter, "fechado": False}, "pc", "cinza", esc=1.0, lado=lado)], pn=pn_x[0], pn_d=pn_x[1], itens=[item_ref(sec, r"TERMINAL", 6)])
    xf = (2158.0 + 22.0 if frente else -2628.0 - 22.0)
    peca(f"batente_{sufixo}", f"Batente do pára-choque {'dianteiro' if frente else 'traseiro'} (moldura central)", sec,
         [caixa([xf + sinal * 6.0, y, 0.0], [14.0, 70.0, 150.0], "borracha"), caixa([xf, y, 0.0], [8.0, 100.0, 190.0], "cinza")],
         pn=pn_unico(sec, r"BATENTE", item=3), itens=[item_ref(sec, r"BATENTE", 3)], espelhar=False)
    # suportes parafusados entre o pára-choque e a longarina (atrás da chapa): lateral e central
    xs = 2158.0 if frente else -2628.0
    suportes = (("lateral", -640.0, "lateral"), ("central", -250.0, "central")) if frente else (("superior", -520.0, "do p.ra-choque traseiro superior"),)
    for nome, z, rotulo in suportes:
        x0 = xs - sinal * 36.0
        pontos = []
        # o catálogo dá 2 parafusos do suporte no pára-choque dianteiro (um por lado, no suporte central) e 2 "frontais" no traseiro
        if (frente and nome == "central") or not frente:
            pn_p, rosca = ("06698204", "3/8") if frente else ("52270678", "M8")
            pontos.append(ponto(pn_p, [x0 + sinal * 16.0, y + 20.0, z], [sinal, 0, 0], rosca, 30.0))
        padrao = rf"SUPORTE {rotulo}"
        pn_s = lados(sec, padrao, item=7)
        peca(f"suporte_{nome}_pc_{sufixo}_e", f"Suporte {nome} do pára-choque {'dianteiro' if frente else 'traseiro'} E", sec,
             [caixa([x0, y, z], [36.0, 66.0, 90.0], "metal")], pn=pn_s[0], pn_d=pn_s[1], itens=[item_ref(sec, padrao, 7)], pontos=pontos)


pc_pecas(True)
pc_pecas(False)

# frisos e calhas do teto (fig. 434)
MO = "Molduras"
bt = CONT["borda_teto_e"]
corte = max(i for i, p in enumerate(bt) if p[0] >= -365.0)
fr_d = lados(MO, r"MOLDURA da calha do teto diant", item=34)
fr_t = lados(MO, r"MOLDURA da calha do teto tras", item=35)
peca("calha_teto_diant_e", "Moldura da calha do teto, dianteira E", MO,
     [varrer({"ref": "borda_teto_e"}, "calha", "cromo", trecho=[0, corte], lado=-1, normal=[0, 1, 0], v0=3.0)], pn=fr_d[0], pn_d=fr_d[1], itens=[item_ref(MO, r"calha do teto diant", 34)])
peca("calha_teto_tras_e", "Moldura da calha do teto, traseira E", MO,
     [varrer({"ref": "borda_teto_e"}, "calha", "cromo", trecho=[corte, len(bt) - 1], lado=-1, normal=[0, 1, 0], v0=3.0)], pn=fr_t[0], pn_d=fr_t[1], itens=[item_ref(MO, r"calha do teto tras", 35)])
peca("moldura_painel_traseiro_sup", "Moldura superior do painel traseiro", MO,
     [varrer({"pontos": [[-2592.0, 826.0, z] for z in range(-740, 741, 80)], "fechado": False}, "friso", "cromo", normal=[-1, 0, 0])],
     pn=pn_unico(MO, r"MOLDURA do painel traseiro superior", item=22), itens=[item_ref(MO, r"MOLDURA do painel traseiro superior", 22)], espelhar=False)
peca("moldura_painel_traseiro_inf", "Moldura inferior do painel traseiro", MO,
     [varrer({"pontos": [[-2592.0, 600.0, z] for z in range(-640, 641, 80)], "fechado": False}, "friso", "cromo", normal=[-1, 0, 0])],
     pn=pn_unico(MO, r"MOLDURA do painel traseiro inferior", item=23), itens=[item_ref(MO, r"MOLDURA do painel traseiro inferior", 23)], espelhar=False)

# Molduras laterais largas, cinza com dois filetes cromados (fotos do carro): na parte baixa (y 335 a 535) do paralama, da porta dianteira, da porta traseira e do quarto.
# A chapa da lateral E foi medida na lataria própria (public/models/lataria_paineis.glb, raio em +z): z = -864 (y 330), -873 (y 400), -878 (y 470), -882 (y 540) nas portas,
# então a moldura inclina 4,9° e fica ~3 mm para fora; no quarto a chapa fecha para dentro (z -866 a x = -1900, y 435). Só o lado E: o D é o espelho.
ML = "Moldura lateral"
INCL_PORTA, INCL_QUARTO = -4.9, -6.0


def moldura_lateral(pid, nome, x0, x1, zc, incl, abertura=None):
    xm, comp = (x0 + x1) / 2.0, abs(x0 - x1)
    prims = [caixa([xm, 435.0, zc - 2.0], [comp, 200.0, 6.0], "cinza", r=[incl, 0.0, 0.0])]
    for y in (505.0, 455.0):  # filetes cromados
        dz = (y - 435.0) * math.tan(math.radians(incl))
        prims.append(caixa([xm, y, zc - 5.2 + dz], [comp - 20.0, 4.0, 1.6], "cromo", r=[incl, 0.0, 0.0]))
    kw = {"abertura": abertura} if abertura else {}
    peca(pid, nome, ML, prims, funcao="Moldura de plástico cinza com dois filetes cromados na parte baixa da lateral (foto do carro); o catálogo consultado não a traz como peça, então a forma e a posição são estimadas.", **kw)


moldura_lateral("moldura_lateral_paralama_e", "Moldura lateral do paralama dianteiro E", 905.0, 650.0, -877.5, INCL_PORTA)
moldura_lateral("moldura_lateral_diant_e", "Moldura lateral da porta dianteira E", 640.0, -325.0, -877.5, INCL_PORTA, "porta_diant_e")
moldura_lateral("moldura_lateral_tras_e", "Moldura lateral da porta traseira E", -385.0, -920.0, -877.5, INCL_PORTA, "porta_tras_e")
moldura_lateral("moldura_lateral_quarto_e", "Moldura lateral do quarto traseiro E", -1750.0, -2150.0, -868.0, INCL_QUARTO)
# friso cromado na face dos para-choques (fotos): uma tira reta no trecho central
peca("moldura_para_choque_diant", "Friso cromado do pára-choque dianteiro", ML,
     [varrer({"pontos": [[2182.0, 480.0, z] for z in range(-500, 501, 100)], "fechado": False}, "friso", "cromo", normal=[1, 0, 0])], espelhar=False,
     funcao="Tira cromada na face do pára-choque cinza (foto do carro); o catálogo consultado não a traz, então a posição é estimada.")
peca("moldura_para_choque_tras", "Friso cromado do pára-choque traseiro", ML,
     [varrer({"pontos": [[-2652.0, 548.0, z] for z in range(-500, 501, 100)], "fechado": False}, "friso", "cromo", normal=[-1, 0, 0])], espelhar=False,
     funcao="Tira cromada na face do pára-choque cinza (foto do carro), acima da placa; o catálogo consultado não a traz, então a posição é estimada.")

# ======================================================================= 4. Faróis, lanternas e luz da placa
FL = "Farol e lanterna dianteira"
LT = "Lanterna traseira e lanterna da licença"


def lampada(a, b, r=7.0):
    return [cil(a, b, r, "lampada", seg=12), esfera(b, r * 1.15, "lampada")]


def moldura(x, y, z, dy, dz, esp, m="cromo", prof=9.0):
    """Quadro retangular (a moldura da lente), em x."""
    h = esp
    return [
        caixa([x, y + dy / 2 - h / 2, z], [prof, h, dz], m), caixa([x, y - dy / 2 + h / 2, z], [prof, h, dz], m),
        caixa([x, y, z - dz / 2 + h / 2], [prof, dy, h], m), caixa([x, y, z + dz / 2 - h / 2], [prof, dy, h], m),
    ]


XF = 2132.0
yf, zf = 654.0, -603.0
prims = [
    # carcaça (casca aberta para a frente)
    caixa([XF - 21.0, yf, zf], [2.0, 134.0, 312.0], "plastico"), caixa([XF - 21.0 + 0.0, yf + 66.0, zf], [40.0, 2.0, 312.0], "plastico"),
    caixa([XF - 21.0, yf - 66.0, zf], [40.0, 2.0, 312.0], "plastico"), caixa([XF - 21.0, yf, zf - 155.0], [40.0, 134.0, 2.0], "plastico"),
    caixa([XF - 21.0, yf, zf + 155.0], [40.0, 134.0, 2.0], "plastico"),
    # refletor parabólico atrás, voltado para a frente
    rev([XF - 38.0, yf, zf], [1, 0, 0], [[0, 0], [22, 5], [44, 17], [60, 36], [66, 40]], "refletor", seg=32),
    *lampada([XF - 36.0, yf, zf], [XF - 14.0, yf, zf], 8.0),
    caixa([XF - 0.5, yf, zf], [3.0, 128.0, 306.0], "lente_clara"),  # lente
    *moldura(XF + 3.0, yf, zf, 140.0, 318.0, 6.0),
]
fix_farol = [ponto("11035602", [XF - 40.0, yf + dy, zf + dz], [-1, 0, 0], "M6", None, "arruela_lisa") for dy, dz in ((55, -135), (55, 0), (55, 135), (-55, -135), (-55, 0), (-55, 135))]
peca("farol_e", "Farol E", FL, prims, existente=True, pn=pn_unico(FL, r"FAROL conj", "e", 1), pn_d=pn_unico(FL, r"FAROL conj", "d", 1),
     itens=[item_ref(FL, r"FAROL conj", 1)], pontos=fix_farol, funcao="Conjunto óptico retangular: carcaça, refletor, lâmpada H4 e lente lisa.")
yl = 556.0
prims = [
    caixa([XF - 16.0, yl, zf], [30.0, 44.0, 310.0], "plastico"),
    caixa([XF - 29.5, yl, zf], [1.0, 38.0, 300.0], "refletor"),  # fundo refletor
    caixa([XF - 0.5, yl, zf], [3.0, 40.0, 304.0], "lente_ambar"),
    *moldura(XF + 2.5, yl, zf, 50.0, 316.0, 5.0, prof=7.0),
    *lampada([XF - 25.0, yl, zf - 90.0], [XF - 8.0, yl, zf - 90.0], 6.0), *lampada([XF - 25.0, yl, zf + 90.0], [XF - 8.0, yl, zf + 90.0], 6.0),
]
peca("farolete_e", "Farolete / lanterna dianteira E", FL, prims, existente=True, pn=pn_unico(FL, r"LANTERNA dianteira", "e", 4), pn_d=pn_unico(FL, r"LANTERNA dianteira", "d", 4),
     itens=[item_ref(FL, r"LANTERNA dianteira", 4)], funcao="Lanterna de posição e indicador de direção (lente âmbar), com duas lâmpadas de 21 W.")
# traseira: o x cresce para a frente; a lente fica atrás (x mais negativo)
XT = -2590.0
yt, zt = 715.0, -584.0
lente_z = [(-765.0, -500.0, "lente_vermelha"), (-500.0, -440.0, "lente_ambar"), (-440.0, -403.0, "lente_branca")]
prims = [
    caixa([XT - 8.0, yt, zt], [16.0, 144.0, 360.0], "plastico"),
    caixa([XT + 1.0, yt, zt], [2.0, 138.0, 354.0], "refletor"),
]
for z0, z1, m in lente_z:
    prims.append(caixa([XT - 18.0, yt, (z0 + z1) / 2], [6.0, 140.0, (z1 - z0) - 2.0], m))
    prims += lampada([XT - 2.0, yt, (z0 + z1) / 2], [XT - 14.0, yt, (z0 + z1) / 2], 7.0 if z1 - z0 > 100 else 6.0)
prims += lampada([XT - 2.0, yt + 36.0, -640.0], [XT - 14.0, yt + 36.0, -640.0], 7.0) + lampada([XT - 2.0, yt - 36.0, -640.0], [XT - 14.0, yt - 36.0, -640.0], 7.0)
prims += moldura(XT - 20.0, yt, zt, 146.0, 362.0, 5.0, "cromo", prof=4.0)
fix_lt = [ponto("11024191", [XT + 4.0, yt, zt], [1, 0, 0], "M5", None, "arruela_pressao")]
peca("lanterna_tras_e", "Lanterna traseira E (R69)", LT, prims, existente=True, pn=pn_unico(LT, r"LANTERNA traseira", "e", 1), pn_d=pn_unico(LT, r"LANTERNA traseira", "d", 1),
     itens=[item_ref(LT, r"LANTERNA traseira", 1)], pontos=fix_lt,
     funcao="Lanterna traseira da série R: lente vermelha (posição e freio), âmbar (seta) e branca (ré), com junta e soquetes.")
xr = -2603.0
prims = [caixa([xr + 6.0, 668.0, -346.0], [12.0, 36.0, 106.0], "plastico"), caixa([xr - 1.0, 668.0, -346.0], [4.0, 32.0, 100.0], "lente_branca"),
         caixa([xr + 11.5, 668.0, -346.0], [1.0, 30.0, 96.0], "refletor"), *lampada([xr + 6.0, 668.0, -346.0], [xr - 3.0, 668.0, -346.0], 6.0)]
peca("farol_re_e", "Farol de marcha à ré E", LT, prims, existente=True, funcao="Lâmpada de ré sob o pára-choque traseiro; sem número próprio no catálogo desta série.")
prims = [caixa([-2594.0, 783.0, 0.0], [20.0, 14.0, 72.0], "plastico"), caixa([-2595.0 - 9.0, 779.0, 0.0], [3.0, 8.0, 64.0], "lente_clara"),
         caixa([-2583.5, 783.0, 0.0], [1.0, 12.0, 68.0], "refletor"), *lampada([-2594.0, 783.0, 0.0], [-2601.0, 779.0, 0.0], 3.0)]
peca("luz_placa", "Luz da placa (licença)", LT, prims, existente=True, espelhar=False, funcao="Lanterna da licença, no painel traseiro; o catálogo não traz a peça para esta série.")
# lanternas traseiras em faixa (fotos): entre as duas lanternas laterais, três lentes vermelhas e a faixa escura de baixo, de uma lanterna à outra
peca("lanterna_tras_faixa", "Faixa central das lanternas traseiras", LT,
     [caixa([-2597.0, 712.0, zc], [12.0, 110.0, 150.0], "lente_vermelha") for zc in (-190.0, 0.0, 190.0)] +
     [caixa([-2597.0, 652.0, 0.0], [12.0, 20.0, 560.0], "plastico")], espelhar=False,
     funcao="Parte central da faixa de lanternas, entre as lanternas laterais (foto do carro); o catálogo consultado não a traz separada, então a forma é estimada.")

# ======================================================================= 5. Maçanetas, fechaduras, retrovisores, emblemas, antena
MC = "Maçaneta externa"
a = MAL["ancoras"]


def macaneta(nome, ancora_nome, dx, pn_sec, com_cilindro):
    anc = a[ancora_nome]
    n = anc["n"]
    rx = round(math.degrees(math.asin(n[1])), 1)
    c = sobre(anc, 0.0, 0.0, 11.0)
    prims = [
        caixa(sobre(anc, 0.0, 0.0, 1.0), [180.0, 44.0, 2.0], "cromo", r=[rx, 0, 0]),  # espelho (placa)
        caixa(c, [140.0, 20.0, 9.0], "cromo", r=[rx, 0, 0]),  # alça
        caixa(sobre(anc, -66.0, 0.0, 5.0), [12.0, 18.0, 10.0], "cromo", r=[rx, 0, 0]),
        caixa(sobre(anc, 66.0, 0.0, 5.0), [12.0, 18.0, 10.0], "cromo", r=[rx, 0, 0]),
    ]
    if com_cilindro:
        e = sobre(anc, 130.0, 6.0, 0.0)
        # cilindro da fechadura, atrás da alça (o carro anda para +x; a maçaneta fica no fim da porta, atrás)
        prims.append(cil(e, [e[0] + n[0] * 5.0, e[1] + n[1] * 5.0, e[2] + n[2] * 5.0], 11.0, "cromo", seg=16))
    return prims


pn_m = lados(MC, r"MA.ANETA externa da porta", item=1)
peca("macaneta_externa_diant_e", "Maçaneta externa da porta dianteira E", MC, macaneta("diant", "macaneta_diant_e", 0, MC, True), abertura="porta_diant_e",
     pn=pn_m[0], pn_d=pn_m[1], itens=[item_ref(MC, r"MA.ANETA externa da porta", 1)])
peca("macaneta_externa_tras_e", "Maçaneta externa da porta traseira E", MC, macaneta("tras", "macaneta_tras_e", 0, MC, False), abertura="porta_tras_e",
     pn=pn_m[0], pn_d=pn_m[1], itens=[item_ref(MC, r"MA.ANETA externa da porta", 1)],
     funcao="O catálogo dá uma só maçaneta externa para as quatro portas (sem cilindro nas traseiras).")
an = a["retrovisor_e"]
b0 = sobre(an, 0.0, 15.0, 4.0)
prims = [
    caixa(b0, [52.0, 26.0, 36.0], "plastico"),
    cil(b0, [b0[0] - 14.0, b0[1] + 62.0, b0[2] - 110.0], 6.0, "metal", seg=12),
    caixa([b0[0] - 16.0, b0[1] + 78.0, b0[2] - 150.0], [64.0, 118.0, 170.0], "plastico"),
    caixa([b0[0] - 49.0, b0[1] + 78.0, b0[2] - 150.0], [4.0, 106.0, 158.0], "cromo"),  # o vidro do espelho, voltado para trás
]
peca("retrovisor_externo_e", "Espelho retrovisor externo E", "Espelho retrovisor externo", prims, abertura="porta_diant_e",
     itens=[item_ref("Espelho retrovisor externo", r"PARAFUSO do ret", 7)],
     funcao="Forma genérica: o catálogo lista só os parafusos e a moldura do espelho (sem número do conjunto).")
# emblemas: só texto em relevo
rel = -2.0
# Largura (mm) do texto de bloco: as mesmas regras de src/acabamento_geom.ts (letra de 4 pontos, salvo as de LARG_LETRA; 1 ponto de vão; espaço de 3 pontos).
LARG_LETRA = {"I": 3, "1": 3, "M": 5, "T": 5, ".": 1}


def largura_texto(t, alt):
    pontos, ponto = 0, alt / 7.0
    for ch in t.upper():
        pontos += 3 if ch == " " else LARG_LETRA.get(ch, 4) + 1
    return (pontos - 1) * ponto


# O texto é gerado já na orientação certa de cada lado: texto não se espelha (o D não é o espelho do E). `c` é o canto em que a primeira letra começa;
# `sentido` é o sentido em que a leitura corre, para quem olha de fora: o observador que olha para +x (por trás) tem +z à direita; o que olha para +z (lateral E)
# tem -x à direita; o que olha para -z (lateral D) tem +x à direita.
# Fotos do carro: "4.1/S" à esquerda e "CHEVROLET" à direita da tampa (de quem olha por trás), na altura da fechadura;
# "Diplomata SE" na parte baixa da porta dianteira. Só texto genérico em relevo, sem logotipo de marca (o catálogo traz o emblema do painel traseiro como peça única).
# Os blocos ocupam o mesmo trecho de antes: o `c` do que corre para +z (ou +x) é o início do trecho, calculado a partir da ponta final.
alt_41, alt_chev, alt_dip = 42.0, 30.0, 14.0
peca("emblema_41s_tampa", "Emblema \"4.1/S\" da tampa do porta-malas (texto em relevo)", "Emblemas",
     [texto("4.1/S", [-2590.0, 844.0, round(623.0 - largura_texto("4.1/S", alt_41), 1)], alt_41, rel, "cromo", sentido=1)], espelhar=False,
     itens=[item_ref("Emblemas", r"EMBLEMA do painel traseiro", 9)], funcao="Letras em relevo simples, à esquerda da fechadura (vista por trás); não reproduz logotipos de marca.")
peca("emblema_chevrolet_tampa", "Emblema \"CHEVROLET\" da tampa do porta-malas (texto em relevo)", "Emblemas",
     [texto("CHEVROLET", [-2590.0, 850.0, round(-415.0 - largura_texto("CHEVROLET", alt_chev), 1)], alt_chev, rel, "cromo", sentido=1)], espelhar=False,
     funcao="Letras em relevo simples, à direita da fechadura (vista por trás); só o nome em texto genérico, sem o logotipo da marca.")
peca("emblema_diplomata_se", "Emblema \"Diplomata SE\" da porta dianteira esquerda (texto em relevo)", "Emblemas",
     [texto("DIPLOMATA SE", [610.0, 425.0, -882.0], alt_dip, -2.5, "cromo", sentido=-1, plano="xy")], abertura="porta_diant_e", espelhar=False,
     funcao="Texto pequeno em relevo na parte baixa da porta dianteira esquerda (foto do carro); sem logotipo de marca.")
# lado D: peça própria (o texto não se espelha). Lê-se da esquerda para a direita de quem olha de fora: no lado E isso é da frente para trás (-x), no D, de trás para a frente (+x)
peca("emblema_diplomata_se_dir", "Emblema \"Diplomata SE\" da porta dianteira direita (texto em relevo)", "Emblemas",
     [texto("DIPLOMATA SE", [round(610.0 - largura_texto("DIPLOMATA SE", alt_dip), 1), 425.0, 882.0], alt_dip, 2.5, "cromo", sentido=1, plano="xy")],
     abertura="porta_diant_d", espelhar=False,
     funcao="Texto pequeno em relevo na parte baixa da porta dianteira direita, escrito para ser lido de fora (não é o espelho do esquerdo); sem logotipo de marca.")
# fechadura externa da tampa do porta-malas
peca("fechadura_externa_tampa", "Fechadura externa da tampa do porta-malas", "Tampa do porta-malas",
     [cil([-2589.0, 851.0, 0.0], [-2600.0, 851.0, 0.0], 14.0, "cromo", seg=20), cil([-2600.0, 851.0, 0.0], [-2601.5, 851.0, 0.0], 8.0, "metal", seg=16)],
     espelhar=False, itens=[item_ref("Tampa do porta-malas", r"FECHADURA da tampa", 45)])
# antena no pára-lama direito
aa = a["antena"]
base = aa["p"]
prims = [cil([base[0], base[1] - 2.0, base[2]], [base[0], base[1] + 22.0, base[2]], 14.0, "plastico", seg=16),
         cil([base[0], base[1] + 22.0, base[2]], [base[0] - 150.0, base[1] + 680.0, base[2] + 20.0], 3.0, "metal", seg=8),
         esfera([base[0] - 150.0, base[1] + 684.0, base[2] + 20.0], 5.0, "metal")]
peca("antena", "Antena (AM/FM) do pára-lama direito", "Sistema de som", prims, espelhar=False, itens=[item_ref("Sistema de som", r"ANTENA", None)],
     funcao="O catálogo traz dois números de antena (comum e de dois estágios), então o número não é ligado.")


# ---------------------------------------------------------------- hospedeiros (lote 19)
# Painel da carroceria a que cada peça do acabamento está presa: na vista explodida e no Desmontar ela anda com ele
# (src/data.ts herda a etapa e o caminho). Ids com "_e" valem também para a "_d" (o lado D usa o painel "_d").
HOSPEDEIRO = {
    "vidro_parabrisa": "painel_superior_curvao", "guarnicao_parabrisa": "painel_superior_curvao", "grade_ventilacao_curvao": "painel_superior_curvao",
    "vidro_traseiro": "painel_superior_traseiro", "guarnicao_vidro_traseiro": "painel_superior_traseiro",
    "vedador_capo": "capo_externo", "guarnicao_tampa_porta_malas": "tampa_externo", "fechadura_externa_tampa": "tampa_externo",
    "vidro_porta_diant_e": "porta_diant_armacao_janela_e", "quebra_vento_diant_e": "porta_diant_armacao_janela_e",
    "regulador_vidro_diant_e": "porta_diant_estrutura_e", "motor_vidro_diant_e": "porta_diant_estrutura_e",
    "chicote_porta_diant_e": "porta_diant_estrutura_e", "motor_vidro_tras_e": "porta_tras_estrutura_e", "chicote_porta_tras_e": "porta_tras_estrutura_e", "guarnicao_porta_diant_e": "porta_diant_externo_e",
    "raspador_vidro_porta_diant_e": "porta_diant_externo_e", "macaneta_externa_diant_e": "porta_diant_externo_e",
    "retrovisor_externo_e": "porta_diant_externo_e",
    "vidro_porta_tras_e": "porta_tras_armacao_janela_e", "vidro_fixo_porta_tras_e": "porta_tras_armacao_janela_e",
    "regulador_vidro_tras_e": "porta_tras_estrutura_e", "guarnicao_porta_tras_e": "porta_tras_externo_e",
    "passa_fio_porta_diant_e": "porta_diant_estrutura_e", "presilhas_porta_diant_e": "porta_diant_estrutura_e",
    "passa_fio_porta_tras_e": "porta_tras_estrutura_e", "presilhas_porta_tras_e": "porta_tras_estrutura_e",
    "raspador_vidro_porta_tras_e": "porta_tras_externo_e", "macaneta_externa_tras_e": "porta_tras_externo_e",
    "calha_teto_diant_e": "teto", "calha_teto_tras_e": "teto",
    "moldura_painel_traseiro_sup": "painel_traseiro", "moldura_painel_traseiro_inf": "painel_traseiro",
    "emblema_41s_tampa": "tampa_externo", "emblema_chevrolet_tampa": "tampa_externo", "emblema_diplomata_se": "porta_diant_externo_e", "emblema_diplomata_se_dir": "porta_diant_externo_d",
    "grade_radiador": "avental_diant", "farol_e": "avental_diant", "farolete_e": "avental_diant",
    "lanterna_tras_e": "painel_traseiro", "lanterna_tras_faixa": "painel_traseiro", "farol_re_e": "painel_traseiro", "luz_placa": "painel_traseiro",
    "para_choque_diant": "avental_diant", "moldura_para_choque_diant": "avental_diant", "tira_protetora_diant_e": "avental_diant", "terminal_diant_e": "avental_diant",
    "batente_diant": "avental_diant", "suporte_lateral_pc_diant_e": "avental_diant", "suporte_central_pc_diant_e": "avental_diant",
    "para_choque_tras": "painel_traseiro", "moldura_para_choque_tras": "painel_traseiro", "tira_protetora_tras_e": "painel_traseiro", "terminal_tras_e": "painel_traseiro",
    "batente_tras": "painel_traseiro", "suporte_superior_pc_tras_e": "painel_traseiro",
    "antena": "paralama_diant_d", "vedadores_dreno_assoalho": "tunel_assoalho",
    "moldura_lateral_paralama_e": "paralama_diant_e", "moldura_lateral_diant_e": "porta_diant_externo_e", "moldura_lateral_tras_e": "porta_tras_externo_e", "moldura_lateral_quarto_e": "painel_lateral_tras_e",
    "coifa_coluna_direcao": "painel_corta_fogo", "coifa_pedal_freio": "painel_corta_fogo", "coifa_cabo_embreagem": "painel_corta_fogo",
}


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
    for k in ("pn_gm", "pn_gm_d", "itens_gm", "funcao", "abertura"):
        if k in p:
            d[k] = p[k]
    d["geo"] = {"tipo": "box", "dim": dim, "pos": pos}
    d["espelhar"] = p["espelhar"]
    d["forma"] = pid
    if pid in HOSPEDEIRO:
        d["hospedeiro"] = HOSPEDEIRO[pid]
    d["estimado"] = True
    d["secao_gm"] = p["secao_gm"]
    return d


def escrever_parts(novas, existentes):
    """O sistema "acabamento" é só deste gerador: troca as peças dele no lugar (ou no fim) e não toca nos outros sistemas."""
    parts = D.ler_parts()
    # luminárias que já existem (outros sistemas): só os campos "forma" e "hospedeiro"; o limite da peça fica como estava
    # (a peça que já tem "forma" fica como está: o "hospedeiro" dela pode ter sido tirado de propósito)
    for pid in existentes:
        if "forma" in D.todas(parts)[pid]:
            continue
        campos = {"forma": pid}
        if pid in HOSPEDEIRO:
            campos["hospedeiro"] = HOSPEDEIRO[pid]
        D.corrigir(parts, pid, campos)
    D.trocar_pecas(parts, SISTEMA["id"], SISTEMA["nome"], novas, exclusivo=True)
    D.gravar_parts(parts)
    D.relatar_removidos(REMOCOES_ESPERADAS)


def main():
    ids = [p["id"] for p in PECAS]
    assert len(ids) == len(set(ids)), "ids repetidos: " + str({i for i in ids if ids.count(i) > 1})
    formas = {}
    for p in PECAS:
        f = {"prims": p["prims"]}
        if p.get("curso"):
            f["curso"] = p["curso"]
        formas[p["id"]] = f
    novas = [peca_json(p) for p in PECAS if not p["existente"]]
    existentes = [p["id"] for p in PECAS if p["existente"]]
    escrever_parts(novas, existentes)
    out = {
        "versao": 1,
        "descricao": "Formas do acabamento externo (lote 18): primitivas lidas por src/acabamento_geom.ts, em mm, só o lado E (o D é o espelho z -> -z). Geradas por tools/lote18.py; os limites, por tools/lote18_exportar.mjs.",
        "formas": formas,
        "limites": LIMITES,
    }
    D.gravar(SAIDA, out, "compacto", final=True)
    com_pn = sum(1 for p in PECAS if p.get("pn_gm"))
    com_pn_d = sum(1 for p in PECAS if p.get("pn_gm_d"))
    print(f"{len(novas)} peças novas + {len(existentes)} luminárias com forma; {com_pn} com PN (E/central), {com_pn_d} com PN do lado D; limites: {len(LIMITES)}/{len(PECAS)}")


if __name__ == "__main__":
    main()
