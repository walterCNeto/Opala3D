"""Classifica cada item do catalogo que aplica ao carro e grava o resultado em data/catalogo_gm.json (privado):
  classe:  'modelavel' | 'consumivel_kit' | 'duplicado'   (so nos itens que aplicam; os demais ficam null)
  corte_chassi: {corte: true|false} dos cortes de chassi decididos pelo sequencial do chassi (configuracao_privada.json);
                so o resultado, nunca o numero, para o app ler sem o chassi.
Regras em classificar(); o catalogo e material da GM e nao vai para o git. Uso: python tools/classificar_itens.py"""
import json
import pathlib
import re
import sys

from catalogo_regras import carregar_config, corte_de_chassi, situacao

RAIZ = pathlib.Path(__file__).resolve().parents[1]

# kits, jogos de reparo/pecas pequenas, graxa, aditivo, adesivo, etiqueta, lampada avulsa e fluido: nao ha o que modelar
CONSUMIVEL = re.compile(
    r"^(KIT\b|JOGO\b(?! de cabos)|GRAXA\b|ADITIVO\b|ADESIVO\b|ETIQUETA\b|L[ÂA]MPADA\b|FLUIDO\b|SELANTE\b|COLA\b)",
    re.IGNORECASE,
)
LD = re.compile(r"^(.*\S)\s+LD\b(.*)$")


def gemeo_esquerdo(descricao):
    """A descricao do lado esquerdo de um item 'LD' ('X LD' -> 'X LE'), ou None se nao e de um lado so."""
    m = LD.match(descricao)
    return f"{m.group(1)} LE{m.group(2)}" if m and "LE" not in descricao else None


def classificar(itens, cfg):
    """Lista de classes na ordem de itens (None onde o item nao aplica)."""
    aplica = [situacao(i, cfg) == "aplica" for i in itens]
    esquerdos = {i["descricao"] for i, a in zip(itens, aplica) if a and not CONSUMIVEL.match(i["descricao"])}
    classes, vistos = [], set()
    for i, a in zip(itens, aplica):
        if not a:
            classes.append(None)
        elif CONSUMIVEL.match(i["descricao"]):
            classes.append("consumivel_kit")
        elif (g := gemeo_esquerdo(i["descricao"])) and g in esquerdos:
            classes.append("duplicado")  # mesma geometria do lado oposto
        elif i["pn"] and i["pn"] in vistos:
            classes.append("duplicado")  # o mesmo numero ja apareceu em outra secao/figura
        else:
            if i["pn"]:
                vistos.add(i["pn"])
            classes.append("modelavel")
    return classes


def cortes_de_chassi(item, cfg):
    saida = {}
    for c in item["corte"]:
        r = corte_de_chassi(c, item, cfg)
        if isinstance(r, bool):
            saida[c] = r
    return saida


def main():
    cfg = carregar_config(RAIZ / "data")
    caminho = RAIZ / "data" / "catalogo_gm.json"
    cat = json.loads(caminho.read_text(encoding="utf-8"))
    for i in cat["itens"]:  # o resultado gravado nao entra na decisao
        i.pop("corte_chassi", None)
        i.pop("classe", None)
    # sem o sequencial, nao ha o que gravar (e o app cai em "verificar" nos cortes de chassi)
    if cfg.get("chassi_sequencial") is not None:
        for i in cat["itens"]:
            c = cortes_de_chassi(i, cfg)
            if c:
                i["corte_chassi"] = c
    # decide com o sequencial vivo; grava so o resultado
    for i, classe in zip(cat["itens"], classificar(cat["itens"], cfg)):
        i["classe"] = classe
    itens = cat.pop("itens")  # mesmo formato do importador: um item por linha
    topo = json.dumps(cat, ensure_ascii=False, indent=1)[:-2]
    corpo = ",\n".join(json.dumps(i, ensure_ascii=False, separators=(",", ":")) for i in itens)
    caminho.write_text(f'{topo},\n "itens": [\n{corpo}\n ]\n}}\n', encoding="utf-8", newline="\n")
    cat["itens"] = itens
    contagem = {}
    for i in cat["itens"]:
        contagem[i["classe"]] = contagem.get(i["classe"], 0) + 1
    print(contagem)


if __name__ == "__main__":
    if sys.argv[1:] == ["--stdin"]:  # para os testes: {"itens": [], "cfg": {}} -> classes
        e = json.load(sys.stdin)
        json.dump(classificar(e["itens"], e["cfg"]), sys.stdout)
    else:
        main()
