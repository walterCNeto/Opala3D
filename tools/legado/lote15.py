"""Lote 15a: peças internas da transmissão (embreagem, câmbio, diferencial).

Uso:  python tools/legado/lote15.py        (só a biblioteca padrão; idempotente; depois de pecas_cad/gerar_todas.py)

Grava no data/parts.json as peças internas (caixa de cada uma a partir de pecas_cad/out/manifesto.json, que
vem das cotas de data/transmissao.json), troca as formas provisórias da embreagem, do câmbio e do diferencial
pelas caixas das malhas paramétricas e ajusta o garfo ao novo rolamento de encosto.
Referencial do carro: mm, x frente, y cima, +z direita.
"""

import sys as _sys

if "--forcar-legado" not in _sys.argv:
    raise SystemExit(
        "Este gerador e LEGADO: edita o parts.json por texto e ja nao reproduz o estado do repositorio (as pecas foram mexidas depois).\n"
        "Nao esta na cadeia do gerar_tudo. So rode com revisao do git diff, passando --forcar-legado."
    )
_sys.argv.remove("--forcar-legado")
import json
import pathlib

R = pathlib.Path(__file__).resolve().parents[2]
PARTS = R / "data" / "parts.json"
MANIFESTO = R / "pecas_cad" / "out" / "manifesto.json"
CFG = json.loads((R / "data" / "transmissao.json").read_text(encoding="utf-8"))
EIXO_Y = CFG["eixo"]["y"]
POS_EMB = [CFG["embreagem"]["pos_x"], EIXO_Y, 0]
POS_CAM = [CFG["cambio"]["pos_x"], EIXO_Y, 0]
POS_DIF = list(CFG["diferencial"]["pos"])

# id: (nome, sistema, pos, ref_fig, itens_ref, função)
NOVAS = {
    # --- embreagem (fig. 339)
    "diafragma_embreagem": ("Mola de diafragma da embreagem", "transmissao", POS_EMB, "339", ["339:10"],
                            "Cone de chapa com dedos: o rolamento empurra as pontas e o aro solta o disco de pressão."),
    "disco_pressao": ("Disco de pressão da embreagem", "transmissao", POS_EMB, "339", ["339:28", "339:14"],
                      "Aperta o disco de fricção contra o volante; recua quando o pedal é acionado."),
    "disco_embreagem": ("Disco da embreagem (de fricção)", "transmissao", POS_EMB, "339", ["339:25", "339:31"],
                        "Preso entre o volante e o disco de pressão, transmite o giro ao eixo piloto."),
    "rolamento_encosto": ("Rolamento de encosto da embreagem", "transmissao", POS_EMB, "339", ["339:34"],
                          "Empurrado pelo garfo, pressiona as pontas da mola de diafragma."),
    # --- câmbio de 4 marchas (figs. 343 a 345)
    "eixo_piloto": ("Eixo piloto", "transmissao", POS_CAM, "343", ["343:8", "343:7"],
                    "Recebe o giro do disco de fricção e leva à engrenagem de entrada."),
    "eixo_principal": ("Eixo principal", "transmissao", POS_CAM, "343", ["343:19", "343:30"],
                       "Eixo de saída: gira com a engrenagem engatada pelo sincronizador e leva o giro ao cardã."),
    "engrenagem_1a": ("Engrenagem da 1ª", "transmissao", POS_CAM, "343", ["343:29"],
                      "Livre no eixo principal; engrena sempre no trem do secundário."),
    "engrenagem_2a": ("Engrenagem da 2ª", "transmissao", POS_CAM, "343", ["343:24"],
                      "Livre no eixo principal; engrena sempre no trem do secundário."),
    "engrenagem_3a": ("Engrenagem da 3ª", "transmissao", POS_CAM, "343", ["343:15"],
                      "Livre no eixo principal; engrena sempre no trem do secundário."),
    "engrenagem_re": ("Engrenagem da ré", "transmissao", POS_CAM, "343", ["343:32"],
                      "Desliza nas estrias do eixo principal até engrenar na intermediária (inverte o sentido)."),
    "trem_secundario": ("Trem de engrenagens do secundário", "transmissao", POS_CAM, "343", ["343:39", "343:36"],
                        "Gira com o eixo piloto, em sentido contrário, e leva o giro à engrenagem engatada."),
    "engrenagem_intermediaria_re": ("Engrenagem intermediária da ré", "transmissao", POS_CAM, "343", ["343:34", "343:36"],
                                    "Entre o trem do secundário e a engrenagem da ré."),
    "sincronizador_12": ("Sincronizador da 1ª e 2ª", "transmissao", POS_CAM, "343", ["343:26", "343:23", "343:28"],
                         "A luva desliza e prende ao eixo principal a engrenagem da 1ª ou da 2ª."),
    "sincronizador_34": ("Sincronizador da 3ª e 4ª", "transmissao", POS_CAM, "343", ["343:13", "343:11", "343:14"],
                         "A luva desliza e prende ao eixo principal a engrenagem da 3ª ou o eixo piloto (4ª direta)."),
    "haste_12": ("Haste e garfo da 1ª e 2ª", "transmissao", POS_CAM, "344", ["344:18", "345:25"],
                 "Empurrada pelo setor, leva o garfo e a luva do sincronizador da 1ª e 2ª."),
    "haste_34": ("Haste e garfo da 3ª e 4ª", "transmissao", POS_CAM, "344", ["344:18", "345:24"],
                 "Empurrada pelo setor, leva o garfo e a luva do sincronizador da 3ª e 4ª."),
    "haste_re": ("Haste e garfo da ré", "transmissao", POS_CAM, "344", ["344:18", "345:18"],
                 "Leva a engrenagem da ré até engrenar na intermediária."),
    "setor_12": ("Setor da 1ª e 2ª", "transmissao", POS_CAM, "344", ["344:15", "345:28"],
                 "Transforma o giro da alavanca de fora no empurrão da haste da 1ª e 2ª."),
    "setor_34": ("Setor da 3ª e 4ª", "transmissao", POS_CAM, "344", ["344:14", "345:29"],
                 "Transforma o giro da alavanca de fora no empurrão da haste da 3ª e 4ª."),
    "tampa_cambio": ("Tampa lateral do câmbio", "transmissao", POS_CAM, "344", ["344:10", "344:23"],
                     "Fecha a janela da caixa; sai primeiro para mostrar o interior."),
    # --- diferencial (fig. 346)
    "pinhao_diferencial": ("Pinhão do diferencial", "eixo_traseiro", POS_DIF, "346", ["346:29"],
                           "Recebe o giro do cardã e aciona a coroa (relação 41:15 = 2,73)."),
    "satelite_dif_a": ("Satélite do diferencial (cima)", "eixo_traseiro", POS_DIF, "346", ["346:20"],
                       "Gira no eixo dos satélites quando as duas rodas giram diferente."),
    "satelite_dif_b": ("Satélite do diferencial (baixo)", "eixo_traseiro", POS_DIF, "346", ["346:24"],
                       "Gira no eixo dos satélites quando as duas rodas giram diferente."),
    "planetaria_e": ("Planetária E", "eixo_traseiro", POS_DIF, "346", ["346:27", "346:21"],
                     "Engrenagem presa à semiárvore; engrena nos satélites.", True),
    "eixo_satelites": ("Eixo dos satélites", "eixo_traseiro", POS_DIF, "346", ["346:25", "346:22"],
                       "Pino preso à caixa em que giram os satélites."),
    "rolamento_dif_e": ("Rolamento da caixa do diferencial E", "eixo_traseiro", POS_DIF, "346", ["346:12", "346:16", "346:6"],
                        "Apoia a caixa do diferencial na carcaça.", True),
    "rolamento_pinhao": ("Rolamentos do pinhão", "eixo_traseiro", POS_DIF, "346", ["346:9", "346:6", "346:7"],
                         "Apoiam o eixo do pinhão no focinho da carcaça."),
}
# peças existentes: o geo vira a caixa da malha paramétrica nova (pos fixa, sem rotação)
RECONSTRUIDAS = {
    "embreagem": (POS_EMB, ["339:30", "339:29", "339:14"], "Tampa aparafusada no volante: leva o disco de pressão e a mola de diafragma."),
    "diferencial": (POS_DIF, ["346:14", "346:29", "346:17"], "Caixa do diferencial com a coroa: gira com ela e leva os satélites."),
}
ITENS_EXTRA = {"carcaca_eixo": ["346:10"], "cambio": ["339:12", "344:6", "344:24"]}


def caixa(m):
    mn, mx = m["min"], m["max"]
    return {"dim": [round(b - a, 3) for a, b in zip(mn, mx)], "centro": [round((a + b) / 2, 3) for a, b in zip(mn, mx)]}


def geo_de(m, pos):
    c = caixa(m)
    return {"tipo": "box", "dim": c["dim"], "pos": pos, "envelope": {"dim": c["dim"], "centro": c["centro"]}}


def main():
    manifesto = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    bruto = PARTS.read_bytes()
    dados = json.loads(bruto.decode("utf-8-sig"))
    sistemas = {s["id"]: s for s in dados["sistemas"]}
    existentes = {p["id"]: p for s in dados["sistemas"] for p in s["pecas"]}

    for pid, (pos, itens, funcao) in RECONSTRUIDAS.items():
        p = existentes[pid]
        p["geo"] = geo_de(manifesto[pid], pos)
        p["itens_ref"] = itens
        p["funcao"] = funcao
    for pid, extra in ITENS_EXTRA.items():
        p = existentes[pid]
        p["itens_ref"] = [*p.get("itens_ref", []), *[i for i in extra if i not in p.get("itens_ref", [])]]
    # o câmbio ficou oco e perdeu 2,5 mm do bico do eixo piloto: a caixa vem da malha nova
    cam = existentes["cambio"]
    cam["geo"] = geo_de(manifesto["cambio"], POS_CAM)
    # o garfo passa a abraçar o canal do rolamento de encosto, e os braços abrem para o colar (r = 51)
    garfo = existentes["garfo_embreagem"]
    garfo["geo"]["pos"][0] = CFG["embreagem"]["garfo"]["x"]
    garfo["geo"]["dim"] = [10, 140, 270]

    for pid, dados_peca in NOVAS.items():
        nome, sis, pos, fig, itens, funcao, *resto = dados_peca
        peca = {
            "id": pid, "nome": nome, "geo": geo_de(manifesto[pid], pos), "ref_fig": fig, "espelhar": bool(resto and resto[0]),
            "funcao": funcao, "glb": f"opala_detalhe.glb#{pid}", "glb_transform": "node", "itens_ref": itens,
        }
        if pid in existentes:
            peca = {**existentes[pid], **{k: v for k, v in peca.items() if k != "glb"}}
            existentes[pid].clear()
            existentes[pid].update(peca)
        else:
            sistemas[sis]["pecas"].append(peca)

    texto = json.dumps(dados, ensure_ascii=False, indent=1)
    if bruto.endswith(b"\n"):
        texto += "\n"
    if b"\r\n" in bruto:
        texto = texto.replace("\n", "\r\n")
    PARTS.write_bytes(texto.encode("utf-8"))
    print(f"[ok] {len(NOVAS)} peças novas, {len(RECONSTRUIDAS)} reconstruídas; garfo em x = {garfo['geo']['pos'][0]}")


if __name__ == "__main__":
    main()
