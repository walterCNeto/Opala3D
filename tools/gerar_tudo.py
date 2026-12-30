"""gerar_tudo: a cadeia dos geradores de dados (data/*.json), na ordem certa, até convergir.

Uso:  python tools/gerar_tudo.py                 roda a cadeia (até 3 voltas; para quando data/ não muda mais)
      python tools/gerar_tudo.py --ate 20        roda do começo até o lote 20 (inclusive)
      python tools/gerar_tudo.py --so 21         roda só o lote 21 (os passos node dele também)
      python tools/gerar_tudo.py --verificar     só confere: roda UMA volta numa cópia (blender/_check/verificar_tudo/),
                                                 sem tocar em data/; falha se a cópia sair diferente ou se algo sumir

Os lotes (e o que cada um lê e escreve) estão em tools/gerar_tudo.md. Cada gerador é aditivo (tools/_dados.py): troca só o
próprio sistema/ids de data/parts.json. No fim, o script compara com o estado de antes e falha se algum id de peça, número
GM, ponto de fixação ou linha (com as pontas, que são os bocais) sumiu sem estar nas remoções esperadas do gerador.
Não gera STL nem glb: isso é o pecas_cad/gerar_todas.py e o blender/gerar_pecas.py, depois deste script.
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
from collections import Counter

R = pathlib.Path(__file__).resolve().parents[1]
MAX_VOLTAS = 3
RAIZ = R  # onde os geradores rodam: o repositório, ou a cópia do --verificar
COPIA = R / "blender" / "_check" / f"verificar_tudo_{os.getpid()}"  # (um por processo: dois --verificar ao mesmo tempo não se pisam)
# (blender/_check/ não vai para o git; está acima do node_modules do repositório)

PY, NODE = "py", "node"


def py(nome, *args):
    return (PY, f"tools/{nome}.py", args)


def node(nome, *args):
    return (NODE, f"tools/{nome}.mjs", args)


# (lote, passos). Os passos "py, node, py" são o ciclo de cada forma: o python grava as formas e o geo com os limites que
# já há, o node mede os limites, o python de novo grava o geo com eles. O último a gravar cada arquivo é o que o arquivo tem
# no repositório (acabamento, interior e eletrica21: python; mecanica20: node, por isso o lote20_exportar fecha os lotes 20, 21 e 22b).
CADEIA = [
    # os números GM das peças (a partir do catálogo filtrado pela configuração do carro): antes dos lotes que leem pn_gm
    ("pn_gm", [py("ligar_pn_gm")]),
    ("14", [py("lote14")]),
    ("16b", [py("lote16b")]),
    ("17", [py("lote17")]),
    ("18", [node("lote18_malhas"), py("lote18"), node("lote18_exportar"), py("lote18")]),
    ("19", [node("lote19_malhas"), py("lote19"), node("lote19_exportar"), py("lote19")]),
    ("20", [py("lote20"), node("lote20_exportar"), py("lote20"), node("lote20_exportar")]),
    ("21", [py("lote21"), node("lote21_exportar"), py("lote21"), node("lote20_exportar")]),
    # as linhas: o 16c refaz o linhas.json (precisa do acumulador_ac, que o 21 cria) e o 20 e o 21 reaplicam os ajustes deles
    ("16c", [node("lote16c_malhas"), py("lote16c"), py("lote20"), py("lote21"), node("lote20_exportar")]),
    ("22b", [py("lote22b"), node("lote20_exportar")]),
    # o motor por dentro (lubrificação, vedação, cabeçote, ventilação): formas no mecanica20.json
    ("23", [py("lote23"), node("lote20_exportar"), py("lote23"), node("lote20_exportar")]),
    # os bocais de conexão e as linhas de fluido presas a eles: por último, porque o 16c refaz o linhas.json e o 20 e o 21 o ajustam
    ("bocais", [py("gerar_bocais")]),
    # o traçado: refaz os trechos que atravessam peça ou outra linha (malha e raio externo); depois dos bocais
    ("linhas", [node("planejar_linhas")]),
]
LOTES = [l for l, _ in CADEIA]


# ---------------------------------------------------------------- arquivos de data/
def arquivos(raiz=None):
    return sorted(((raiz or RAIZ) / "data").glob("*.json"))


def normal(raw):
    return raw.replace(b"\r\n", b"\n")


def impressao():
    return {p.name: hashlib.sha1(normal(p.read_bytes())).hexdigest() for p in arquivos()}


def fotografar(raiz=None):
    return {p.name: p.read_bytes() for p in arquivos(raiz)}


def restaurar(foto):
    for p in arquivos():
        if p.name not in foto:
            p.unlink()
    for nome, raw in foto.items():
        p = RAIZ / "data" / nome
        if not p.exists() or p.read_bytes() != raw:
            p.write_bytes(raw)


def copiar_para_verificar():
    """O mínimo para os geradores rodarem noutro lugar: eles acham a raiz pelo próprio caminho, então a cópia roda sozinha e
    o data/ de verdade não é tocado nem por um instante (os testes do vitest leem data/ ao mesmo tempo)."""
    if COPIA.exists():
        shutil.rmtree(COPIA)
    COPIA.mkdir(parents=True)
    ignorar = shutil.ignore_patterns("__pycache__", "*.pyc")
    for pasta in ("tools", "src", "data"):
        shutil.copytree(R / pasta, COPIA / pasta, ignore=ignorar)
    (COPIA / "pecas_cad").mkdir(parents=True)
    for arq in (R / "pecas_cad").glob("*.py"):  # os BOCAIS de cada peça CAD (o gerar_bocais lê o texto, sem build123d)
        shutil.copy2(arq, COPIA / "pecas_cad" / arq.name)
    (COPIA / "public" / "models").mkdir(parents=True)
    for g in (R / "public" / "models").glob("*.glb"):
        shutil.copy2(g, COPIA / "public" / "models" / g.name)
    saida = COPIA / "pecas_cad" / "out"
    saida.mkdir(parents=True, exist_ok=True)
    for nome in ("manifesto.json",):
        if (R / "pecas_cad" / "out" / nome).exists():
            shutil.copy2(R / "pecas_cad" / "out" / nome, saida / nome)
    for nome in ("package.json", "tsconfig.json", "vite.config.ts", "vite.publico.ts", "index.html"):
        if (R / nome).exists():
            shutil.copy2(R / nome, COPIA / nome)
    (COPIA / "blender" / "_check").mkdir(parents=True)


class Fim:
    """Guarda o fim de linha que cada arquivo tinha (os geradores node gravam LF, e o repositório está em CRLF no Windows)."""

    def __init__(self, foto):
        self.crlf = {n for n, raw in foto.items() if b"\r\n" in raw}
        self.visto = {}

    def acertar(self):
        for p in arquivos():
            m = p.stat().st_mtime_ns
            if self.visto.get(p.name) == m:
                continue
            raw = p.read_bytes()
            if p.name in self.crlf and b"\n" in raw and b"\r\n" not in raw:
                p.write_bytes(raw.replace(b"\n", b"\r\n"))
                m = p.stat().st_mtime_ns
            self.visto[p.name] = m


# ---------------------------------------------------------------- execução
def rodar(passo, fim):
    tipo, arq, args = passo
    cmd = [sys.executable, "-X", "utf8", arq, *args] if tipo == PY else ["node", arq, *args]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    t0 = time.time()
    r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, env=env, encoding="utf-8", errors="replace")
    dt = time.time() - t0
    fim.acertar()
    nome = f"{tipo} {arq.removeprefix('tools/')}"
    if r.returncode != 0:
        print(f"  FALHOU {nome} (código {r.returncode})\n{r.stdout[-1500:]}\n{r.stderr[-2500:]}")
        raise SystemExit(1)
    removidos = [l.split(" ", 1)[1] for l in r.stderr.splitlines() if l.startswith("REMOVIDO ")]
    print(f"  {nome:34} {dt:5.1f}s" + (f"  removidos: {len(removidos)}" if removidos else ""))
    return removidos


def volta(lotes, fim):
    removidos = []
    for lote, passos in CADEIA:
        if lote in lotes:
            print(f" lote {lote}")
            for passo in passos:
                removidos += rodar(passo, fim)
    return removidos


# ---------------------------------------------------------------- o que não pode sumir
def carregar(nome, foto):
    return json.loads(foto[nome].decode("utf-8-sig"))


def inventario(foto):
    """Tudo o que o modelo promete: ids de peça, números GM, pontos de fixação e linhas (com as pontas/bocais)."""
    parts = carregar("parts.json", foto)
    inv = {"id": set(), "pn_gm": set(), "ponto": Counter(), "linha": set(), "bocal": set()}
    for s in parts["sistemas"]:
        for p in s["pecas"]:
            inv["id"].add(p["id"])
            for k in ("pn_gm", "pn_gm_d"):
                for pn in p.get(k) or []:
                    inv["pn_gm"].add((p["id"], pn))
            for q in p.get("pontos_fixacao") or []:
                inv["ponto"][(p["id"], q.get("tipo"), q.get("rosca"), q.get("comprimento"))] += 1
            for b in p.get("bocais") or []:
                inv["bocal"].add((p["id"], "bocal:" + b["id"]))
    if "linhas.json" in foto:
        lin = carregar("linhas.json", foto)
        for l in lin["linhas"]:
            inv["linha"].add(l["id"])
            for lado in ("origem", "destino"):
                ponta = l[lado]
                inv["bocal"].add((l["id"], lado, ponta["peca"] if isinstance(ponta, dict) else ponta))
                if isinstance(ponta, dict) and ponta.get("bocal"):
                    inv["bocal"].add((l["id"], lado + ":bocal", ponta["bocal"]))
            for pn in l.get("pn_gm") or []:
                inv["pn_gm"].add((l["id"], pn))
        for c in lin.get("componentes", {}):
            inv["id"].add(f"componente:{c}")
    return inv


def conferir(antes, depois, removidos):
    """Devolve a lista de erros: o que sumiu e não foi removido por um gerador que o esperava."""
    esperados = {r.split(" ")[0].split("/", 1)[1] for r in removidos if r.endswith(" esperado")}
    inesperados = [r for r in removidos if r.endswith(" inesperado")]
    erros = [f"removido sem estar na lista do gerador: {r.rsplit(' ', 1)[0]}" for r in inesperados]
    for chave, rotulo in (("id", "id de peça"), ("pn_gm", "número GM"), ("linha", "linha"), ("bocal", "bocal/ponta de linha")):
        for x in sorted(antes[chave] - depois[chave], key=str):
            dono = x[0] if isinstance(x, tuple) else x
            if dono in esperados or (isinstance(dono, str) and dono.startswith("componente:") and dono.split(":", 1)[1] in esperados):
                continue
            erros.append(f"sumiu {rotulo}: {x}")
    for k, n in antes["ponto"].items():
        if depois["ponto"][k] < n and k[0] not in esperados:
            erros.append(f"sumiu ponto de fixação: {k} ({n} -> {depois['ponto'][k]})")
    return erros


# ---------------------------------------------------------------- principal
def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--ate", metavar="LOTE", help="roda do começo até este lote (inclusive)")
    g.add_argument("--so", metavar="LOTE", help="roda só este lote")
    ap.add_argument("--verificar", action="store_true", help="só confere: uma volta, sem deixar nada gravado")
    a = ap.parse_args()
    for x in (a.ate, a.so):
        if x and x not in LOTES:
            ap.error(f"lote {x} não existe; os lotes são: {', '.join(LOTES)}")
    lotes = set(LOTES)
    if a.ate:
        lotes = set(LOTES[: LOTES.index(a.ate) + 1])
    if a.so:
        lotes = {a.so}

    global RAIZ
    t0 = time.time()
    foto0 = fotografar(R)  # o estado de antes (o data/ do repositório)
    if a.verificar:
        copiar_para_verificar()
        RAIZ = COPIA
    fim = Fim(foto0)
    antes = inventario(foto0)
    removidos = []
    voltas = 0
    convergiu = False
    for n in range(1, (1 if a.verificar else MAX_VOLTAS) + 1):
        print(f"volta {n}")
        ini = impressao()
        removidos += volta(lotes, fim)
        voltas = n
        mudou = sorted(k for k, v in impressao().items() if ini.get(k) != v)
        print(f" mudou: {', '.join(mudou) if mudou else 'nada'}")
        if not mudou:
            convergiu = True
            break
    depois = fotografar()
    mudou_total = sorted(k for k in set(depois) | set(foto0) if hashlib.sha1(normal(foto0.get(k, b""))).hexdigest() != hashlib.sha1(normal(depois.get(k, b""))).hexdigest())
    erros = conferir(antes, inventario(depois), removidos)
    dt = time.time() - t0
    if a.verificar:
        if mudou_total:
            erros.append(f"a cadeia mudaria: {', '.join(mudou_total)}")
        shutil.rmtree(COPIA, ignore_errors=True)
        resumo = "confere: a cadeia não muda nenhum arquivo de data/" if not erros else "NÃO confere"
    else:
        if not convergiu:
            erros.append(f"não convergiu em {MAX_VOLTAS} voltas")
        resumo = f"{voltas} volta(s), " + ("convergiu" if convergiu else "não convergiu") + f"; mudou em relação ao início: {', '.join(mudou_total) or 'nada'}"
    print(f"{resumo}; {dt:.0f}s")
    for e in erros:
        print("ERRO:", e)
    if erros and not a.verificar:
        restaurar(foto0)  # nunca deixa em data/ um estado que perdeu alguma coisa
        print("data/ voltou ao que era antes da execução")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
