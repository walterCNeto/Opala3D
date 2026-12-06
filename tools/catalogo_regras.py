"""Regras do catalogo GM sem dependencias (os testes chamam sem pymupdf):
aplicacao -> modelos/RPO/corte, filtro da configuracao do carro e medidas de fixadores.
O filtro tem uma copia em TypeScript (src/catalogoGm.ts); os testes comparam as duas."""
import json
import pathlib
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


def carregar_config(pasta):
    """configuracao.json mais, so se existir, configuracao_privada.json (chassi e motor; fora do git)."""
    cfg = json.loads((pathlib.Path(pasta) / "configuracao.json").read_text(encoding="utf-8"))
    privada = pathlib.Path(pasta) / "configuracao_privada.json"
    if privada.exists():
        cfg.update(json.loads(privada.read_text(encoding="utf-8")))
    seq = sequencial_do_chassi(cfg)
    if seq is not None:
        cfg["chassi_sequencial"] = seq
    return cfg


# ano-modelo do chassi (10a posicao): so K = 1989 interessa; o sequencial sao os 6 ultimos digitos
ANO_DO_CHASSI = {"K": 1989}


def sequencial_do_chassi(cfg):
    chassi = cfg.get("chassi", "")
    if cfg.get("chassi_sequencial") is not None:
        return int(cfg["chassi_sequencial"])
    if len(chassi) != 17 or not chassi[-6:].isdigit() or ANO_DO_CHASSI.get(chassi[9]) != cfg.get("ano"):
        return None
    return int(chassi[-6:])


# numero de motor: serie (9JC), sequencia (3 digitos) e sufixo, que nao entra na comparacao
MOTOR = re.compile(r"^(\d[A-Z]{2})(\d{3})[A-Z]*$")
CORTE_MOTOR = re.compile(r"^(?:(\d)cil:)?(AP|AS)/M-(.*)$")
CILINDROS = {"L22": 6, "L30": 6, "LX7": 6, "LW6": 4, "LX5": 4, "LX6": 4}


def corte_de_motor(corte, cfg):
    """True (o motor do carro esta dentro do corte), False (fora) ou None (nao da para decidir).
    'outro' = o corte e do motor de outra quantidade de cilindros."""
    m = CORTE_MOTOR.match(corte)
    if not m:
        return None
    if m.group(1) and int(m.group(1)) != CILINDROS.get(cfg["motor"]):
        return "outro"
    alvo = MOTOR.match(m.group(3))
    exato = MOTOR.match(cfg.get("motor_numero", ""))
    minimo = exato or MOTOR.match(cfg.get("motor_posterior_a", ""))
    if not alvo or not minimo or alvo.group(1) != minimo.group(1):
        return None
    c = int(alvo.group(2))
    # sem o numero exato so se sabe que ele e maior que o de motor_posterior_a
    menor = int(minimo.group(2)) + (0 if exato else 1)
    maior = int(exato.group(2)) if exato else float("inf")
    if m.group(2) == "AP":  # a partir de
        return True if menor >= c else False if maior < c else None
    return True if maior <= c else False if menor > c else None  # ate


# corte de chassi: A/P-nnnnnn ou A/S-nnnnnn. O de 5 digitos perdeu um zero na impressao do catalogo: vale como
# n e como n*10, e so decide quando as duas leituras concordam (datas, 9Jnnnn e cortes sem numero ficam em "verificar")
CORTE_CHASSI = re.compile(r"^(?:(\d)cil:)?A/([PS])-(\d{5,6})\.?$")


def corte_de_chassi(corte, item, cfg):
    """True (o chassi do carro esta dentro do corte), False (fora), 'outro' (corte de outro numero de cilindros)
    ou None (nao da para decidir). So decide o corte claramente do ano do carro: 'a partir de' no inicio da
    faixa de anos do item, 'ate' no fim dela. Sem o sequencial (build publico), usa o resultado gravado no
    item por tools/classificar_itens.py (item['corte_chassi'][corte]), que nunca leva o numero."""
    m = CORTE_CHASSI.match(corte)
    if not m:
        return None
    if m.group(1) and int(m.group(1)) != CILINDROS.get(cfg["motor"]):
        return "outro"
    a_partir = m.group(2) == "P"
    if item["ano_ini"] > item["ano_fim"] or (item["ano_ini"] if a_partir else item["ano_fim"]) != cfg["ano"]:
        return None
    seq = cfg.get("chassi_sequencial")
    if seq is None:
        return item.get("corte_chassi", {}).get(corte)
    n = int(m.group(3))
    leituras = {n} if len(m.group(3)) == 6 else {n, n * 10}
    r = {seq >= n if a_partir else seq <= n for n in leituras}
    return r.pop() if len(r) == 1 else None


def situacao(item, cfg):
    """'aplica', 'verificar' (o corte cai dentro do ano do carro) ou 'nao'."""
    ano = cfg["ano"]
    ini, fim = sorted((item["ano_ini"], item["ano_fim"]))
    if not ini <= ano <= fim or item["secao"] in cfg.get("secoes_ausentes", []):
        return "nao"
    # modelos "NPQR15/69": os numeros sao as carrocerias; sem numero, serve a todas
    carrocerias = re.findall(r"\d\d", item.get("modelos") or "")
    if cfg.get("modelo") and carrocerias and cfg["modelo"] not in carrocerias:
        return "nao"
    # serie do codigo de modelo ("NPQR15/69/87"): as letras sao as series; sem letras, serve a todas
    series = re.match(r"[A-Z]*", item.get("modelos") or "").group()
    if cfg.get("serie") and series and cfg["serie"] not in series:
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
    na_borda = False
    for c in item["corte"]:
        motor = corte_de_motor(c, cfg)
        if motor is False:
            return "nao"
        if motor is not None:  # decidido, ou de outro motor
            continue
        chassi = corte_de_chassi(c, item, cfg)
        if chassi is False:
            return "nao"
        if chassi is not None:
            continue
        # "a partir de" so e duvidoso se a faixa comeca no ano do carro; "ate", se termina nele
        borda = item["ano_ini"] if c.split(":")[-1].startswith(("A/P", "AP/")) else item["ano_fim"]
        na_borda = na_borda or borda == ano
    return "verificar" if duvida or na_borda else "aplica"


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
# passos padrao de cada diametro: em "PARAFUSO M12X15" o numero e o passo, nao o comprimento
PASSO_PADRAO = {"M6": ("10",), "M8": ("125",), "M10": ("15", "125"), "M12": ("175", "15", "125"), "M14": ("15",)}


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
        if b:
            passo, comp = _passo(a), _decimal(b)
        elif a:
            if tipo != "PARAFUSO" or "," in a or "." in a or a in PASSO_PADRAO.get(rosca, ()):
                passo = _passo(a)  # porca e arruela nao tem comprimento
            else:
                comp = _decimal(a)
        return {**base, "sistema": "metrico", "rosca": rosca, "passo": passo, "comprimento": comp,
                "unidade": "mm"}
    m = POLEGADA.search(descricao)
    if m:
        rosca = re.sub(r"^(\d)\s*[.ª\s]\s*", r"\1.", m.group(1))
        comp = m.group(3) if tipo in ("PARAFUSO", "PRESILHA") else None  # na arruela, "x" e o diametro externo
        return {**base, "sistema": "polegada", "rosca": rosca, "passo": int(m.group(2)) if m.group(2) else None,
                "comprimento": polegadas(comp) if comp else None, "unidade": "pol"}
    return None


if __name__ == "__main__":
    # entrada JSON pela stdin, para os testes: {"medidas": [], "aplicacoes": [], "itens": [], "cfg": {}, "pasta": ""}
    e = json.load(sys.stdin)
    json.dump({
        "medidas": [medida(d) for d in e.get("medidas", [])],
        "aplicacoes": [interpretar_aplicacao(a)[0] for a in e.get("aplicacoes", [])],
        "situacoes": [situacao(i, e["cfg"]) for i in e.get("itens", [])],
        "config": carregar_config(e["pasta"]) if "pasta" in e else None,
    }, sys.stdout)
