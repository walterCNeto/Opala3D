"""Lote 15b: freios por dentro (disco dianteiro, tambor traseiro e comando hidráulico).

Uso:  python tools/legado/lote15b.py       (só a biblioteca padrão; idempotente; depois de pecas_cad/gerar_todas.py)

Grava no data/parts.json as peças novas dos freios e troca as formas provisórias das que já existiam pelas
caixas das malhas paramétricas (pecas_cad/out/manifesto.json, a partir das cotas de data/freios.json).
itens_ref só onde a correspondência com o catálogo é inequívoca pela descrição.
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
CFG = json.loads((R / "data" / "freios.json").read_text(encoding="utf-8"))
DISCO = CFG["disco"]["centro"]
TAMBOR = CFG["tambor"]["centro"]
MESTRE = CFG["mestre"]["pos"]

# id: (nome, pos, itens_ref, função)   — o ref_fig é a figura do primeiro item
NOVAS = {
    # --- dianteiro a disco
    "suporte_pinca_e": ("Suporte da pinça E", DISCO, [], "Preso à ponta de eixo: guia as pastilhas e leva os pinos-guia."),
    "pistao_pinca_e": ("Pistão da pinça E", DISCO, ["357:9"], "Empurra a pastilha interna contra o disco quando a linha é pressurizada."),
    "pastilha_int_e": ("Pastilha interna E", DISCO, ["357:11", "357:3"], "Material de atrito empurrado pelo pistão."),
    "pastilha_ext_e": ("Pastilha externa E", DISCO, ["357:11", "357:3"], "Puxada contra o disco pelos dedos da pinça, que desliza."),
    "pinos_guia_e": ("Pinos-guia da pinça E", DISCO, [], "Deixam a pinça flutuante deslizar de lado no suporte."),
    "sangrador_e": ("Sangrador da pinça E", DISCO, ["357:7"], "Por ele se tira o ar da linha."),
    # --- traseiro a tambor
    "espelho_freio_e": ("Espelho (prato) do freio traseiro E", TAMBOR, ["353:3"], "Fecha o tambor e sustenta as sapatas e o cilindro."),
    "sapata_prim_e": ("Sapata primária com lona E", TAMBOR, ["353:13", "353:23"], "Sapata da frente: é aberta pelo cilindro contra o tambor."),
    "sapata_sec_e": ("Sapata secundária com lona E", TAMBOR, ["353:13", "353:23"], "Sapata de trás: é aberta pelo cilindro e pela alavanca do estacionamento."),
    "pistao_cil_frente_e": ("Pistão da frente do cilindro de roda E", TAMBOR, ["354:2"], "Empurra a sapata primária."),
    "pistao_cil_tras_e": ("Pistão de trás do cilindro de roda E", TAMBOR, ["354:2"], "Empurra a sapata secundária."),
    "coifa_cil_frente_e": ("Coifa da frente do cilindro de roda E", TAMBOR, ["354:1"], "Protege o pistão contra pó."),
    "coifa_cil_tras_e": ("Coifa de trás do cilindro de roda E", TAMBOR, ["354:1"], "Protege o pistão contra pó."),
    "mola_retorno_sup_e": ("Mola de retorno das sapatas E", TAMBOR, [], "Recolhe as sapatas quando a pressão acaba."),
    "mola_retorno_inf_e": ("Mola inferior das sapatas E", TAMBOR, [], "Mantém as sapatas encostadas no regulador."),
    "regulador_freio_e": ("Regulador automático das sapatas E", TAMBOR, ["353:15"], "Extensor com roda estrelada: compensa o desgaste das lonas."),
    "alavanca_estac_e": ("Alavanca do freio de estacionamento E", TAMBOR, ["353:9"], "Puxada pelo cabo, abre as sapatas sem usar o fluido."),
    # --- comando
    "pedal_freio": ("Pedal do freio (tipo suspenso)", CFG["pedal"]["pivo"], [], "Multiplica a força do pé e empurra a haste do servo."),
    "haste_servo": ("Haste do servo-freio", [CFG["pedal"]["pivo"][0], CFG["pedal"]["pivo"][1] - CFG["pedal"]["braco_haste"], CFG["pedal"]["z_haste"]], [],
                    "Leva o empurrão do pedal ao hidrovácuo."),
    "reservatorio_freio": ("Reservatório de fluido do cilindro-mestre", MESTRE, ["355:5", "355:2"], "Guarda o fluido DOT 3 dos dois circuitos."),
    "pistao_primario": ("Pistão primário do cilindro-mestre", MESTRE, [], "Pressuriza o circuito dianteiro."),
    "pistao_secundario": ("Pistão secundário do cilindro-mestre", MESTRE, [], "Pressuriza o circuito traseiro."),
    "valvula_freio": ("Válvula equalizadora e distribuidora", CFG["valvula"]["pos"], [],
                      "Distribui o fluido e limita a pressão traseira para as rodas não travarem antes."),
    "tubo_freio_diant": ("Tubulação do circuito dianteiro", CFG["tubos"]["tubo_freio_diant"][0][0], [], "Leva a pressão às duas pinças."),
    "tubo_freio_tras": ("Tubulação do circuito traseiro", CFG["tubos"]["tubo_freio_tras"][0][0], [], "Leva a pressão aos dois cilindros de roda."),
    "flexivel_diant_e": ("Flexível do freio dianteiro E", CFG["flexiveis"]["flexivel_diant_e"]["chassi"], [],
                         "Mangueira que acompanha o esterço e a suspensão."),
    "flexivel_tras_e": ("Flexível do freio traseiro E", CFG["flexiveis"]["flexivel_tras_e"]["chassi"], ["353:14"],
                        "Mangueira entre a carroceria e o eixo."),
}
# peças que já existiam: o geo vira a caixa da malha paramétrica (sem rotação); nome e itens ficam
RECONSTRUIDAS = {
    "disco_diant_e": (DISCO, "Disco ventilado: gira com a roda e é apertado pelas pastilhas."),
    "pinca_e": (CFG["disco"]["pinca_pos"], "Pinça flutuante: o pistão empurra uma pastilha e o corpo, deslizando, puxa a outra."),
    "tambor_tras_e": (TAMBOR, "Gira com a roda; as sapatas abrem contra a pista interna."),
    "cilindro_roda_tras_e": (TAMBOR, "A pressão afasta os dois pistões, que abrem as sapatas."),
    "cilindro_mestre": (MESTRE, "Transforma o empurrão do servo em pressão, em dois circuitos independentes."),
    "servo_freio": (None, "Hidrovácuo: o vácuo do motor multiplica a força do pedal."),
}


def geo_de(m, pos):
    dim = [round(b - a, 3) for a, b in zip(m["min"], m["max"])]
    centro = [round((a + b) / 2, 3) for a, b in zip(m["min"], m["max"])]
    return {"tipo": "box", "dim": dim, "pos": list(pos), "envelope": {"dim": dim, "centro": centro}}


def main():
    manifesto = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    bruto = PARTS.read_bytes()
    dados = json.loads(bruto.decode("utf-8-sig"))
    sistema = next(s for s in dados["sistemas"] if s["id"] == "freios")
    existentes = {p["id"]: p for s in dados["sistemas"] for p in s["pecas"]}

    for pid, (pos, funcao) in RECONSTRUIDAS.items():
        p = existentes[pid]
        p["geo"] = geo_de(manifesto[pid], pos or p["geo"]["pos"])
        p["funcao"] = funcao
        p["estimado"] = True

    for pid, (nome, pos, itens, funcao) in NOVAS.items():
        peca = {"id": pid, "nome": nome, "geo": geo_de(manifesto[pid], pos), "espelhar": pid.endswith("_e"),
                "funcao": funcao, "estimado": True, "glb": f"opala_detalhe.glb#{pid}", "glb_transform": "node"}
        if itens:
            peca["ref_fig"] = itens[0].split(":")[0]
            peca["itens_ref"] = itens
        if pid in existentes:
            velho = existentes[pid]
            peca["glb"] = velho.get("glb", peca["glb"])
            velho.clear()
            velho.update(peca)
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
