"""Lote 5: frente do motor e suspensões no data/parts.json (peças novas, geo e envelopes).

Uso:  python tools/legado/lote5.py                       cria/atualiza as peças
      python pecas_cad/gerar_todas.py
      python tools/legado/lote5.py                       ajusta os envelopes pelas malhas (manifesto.json)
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


def peca(sistema, pid, nome=None, pos=None, rot=None, **campos):
    """Cria ou atualiza uma peça com geo em caixa; o tamanho vem da malha (abaixo)."""
    p = por_id.get(pid)
    if p is None:
        p = {"id": pid, "nome": nome, "geo": {"tipo": "box", "dim": [100, 100, 100], "pos": pos}, "espelhar": False}
        sistemas[sistema].append(p)
        por_id[pid] = p
    velha = p["geo"]
    geo = {"tipo": "box", "dim": velha.get("dim", [100, 100, 100]), "pos": pos or velha["pos"]}
    if rot:
        geo["rot"] = rot
    if "envelope" in velha:
        geo["envelope"] = velha["envelope"]
    p["geo"] = geo
    if nome:
        p["nome"] = nome
    p.update(campos)


peca("motor", "carburador", "Carburador DFV")
peca("motor", "distribuidor", "Distribuidor com avanço a vácuo", itens_ref=["325A:4", "324:21", "324:20"])
peca("motor", "cabos_vela", "Cabos de vela", pos=[1150, 735, 170], ref_fig="324", itens_ref=["324:5"])
peca("motor", "radiador", "Radiador")
peca("motor", "mangueiras", "Mangueiras do radiador", pos=[1590, 575, 0], ref_fig="335", estimado=True)
peca("freios", "cilindro_mestre")
peca("freios", "servo_freio", "Servo-freio", estimado=True)
peca("susp_diant", "bandeja_inf_e")
peca("susp_diant", "bandeja_sup_e")
peca("susp_diant", "ponta_eixo_e")
peca("susp_tras", "braco_ctrl_inf_e")
peca("susp_tras", "braco_ctrl_sup_e", rot=[0, 20, 0])
# 28 mm abaixo da posição antiga: passa sob o braço superior sem atravessá-lo
peca("susp_tras", "barra_lateral", "Barra estabilizadora lateral", pos=[-1250, 372, 0])

NOVAS = ["carburador", "distribuidor", "cabos_vela", "radiador", "mangueiras", "cilindro_mestre", "servo_freio",
         "bandeja_inf_e", "bandeja_sup_e", "ponta_eixo_e", "braco_ctrl_inf_e", "braco_ctrl_sup_e", "barra_lateral"]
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

dados["schema_peca"]["estimado"] = "bool? (forma estimada: o manual não tem figura numerada da peça)"
texto = json.dumps(dados, ensure_ascii=False, indent=1)
if bruto.endswith(b"\n"):
    texto += "\n"
if b"\r\n" in bruto:
    texto = texto.replace("\n", "\r\n")
PARTS.write_bytes(texto.encode("utf-8"))
print(f"[ok] lote 5: {len(NOVAS)} peças, {ajustadas} envelopes pelas malhas")
