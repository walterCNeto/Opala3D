"""Lote 7: longarinas e assoalho traseiro no data/parts.json.

Uso:  python tools/legado/lote7.py                       cria/atualiza as peças
      python pecas_cad/gerar_todas.py
      python tools/legado/lote7.py                       ajusta os envelopes pelas malhas (manifesto.json)
Pode rodar quantas vezes for preciso.
"""

import sys as _sys

if "--forcar-legado" not in _sys.argv:
    raise SystemExit(
        "Este gerador e LEGADO: edita o parts.json por texto e ja nao reproduz o estado do repositorio (as pecas foram mexidas depois).\n"
        "Nao esta na cadeia do gerar_tudo. So rode com revisao do git diff, passando --forcar-legado."
    )
_sys.argv.remove("--forcar-legado")
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PARTS = RAIZ / "data" / "parts.json"
MANIFESTO = RAIZ / "pecas_cad" / "out" / "manifesto.json"

bruto = PARTS.read_bytes()
dados = json.loads(bruto.decode("utf-8-sig"))
sistemas = {s["id"]: s["pecas"] for s in dados["sistemas"]}
por_id = {p["id"]: p for pecas in sistemas.values() for p in pecas}


def peca(sistema, pid, nome, pos, depois=None, **campos):
    """Cria ou atualiza uma peça com geo em caixa; o tamanho vem da malha (abaixo)."""
    p = por_id.get(pid)
    if p is None:
        p = {"id": pid, "nome": nome, "geo": {}, "espelhar": False}
        lista = sistemas[sistema]
        i = lista.index(por_id[depois]) + 1 if depois else len(lista)
        lista.insert(i, p)
        por_id[pid] = p
    velha = p["geo"]
    geo = {"tipo": "box", "dim": velha.get("dim", [100, 100, 100]), "pos": pos}
    if "envelope" in velha:
        geo["envelope"] = velha["envelope"]
    p["geo"] = geo
    p["nome"] = nome
    p.update(campos)


peca("estrutura", "longarina_e", "Longarina E", [-410, 450, -400], depois="assoalho", estimado=True,
     espelhar=True)
peca("estrutura", "assoalho_tras", "Assoalho traseiro", [-1690, 490, 0], depois="longarina_e", estimado=True)

NOVAS = ["longarina_e", "assoalho_tras"]
ajustadas = 0
if MANIFESTO.is_file():
    man = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    for pid in NOVAS:
        m = man.get(pid)
        if not m:
            continue
        g = por_id[pid]["geo"]
        dim = [round(b - a, 2) for a, b in zip(m["min"], m["max"])]
        g["dim"] = dim
        g["envelope"] = {"dim": list(dim), "centro": [round((a + b) / 2, 2) for a, b in zip(m["min"], m["max"])]}
        ajustadas += 1

texto = json.dumps(dados, ensure_ascii=False, indent=1)
if bruto.endswith(b"\n"):
    texto += "\n"
if b"\r\n" in bruto:
    texto = texto.replace("\n", "\r\n")
PARTS.write_bytes(texto.encode("utf-8"))
print(f"[ok] lote 7: {len(NOVAS)} peças, {ajustadas} envelopes pelas malhas")
