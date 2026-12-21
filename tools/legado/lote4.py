"""Lote 4: interior do motor 250 no data/parts.json (peças novas, instâncias e envelopes).

Uso:  python tools/legado/lote4.py                       cria/atualiza as peças
      python pecas_cad/gerar_todas.py
      python tools/legado/lote4.py                       ajusta os envelopes pelas malhas (manifesto.json)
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
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PARTS = RAIZ / "data" / "parts.json"
MANIFESTO = RAIZ / "pecas_cad" / "out" / "manifesto.json"

bruto = PARTS.read_bytes()
dados = json.loads(bruto.decode("utf-8-sig"))
motor = dados["veiculo"]["motor"]
# cotas que o manual não dá (biela, distribuição e trem de válvulas): estimadas para o modelo
motor.update({
    "biela_mm": 144.8,
    "levante_valvula_mm": 9.5,
    "abertura_adm_graus": [345, 580],  # graus de virabrequim desde o PMS de explosão do cilindro
    "abertura_esc_graus": [140, 375],
    "comando_eixo_mm": [95.0, 78.0],  # (acima, à direita) do eixo do virabrequim
    "comando_base_mm": 16.0,
    "balancim_pivo_z_mm": 24.0,
    "vareta_z_mm": 40.0,
    "valvula_topo_y_mm": 750.0,
    "mola_base_y_mm": 711.4,
    "mola_altura_mm": 30.6,
})

sistema = next(s for s in dados["sistemas"] if s["id"] == "motor")
pecas = sistema["pecas"]
por_id = {p["id"]: p for p in pecas}

EIXO_Y = por_id["virabrequim"]["geo"]["pos"][1]
MEIO_X = por_id["bloco"]["geo"]["pos"][0]
R, L = motor["curso_mm"] / 2, motor["biela_mm"]
ORDEM = [int(n) for n in motor["ignicao"].split("-")]
FASE = {c: 120 * i for i, c in enumerate(ORDEM)}
CILINDROS = [111.76 * (2.5 - i) for i in range(6)]
DX = 24.0
ESC_X = [c + (DX if i % 2 == 0 else -DX) for i, c in enumerate(CILINDROS)]
ADM_X = [c - (DX if i % 2 == 0 else -DX) for i, c in enumerate(CILINDROS)]
cy, cz = EIXO_Y + motor["comando_eixo_mm"][0], motor["comando_eixo_mm"][1]
TOPO, VZ, PZ = motor["valvula_topo_y_mm"], motor["vareta_z_mm"], motor["balancim_pivo_z_mm"]
n = math.hypot(TOPO - cy, VZ - cz)
U = ((TOPO - cy) / n, (VZ - cz) / n)  # (y, z) do eixo do tucho e da vareta


def arred(v):
    return [round(c, 3) for c in v]


def peca(pid, nome, geo, **campos):
    nova = {"id": pid, "nome": nome, "geo": geo, "espelhar": False, **campos}
    velha = por_id.get(pid)
    if velha is None:
        pecas.append(nova)
        por_id[pid] = nova
        return
    for chave in ("glb", "glb_transform"):
        if chave in velha:
            nova[chave] = velha[chave]
    velha.clear()
    velha.update(nova)


def com_envelope(g):
    if g["tipo"] == "box":
        g["envelope"] = {"dim": list(g["dim"]), "centro": [0, 0, 0]}
    return g


def box(dim, pos, rot=None):
    g = {"tipo": "box", "dim": arred(dim), "pos": arred(pos)}
    if rot:
        g["rot"] = arred(rot)
    return com_envelope(g)


vira = por_id["virabrequim"]
vira["geo"].setdefault("envelope", {"dim": [150, 760, 150], "centro": [0, 0, 0]})

for i, x in enumerate(CILINDROS):
    c = i + 1
    a = math.radians(-FASE[c])  # ângulo do cilindro com o virabrequim parado em 0
    pino = (MEIO_X + x, EIXO_Y + R * math.cos(a), -R * math.sin(a))
    incl = math.asin(R * math.sin(a) / L)
    h = R * math.cos(a) + L * math.cos(incl)
    cil = {"tipo": "cyl", "r": 49.2, "h": 80.35, "pos": arred((MEIO_X + x, EIXO_Y + h, 0)),
           "envelope": {"dim": [98.4, 80.35, 98.4], "centro": [0, 6.175, 0]}}
    peca(f"pistao_{c}", f"Pistão {c} com anéis", cil, ref_fig="325A", itens_ref=["325A:8", "325A:7"], malha="pistao")
    peca(f"biela_{c}", f"Biela {c}", box((26, 197, 72), pino, (math.degrees(incl), 0, 0)),
         ref_fig="325A", itens_ref=["325A:9"], malha="biela")

peca("arvore_comando", "Árvore comando de válvulas", box((690, 47, 47), (MEIO_X, cy, cz)),
     ref_fig="325A", itens_ref=["325A:23"])
peca("engrenagem_comando", "Engrenagem do comando (distribuição)", box((14, 171, 171), (MEIO_X + 350.5, cy, cz)),
     ref_fig="325A", itens_ref=["325A:20"])
peca("engrenagem_virabrequim", "Engrenagem do virabrequim", box((12, 89, 89), (MEIO_X + 350.5, EIXO_Y, 0)),
     ref_fig="326", itens_ref=["326:8"])


def grupo(pid, nome, origem, itens, **campos):
    """Peça única com várias cópias da mesma malha; `itens`: (cilindro, tipo, x relativo)."""
    inst = [{"pos": [round(x, 3), 0, 0], "cil": c, "valvula": t} for c, t, x in itens]
    peca(pid, nome, box((600, 100, 100), origem), instancias=inst, **campos)


adm = [(i + 1, "adm", x) for i, x in enumerate(ADM_X)]
esc = [(i + 1, "esc", x) for i, x in enumerate(ESC_X)]
todas = sorted(adm + esc, key=lambda v: -v[2])
grupo("valvulas_adm", "Válvulas de admissão (6)", (MEIO_X, TOPO, 0), adm, ref_fig="325B",
      itens_ref=["325B:18", "325B:27"])
grupo("valvulas_esc", "Válvulas de escape (6)", (MEIO_X, TOPO, 0), esc, ref_fig="325B", itens_ref=["325B:16"])
grupo("molas_valvulas", "Molas das válvulas (12)", (MEIO_X, motor["mola_base_y_mm"], 0), todas, ref_fig="325B",
      itens_ref=["325B:23"])
grupo("balancins", "Balancins (12)", (MEIO_X, TOPO + 4, PZ), todas, ref_fig="325B", itens_ref=["325B:21"])
base = motor["comando_base_mm"]
grupo("tuchos", "Tuchos (12)", (MEIO_X, cy + U[0] * base, cz + U[1] * base), todas, ref_fig="325A",
      itens_ref=["325A:6"])
d0 = base + 34
grupo("varetas", "Varetas dos balancins (12)", (MEIO_X, cy + U[0] * d0, cz + U[1] * d0), todas, ref_fig="325B",
      itens_ref=["325B:17"])
grupo("velas", "Velas de ignição (6)", (MEIO_X, 646.0, 40.0), [(i + 1, "vela", x) for i, x in enumerate(CILINDROS)],
      ref_fig="325B", itens_ref=["325B:1", "324:3"])

# ---------------------------------------------------------------- envelopes pelas malhas
NOVAS = {"virabrequim", "arvore_comando", "engrenagem_comando", "engrenagem_virabrequim"}
if MANIFESTO.is_file():
    man = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    c = man.get("cabecote")
    if c:  # sem as velas e com os prisioneiros: só o envelope muda, a forma de geo fica
        por_id["cabecote"]["geo"]["envelope"] = {
            "dim": [round(b - a, 2) for a, b in zip(c["min"], c["max"])],
            "centro": [round((a + b) / 2, 2) for a, b in zip(c["min"], c["max"])]}
    for p in pecas:
        m = man.get(p.get("malha", p["id"]))
        if not m or not (p["id"] in NOVAS or "malha" in p or "instancias" in p):
            continue
        mn, mx = list(m["min"]), list(m["max"])
        if "instancias" in p:
            for i in range(3):
                desl = [q["pos"][i] for q in p["instancias"]]
                mn[i] += min(desl)
                mx[i] += max(desl)
        dim = [round(b - a, 2) for a, b in zip(mn, mx)]
        centro = [round((a + b) / 2, 2) for a, b in zip(mn, mx)]
        p["geo"]["envelope"] = {"dim": dim, "centro": centro}
        if p["geo"]["tipo"] == "box":
            p["geo"]["dim"] = dim

texto = json.dumps(dados, ensure_ascii=False, indent=1)
if bruto.endswith(b"\n"):
    texto += "\n"
if b"\r\n" in bruto:
    texto = texto.replace("\n", "\r\n")
PARTS.write_bytes(texto.encode("utf-8"))
print(f"[ok] motor com {len(pecas)} peças" + (" (envelopes ajustados)" if MANIFESTO.is_file() else ""))
