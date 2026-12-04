"""Regras do catalogo GM sem dependencias (os testes chamam sem pymupdf):
aplicacao -> modelos/RPO/corte, filtro da configuracao do carro e medidas de fixadores.
O filtro tem uma copia em TypeScript (src/catalogoGm.ts); os testes comparam as duas."""
import json
import re
import sys

CORTE = re.compile(r"^(\dcil:)?(A/P|A/S|AP/M|AS/M)-?")
# RPO (L30, C64) ou codigo de cor de acabamento (152, 192)
CODIGO = re.compile(r"^([A-Z][A-Z0-9]{2}|\d{3})$")


def familia(codigo):
    """Motores (L..) e transmissoes (M..) sao exclusivos: dois grupos seguidos sao alternativas."""
    return codigo[0] if codigo[0] in "LM" else None


def interpretar_aplicacao(linhas):
    texto = ""
    for linha in linhas:
        linha = linha.strip()
        texto += linha if texto.endswith("/") and not CORTE.match(linha) else " " + linha
    texto = re.sub(r"(^|\s)([+-])\s+(?=[A-Z])", r"\1\2", texto)
    modelos, inclui, exclui, corte, falhas = None, [], [], [], []
    for t in texto.split():
        if CORTE.match(t):
            corte.append(t)
        elif t[0] in "+-":
            codigos = [c for c in t[1:].split("/") if c]
            if not codigos or not all(CODIGO.match(c) for c in codigos):
                falhas.append(t)
            if not codigos:
                continue
            if t[0] == "-":
                exclui += codigos
                continue
            fam = {familia(c) for c in codigos}
            for g in inclui:
                if len(fam) == 1 and None not in fam and {familia(c) for c in g} == fam:
                    g += [c for c in codigos if c not in g]
                    break
            else:
                inclui.append(codigos)
        elif modelos is None and re.match(r"^[A-Z]+\d", t) or (modelos is None and re.match(r"^[NPQR]+$", t)):
            modelos = t
        elif corte and re.match(r"^[0-9A-Z/-]*\d[0-9A-Z/-]*$", t) and corte[-1].endswith("-"):
            corte[-1] += t
        else:
            falhas.append(t)
    return {"modelos": modelos, "rpo_inclui": inclui, "rpo_exclui": exclui, "corte": corte}, falhas


def codigos_do_carro(cfg):
    return {cfg["motor"], cfg["cambio"], *cfg["opcionais"]}


def situacao(item, cfg):
    """'aplica', 'verificar' (o corte cai dentro do ano do carro) ou 'nao'."""
    ano = cfg["ano"]
    ini, fim = sorted((item["ano_ini"], item["ano_fim"]))
    if not ini <= ano <= fim or item["secao"] in cfg.get("secoes_ausentes", []):
        return "nao"
    carro = codigos_do_carro(cfg)
    duvida = item["ano_ini"] > item["ano_fim"]  # faixa invertida no proprio catalogo
    for g in item["rpo_inclui"]:
        if not carro.intersection(g):
            if not all(c.isdigit() for c in g):
                return "nao"
            duvida = True  # cor do acabamento: a configuracao nao a informa
    if carro.intersection(item["rpo_exclui"]):
        return "nao"
    duvida = duvida or any(c.isdigit() for c in item["rpo_exclui"])
    for c in item["corte"]:
        # "a partir de" so e duvidoso se a faixa comeca no ano do carro; "ate", se termina nele
        borda = item["ano_ini"] if c.split(":")[-1].startswith(("A/P", "AP/")) else item["ano_fim"]
        if borda == ano:
            return "verificar"
    return "verificar" if duvida else "aplica"


# ---------------------------------------------------------------- fixadores
TIPOS = ("PARAFUSO", "PORCA", "ARRUELA", "PRESILHA")
_FRAC = r"\d{1,2}/\d{1,2}"
# o PDF escreve a polegada mista como 1. 1/2, 1.1/2, 1 1/2 ou 1ª 1/2
_MISTO = rf"(?:\d\s*[.ª\s]\s*)?{_FRAC}"
_POL = rf"(?:\d{{1,2}}\s*[.ª\s-]\s*{_FRAC}|{_FRAC}|\d{{1,2}}(?![\d/,]))(?!\s*mm)"
_NUM = r"\d+(?:[.,]\d+)?"
METRICA = re.compile(rf"\bM\s?(\d{{1,2}}(?:,\d+)?)(?![\d/])(?:\s*[Xx]\s*({_NUM}))?(?:\s*[Xx]\s*({_NUM}))?")
POLEGADA = re.compile(
    rf"(?<![\d/,])({_MISTO})(?![\d/])"                                # diametro
    rf"(?:(?:\s*[-Xx]\s*|\s+)(\d{{2}})(?![\d/.,ª]))?"                 # fios por polegada
    rf"(?:\s*-\s*\d{{2}}(?![\d/.,])|\s*[Xx]\s*\d{{2}}(?=\s*[Xx]))?"          # 2a rosca (prisioneiro)
    rf"(?:\s*(?:[Xx]|-)\s*({_POL}))?"                                    # comprimento
)
# passos metricos que o PDF imprime sem a virgula
PASSOS = {"075": 0.75, "08": 0.8, "10": 1.0, "125": 1.25, "15": 1.5, "175": 1.75}
USUAIS = {"M8": ("125",), "M10": ("125", "15"), "M12": ("125", "15", "175")}


def polegadas(texto):
    total = 0.0
    for p in re.findall(r"\d+/\d+|\d+", texto):
        a, _, b = p.partition("/")
        total += int(a) / int(b) if b else int(a)
    return total


def _decimal(t):
    return float(t.replace(",", "."))


def _passo(t):
    return PASSOS.get(t, _decimal(t))


def medida(descricao):
    """Medida de um PARAFUSO/PORCA/ARRUELA/PRESILHA, ou None se a descricao nao a traz."""
    tipo = next((t for t in TIPOS if re.match(rf"{t}S?\b", descricao)), None)
    if not tipo:
        return None
    base = {"tipo": tipo.lower(), "sistema": None, "rosca": None, "passo": None, "comprimento": None,
            "unidade": None, "revisar": False}
    m = METRICA.search(descricao)
    if m:
        rosca, a, b = "M" + m.group(1), m.group(2), m.group(3)
        passo = comp = None
        revisar = False
        if b:
            passo, comp = _passo(a), _decimal(b)
        elif a:
            if tipo != "PARAFUSO" or "," in a or "." in a:
                passo = _passo(a)  # porca e arruela nao tem comprimento
            else:
                comp = _decimal(a)
                revisar = a in USUAIS.get(rosca, ())  # M12X15: comprimento 15 ou passo 1,5?
        return {**base, "sistema": "metrico", "rosca": rosca, "passo": passo, "comprimento": comp,
                "unidade": "mm", "revisar": revisar}
    m = POLEGADA.search(descricao)
    if m:
        rosca = re.sub(r"^(\d)\s*[.ª\s]\s*", r"\1.", m.group(1))
        comp = m.group(3) if tipo in ("PARAFUSO", "PRESILHA") else None  # na arruela, "x" e o diametro externo
        return {**base, "sistema": "polegada", "rosca": rosca, "passo": int(m.group(2)) if m.group(2) else None,
                "comprimento": polegadas(comp) if comp else None, "unidade": "pol"}
    return None


if __name__ == "__main__":
    # entrada JSON pela stdin, para os testes: {"medidas": [...], "aplicacoes": [...], "itens": [...], "cfg": {}}
    e = json.load(sys.stdin)
    json.dump({
        "medidas": [medida(d) for d in e.get("medidas", [])],
        "aplicacoes": [interpretar_aplicacao(a)[0] for a in e.get("aplicacoes", [])],
        "situacoes": [situacao(i, e["cfg"]) for i in e.get("itens", [])],
    }, sys.stdout)
