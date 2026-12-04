"""Importa o Catalogo Eletronico de Pecas GM do Opala (refs/manuais/, fora do git).
Uso: python tools/importar_catalogo_gm.py [--sem-figuras]   (requer pymupdf)
Saidas: data/catalogo_gm.json, data/fixadores_gm.json e, privadas, public/figs_gm/<pagina>.jpg."""
import json
import pathlib
import re
import sys

import pymupdf

from catalogo_regras import TIPOS, interpretar_aplicacao, medida, situacao

RAIZ = pathlib.Path(__file__).resolve().parents[1]
PDF = RAIZ / "refs" / "manuais" / "Catalogo_Pecas_GM_Opala.pdf"
FIGS = RAIZ / "public" / "figs_gm"
LARGURA, QUALIDADE = 1600, 75

# inicio (x, pt) de cada coluna da tabela
COLUNAS = (("item", 0), ("ano", 51), ("aplic", 96), ("desc", 232), ("pn", 419), ("qtd", 472), ("subst", 494))
ANO = re.compile(r"^(19\d\d)/(19\d\d)$")


def coluna(x):
    return next(nome for nome, ini in reversed(COLUNAS) if x >= ini)


def linhas(palavras):
    """Agrupa palavras (x0, y0, texto) em linhas visuais, de cima para baixo."""
    saida = []
    for x, y, t in sorted(palavras, key=lambda p: (p[1], p[0])):
        if not saida or y - saida[-1][0] > 3:
            saida.append((y, []))
        saida[-1][1].append((x, t))
    return [(y, sorted(ws)) for y, ws in saida]


def assunto(palavras):
    marca = next((p for p in palavras if p[2] == "Assunto:"), None)
    if not marca:
        return None
    x, y = marca[0], marca[1]
    resto = [p for p in palavras if y - 4 <= p[1] <= y + 14 and x + 40 < p[0] < 365]
    return " ".join(t for _, ws in linhas(resto) for _, t in ws).strip(" -")


def e_codigo(linha):
    x, t = linha[1][0]
    return x < 58 and re.match(r"^[A-Z][A-Z0-9]{2}$", t) is not None


def montar(linhas_item, secao, pagina, figura, falhas):
    col = {nome: [] for nome, _ in COLUNAS}
    for _, ws in linhas_item:
        celulas = {}
        for x, t in ws:
            celulas.setdefault(coluna(x), []).append(t)
        for k, v in celulas.items():
            col[k].append(" ".join(v))
    onde = f"p.{pagina} {secao}: {' | '.join(col['desc'])[:60]}"
    ano = ANO.match(col["ano"][0])
    aplic, ruins = interpretar_aplicacao(col["aplic"])
    pn_txt = "".join(col["pn"]).replace(" ", "")
    pn = pn_txt.strip("()*") or None
    qtd = " ".join(col["qtd"]).split()
    subst = " ".join(col["subst"]).split()
    nls = "NLS" in subst or "NLS" in qtd
    qtd = [q for q in qtd if q not in ("NLS", "*")]
    subst = [s for s in subst if s != "NLS"]
    item = " ".join(col["item"]).strip()
    if int(ano.group(1)) > int(ano.group(2)):
        falhas.append(f"{onde} -> anos invertidos no catalogo: {col['ano'][0]}")
    for r in ruins:
        falhas.append(f"{onde} -> aplicacao nao entendida: {r}")
    if not col["desc"]:
        falhas.append(f"{onde} -> sem descricao")
    if pn is None or not re.match(r"^(NR|NS|(?=(?:\D*\d){4})[0-9A-Z]{8})$", pn):
        falhas.append(f"{onde} -> numero de peca estranho: {pn_txt!r}")
    if len(qtd) != 1 or not re.match(r"^(\d+|AN)$", qtd[0]):
        falhas.append(f"{onde} -> quantidade estranha: {qtd}")
    if item and not item.isdigit():
        falhas.append(f"{onde} -> item estranho: {item!r}")
    if any(not re.match(r"^(?=(?:\D*\d){4})[0-9A-Z]{8}$", s) for s in subst):
        falhas.append(f"{onde} -> substituta estranha: {subst}")
    q = " ".join(qtd)
    return {
        "secao": secao, "pagina_pdf": pagina, "figura": figura,
        "item": int(item) if item.isdigit() else None,
        "ano_ini": int(ano.group(1)), "ano_fim": int(ano.group(2)),
        **aplic,
        "aplicacao": " ".join(col["aplic"]),
        "descricao": re.sub(r"\s+", " ", " ".join(col["desc"])).strip(),
        "pn": None if pn in ("NR", "NS") else pn,
        "pn_entre_parenteses": pn_txt.startswith("("),
        "qtd": int(q) if q.isdigit() else q or None,
        "substituta": " ".join(subst) or None,
        "nls": nls,
    }


def ler(doc):
    itens, opcoes, figuras, falhas = [], {}, {}, []
    figura_da_secao = {}
    for n, pagina in enumerate(doc, 1):
        palavras = [(w[0], w[1], w[4]) for w in pagina.get_text("words")]
        secao = assunto(palavras)
        if not secao:
            if n > 1:
                falhas.append(f"p.{n}: sem Assunto")
            continue
        cab = next((p for p in palavras if p[2].startswith("Aplica") and p[1] < 120), None)
        if not cab:
            if pagina.get_images():
                figuras[n] = secao
                figura_da_secao[secao] = n
            else:
                falhas.append(f"p.{n}: sem tabela nem figura")
            continue
        rodape = min((p[1] for p in palavras if p[2] == "pg."), default=pagina.rect.height)
        marca = min((p[1] for p in palavras if p[2] == "Opções:"), default=None)
        corpo = linhas([p for p in palavras if cab[1] + 6 < p[1] < rodape - 2])
        inicios = [i for i, (_, ws) in enumerate(corpo) if any(coluna(x) == "ano" and ANO.match(t) for x, t in ws)]
        if marca is not None:
            tabela = [l for l in corpo if l[0] < marca - 3]
            legenda = [l for l in corpo if l[0] > marca + 3]
        elif not inicios and any(e_codigo(l) for l in corpo):
            # continuacao da legenda (as vezes sob um "pç" solto da pagina anterior)
            tabela, legenda = [], corpo[next(k for k, l in enumerate(corpo) if e_codigo(l)):]
        else:
            tabela, legenda = corpo, []
        inicios = [i for i in inicios if i < len(tabela)]
        sobra = tabela[: inicios[0]] if inicios else tabela
        if sobra:
            falhas.append(f"p.{n}: linhas fora de item: {' / '.join(' '.join(t for _, t in ws) for _, ws in sobra)[:120]}")
        for a, b in zip(inicios, inicios[1:] + [len(tabela)]):
            itens.append(montar(tabela[a:b], secao, n, figura_da_secao.get(secao), falhas))
        codigo = None
        for _, ws in legenda:
            if ws[0][0] < 58 and re.match(r"^[A-Z0-9]{3}$", ws[0][1]):
                codigo = ws[0][1]
                nome = " ".join(t for x, t in ws[1:] if x >= 64)
                if opcoes.get(codigo, nome) != nome and len(nome) <= len(opcoes[codigo]):
                    codigo = None
                    continue
                opcoes[codigo] = nome
            elif codigo and ws[0][0] >= 64:
                resto = " ".join(t for _, t in ws)
                if not opcoes[codigo].endswith(resto):
                    opcoes[codigo] += " " + resto
            elif [t for _, t in ws] != ["-"]:
                falhas.append(f"p.{n}: linha de legenda nao entendida: {' '.join(t for _, t in ws)}")
    return itens, dict(sorted(opcoes.items())), figuras, falhas


def renderizar(doc, figuras):
    FIGS.mkdir(parents=True, exist_ok=True)
    indice = {}
    for n, secao in figuras.items():
        zoom = LARGURA / doc[n - 1].rect.width
        pix = doc[n - 1].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY)
        pix.save(FIGS / f"{n}.jpg", jpg_quality=QUALIDADE)
        indice[n] = {"arquivo": f"figs_gm/{n}.jpg", "secao": secao}
    (FIGS / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")


def gravar(caminho, cabecalho, chave, linhas_json):
    """JSON com um registro por linha: pequeno e com diff legivel."""
    topo = json.dumps(cabecalho, ensure_ascii=False, indent=1)[:-2]
    corpo = ",\n".join(json.dumps(l, ensure_ascii=False, separators=(",", ":")) for l in linhas_json)
    caminho.write_text(f'{topo},\n "{chave}": [\n{corpo}\n ]\n}}\n', encoding="utf-8", newline="\n")


def main():
    if not PDF.exists():
        sys.exit(f"PDF nao encontrado: {PDF}")
    doc = pymupdf.open(PDF)
    itens, opcoes, figuras, falhas = ler(doc)
    fonte = "Catálogo Eletrônico de Peças GM — Opala, edição Agosto 2006 (material da GM; uso local)"
    gravar(RAIZ / "data" / "catalogo_gm.json", {"fonte": fonte, "paginas": len(doc), "opcoes": opcoes}, "itens", itens)

    fixadores, sem_medida = [], 0
    for i in itens:
        m = medida(i["descricao"])
        if m:
            fixadores.append({**m, "qtd": i["qtd"], "secao": i["secao"], "item": i["item"],
                              "pagina_pdf": i["pagina_pdf"], "pn": i["pn"], "descricao": i["descricao"]})
        elif i["descricao"].startswith(TIPOS):
            sem_medida += 1
    gravar(RAIZ / "data" / "fixadores_gm.json", {"fonte": fonte, "sem_medida": sem_medida}, "fixadores", fixadores)

    if "--sem-figuras" not in sys.argv:
        renderizar(doc, figuras)

    cfg = json.loads((RAIZ / "data" / "configuracao.json").read_text(encoding="utf-8"))
    sit = [situacao(i, cfg) for i in itens]
    print(f"paginas {len(doc)} | itens {len(itens)} | secoes {len({i['secao'] for i in itens})} | opcoes {len(opcoes)} | figuras {len(figuras)}")
    print(f"carro: aplica {sit.count('aplica')} | verificar {sit.count('verificar')} | nao {sit.count('nao')}")
    print(f"fixadores com medida {len(fixadores)} | sem medida {sem_medida}")
    print(f"falhas do parser: {len(falhas)}")
    for f in falhas:
        print("  " + f)


if __name__ == "__main__":
    main()
