"""Lote 14 (dados): circuitos elétricos A-M do manual + fig. 363 (distribuidor) no catálogo.

Uso:  python tools/eletrica.py
Grava data/circuitos.json e acrescenta a fig. 363 em data/catalogo_pecas.json (idempotente).
Fonte: Manual da Mecânica, linha Chevrolet, pp. 515-521 (circuitos A-M, fusíveis e fig. 363).
Os códigos de fio (SN, UO, VC...) são os do manual. Edição antiga: o 89 pode diferir (marcado).
"""
import json
import pathlib
import re
import unicodedata

R = pathlib.Path(__file__).resolve().parents[1]
CAT = R / "data" / "catalogo_pecas.json"
OUT = R / "data" / "circuitos.json"

# Caixa de fusíveis: 9 posições rotuladas no desenho dos circuitos E-J (de cima para baixo).
# Amperagens da lista "Especificações dos fusíveis" (p. 515-516); onde o manual dá dois valores, os dois ficam.
FUSIVEIS = [
    {"pos": 1, "rotulo": "BUZINA", "amperes": "15 A (buzina dupla) / 10 A (buzina simples)"},
    {"pos": 2, "rotulo": "PARE - P. MALAS", "amperes": "5 A", "protege": "lanterna de freio e lanterna da mala"},
    {"pos": 3, "rotulo": "TETO - REL. - LIMP.", "amperes": "15 A", "protege": "luz do teto, relógio e limpador"},
    {"pos": 4, "rotulo": "IND. DIR. - RÉ", "amperes": "15 A (o manual também lista setas em 5 A)", "protege": "setas e farol de ré"},
    {"pos": 5, "rotulo": "ACENDEDOR", "amperes": "25 A (com desembaçador) / 10 A", "protege": "acendedor de cigarros (e desembaçador, se houver)"},
    {"pos": 6, "rotulo": "LUZ BAIXA", "amperes": "15 A"},
    {"pos": 7, "rotulo": "LUZ ALTA", "amperes": "15 A"},
    {"pos": 8, "rotulo": "L. TRAS. - COFRE", "amperes": "5 A", "protege": "lanterna traseira e luz do cofre do motor"},
    {"pos": 9, "rotulo": "PAINEL - FAROLETE", "amperes": "5 A", "protege": "luzes do painel e faroletes"},
]

# Componentes elétricos. "peca" = id no parts.json (existente ou a criar no lote 14).
C = {
    "bateria": "Bateria", "alternador": "Alternador", "regulador": "Regulador de voltagem",
    "motor_partida": "Motor de arranque (solenoide)", "cabo_fusivel": "Cabo-fusível",
    "chave_ignicao": "Chave de ignição", "caixa_fusiveis": "Caixa de fusíveis",
    "painel_instrumentos": "Painel de instrumentos (circuito impresso)",
    "bobina": "Bobina de ignição", "distribuidor": "Distribuidor", "cabos_vela": "Cabos de vela",
    "velas": "Velas de ignição",
    "interruptor_pressao_oleo": "Interruptor de pressão do óleo",
    "bulbo_temperatura": "Medidor (bulbo) de temperatura", "boia_combustivel": "Medidor de gasolina (boia no tanque)",
    "interruptor_luzes": "Interruptor de luzes", "comutador_farol": "Comutador de luz alta e baixa",
    "interruptor_limpador": "Interruptor do farol de neblina e do limpador", "motor_limpador": "Motor do limpador de para-brisa",
    "farol_e": "Farol E (alta e baixa)", "farolete_e": "Farolete/lanterna dianteira E",
    "lanterna_tras_e": "Lanterna traseira E", "luz_placa": "Luz da placa (licença)", "luz_teto": "Luz do teto",
    "interruptor_porta_e": "Interruptor de porta E", "pisca": "Automático do indicador de direção (pisca)",
    "chave_seta": "Chave do indicador de direção", "interruptor_luz_freio": "Interruptor da luz de freio",
    "interruptor_re": "Interruptor (indicador) da marcha à ré", "farol_re_e": "Farol de marcha à ré E",
    "rele_buzina": "Relé da buzina", "botao_buzina": "Botão da buzina", "buzina_e": "Buzina E",
    "acendedor": "Acendedor de cigarros", "luz_cofre": "Luz do cofre do motor", "luz_porta_malas": "Luz do porta-malas",
    "terra": "Massa (terra)",
}

def caminho(*passos):
    """passos alternam componente e fio: ('bateria', 'SN', 'chave_ignicao', ...)."""
    out = []
    for i in range(0, len(passos) - 1, 2):
        out.append({"de": passos[i], "fio": passos[i + 1], "para": passos[i + 2]})
    return out

CIRCUITOS = [
    {"id": "A", "nome": "Indicador da pressão de óleo", "pag": 516,
     "trechos": [caminho("bateria", "SN", "chave_ignicao", "UO", "painel_instrumentos", "VC", "interruptor_pressao_oleo", "bloco", "terra")],
     "funcionamento": "Com a ignição ligada e sem pressão, o interruptor fecha à massa e acende a luz ÓLEO; com o motor funcionando, a pressão abre o interruptor e a luz apaga."},
    {"id": "C", "nome": "Indicador de gasolina", "pag": 516,
     "trechos": [caminho("chave_ignicao", "UO", "painel_instrumentos", "VH", "boia_combustivel", "carcaça", "terra")],
     "funcionamento": "A boia varia a resistência do sensor no tanque e o marcador GAS no painel mostra o nível."},
    {"id": "D", "nome": "Medidor de temperatura", "pag": 516,
     "trechos": [caminho("chave_ignicao", "UO", "painel_instrumentos", "VM", "bulbo_temperatura", "cabeçote", "terra")],
     "funcionamento": "O bulbo no cabeçote muda a resistência com a temperatura da água; o medidor TEMP do painel acompanha."},
    {"id": "E", "nome": "Lâmpadas do painel e limpador de para-brisa", "pag": 517, "fusiveis": [3, 9],
     "trechos": [caminho("bateria", "SN", "caixa_fusiveis", "VJ", "interruptor_limpador", "VI/VB/VC", "motor_limpador"),
                 caminho("interruptor_luzes", "VM", "caixa_fusiveis", "VP", "painel_instrumentos")],
     "funcionamento": "O fusível TETO-REL.-LIMP. alimenta o interruptor do limpador, que escolhe a velocidade pelos fios VI/VB/VC; as lâmpadas do painel acendem com o interruptor de luzes, pelo fusível PAINEL-FAROLETE."},
    {"id": "F", "nome": "Faróis e lanternas (faroletes)", "pag": 517, "fusiveis": [6, 7, 9],
     "trechos": [caminho("bateria", "SN", "interruptor_luzes", "TB", "comutador_farol", "UH", "caixa_fusiveis", "UH", "farol_e", "VI", "terra"),
                 caminho("comutador_farol", "UL", "caixa_fusiveis", "UL", "farol_e"),
                 caminho("comutador_farol", "XL", "painel_instrumentos"),
                 caminho("interruptor_luzes", "VM", "caixa_fusiveis", "VP", "farolete_e", "XP", "terra")],
     "funcionamento": "O interruptor de luzes manda corrente ao comutador de pé, que escolhe alta (UH) ou baixa (UL), cada uma com seu fusível; a luz alta acende o indicador L.A. no painel. Os faroletes saem pelo fusível PAINEL-FAROLETE."},
    {"id": "G", "nome": "Lanternas, luz do teto e da placa", "pag": 518, "fusiveis": [3, 8],
     "trechos": [caminho("interruptor_luzes", "VM", "caixa_fusiveis", "VG", "lanterna_tras_e", "XG", "luz_placa"),
                 caminho("caixa_fusiveis", "VA", "luz_teto", "XD", "interruptor_porta_e", "VD", "terra")],
     "funcionamento": "As lanternas traseiras e a luz da placa acendem com o interruptor de luzes (fusível L. TRAS.-COFRE); a luz do teto acende quando uma porta abre e o interruptor da porta fecha à massa."},
    {"id": "H", "nome": "Lanterna de freio, setas e marcha à ré", "pag": 518, "fusiveis": [2, 4], "simplificado": True,
     "trechos": [caminho("bateria", "SN", "caixa_fusiveis", "VF", "interruptor_luz_freio", "VM", "lanterna_tras_e"),
                 caminho("chave_ignicao", "UO", "caixa_fusiveis", "VC", "pisca", "VB", "chave_seta", "VC/VD", "farolete_e"),
                 caminho("chave_seta", "VA", "lanterna_tras_e"),
                 caminho("caixa_fusiveis", "UO", "interruptor_re", "VL", "farol_re_e")],
     "funcionamento": "O pedal fecha o interruptor da luz de freio; as setas passam pelo automático (pisca) e pela chave do indicador, que escolhe o lado; o interruptor no câmbio acende os faróis de ré com a marcha engatada."},
    {"id": "I", "nome": "Buzinas", "pag": 519, "fusiveis": [1],
     "trechos": [caminho("bateria", "SN", "rele_buzina", "UG", "buzina_e"),
                 caminho("caixa_fusiveis", "UM", "rele_buzina", "HX", "botao_buzina", "volante", "terra")],
     "funcionamento": "O botão fecha à massa a bobina do relé (corrente pequena); o relé então liga as buzinas direto à bateria (corrente grande)."},
    {"id": "J", "nome": "Acendedor de cigarros, luz da mala e do cofre", "pag": 519, "fusiveis": [5, 8],
     "observacao": "O circuito B (p. 516) mostra o mesmo conjunto com a caixa de fusíveis em outro desenho.",
     "trechos": [caminho("bateria", "SN", "caixa_fusiveis", "VO", "acendedor", "VI", "terra"),
                 caminho("interruptor_luzes", "VM", "caixa_fusiveis", "VG", "luz_cofre"),
                 caminho("caixa_fusiveis", "VJ", "luz_porta_malas")],
     "funcionamento": "O acendedor tem fusível próprio; as luzes do cofre e do porta-malas têm interruptores de mercúrio que fecham quando o capô ou a tampa abrem."},
    {"id": "L", "nome": "Ignição e motor de arranque", "pag": 519,
     "trechos": [caminho("bateria", "RI", "motor_partida", "SN", "cabo_fusivel", "SN", "chave_ignicao", "TP", "motor_partida"),
                 caminho("chave_ignicao", "XA", "bobina", "primário", "distribuidor"),
                 caminho("motor_partida", "XJ", "bobina"),
                 caminho("bobina", "alta tensão", "distribuidor", "cabos 1-5-3-6-2-4", "velas"),
                 caminho("bateria", "RI", "terra")],
     "funcionamento": "Na partida, a chave (TP) aciona o solenoide e o motor de arranque; a bobina recebe 12 V também pelo solenoide (XJ) durante a partida. Com o motor girando, o platinado abre e fecha o primário da bobina, que gera a alta tensão; o rotor do distribuidor a distribui às velas na ordem 1-5-3-6-2-4.",
     "edicao_antiga": "O 89 pode usar ignição eletrônica no lugar do platinado; conferir."},
    {"id": "M", "nome": "Sistema de carga", "pag": 520,
     "trechos": [caminho("alternador", "SN", "bateria"),
                 caminho("alternador", "VC/VD", "regulador", "XG", "painel_instrumentos", "UO/ZG", "chave_ignicao"),
                 caminho("alternador", "TI", "terra"), caminho("bateria", "RI", "terra")],
     "funcionamento": "O alternador carrega a bateria pelo fio SN; o regulador controla a corrente de campo (VC/VD) para manter ~14 V; a luz BAT do painel acende quando o alternador não está carregando."},
]

FIG363 = ["Tampa do distribuidor", "Ruptor (cachimbo)", "Fixação do prato fixo do platinado",
          "Parafuso do cabo do condensador", "Condensador", "Suporte do condensador", "Prato móvel do platinado",
          "Fixação da chapa", "Escora e coberta de pesos", "Árvore do distribuidor (ressalto)", "Molas dos pesos",
          "Reguladores do avanço centrífugo", "Fixação do avanço a vácuo", "Avanço a vácuo", "Sede do distribuidor",
          "Fixação da engrenagem", "Fixação da tampa", "Prato fixo do platinado", "Mola",
          "Pavio (mecha de lubrificação)", "Terminal do primário", "Cabo do primário", "Árvore do distribuidor",
          "Fixação do conjunto", "Elemento de retenção", "Grampo", "Engrenagem do distribuidor", "Arruela", "Mancal"]
FX = ("Parafuso", "Porca", "Arruela", "Fixação", "Grampo", "Elemento de retenção", "Mola")


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def main():
    usados = {p for c in CIRCUITOS for t in c["trechos"] for s in t for p in (s["de"], s["para"])}
    comps = {k: {"nome": v} for k, v in C.items() if k in usados}
    extras = sorted(usados - set(C))  # pontos de massa: bloco, carcaça, cabeçote, volante
    doc = {"fonte": "Manual da Mecânica, linha Chevrolet, pp. 515-521 (circuitos A-M e fusíveis)",
           "aviso": "Edição antiga do manual; o Opala 1989 pode diferir em detalhes (ex.: ignição). Fios com o código do manual.",
           "fusiveis": FUSIVEIS, "componentes": comps, "pontos_de_massa": extras, "circuitos": CIRCUITOS}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

    cat = json.loads(CAT.read_text(encoding="utf-8-sig"))
    figs = [f for f in cat["figuras"] if f["fig"] != "363"]
    figs.append({"fig": "363", "titulo": "Distribuidor", "sistema": "eletrica", "pdf_pag": 37, "revisado": True,
                 "itens_faltando": [],
                 "itens": [{"item": i, "nome": n, "id": f"f363_{i:02d}_{slug(n)[:30]}",
                            "classe": "fixador_vedacao" if n.startswith(FX) else "peca",
                            "revisar": False, "origem": "leitura_manual"} for i, n in enumerate(FIG363, 1)]})
    figs.sort(key=lambda f: (int(f["fig"][:3]), f["fig"]))
    cat["figuras"] = figs
    CAT.write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ok: {len(CIRCUITOS)} circuitos, {len(comps)} componentes, {len(FUSIVEIS)} fusíveis; fig. 363 com {len(FIG363)} itens; figuras no catálogo: {len(figs)}")


if __name__ == "__main__":
    main()
