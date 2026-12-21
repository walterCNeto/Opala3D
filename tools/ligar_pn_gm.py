"""Grava pn_gm[] (e pn_gm_d[], quando o lado direito tem numero proprio) em data/parts.json.
So entram correspondencias inequivocas entre a peca 3D e secao + descricao do catalogo; variantes
de fabricante (BRASEIXOS/DANA, Varga/Teves, tanque 65/84 l) ficam de fora. Os numeros vem so dos
itens que 'aplicam' ao carro de data/configuracao.json (e configuracao_privada.json, se houver).
Aditivo (tools/_dados.py): le o parts.json como JSON, troca so o pn_gm/pn_gm_d das pecas de LIGACOES (no lugar em que ja estao) e
nao mexe no resto; idempotente. E o primeiro passo da cadeia (gerar_tudo), antes dos lotes que leem pn_gm.
Uso: python tools/ligar_pn_gm.py"""
import json
import pathlib
import re

import _dados
from catalogo_regras import carregar_config, situacao

RAIZ = pathlib.Path(__file__).resolve().parents[1]

# id: [(inicio da secao, regex da descricao)]; "LE" vira "LD" para o lado direito
LADO = "{L}"
LIGACOES = {
    **{f"roda_{p}_e": [("Rodas e calotas", r"RODA de liga de alumínio"), ("Rodas e calotas", r"CALOTA da roda")] for p in ("diant", "tras")},
    "bloco": [("Bloco do motor", r"BLOCO do motor 4\.1 l$")],
    "arvore_comando": [("Bloco do motor", r"ÁRVORE de comando de válvulas$")],
    "engrenagem_comando": [("Bloco do motor", r"ENGRENAGEM de distribuição da árvore de comando")],
    **{f"biela_{n}": [("Bloco do motor", r"BIELA do motor")] for n in range(1, 7)},
    **{f"pistao_{n}": [("Bloco do motor", r"ÊMBOLO do motor STD")] for n in range(1, 7)},
    "tuchos": [("Bloco do motor", r"TUCHO da válvula")],
    "interruptor_pressao_oleo": [("Bloco do motor", r"INTERRUPTOR da pressão do óleo$")],
    "cabecote": [("Cabeçote", r"CABEÇOTE do motor$")],
    "tampa_valvulas": [("Cabeçote", r"TAMPA das válvulas$")],
    "bulbo_temperatura": [("Cabeçote", r"BULBO do termômetro de água")],
    "valvulas_adm": [("Cabeçote", r"VÁLVULA do motor admissão STD")],
    "valvulas_esc": [("Cabeçote", r"VÁLVULA do motor escape STD")],
    "varetas": [("Cabeçote", r"VARETA impulsora")],
    "molas_valvulas": [("Cabeçote", r"MOLA da válvula de admissão e escape")],
    "balancins": [("Cabeçote", r"BALANCIM da válvula")],
    "virabrequim": [("Árvore de manivelas", r"ÁRVORE de manivelas")],
    "engrenagem_virabrequim": [("Árvore de manivelas", r"ENGRENAGEM de distribuição da árvore de manivelas")],
    "volante_motor": [("Pedal e controle da embreagem", r"VOLANTE do motor$")],
    "pedal_embreagem": [("Pedal e controle da embreagem", r"PEDAL da embreagem")],
    "cabo_embreagem": [("Pedal e controle da embreagem", r"CABO da embreagem$")],
    "garfo_embreagem": [("Pedal e controle da embreagem", r"GARFO desligador da embreagem")],
    "disco_pressao": [("Pedal e controle da embreagem", r"PLATÔ da embreagem")],
    "rolamento_encosto": [("Pedal e controle da embreagem", r"ROLAMENTO de encosto da embreagem")],
    "bomba_agua": [("Bomba de água", r"BOMBA de água do motor completa")],
    "correia": [("Embreagem eletro-magnética", r"CORREIA da bomba de água")],
    "radiador": [("Radiador", r"RADIADOR completo")],
    "mangueiras": [("Radiador", r"MANGUEIRA (superior|inferior) do radiador")],
    "carter": [("Carter de óleo", r"CÁRTER do óleo do motor")],
    "filtro_oleo": [("Bomba - filtro", r"FILTRO de óleo do motor")],
    "partida_solenoide": [("Motor de partida", r"SOLENÓIDE do motor de partida")],
    "partida_bendix": [("Motor de partida", r"DISPOSITIVO de engrenamento")],
    "partida_bobinas": [("Motor de partida", r"BOBINA de campo")],
    "partida_nucleo": [("Motor de partida", r"NÚCLEO móvel do solenóide")],
    "partida_garfo": [("Motor de partida", r"ALAVANCA do dispositivo$")],
    "distribuidor": [("Distribuidor", r"DISTRIBUIDOR de ignição eletrônica$")],
    "cabos_vela": [("Distribuidor", r"JOGO de cabos das velas")],
    "velas": [("Distribuidor", r"VELA de ignição")],
    "dist_tampa": [("Componentes do distribuidor de ignição eletrônica - Bosch", r"TAMPA s/ presilha")],
    "dist_rotor": [("Componentes do distribuidor de ignição eletrônica - Bosch", r"ROTOR do distribuidor$")],
    "bomba_combustivel": [("Linha do combustível", r"BOMBA de combustível completa")],
    "carburador": [("Carburador de corpo duplo - Brosol", r"CARBURADOR de corpo duplo")],
    "carb_tampa": [("Carburador de corpo duplo - Brosol", r"TAMPA do carburador$")],
    "carb_bomba": [("Carburador de corpo duplo - Brosol", r"MEMBRANA da bomba de aceleração")],
    "carb_gicles": [("Carburador de corpo duplo - Brosol", r"CALIBRE principal")],
    "filtro_ar": [("Filtro de ar", r"FILTRO de ar$")],
    "coletor_admissao": [("Coletor de admissão", r"COLETOR da admissão")],
    "tubo_escape_diant": [("Sistema de escapamento", r"TUBO do escapamento do motor$")],
    "silenciador": [("Sistema de escapamento", r"SILENCIOSO central")],
    "tubo_escape_tras": [("Sistema de escapamento", r"TUBO de descarga tra\w+ c/abafador")],
    "cambio": [("Carcaça e mecanismo da transmissão mecânica de 4", r"TRANSMISSÃO mecânica")],
    "trem_secundario": [("Componentes da transmissão mecânica de 4", r"EIXO intermediário transmissão")],
    "eixo_principal": [("Componentes da transmissão mecânica de 4", r"ÁRVORE secundária$")],
    "eixo_piloto": [("Componentes da transmissão mecânica de 4", r"ÁRVORE primária da transmissão")],
    "engrenagem_2a": [("Componentes da transmissão mecânica de 4", r"ENGRENAGEM da 2ª velocidade")],
    "engrenagem_3a": [("Componentes da transmissão mecânica de 4", r"ENGRENAGEM da 3ª velocidade")],
    "engrenagem_re": [("Componentes da transmissão mecânica de 4", r"ENGRENAGEM da marcha-a- ?ré \(24")],
    "engrenagem_intermediaria_re": [("Componentes da transmissão mecânica de 4", r"ENGRENAGENS da marcha-a ré")],
    "sincronizador_12": [("Componentes da transmissão mecânica de 4", r"SINCRONIZADOR de velocidades da 1ª")],
    "sincronizador_34": [("Componentes da transmissão mecânica de 4", r"SINCRONIZADOR de velocidades da 3ª")],
    "cardan": [("Árvore de transmissão", r"ÁRVORE de transmissão (dianteira|traseira)")],
    "travessa_diant": [("Travessa da suspensão", r"TRAVESSA da suspensão$")],
    "barra_estab_diant": [("Barra estabilizadora dianteira", r"BARRA estabilizadora$")],
    "bandeja_sup_e": [("Braço controle da suspensão", r"BRAÇO de controle superior c/ eixo " + LADO)],
    "bandeja_inf_e": [("Braço controle da suspensão", r"BRAÇO de controle inferior c/ bucha " + LADO)],
    "amort_diant_e": [("Amortecedor e mola", r"AMORTECEDOR dianteiro$")],
    "mola_diant_e": [("Amortecedor e mola", r"MOLA da suspensão")],
    "amort_tras_e": [("Suspensão traseira", r"AMORTECEDOR traseiro$")],
    "mola_tras_e": [("Suspensão traseira", r"MOLA - traseira")],
    "braco_ctrl_inf_e": [("Suspensão traseira", r"BRAÇO inferior da suspensão traseira " + LADO)],
    "braco_ctrl_sup_e": [("Suspensão traseira", r"BRAÇO superior da suspensão traseira")],
    "barra_lateral": [("Suspensão traseira", r"BARRA estabilizadora do eixo traseiro")],
    "volante": [("Volante e coluna", r"VOLANTE da direção")],
    "coluna_direcao": [("Volante e coluna", r"COLUNA da direção fixa")],
    "caixa_direcao": [("Caixa da direção hidraúlica", r"CAIXA da direção hidraúlica completa")],
    "braco_pitman": [("Barra - braço", r"BRAÇO pitman")],
    "braco_intermediario": [("Barra - braço", r"BRAÇO intermediário s/ bucha")],
    "barra_central": [("Barra - braço", r"BARRA central da direção")],
    "tirante_ext_e": [("Barra - braço", r"BARRA externa da direção")],
    "pedal_freio": [("Pedal e cilindro mestre", r"PEDAL do freio")],
    "disco_diant_e": [("Freio à disco dianteiro", r"DISCO do freio integrado")],
    "pinca_e": [("Freio à disco dianteiro", r"PINÇA do freio completa (VARGA )?" + LADO)],
    "sangrador_e": [("Freio à disco dianteiro", r"VÁLVULA de sangria da pinça")],
    "flexivel_diant_e": [("Linha do freio", r"MANGUEIRA do freio dianteiro$")],
    "espelho_freio_e": [("Freio traseiro à tambor - Varga", r"PRATO do freio traseiro " + LADO)],
    "cilindro_roda_tras_e": [("Freio traseiro à tambor - Varga", r"CILINDRO do freio da roda .* " + LADO + "$")],
    "regulador_freio_e": [("Freio traseiro à tambor - Varga", r"PIVÔ de regulagem da sapata completo " + LADO)],
    "sapata_prim_e": [("Freio traseiro à tambor - Varga", r"SAPATA .*primária.* " + LADO + "$")],
    "sapata_sec_e": [("Freio traseiro à tambor - Varga", r"SAPATA .*secundária " + LADO + "$")],
    "mola_retorno_sup_e": [("Freio traseiro à tambor - Varga", r"MOLA traseira de retorno da sapata do freio " + LADO)],
    "mola_retorno_inf_e": [("Freio traseiro à tambor - Varga", r"MOLA de retrocesso inferior")],
    "coifa_cil_frente_e": [("Freio traseiro à tambor - Varga", r"COIFA de proteção do cilin")],
    "coifa_cil_tras_e": [("Freio traseiro à tambor - Varga", r"COIFA de proteção do cilin")],
    "cabo_freio_estac": [("Freio de estacionamento com alavanca no assoalho", r"CABO do freio traseiro completo")],
    "painel_instrumentos": [("Painel de instrumentos", r"CONJUNTO dos instrumentos")],
    "motor_limpador": [("Motor do limpador", r"MOTOR do limpador do pára-brisa")],
    "bateria": [("Bateria", r"BATERIA ")],
    "cabo_terra": [("Bateria", r"CABO negativo da bateria")],
    "farol_e": [("Farol e lanterna", r"FAROL conj\. " + LADO)],
    "farolete_e": [("Farol e lanterna", r"LANTERNA dianteira " + LADO)],
    "lanterna_tras_e": [("Lanterna traseira", r"LANTERNA traseira " + LADO + "$")],
    "luz_teto": [("Iluminação interna", r"LANTERNA de iluminação interna do teto")],
    "interruptor_porta_e": [("Alarme, buzina", r"INTERRUPTOR das portas diant\. " + LADO)],
    "caixa_fusiveis": [("Fusíveis", r"CAIXA de fusível")],
    "rele_buzina": [("Fusíveis", r"RELÊ da buzina")],
    "pisca": [("Fusíveis", r"AUTOMÁTICO indicador da direção")],
    "chave_seta": [("Fusíveis", r"CHAVE interruptora da coluna da direção")],
    "interruptor_luzes": [("Fusíveis", r"INTERRUPTOR das luzes lanterna e farol")],
    "interruptor_re": [("Fusíveis", r"INTERRUPTOR da luz da ré")],
    "comutador_farol": [("Fusíveis", r"COMUTADOR da luz alta e baixa")],
    "cabo_fusivel": [("Fusíveis", r"CABO fusível")],
    "chave_ignicao": [("Fusíveis", r"CILINDRO \(c/chaves\) de ignição")],
}


def numeros(itens, regras, lado):
    achados = []
    for secao, desc in regras:
        for i in itens:
            if i["pn"] and i["secao"].startswith(secao) and re.match(desc.replace(LADO, lado), i["descricao"]):
                achados.append(i["pn"])
    return list(dict.fromkeys(achados))


# ids que o gerador deixa de ligar e que o gerar_tudo aceita sumir (nenhum: ele só troca o número, nunca tira a peça)
REMOCOES_ESPERADAS = ()


def main():
    cfg = carregar_config(RAIZ / "data")
    cat = json.loads((RAIZ / "data" / "catalogo_gm.json").read_text(encoding="utf-8"))
    itens = [i for i in cat["itens"] if situacao(i, cfg) == "aplica"]
    d = _dados.ler_parts()
    por_id = _dados.todas(d)
    vazias, total = [], 0
    for pid, regras in LIGACOES.items():
        peca = por_id.get(pid)
        e = numeros(itens, regras, "LE")
        dd = numeros(itens, regras, "LD")
        if peca is None or not e:
            vazias.append(pid)  # fica com o número que já tem (aditivo): só a seção/descrição certa troca um número
            continue
        # o número vai no lugar em que já está; a peça sem número recebe-o logo depois do id
        novos = {"pn_gm": e}
        if dd != e:
            novos["pn_gm_d"] = dd
        else:
            peca.pop("pn_gm_d", None)
        if "pn_gm" in peca:
            peca["pn_gm"] = e
            if "pn_gm_d" in novos:
                if "pn_gm_d" in peca:
                    peca["pn_gm_d"] = dd
                else:
                    ordem = list(peca)
                    resto = {k: peca.pop(k) for k in ordem[ordem.index("pn_gm") + 1:]}
                    peca["pn_gm_d"] = dd
                    peca.update(resto)
        else:
            ordem = list(peca)
            resto = {k: peca.pop(k) for k in ordem[1:]}
            peca.update(novos)
            peca.update(resto)
        total += 1
    mudou = _dados.gravar_parts(d)
    print(f"{total} pecas ligadas" + ("" if mudou else " (parts.json sem mudança)"))
    if vazias:
        # o numero depende do numero do motor do carro (situacao "verificar")
        print(f"sem numero seguro (ficam como estao): {vazias}")
    _dados.relatar_removidos(REMOCOES_ESPERADAS)


if __name__ == "__main__":
    main()
