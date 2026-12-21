"""Lote 6: tanque, bateria e cabos, barra estabilizadora dianteira e escapamento no data/parts.json.

Uso:  python tools/legado/lote6.py                       cria/atualiza as peças
      python pecas_cad/gerar_todas.py
      python tools/legado/lote6.py                       ajusta os envelopes pelas malhas (manifesto.json)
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


peca("estrutura", "tanque", "Tanque de combustível", [-2150, 380, 0], estimado=True)
peca("susp_diant", "barra_estab_diant", "Barra estabilizadora diant.", [1590, 215, 0], estimado=True)
peca("motor", "bateria", "Bateria", [1850, 640, 550], estimado=True)
peca("motor", "cabo_bateria", "Cabo positivo da bateria", [1340, 590, 340], depois="bateria", estimado=True)
# numerado na figura: não é "estimado", embora o caminho até a bateria seja aproximado
peca("motor", "cabo_terra", "Cabo terra da bateria", [1620, 605, 320], depois="cabo_bateria",
     ref_fig="324", itens_ref=["324:24"])
peca("escapamento", "tubo_escape_diant", "Tubo do escapamento (dianteiro)", [300, 245, -280], estimado=True)
peca("escapamento", "silenciador", "Silenciador", [-650, 224, -290], estimado=True)
peca("escapamento", "tubo_escape_tras", "Tubo do escapamento (traseiro)", [-1700, 360, -360],
     depois="silenciador", estimado=True)
peca("escapamento", "ponteira", "Ponteira", [-2530, 270, -518], estimado=True)
peca("escapamento", "suportes_escape", "Suportes de borracha do escapamento", [-1150, 300, -420],
     depois="ponteira", estimado=True)

NOVAS = ["tanque", "barra_estab_diant", "bateria", "cabo_bateria", "cabo_terra", "tubo_escape_diant", "silenciador",
         "tubo_escape_tras", "ponteira", "suportes_escape"]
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
print(f"[ok] lote 6: {len(NOVAS)} peças, {ajustadas} envelopes pelas malhas")
