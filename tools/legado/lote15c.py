"""Lote 15c: carburador, distribuidor, alternador e motor de partida por dentro.

Uso:  python tools/legado/lote15c.py       (só a biblioteca padrão; idempotente; depois de pecas_cad/gerar_todas.py)

Grava no data/parts.json as peças internas novas e atualiza as quatro que já existiam (agora só a casca
de cada conjunto) com as caixas das malhas paramétricas (pecas_cad/out/manifesto.json).
itens_ref só onde a correspondência com o catálogo é inequívoca pela descrição: fig. 363 (distribuidor),
359 (alternador) e 360 (motor de arranque Bosch). O carburador fica sem itens novos: as figs. 329/330
não confirmam o modelo duplo progressivo (a 329 mostra um DFV de corpo simples).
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
CFG = json.loads((R / "data" / "auxiliares.json").read_text(encoding="utf-8"))
CARB, DIST, ALT, PART = (CFG[k]["pos"] for k in ("carburador", "distribuidor", "alternador", "partida"))

# id: (nome, pos, itens_ref, função)   — o ref_fig é a figura do primeiro item
NOVAS = {
    # --- carburador
    "carb_tampa": ("Tampa do carburador", CARB, [], "Fecha a cuba, leva o bocal de ar, a sede da agulha e a entrada de álcool."),
    "carb_boia": ("Boia da cuba", CARB, [], "Flutua no álcool: ao descer, deixa a agulha abrir a entrada."),
    "carb_agulha": ("Agulha da boia", CARB, [], "Fecha a entrada de combustível quando a cuba está no nível."),
    "carb_venturis": ("Venturis (difusores) dos dois estágios", CARB, [], "O estreitamento acelera o ar e puxa o combustível dos giclês."),
    "carb_borboleta_1": ("Borboleta do 1º estágio", CARB, [], "Abre com o acelerador desde o começo do curso."),
    "carb_borboleta_2": ("Borboleta e eixo do 2º estágio", CARB, [], "Só abre depois que a do 1º passa do limiar (abertura progressiva)."),
    "carb_eixo_acel": ("Eixo e alavanca do acelerador", CARB, [], "Recebe o cabo do acelerador e gira a borboleta do 1º estágio."),
    "carb_afogador": ("Afogador (borboleta de partida a frio)", CARB, [], "Fechado, enriquece a mistura na partida a frio."),
    "carb_bomba": ("Bomba de aceleração (diafragma)", CARB, [], "Numa pisada rápida, injeta um jato extra de álcool."),
    "carb_gicles": ("Giclês principais", CARB, [], "Orifícios calibrados que dosam o combustível de cada estágio."),
    # --- distribuidor (fig. 363)
    "dist_tampa": ("Tampa do distribuidor", DIST, ["363:1", "324:4"], "Leva a alta tensão do rotor ao cabo de cada vela."),
    "dist_rotor": ("Rotor (cachimbo)", DIST, ["363:2"], "Gira sobre o came e aponta o cabo do cilindro da vez."),
    "dist_eixo": ("Árvore do distribuidor", DIST, ["363:23"], "Gira a meia rotação do virabrequim e leva o prato dos pesos."),
    "dist_came": ("Came de 6 ressaltos", DIST, ["363:10"], "Cada ressalto abre o platinado uma vez."),
    "dist_prato": ("Prato móvel do platinado", DIST, ["363:7"], "O avanço a vácuo o gira para adiantar a faísca."),
    "dist_contato": ("Prato fixo do platinado (contato fixo)", DIST, ["363:18"], "Contato parado do platinado."),
    "dist_platinado": ("Platinado (braço móvel)", DIST, [], "O came o empurra e interrompe o primário da bobina."),
    "dist_condensador": ("Condensador", DIST, ["363:5", "363:6"], "Absorve o arco ao abrir o platinado."),
    "dist_contrapeso_1": ("Contrapeso do avanço centrífugo 1", DIST, ["363:12"], "Abre com a rotação e adianta o came."),
    "dist_contrapeso_2": ("Contrapeso do avanço centrífugo 2", DIST, ["363:12"], "Abre com a rotação e adianta o came."),
    "dist_mola_1": ("Mola do contrapeso 1", DIST, ["363:11"], "Recolhe o contrapeso quando a rotação cai."),
    "dist_mola_2": ("Mola do contrapeso 2", DIST, ["363:11"], "Recolhe o contrapeso quando a rotação cai."),
    "dist_vacuo": ("Cápsula do avanço a vácuo", DIST, ["363:14", "324:20"], "O vácuo do coletor puxa o diafragma conforme a carga."),
    "dist_haste_vacuo": ("Haste do avanço a vácuo", DIST, [], "Liga o diafragma ao prato móvel."),
    "dist_engrenagem": ("Engrenagem do distribuidor", DIST, ["363:27"], "Movida pela árvore de comando."),
    # --- alternador (fig. 359)
    "alt_carcaca_tras": ("Tampa posterior do alternador", ALT, ["359:1"], "Leva o mancal traseiro, a ponte, o regulador e as escovas."),
    "alt_estator": ("Estator", ALT, ["359:9"], "Bobinas paradas em que o campo girante induz a corrente."),
    "alt_rotor": ("Rotor de garras", ALT, ["359:11"], "Eletroímã girado pela correia."),
    "alt_ponte": ("Ponte retificadora", ALT, ["359:7", "359:30"], "Seis diodos transformam a corrente alternada em contínua."),
    "alt_regulador": ("Regulador interno do alternador", ALT, [], "Controla a corrente de campo para manter a tensão de carga."),
    "alt_escovas": ("Escovas e suporte", ALT, ["359:28", "359:29"], "Levam a corrente de campo aos anéis do rotor."),
    "alt_ventilador": ("Ventilador do alternador", ALT, ["359:13"], "Puxa ar através das carcaças."),
    "alt_polia": ("Polia do alternador", ALT, ["359:14"], "Recebe o giro do virabrequim pela correia."),
    # --- motor de partida (fig. 360)
    "partida_tampa_coletor": ("Tampa do coletor do motor de arranque", PART, ["360:22"], "Fecha o lado das escovas."),
    "partida_induzido": ("Induzido do motor de arranque", PART, ["360:15"], "Gira com a corrente da bateria."),
    "partida_bobinas": ("Bobinas de campo", PART, ["360:16"], "Criam o campo magnético em volta do induzido."),
    "partida_escovas": ("Escovas do motor de arranque", PART, ["360:20", "360:18"], "Levam a corrente ao coletor do induzido."),
    "partida_solenoide": ("Solenoide do motor de arranque", PART, ["360:1"], "Puxa o garfo e fecha o contato de potência."),
    "partida_nucleo": ("Núcleo do solenoide", PART, [], "Peça móvel puxada pela bobina do solenoide."),
    "partida_garfo": ("Alavanca de acionamento (garfo)", PART, ["360:2", "360:10"], "Empurra o Bendix até a cremalheira."),
    "partida_bendix": ("Roda livre do Bendix", PART, ["360:14"], "Transmite o giro e deixa o pinhão disparar quando o motor pega."),
    "partida_pinhao": ("Pinhão do Bendix", PART, ["360:14"], "Engrena na cremalheira do volante só durante a partida."),
}

# peças que já existiam: viram a casca do conjunto. id: (nome, itens_ref ou None para manter, ref_fig, função)
RECONSTRUIDAS = {
    "carburador": ("Carburador de corpo duplo progressivo", None, None,
                   "Corpo com os dois dutos e a cuba: dosa a mistura de ar e álcool."),
    "distribuidor": ("Distribuidor com avanço a vácuo", ["363:15", "325A:4", "324:21"], "363",
                     "Sede do distribuidor: dispara a faísca no cilindro da vez."),
    "alternador": ("Alternador", ["323:20", "359:19"], "359", "Carrega a bateria com o motor girando."),
    "motor_partida": ("Motor de arranque", ["324:29", "360:9"], "360", "Gira o volante do motor na partida."),
}


def caixa_de(m):
    dim = [round(b - a, 3) for a, b in zip(m["min"], m["max"])]
    centro = [round((a + b) / 2, 3) for a, b in zip(m["min"], m["max"])]
    return dim, centro


def main():
    manifesto = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    bruto = PARTS.read_bytes()
    dados = json.loads(bruto.decode("utf-8-sig"))
    sistema = next(s for s in dados["sistemas"] if s["id"] == "motor")
    existentes = {p["id"]: p for s in dados["sistemas"] for p in s["pecas"]}

    for pid, (nome, itens, fig, funcao) in RECONSTRUIDAS.items():
        p = existentes[pid]
        dim, centro = caixa_de(manifesto[pid])
        if p["geo"].get("rot"):  # alternador e partida: a malha segue no local girado
            p["geo"]["envelope"] = {"dim": dim, "centro": centro}
        else:
            p["geo"] = {"tipo": "box", "dim": dim, "pos": p["geo"]["pos"], "envelope": {"dim": dim, "centro": centro}}
        p["nome"], p["funcao"], p["estimado"] = nome, funcao, True
        if itens is not None:
            p["itens_ref"], p["ref_fig"] = itens, fig

    for pid, (nome, pos, itens, funcao) in NOVAS.items():
        dim, centro = caixa_de(manifesto[pid])
        peca = {"id": pid, "nome": nome, "geo": {"tipo": "box", "dim": dim, "pos": list(pos), "envelope": {"dim": dim, "centro": centro}},
                "espelhar": False, "funcao": funcao, "estimado": True, "glb": f"opala_detalhe.glb#{pid}", "glb_transform": "node"}
        if itens:
            peca["ref_fig"] = itens[0].split(":")[0]
            peca["itens_ref"] = itens
        if pid in existentes:
            existentes[pid].clear()
            existentes[pid].update(peca)
        else:
            sistema["pecas"].append(peca)

    texto = json.dumps(dados, ensure_ascii=False, indent=1)
    if bruto.endswith(b"\n"):
        texto += "\n"
    if b"\r\n" in bruto:
        texto = texto.replace("\n", "\r\n")
    PARTS.write_bytes(texto.encode("utf-8"))
    print(f"[ok] {len(NOVAS)} peças novas, {len(RECONSTRUIDAS)} reconstruídas")


if __name__ == "__main__":
    main()
