"""Grava em data/parts.json o campo itens_ref de cada peça: lista de "fig:item" do catálogo.
Uso: python tools/itens_ref.py   (valida tudo contra data/catalogo_pecas.json)"""
import json, sys, pathlib
R = pathlib.Path(__file__).resolve().parents[1] if len(sys.argv) < 3 else None
PARTS = sys.argv[1] if len(sys.argv) > 2 else str(R / "data" / "parts.json")
CAT = sys.argv[2] if len(sys.argv) > 2 else str(R / "data" / "catalogo_pecas.json")
M = {
 "travessa_diant": ["350:13"],
 "bandeja_inf_e": ["350:18"], "bandeja_sup_e": ["350:9"],
 "pivo_inf_e": ["350:19"], "pivo_sup_e": ["350:28"],
 "ponta_eixo_e": ["350:23"], "limitador_e": ["350:29"],
 "caixa_direcao": ["348:9"], "braco_pitman": ["349:5", "347:16"],
 "braco_intermediario": ["349:3", "347:14"], "barra_central": ["349:4", "347:19"],
 "tirante_ext_e": ["349:2", "347:22", "347:3"], "braco_curvo_e": ["349:1", "347:24"],
 "coluna_direcao": ["348:24", "348:29", "349:7"], "volante": ["348:34", "349:10"],
 "braco_ctrl_inf_e": ["351A:8", "351B:18"], "braco_ctrl_sup_e": ["351A:1", "351B:25"],
 "barra_lateral": ["351B:16"], "mola_tras_e": ["351A:7"], "amort_tras_e": ["351A:5"],
 "carcaca_eixo": ["352:2", "351A:4", "351B:21"], "diferencial": ["346:29", "346:14", "346:10"],
 "tampa_diferencial": ["352:6"], "semi_arvore_e": ["352:12"],
 "pinca_e": ["357:6"], "tambor_tras_e": ["352:10"], "cilindro_roda_tras_e": ["353:16"],
 "cilindro_mestre": ["355:1"], "cabo_freio_estac": ["358:17", "358:31", "358:14"],
 "bloco": ["325A:17", "323:2"], "cabecote": ["325B:19", "324:12"], "tampa_valvulas": ["325B:5"],
 "carter": ["338:7", "323:17", "324:18"], "filtro_oleo": ["324:22"], "virabrequim": ["326:18"],
 "volante_motor": ["326:15", "339:26"], "bomba_agua": ["334:2", "323:27", "324:19", "325A:14"],
 "ventilador": ["336:1", "323:1", "324:15"], "radiador": ["335:11"],
 "carburador": ["329:1", "323:9"], "filtro_ar": ["331:4", "323:10", "324:10"],
 "distribuidor": ["325A:4", "324:21"], "bobina": ["324:8"], "bomba_combustivel": ["324:23"],
 "alternador": ["323:20"], "motor_partida": ["324:29"],
 "embreagem": ["339:28", "339:25"], "garfo_embreagem": ["339:32", "339:5"],
 "pedal_embreagem": ["339:19"], "cabo_embreagem": ["339:3"], "cambio": ["339:12", "344:6"],
 "alavanca_cambio": ["345:7", "345:5", "339:17"], "cardan": ["351A:10"],
 "coletor_admissao": ["333:10", "332:6", "323:6"], "coletor_escape": ["333:11", "323:4"],
}
cat = json.load(open(CAT, encoding="utf-8"))
idx = {(f["fig"], i["item"]): i["nome"] for f in cat["figuras"] for i in f["itens"]}
d = json.load(open(PARTS, encoding="utf-8"))
ids = {q["id"] for s in d["sistemas"] for q in s["pecas"]}
erros = [f"{k}: peça não existe" for k in M if k not in ids]
for k, refs in M.items():
    for r in refs:
        fig, it = r.split(":")
        if (fig, int(it)) not in idx:
            erros.append(f"{k}: {r} não está no catálogo")
if erros:
    sys.exit("ERROS:\n" + "\n".join(erros))
n = 0
for s in d["sistemas"]:
    for q in s["pecas"]:
        if q["id"] in M:
            q["itens_ref"] = M[q["id"]]; n += 1
        else:
            q.pop("itens_ref", None)
d["schema_peca"]["itens_ref"] = "list? de 'fig:item' no catálogo (peça _d herda da _e)"
json.dump(d, open(PARTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sem = sorted(ids - set(M))
print(f"ok: itens_ref em {n} peças; sem item no manual ({len(sem)}): {', '.join(sem)}")
