"""Lote 17: liga a carroceria em painéis ao resto dos dados.

Uso:  python tools/lote17.py      (só a biblioteca padrão; idempotente; roda DEPOIS do blender/segmentar_lataria.py)

Lê data/paineis.json (contornos, espessura, junta, PN) e data/paineis_medido.json (caixa de cada painel, medida no Blender) e:
  1. grava o sistema "carroceria" em data/parts.json (uma peça por painel "_e" ou central; o "_d" é espelhado pelo app);
  2. confere cada número GM no catálogo (tem de existir, aplicar ao carro e ser inequívoco: o item do catálogo tem de dar
     um só número para o lado) e acha o número do item na figura, que vira o rótulo da vista explodida;
  3. pontos de fixação (lote 16b) dos pára-lamas e das dobradiças do capô e da tampa, com a medida do catálogo;
  4. grava em data/aberturas.json o pivô (mm) de cada abertura, que os painéis das portas, do capô e da tampa usam.
O catálogo (data/catalogo_gm.json) fica fora do git: o que vai para o JSON são só os números e o do item.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from catalogo_regras import carregar_config, situacao  # noqa: E402

R = pathlib.Path(__file__).resolve().parents[1]
PARTS = R / "data" / "parts.json"
PAINEIS = json.loads((R / "data" / "paineis.json").read_text(encoding="utf-8"))
MEDIDO = json.loads((R / "data" / "paineis_medido.json").read_text(encoding="utf-8"))
CAT = json.loads((R / "data" / "catalogo_gm.json").read_text(encoding="utf-8"))
EXTRACAO = json.loads((R / "data" / "fixadores_gm.json").read_text(encoding="utf-8"))["fixadores"]
CFG = carregar_config(R / "data")
POL = 25.4
ARQUIVO = "lataria_paineis.glb"
SISTEMA = {"id": "carroceria", "nome": "Carroceria em painéis"}

MEDIDA_DO_PN = {}
for f in EXTRACAO:
    if f["pn"] and f["rosca"]:
        MEDIDA_DO_PN.setdefault(f["pn"], f)


def linhas_do_pn(pn):
    return [i for i in CAT["itens"] if i["pn"] == pn]


def confere_pn(pid, pn, lado):
    """O número existe, aplica ao carro e é INEQUÍVOCO: o item do catálogo dá esse e só esse número para o lado
    (LE/LD na descrição; item sem lado vale para os dois). Devolve (figura, item)."""
    aplicam = [i for i in linhas_do_pn(pn) if situacao(i, CFG) == "aplica"]
    if not aplicam:
        raise SystemExit(f"{pid}: PN {pn} não existe no catálogo ou não aplica ao carro")
    fig, item = aplicam[0]["figura"], aplicam[0]["item"]
    mesmos = [i for i in CAT["itens"] if i["figura"] == fig and i["item"] == item and i["pn"] and situacao(i, CFG) == "aplica"]
    tem_lado = any(re.search(r"\bL[ED]\b", i["descricao"]) for i in mesmos)
    if tem_lado:
        mesmos = [i for i in mesmos if re.search(rf"\bL{lado.upper()}\b", i["descricao"])]
    pns = {i["pn"] for i in mesmos}
    if pns != {pn}:
        raise SystemExit(f"{pid}: o item {fig}:{item} dá {sorted(pns)} para o lado {lado.upper()}; PN ambíguo, não ligar {pn}")
    return fig, item


# ---------------------------------------------------------------- pontos de fixação (lote 16b)
def medida(pn, fallback, tipo):
    f = MEDIDA_DO_PN.get(pn)
    if f:
        pol = f["unidade"] == "pol"
        comp = f["comprimento"] * (POL if pol else 1) if f["comprimento"] else None
        sem_comp = tipo in ("porca", "porca_trava", "arruela_lisa", "arruela_pressao", "presilha")
        if comp or sem_comp:
            return f["rosca"], f.get("passo"), round(comp, 1) if comp else None, False
        return f["rosca"], f.get("passo"), fallback[1], True
    return fallback[0], None, fallback[1], True


def ponto(pn, pos, normal, fallback, tipo="parafuso_sextavado"):
    rosca, passo, comp, est = medida(pn, fallback, tipo)
    d = {"pos": [round(x, 1) for x in pos], "normal": normal, "tipo": tipo, "rosca": rosca}
    if passo:
        d["passo"] = passo
    if comp:
        d["comprimento"] = comp
    d["pns"] = [pn]
    if est:
        d["estimado"] = True
    return d


# posição em mm do carro (lado esquerdo); o app espelha para o direito
FIXADORES = {
    # pára-lama no enchimento do painel dianteiro (oito no carro: quatro por lado) e na saia (quatro: dois por lado)
    "paralama_diant_e": [("94655630", [(x, 938.0, -652.0) for x in (900.0, 1250.0, 1600.0, 1950.0)], [0.0, 1.0, 0.0], ("M8", 20.0)),
                         ("93218709", [(x, 300.0, -668.0) for x in (1000.0, 1700.0)], [0.0, 0.0, 1.0], ("M8", 20.0))],
}


# ---------------------------------------------------------------- escrita
def peca_json(p):
    pid = p["id"]
    m = MEDIDO["painel"][pid]
    d = {"id": pid, "nome": p["nome"]}
    pontos = []
    for pn, pos, normal, fb in FIXADORES.get(pid, []):
        pontos += [ponto(pn, [a - b for a, b in zip(q, m["pos"])], normal, fb) for q in pos]
    if pontos:
        d["pontos_fixacao"] = pontos
    pn = p.get("pn_gm")
    rotulo = None
    if pn:
        d["pn_gm"] = pn
        fig, item = confere_pn(pid, pn[0], "e")
        rotulo = str(item)
        d["itens_gm"] = [f"{fig}:{item}"]
    for n in p.get("pn_gm_d", []):
        confere_pn(pid, n, "d")
    if p.get("lado") == "e" and (pn or "pn_gm_d" in p):
        d["pn_gm_d"] = p.get("pn_gm_d", [])
    d["geo"] = {"tipo": "box", "dim": [round(x, 3) for x in m["dim"]], "pos": [round(x, 3) for x in m["pos"]]}
    d["espelhar"] = p.get("lado") == "e"
    d["glb"] = f"{ARQUIVO}#{pid}"
    d["glb_transform"] = "node"
    d["estimado"] = True
    d["espessura_mm"] = p["espessura_mm"]
    d["junta"] = p["junta"]
    if p.get("explode"):
        d["explode"] = p["explode"]
    if p.get("etapa"):
        d["etapa"] = p["etapa"]
    d["secao_gm"] = p["secao"]
    if p.get("abertura"):
        d["abertura"] = p["abertura"]
    if rotulo:
        d["rotulo"] = rotulo
    return d


NL = chr(10)


def bloco(sistema, pecas):
    """O sistema como texto, no estilo do arquivo (recuo de 2; pontos de fixação um por linha, logo depois do id)."""
    def uma(p):
        pontos = p.pop("pontos_fixacao", None)
        campos = []
        for k, v in p.items():
            campos.append(f'  "{k}": ' + json.dumps(v, ensure_ascii=False, indent=2).replace(NL, NL + "  "))
            if k == "id" and pontos:
                linhas = ("," + NL).join("    " + json.dumps(q, ensure_ascii=False, separators=(", ", ": ")) for q in pontos)
                campos.append('  "pontos_fixacao": [' + NL + linhas + NL + "  ]")
        corpo = "{" + NL + ("," + NL).join(campos) + NL + "}"
        return NL.join("        " + ln for ln in corpo.split(NL))

    itens = ("," + NL).join(uma(dict(p)) for p in pecas)
    cab = f'    {{{NL}      "id": {json.dumps(sistema["id"])},{NL}      "nome": {json.dumps(sistema["nome"], ensure_ascii=False)},{NL}'
    return cab + f'      "pecas": [{NL}{itens}{NL}      ]{NL}    }}'


def escrever_parts(pecas):
    texto = PARTS.read_bytes().decode("utf-8")
    fim = "\r\n" if "\r\n" in texto else "\n"
    texto = texto.replace("\r\n", "\n")
    # idempotente: tira o sistema de uma rodada anterior (é sempre o último de "sistemas")
    texto = re.sub(r',\n    \{\n      "id": "carroceria",\n.*?\n      \]\n    \}(?=\n  \])', "", texto, flags=re.S)
    novo = bloco(SISTEMA, pecas)
    marca = "\n  ],\n  \"schema_peca\""
    i = texto.index(marca)
    texto = texto[:i] + ",\n" + novo + texto[i:]
    json.loads(texto)  # confere
    PARTS.write_bytes(texto.replace("\n", fim).encode("utf-8"))


def escrever_aberturas():
    caminho = R / "data" / "aberturas.json"
    texto = caminho.read_text(encoding="utf-8")
    abs_ = json.loads(texto)
    for a in abs_:
        a["pivo"] = MEDIDO["pivos"][a["id"]]
    # um objeto por linha, como o arquivo já era
    linhas = ",\n".join(" " + json.dumps(a, ensure_ascii=False) for a in abs_)
    caminho.write_text(f"[\n{linhas}\n]\n", encoding="utf-8")


def main():
    pecas = [peca_json(p) for p in PAINEIS["paineis"]]
    ids = [p["id"] for p in pecas]
    assert len(ids) == len(set(ids)), "ids repetidos"
    escrever_parts(pecas)
    escrever_aberturas()
    com_pn = sum(1 for p in PAINEIS["paineis"] for _ in (p.get("pn_gm") or []))
    n_pontos = sum(len(pos) for v in FIXADORES.values() for _, pos, _, _ in v)
    print(f"{len(pecas)} painéis escritos em parts.json (sistema carroceria); {com_pn} com PN GM; {n_pontos} pontos de fixação (lado E)")


if __name__ == "__main__":
    main()
