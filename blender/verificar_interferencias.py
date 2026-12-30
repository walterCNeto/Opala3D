"""Verifica interferências entre as peças (opala.glb e opala_detalhe.glb) e a carroceria.

Uso:  blender -b -t 2 -P blender/verificar_interferencias.py          (Blender 5.x)
      blender -b -t 2 -P blender/verificar_interferencias.py -- --corpo=lataria

Sem --corpo, confere a lataria própria (lataria.glb) e, se o arquivo existir, a carroceria
escaneada (carroceria.glb), uma de cada vez.

Para cada peça de data/parts.json:
  (a) carroceria: folga vertical dos vértices até a chapa de cima (capô/carroceria), medida por
      raycast, e cruzamento de malhas com a carroceria;
  (b) sobreposição de bounding boxes acima de 5 mm com peças de outros sistemas, classificada em
      acoplada (de propósito, ver ACOPLADAS), so_caixa (as malhas não se tocam) ou conflito;
  (c) vão: peça fora do volume previsto (vão do motor, túnel, parte de baixo do assoalho);
  (d) aberturas (só a lataria própria): capô, tampa e portas girando até abertos não tocam peça;
  (e) movimento (só a lataria própria): com o volante e os cursos nos extremos e no meio (poses de
      src/chassi.ts, escritas por tools/poses_chassi.mjs), nenhuma peça que se mexe passa a cruzar a
      lataria ou outra peça que não tocava parada, fora as juntas listadas em ARTICULADAS.
Saída: blender/_check/interferencias_<corpo>.csv. Termina com código 1 se sobrar algum problema.

Tudo no referencial do app: mm, x frente, y cima, z direita.
"""
import csv
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_pecas import PARTS, RAIZ, CHAPA_E, CHAPA_X, CHAPA_Y, TRAVESSA_PERFIL, TUNEL_MEIA, TUNEL_TOPO, TUNEL_X  # noqa: E402

MODELOS = RAIZ / "public" / "models"
SAIDA = RAIZ / "blender" / "_check"
CORPOS = ("lataria", "carroceria", "paineis")
# "paineis": a lataria própria dividida em painéis do catálogo (lote 17); cada painel é um node de lataria_paineis.glb
ARQUIVO_DO_CORPO = {"lataria": "lataria.glb", "carroceria": "carroceria.glb", "paineis": "lataria_paineis.glb"}
PECAS_GLB = ("opala.glb", "opala_detalhe.glb")
ABERTURAS = json.loads((RAIZ / "data" / "aberturas.json").read_text(encoding="utf-8-sig"))
PASSOS_ABERTURA = 8
POSES = RAIZ / "blender" / "_check" / "poses_chassi.json"
SOBREPOSICAO_MIN = 5.0
FOLGA_CAPO = 30.0

AUXILIARES = json.loads((RAIZ / "data" / "auxiliares.json").read_text(encoding="utf-8"))

# conjunto do motor: precisa ficar FOLGA_CAPO abaixo do capô; os demais só não podem tocar
MOTOR = {"bloco", "cabecote", "tampa_valvulas", "carter", "virabrequim", "volante_motor", "coletor_admissao",
         "coletor_escape", "carburador", "filtro_ar", "distribuidor", "bomba_combustivel", "alternador",
         "motor_partida", "bomba_agua", "ventilador", "filtro_oleo", "bobina", "polia_virabrequim", "correia",
         "arvore_comando", "engrenagem_comando", "engrenagem_virabrequim", "valvulas_adm", "valvulas_esc",
         "molas_valvulas", "balancins", "tuchos", "varetas", "velas", "cabos_vela", "mangueiras", "cabo_terra",
         *(i for c in AUXILIARES["conjuntos"].values() for i in c["deslocamento"]),
         *(f"{p}_{i}" for p in ("pistao", "biela") for i in range(1, 7))}


# limite do cárter: 20 mm abaixo do fundo das pontas da travessa (não do rebaixo central)
CARTER_Y_MIN = TRAVESSA_PERFIL[-1][2] - 20.0


# (regex da peça A, regex da peça B, motivo): contato ou encaixe de propósito entre sistemas diferentes
_L = r"(_[ed])?$"
ACOPLADAS = [
    # motor por dentro (lote 23): contatos de montagem, par a par
    (r"^bomba_oleo$", r"^(bloco|pescador_oleo|galerias_oleo)$", "bomba de óleo parafusada no bloco, com o pescador e a galeria de saída"),
    (r"^conexao_filtro_oleo$", r"^(bloco|filtro_oleo|galerias_oleo)$", "base do filtro no bloco"),
    (r"^tubo_vareta_oleo$", r"^(bloco|carter|vareta_oleo)$", "tubo da vareta encaixado no bloco, com a vareta dentro"),
    (r"^vareta_oleo$", r"^(bloco|carter)$", "vareta mergulhada no cárter"),
    (r"^pescador_oleo$", r"^carter$", "pescador mergulhado no cárter"),
    (r"^galerias_oleo$", r"^(bloco|cabecote|arvore_comando|filtro_oleo|carter|junta_carter)$", "canais de óleo por dentro do motor"),
    (r"^junta_cabecote$", r"^(bloco|cabecote)$", "junta apertada entre o bloco e o cabeçote"),
    (r"^junta_tampa_valvulas$", r"^(cabecote|tampa_valvulas)$", "junta sob a tampa de válvulas"),
    (r"^junta_carter$", r"^(bloco|carter)$", "junta apertada entre o bloco e o cárter"),
    (r"^junta_coletores$", r"^(cabecote|coletor_admissao|coletor_escape)$", "junta entre o cabeçote e os coletores"),
    (r"^retentor_dianteiro$", r"^(polia_virabrequim|virabrequim|bloco)$", "retentor abraçando o cubo do virabrequim"),
    (r"^retentor_traseiro$", r"^(virabrequim|bloco|carter)$", "retentor abraçando o virabrequim"),
    (r"^guias_valvulas$", r"^(cabecote|valvulas_adm|valvulas_esc)$", "guia prensada no cabeçote, com a haste dentro"),
    (r"^(pratos_mola_valvula|travas_valvula)$", r"^(molas_valvulas|valvulas_adm|valvulas_esc|tampa_valvulas|pratos_mola_valvula)$", "prato e trava no topo da válvula e da mola"),
    (r"^(prisioneiros_balancim|porcas_balancim)$", r"^(cabecote|tampa_valvulas|balancins|porcas_balancim|prisioneiros_balancim)$", "prisioneiro, esfera e porca do balancim sob a tampa"),
    (r"^valvula_pcv$", r"^(mangueira_pcv|tampa_valvulas)$", "válvula encaixada na tampa, com a mangueira"),
    (r"^mangueira_pcv$", r"^coletor_admissao$", "mangueira no niple do coletor"),
    (r"^coletor_escape$", r"^tubo_escape_diant$", "flange do escapamento no coletor"),
    (r"^suportes_escape$", r"^longarina_[ed]$", "chapas dos suportes parafusadas na longarina"),
    (r"^barra_estab_diant$", r"^longarina_[ed]$", "suportes da barra estabilizadora parafusados nas longarinas"),
    (r"^braco_intermediario$", r"^longarina_d$", "suporte do braço intermediário parafusado na longarina"),
    (r"^bloco$", r"^travessa_diant$", "coxins do motor assentados na travessa"),
    (r"^coletor_(admissao|escape)$", r"^(cabecote|carburador)$",
     "coletores aparafusados no cabeçote; carburador na base da admissão"),
    (r"^(volante_motor|bloco|virabrequim)$", r"^embreagem$", "embreagem montada no volante do motor"),
    (r"^(volante_motor|motor_partida|bloco)$", r"^cambio$", "caixa seca: câmbio aparafusado no motor"),
    (r"^motor_partida$", r"^embreagem$", "pinhão de partida na cremalheira"),
    (r"^(volante_motor|bloco|virabrequim|motor_partida)$", r"^(disco_pressao|disco_embreagem|diafragma_embreagem)$",
     "disco de fricção e conjunto da embreagem no volante do motor"),
    (r"^cardan$", r"^(pinhao_diferencial|rolamento_pinhao)$", "flange do pinhão dentro do garfo do cardã"),
    (r"^(volante_motor|bloco)$", r"^(rolamento_encosto|eixo_piloto|garfo_embreagem)$",
     "ponta do eixo piloto no mancal do virabrequim; rolamento e garfo na caixa do volante"),
    (r"^cardan$", r"^(diferencial|carcaca_eixo)$", "flange do cardã no pinhão do diferencial"),
    (r"^alavanca_cambio$", r"^assoalho$", "alavanca sai pelo furo do túnel"),
    (r"^travessa_diant$", r"^(bandeja_inf|bandeja_sup|mola_diant|amort_diant|limitador)" + _L,
     "suspensão dianteira apoiada na travessa"),
    (r"^travessa_diant$", r"^(caixa_direcao|braco_intermediario|barra_estab_diant)" + _L,
     "direção e barra estabilizadora fixadas na travessa"),
    (r"^(ponta_eixo|pivo_inf|pivo_sup|bandeja_inf|bandeja_sup)" + _L, r"^(disco_diant|pinca|roda_diant)" + _L,
     "conjunto da roda dianteira"),
    (r"^ponta_eixo" + _L, r"^braco_curvo" + _L, "braço de direção preso à ponta de eixo"),
    (r"^(disco_diant|pinca)" + _L, r"^roda_diant" + _L, "freio dentro da roda"),
    (r"^(tambor_tras|cilindro_roda_tras)" + _L, r"^(roda_tras|semi_arvore|carcaca_eixo)" + _L,
     "freio traseiro na ponta do eixo, dentro da roda"),
    (r"^semi_arvore" + _L, r"^roda_tras" + _L, "roda parafusada na semiárvore"),
    (r"^(ponta_eixo|pivo_inf|pivo_sup|bandeja_inf|bandeja_sup)" + _L, r"^(suporte_pinca|pastilha_int|pastilha_ext|pistao_pinca|pinos_guia)" + _L,
     "suporte da pinça aparafusado na ponta de eixo"),
    (r"^(espelho_freio|regulador_freio|sapata_prim|sapata_sec)" + _L, r"^(semi_arvore|carcaca_eixo)" + _L,
     "espelho aparafusado na ponta do eixo traseiro"),
    (r"^barra_estab_diant$", r"^bandeja_inf" + _L, "bieletas da barra estabilizadora na bandeja"),
    (r"^(carcaca_eixo|diferencial|semi_arvore_[ed]|pinhao_diferencial|rolamento_pinhao)$",
     r"^(braco_ctrl_inf|braco_ctrl_sup|barra_lateral|mola_tras|amort_tras)" + _L, "braços e molas fixados no eixo"),
]


# parte elétrica: o que se prende ou atravessa a chapa de propósito
NA_CHAPA = (r"^(chicote_[A-N]|(farol|farolete|lanterna_tras|farol_re|buzina|interruptor_porta)_[ed]|luz_(placa|teto|porta_malas)"
            r"|painel_instrumentos|interruptor_(luzes|limpador)|acendedor)$")
ACOPLADAS += [
    (r"^interruptor_pressao_oleo$", r"^bloco$", "roscado no bloco"),
    (r"^bulbo_temperatura$", r"^cabecote$", "roscado no cabeçote"),
    (r"^boia_combustivel$", r"^tanque$", "medidor no flange do tanque"),
    (r"^interruptor_re$", r"^cambio$", "roscado na caixa de câmbio"),
    (r"^cabo_fusivel$", r"^motor_partida$", "no borne do solenoide"),
    (r"^(chave_ignicao|chave_seta|botao_buzina)$", r"^(coluna_direcao|volante)$", "montado na coluna e no volante"),
    (r"^chicote_[A-N]$", r"^(longarina_[ed]|assoalho|assoalho_tras|travessa_diant)$", "presilhas e passa-fios na estrutura"),
]


# vidro elétrico (T18): os plugues do chicote N encaixam nos componentes
ACOPLADAS += [
    (r"^(chicote_N|conector_N_[12])$", r"^(disjuntor_vidro|rele_vidro_eletrico|interruptor_vidro_(diant|tras)_[ed])$",
     "plugue no terminal do componente"),
]


# mecânica do lote 20: o que se encosta ou se prende de propósito
_BORRACHA_SUSP = r"^(isolador_(sup|inf)_mola|batente_mola|bucha_(sup|inf)_amort|bucha_braco_(inf|sup)_(dian|tras)|coxim_[a-z_]+)" + _L
_SUSP_TRAS = (r"^(mola_tras|amort_tras|braco_ctrl_(inf|sup)|barra_lateral|carcaca_eixo|diferencial|semi_arvore|tambor_tras|roda_tras|"
              r"longarina|assoalho|assoalho_tras|caixa_roda_tras|monobloco)" + _L)
ACOPLADAS += [
    (_BORRACHA_SUSP, _SUSP_TRAS, "borracha assentada na mola, no olhal do braço ou do amortecedor e na chapa"),
    (r"^bucha_barra_lateral_(eixo|chassi)$", _SUSP_TRAS, "bucha no olhal da barra lateral, presa ao eixo e à carroceria"),
    (_BORRACHA_SUSP, r"^bucha_", "buchas vizinhas"),
    (r"^junta_flange_escape$", r"^(coletor_escape|tubo_escape_diant)$", "junta comprimida entre o coletor e o flange"),
    (r"^(suspensor_silenciador|cinta_silenciador|bracadeira_u_escape)$", r"^(silenciador|tubo_escape_diant|tubo_escape_tras|suportes_escape|assoalho|assoalho_tras|longarina_[ed]|tunel_assoalho|monobloco|cinta_silenciador|suspensor_silenciador)$",
     "suspensor, cinta e braçadeira prendem o silencioso e o tubo ao assoalho"),
    (r"^(unidade_medidor_combustivel|boia_combustivel|gargalo_combustivel|tampa_combustivel|placa_traseira_basculante)$", r"^(tanque|assoalho_tras|gargalo_combustivel|tampa_combustivel|placa_traseira_basculante|unidade_medidor_combustivel|boia_combustivel|monobloco|painel_traseiro|para_choque_tras|[a-z_]*(paralama|lateral)[a-z_]*_tras[a-z_]*|[a-z_]*quarto[a-z_]*|chicote_[A-N])$",
     "medidor e gargalo atravessam o tanque (o medidor sai por um furo de acesso do assoalho); o gargalo e a tampa passam pelo furo do painel traseiro e do para-choque, atrás da placa basculante, cujas dobradiças se prendem ao para-choque"),
    (r"^(camara_termostato|valvula_termostatica|corpo_camara_termostato)$", r"^(cabecote|camara_termostato|valvula_termostatica|corpo_camara_termostato|mangueiras|bloco)$",
     "câmara aparafusada no cabeçote; válvula entre a câmara e o corpo"),
    (r"^(defletor_radiador|suporte_radiador_[ed]|tampa_radiador)$", r"^(radiador|ventilador|travessa_diant|suporte_radiador_[ed]|painel_frontal|mangueiras|[a-z_]*painel_dianteiro[a-z_]*)$",
     "defletor, coxim e tampa presos ao radiador; o defletor tem recortes para as mangueiras chegarem aos bocais"),
    (r"^(compressor_ar|polia_compressor_ar|embreagem_compressor_ar|suporte_compressor_ar|correia_compressor_ar)$",
     r"^(compressor_ar|polia_compressor_ar|embreagem_compressor_ar|suporte_compressor_ar|correia_compressor_ar|correia_bomba_direcao|polia_virabrequim|correia|bloco)$",
     "polia no mancal do compressor, prato junto à polia, suporte no bloco, correia nos canais"),
    (r"^(condensador|suporte_condensador_[ed]|defletor_condensador_[ed])$", r"^(condensador|suporte_condensador_[ed]|defletor_condensador_[ed]|radiador|travessa_diant|painel_frontal)$",
     "condensador preso aos suportes e encostado ao radiador"),
    (r"^(evaporador|caixa_evaporador_(entrada|saida)|motor_ventilador_evaporador|tubo_expansao)$", r"^(evaporador|caixa_evaporador_(entrada|saida)|motor_ventilador_evaporador|tubo_expansao|painel_corta_fogo|aquecedor)$",
     "caixa do evaporador montada no painel corta-fogo, com o ventilador e o tubo de expansão"),
    (r"^(isolador_|bucha_|batente_|condensador|suporte_condensador_|defletor_condensador_|evaporador|caixa_evaporador_|motor_ventilador_evaporador|tubo_expansao|"
     r"unidade_medidor_combustivel|boia_combustivel|gargalo_combustivel|tampa_combustivel|filtro_secador|filtro_combustivel)", r"^chicote_[A-N]$",
     "o chicote corre junto: a caixa dele é a do carro inteiro e cruza o que se afasta na vista explodida"),
    (r"^(bomba_direcao_hidraulica|polia_bomba_direcao|suporte_bomba_direcao|reservatorio_direcao|correia_bomba_direcao)$",
     r"^(bomba_direcao_hidraulica|polia_bomba_direcao|suporte_bomba_direcao|reservatorio_direcao|correia_bomba_direcao|correia_compressor_ar|polia_virabrequim|correia|bloco)$",
     "bomba no suporte, reservatório sobre a bomba, polia no eixo, correia nos canais"),
]


# elétrica do lote 21: o que se encaixa, se prende ou atravessa a chapa de propósito
_FIOS = r"^(chicote_[A-N]|conector_[A-N]_[12]|passa_fio_[a-z_]+_[A-N])$"
ACOPLADAS += [
    (r"^marca_fusivel_[1-9]$", r"^(caixa_fusiveis|tampa_caixa_fusiveis)$", "amperagem e filete em relevo sobre a lâmina do fusível, na caixa"),
    (r"^suporte_reles$", r"^(rele_ar_condicionado|rele_farol_neblina|caixa_fusiveis)$", "relés encaixados nos soquetes da placa, parafusada sob a caixa"),
    (r"^tampa_caixa_fusiveis$", r"^caixa_fusiveis$", "tampa articulada na borda da caixa"),
    (r"^atuador_luz_freio$", r"^interruptor_luz_freio$", "o pino corre dentro do interruptor"),
    (r"^atuador_re$", r"^(interruptor_re|cambio)$", "o pino corre dentro do interruptor, roscado na caixa de câmbio"),
    (r"^pino_interruptor_porta_[ed]$", r"^(interruptor_porta_[ed]|estrutura_abertura_portas_[ed]|porta_(diant|tras)_estrutura_[ed])$",
     "o pino corre dentro do interruptor, na coluna da porta"),
    (_FIOS, r"^(chicote_[A-N]|conector_[A-N]_[12]|passa_fio_[a-z_]+_[A-N]|bateria|cabo_bateria|cabo_fusivel|caixa_fusiveis|painel_instrumentos|chave_ignicao|bulbo_temperatura|"
            r"boia_combustivel|partida_solenoide|rele_buzina|(buzina|farolete|lanterna_tras|farol_re)_[ed]|painel_corta_fogo|painel_traseiro|assoalho_tras|tampa_valvulas|valvulas_esc)$",
     "plugue na ponta do tronco, passa-fio no furo da chapa: o chicote corre junto e termina nas peças que alimenta"),
    (r"^mancal_limpador_[ed]$", r"^(painel_superior_curvao|grade_ventilacao_curvao|braco_limpador_[ed]|liame_limpador_(motor|mancais)|palheta_limpador_[ed])$",
     "o eixo atravessa o painel do curvão; o braço em cima e as alavancas embaixo presos a ele"),
    (r"^braco_limpador_[ed]$", r"^palheta_limpador_[ed]$", "palheta presa ao braço"),
    (r"^(braco|palheta)_limpador_[ed]$", r"^(braco|palheta)_limpador_[ed]$", "os dois lados andam juntos: a pose de um é comparada com o outro parado"),
    (r"^mancal_limpador_[ed]$", r"^filtro_ar$", "só na vista explodida: o mancal, longe do centro do sistema, cruza o filtro em trânsito"),
    (r"^manivela_limpador$", r"^(motor_limpador|liame_limpador_motor)$", "manivela no eixo de saída do motor; o pino puxa a haste"),
    (r"^liame_limpador_(motor|mancais)$", r"^liame_limpador_(motor|mancais)$", "as duas hastes se articulam na alavanca do mancal do passageiro"),
    (r"^(esguicho_lavador_[ed]|mangueira_lavador)$", r"^(painel_superior_curvao|grade_ventilacao_curvao|esguicho_lavador_[ed]|mangueira_lavador|bomba_lavador)$",
     "o esguicho atravessa o painel do curvão e a mangueira sobe por baixo até ele"),
    (r"^(reservatorio_lavador|suporte_reservatorio_lavador|bomba_lavador)$", r"^(reservatorio_lavador|suporte_reservatorio_lavador|bomba_lavador|mangueira_lavador)$",
     "bomba na base do reservatório, cinta em volta dele, mangueira no bocal"),
    (r"^(bandeja_bateria|retentor_bateria)$", r"^(bateria|bandeja_bateria|retentor_bateria)$", "bateria assentada na bandeja e presa pelo retentor"),
]


ATRAVESSA_CORTA_FOGO = r"^(coluna_direcao|cabo_embreagem|pedal_freio|pedal_embreagem|haste_servo|cabo_acelerador|chicote_[A-N])$"


def acoplar_chicote():
    """Cada chicote encosta nas peças em que os fios dele terminam (e na massa ao lado delas)."""
    fios = json.loads((RAIZ / "data" / "chicote.json").read_text(encoding="utf-8"))["fios"]
    massa = {"interruptor_pressao_oleo": ("bloco",), "alternador": ("bloco",), "bulbo_temperatura": ("cabecote",),
             "boia_combustivel": ("tanque",), "interruptor_re": ("cambio",), "motor_partida": ("cabo_bateria",),
             "bateria": ("cabo_bateria", "cabo_terra"), "bobina": ("cabos_vela",), "distribuidor": ("cabos_vela",),
             "botao_buzina": ("coluna_direcao", "volante"), "chave_ignicao": ("coluna_direcao",),
             "chave_seta": ("coluna_direcao",)}
    pares = set()
    for f in fios:
        if "peca" in f:
            continue
        for comp in (f["de"], f["para"]):
            for outra in (comp, *massa.get(comp, ())):
                pares.add((f["circuito"], outra))
    for circuito, outra in sorted(pares):
        ACOPLADAS.append((f"^chicote_{circuito}$", f"^{outra}$", "terminal do fio"))

    # peças internas de um componente em que o chicote termina (lote 15c)
    for circuito, peca in (("M", "alt_carcaca_tras"), ("M", "alt_ponte")):
        ACOPLADAS.append((f"^chicote_{circuito}$", f"^{peca}$", "terminal do fio nos bornes do alternador"))


acoplar_chicote()


def motivo_acoplamento(a, b):
    for ra, rb, motivo in ACOPLADAS:
        if (re.search(ra, a) and re.search(rb, b)) or (re.search(ra, b) and re.search(rb, a)):
            return motivo
    return None


class Solido:
    def __init__(self, *objetos):
        """Um objeto de malha, ou os vários de uma peça com instâncias."""
        self.verts, tris = [], []
        for ob in objetos:
            me, m, n = ob.data, ob.matrix_world, len(self.verts)
            self.verts += [Vector((w.x, w.z, -w.y)) * 1000 for w in (m @ v.co for v in me.vertices)]
            me.calc_loop_triangles()
            tris += [[n + i for i in t.vertices] for t in me.loop_triangles]
        self.tris = tris
        self.refazer()

    def refazer(self):
        self.arvore = BVHTree.FromPolygons(self.verts, self.tris)
        self.mn = Vector([min(v[i] for v in self.verts) for i in range(3)])
        self.mx = Vector([max(v[i] for v in self.verts) for i in range(3)])

    def contem(self, p):
        """Paridade de interseções em três direções (malhas feitas de vários sólidos fechados)."""
        votos = 0
        for d in (Vector((1, 0.0131, 0.0071)), Vector((0.0093, 1, 0.0117)), Vector((0.0057, 0.0083, 1))):
            o, n = p.copy(), 0
            d = d.normalized()
            while n < 64:
                hit = self.arvore.ray_cast(o, d)
                if hit[0] is None:
                    break
                n += 1
                o = hit[0] + d * 0.01
            votos += n % 2
        return votos >= 2


def toca(a, b):
    if a.arvore.overlap(b.arvore):
        return True
    for x, y in ((a, b), (b, a)):  # uma peça inteira dentro da outra
        amostra = x.verts[:: max(1, len(x.verts) // 12)]
        if sum(y.contem(v) for v in amostra) > len(amostra) / 2:
            return True
    return False


def folga_capo(peca, corpo):
    """Menor distância vertical (mm) entre os vértices da peça e a chapa mais alta da carroceria
    naquela posição em planta; negativa = a peça aparece por cima da chapa."""
    menor, onde = None, None
    for v in peca.verts:
        hit = corpo.arvore.ray_cast(Vector((v.x, 3000.0, v.z)), Vector((0, -1, 0)))
        if hit[0] is None:
            continue
        f = hit[0].y - v.y
        if menor is None or f < menor:
            menor, onde = f, v
    return menor, onde


def margem(peca, x=None, y=None, z=None, so_x=None):
    """Quanto a peça (ou o trecho dela no intervalo so_x) sobra dentro dos limites; negativo = fora."""
    verts = [v for v in peca.verts if so_x is None or so_x[0] <= v.x <= so_x[1]]
    if not verts:
        return None
    sobra = []
    for i, lim in enumerate((x, y, z)):
        if lim is None:
            continue
        lo, hi = lim
        if lo is not None:
            sobra.append((min(v[i] for v in verts) - lo, "xyz"[i], +1))
        if hi is not None:
            sobra.append((hi - max(v[i] for v in verts), "xyz"[i], -1))
    return min(sobra)


def malhas_de(ob):
    """O objeto, se for malha, e todas as malhas abaixo dele (instâncias, aberturas, quantização)."""
    return [o for o in (ob, *ob.children_recursive) if o.type == "MESH"]


def girar_aberta(ob, abertura, fracao):
    """Sólido da abertura girada `fracao` do curso em torno da dobradiça (a origem do node)."""
    s = Solido(*malhas_de(ob))
    w = ob.matrix_world.translation
    pivo = Vector((w.x, w.z, -w.y)) * 1000
    giro = Matrix.Rotation(math.radians(abertura.get("graus_chao", abertura["graus"]) * fracao), 3, abertura["eixo"].upper())
    s.verts = [pivo + giro @ (v - pivo) for v in s.verts]
    s.refazer()
    return s


def unir(solidos):
    """Vários sólidos como um só (a carroceria em painéis é um corpo)."""
    solidos = list(solidos)
    u = Solido.__new__(Solido)
    u.verts, u.tris = [], []
    for s in solidos:
        n = len(u.verts)
        u.verts += s.verts
        u.tris += [[n + i for i in t] for t in s.tris]
    u.refazer()
    return u


def girar_em(solido, pivo, eixo, graus):
    """Cópia do sólido girada `graus` em torno da reta que passa por `pivo` (mm) no eixo x, y ou z."""
    p = Vector(pivo)
    giro = Matrix.Rotation(math.radians(graus), 3, eixo.upper())
    return copia(solido, [p + giro @ (v - p) for v in solido.verts])


def aberturas_dos_paineis(solidos_painel, paineis, extras):
    """Como `abertas`, para os painéis: cada abertura leva os painéis que apontam para ela, girados em torno do pivô."""
    abertas = []
    for a in ABERTURAS:
        membros = [solidos_painel[i] for i, m in paineis.items() if m.get("abertura") == a["id"]] + extras.get(a["id"], [])
        if not membros:
            sys.exit(f"ERRO: nenhum painel na abertura {a['id']}")
        porta = unir(membros)
        for k in range(1, PASSOS_ABERTURA + 1):
            f = k / PASSOS_ABERTURA
            abertas.append((a, f, girar_em(porta, a["pivo"], a["eixo"], a.get("graus_chao", a["graus"]) * f)))
    return abertas


def copia_girada(solido, ident, fracao):
    a = next(x for x in ABERTURAS if x["id"] == ident)
    return girar_em(solido, a["pivo"], a["eixo"], a.get("graus_chao", a["graus"]) * fracao)


def verificar_explodida(solidos_painel, paineis, linha):
    """Vista explodida (data/parts.json "explode", o lado D é o espelho): nenhum painel passa a cruzar outro que não cruzava
    montado. Os pares que já se tocavam montados são as juntas (flange, solda, dobradiça) e se afastam."""
    def desloc(pid):
        d = paineis[pid].get("explode")
        if d is None and pid.endswith("_d"):
            d = paineis[pid[:-2] + "_e"].get("explode")
        if d is None:
            return Vector((0, 0, 0))
        return Vector((d[0], d[1], -d[2] if pid.endswith("_d") else d[2]))

    movidos = {pid: copia(s, [v + desloc(pid) for v in s.verts]) for pid, s in solidos_painel.items()}
    ids = list(solidos_painel)
    novos = 0
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            ma, mb = movidos[a], movidos[b]
            if not (caixas_cruzam(ma, mb) and ma.arvore.overlap(mb.arvore)):
                continue
            if caixas_cruzam(solidos_painel[a], solidos_painel[b]) and solidos_painel[a].arvore.overlap(solidos_painel[b].arvore):
                continue
            linha(a, "explodida", b, 0.0, "conflito", "os dois painéis se cruzam na vista explodida: mudar o explode de um deles")
            novos += 1
    print(f"[explodida] {len(ids)} painéis, {novos} cruzamentos novos")


# (regex A, regex B, motivo): juntas que se encontram de formas diferentes conforme a posição
ARTICULADAS = [
    (r"^bandeja_inf" + _L, r"^(mola_diant|ponta_eixo)" + _L, "assento da mola e junta do pivô inferior"),
    (r"^longarina" + _L, r"^mola_tras" + _L, "assento de cima da mola traseira"),
    (r"^cardan$", r"^diferencial$", "junta universal no pinhão"),
]


def articulada(a, b):
    for ra, rb, motivo in ARTICULADAS:
        if (re.search(ra, a) and re.search(rb, b)) or (re.search(ra, b) and re.search(rb, a)):
            return motivo
    return None


def poses_do_app():
    subprocess.run(["node", str(RAIZ / "tools" / "poses_chassi.mjs"), str(POSES)], check=True, cwd=RAIZ)
    return json.loads(POSES.read_text(encoding="utf-8"))


def copia(solido, verts):
    s = Solido.__new__(Solido)
    s.verts, s.tris = verts, solido.tris
    s.refazer()
    return s


def posar(solido, e):
    """`e`: os 16 elementos (por coluna) da Matrix4 do app, em mm."""
    m = Matrix([[e[c * 4 + r] for c in range(4)] for r in range(4)])
    return copia(solido, [m @ v for v in solido.verts])


def torcer_barra(solido, barra, extremos_x):
    """A barra estabilizadora torce: o mesmo peso de subidaDaBarra (src/chassi.ts)."""
    fixa, ponta = extremos_x
    verts = []
    for v in solido.verts:
        peso = min(1.0, max(0.0, (fixa - v.x) / (fixa - ponta)))
        verts.append(v + Vector((0, peso * barra[0 if v.z < 0 else 1], 0)))
    return copia(solido, verts)


def caixas_cruzam(a, b):
    return all(a.mn[k] <= b.mx[k] and b.mn[k] <= a.mx[k] for k in range(3))


def varrer_movimento(solidos, corpo, casos, barra_x):
    """{(peça, outra): (casos em que passam a se cruzar, total)}; "monobloco" é a lataria."""
    cruzam = lambda a, b: caixas_cruzam(a, b) and bool(a.arvore.overlap(b.arvore))
    todos = dict(solidos, monobloco=corpo)
    em_repouso = {}

    def parado(a, b):
        chave = tuple(sorted((a, b)))
        if chave not in em_repouso:
            em_repouso[chave] = cruzam(todos[a], todos[b])
        return em_repouso[chave]

    achados = {}
    for n, caso in enumerate(casos):
        movidas = {pid: posar(solidos[pid], e) for pid, e in caso["poses"].items() if pid in solidos}  # as procedurais: verificar_mecanica20
        if any(caso["barra"]):
            movidas["barra_estab_diant"] = torcer_barra(solidos["barra_estab_diant"], caso["barra"], barra_x)
        vistos = set()
        for pid, s in movidas.items():
            for outra, fixa in todos.items():
                if outra == pid or (outra, pid) in vistos:
                    continue
                # o que se move junto, pela mesma matriz, não muda de posição relativa
                if outra in movidas and caso["poses"].get(pid) is not None                         and caso["poses"].get(pid) == caso["poses"].get(outra):
                    continue
                vistos.add((pid, outra))
                if cruzam(s, movidas.get(outra, fixa)) and not parado(pid, outra):
                    chave = tuple(sorted((pid, outra), key=lambda x: (x == "monobloco", x)))
                    achados.setdefault(chave, []).append(caso)
        if n % 20 == 0:
            print(f"[movimento] caso {n + 1} de {len(casos)}", flush=True)
    return achados


def descrever(caso):
    c = caso["cursos"]
    return f"volante {caso['volante']:+.0f}, curso de {c['de']:+.0f} dd {c['dd']:+.0f} te {c['te']:+.0f} td {c['td']:+.0f}"


# freios (lote 15b): pares que nunca podem se cruzar, nem em repouso nem com o pedal a fundo
_RODA = r"^roda_(diant|tras)" + _L
NO_FREIO = [
    (r"^(disco_diant|pinca|suporte_pinca|pistao_pinca|pastilha_int|pastilha_ext|pinos_guia|sangrador|flexivel_diant)" + _L, _RODA),
    (r"^(tambor_tras|espelho_freio|sapata_prim|sapata_sec|cilindro_roda_tras|mola_retorno_sup|mola_retorno_inf|regulador_freio|alavanca_estac|flexivel_tras)" + _L, _RODA),
    (r"^(pinca|suporte_pinca|pinos_guia|sangrador|pistao_pinca)" + _L, r"^disco_diant" + _L),
    (r"^pastilha_(int|ext)" + _L, r"^disco_diant" + _L),
    (r"^(sapata_prim|sapata_sec|cilindro_roda_tras|mola_retorno_sup|mola_retorno_inf|regulador_freio|alavanca_estac|espelho_freio)" + _L,
     r"^tambor_tras" + _L),
]


PAINEIS_ATUAIS = {}


def verificar_freios(solidos, corpo, casos):
    """[(a, b, caso)]: pares de NO_FREIO que se cruzam (em repouso ou no caso) e peças movidas pelo pedal ou
    pela vista explodida que passam a cruzar a lataria ou peça de outro conjunto."""
    cruzam = lambda a, b: caixas_cruzam(a, b) and bool(a.arvore.overlap(b.arvore))
    lado = lambda p: p[-1] if p[-2:] in ("_e", "_d") else ""
    todos = dict(solidos, monobloco=corpo)
    repouso = {}

    def parado(a, b):
        chave = tuple(sorted((a, b)))
        if chave not in repouso:
            repouso[chave] = cruzam(todos[a], todos[b])
        return repouso[chave]

    estritos = [(a, b) for ra, rb in NO_FREIO for a in solidos for b in solidos
                if re.search(ra, a) and re.search(rb, b) and lado(a) == lado(b)]
    achados = [(a, b, "em repouso") for a, b in estritos if parado(a, b)]
    for caso in casos:
        movidas = {p: posar(solidos[p], e) for p, e in caso["poses"].items()}
        atual = dict(todos, **movidas)
        achados += [(a, b, caso["nome"]) for a, b in estritos if cruzam(atual[a], atual[b]) and not parado(a, b)]
        vistos = set()
        for pid, s in movidas.items():
            for outra, o in atual.items():
                if outra == pid or (outra, pid) in vistos or caso["poses"].get(outra) == caso["poses"][pid]:
                    continue
                vistos.add((pid, outra))
                if not cruzam(s, o) or parado(pid, outra):
                    continue
                # com o pedal, só contam as peças que não fazem parte do próprio mecanismo
                if caso["tipo"] == "pedal" and outra in caso["poses"]:
                    continue
                if motivo_acoplamento(pid, outra) and caso["tipo"] == "pedal":
                    continue
                detalhe = ""
                if outra == "monobloco" and PAINEIS_ATUAIS:
                    detalhe = " | painéis: " + ", ".join(q for q, sp in PAINEIS_ATUAIS.items() if cruzam(s, sp)) + (" (sem painel: acessório da lataria)" if not any(cruzam(s, sp) for sp in PAINEIS_ATUAIS.values()) else "")
                achados.append((pid, outra, caso["nome"] + detalhe))
        print(f"[freios] {caso['nome']}: conferido", flush=True)
    return achados


# auxiliares (lote 15c): dentro de cada conjunto as malhas nunca se cruzam, montadas, em movimento ou
# explodidas; no motor de partida o volante (cremalheira) entra na mesma regra
ENCAIXES = [
    (r"^motor_partida$", r"^partida_solenoide$", "cabo do solenoide entrando na carcaça"),
]


def encaixe(a, b):
    return any((re.search(ra, a) and re.search(rb, b)) or (re.search(ra, b) and re.search(rb, a)) for ra, rb, _ in ENCAIXES)


def verificar_auxiliares(solidos, corpo, casos):
    """[(a, b, caso)]: cruzamentos dentro de um conjunto (em qualquer pose) e peças que, movidas ou
    explodidas, passam a cruzar a lataria ou uma peça de fora."""
    cruzam = lambda a, b: caixas_cruzam(a, b) and bool(a.arvore.overlap(b.arvore))
    todos = dict(solidos, monobloco=corpo)
    grupos = {c: set(v["deslocamento"]) for c, v in AUXILIARES["conjuntos"].items()}
    grupos["aux_partida"].add("volante_motor")
    estritos = sorted({tuple(sorted((a, b))) for g in grupos.values() for a in g for b in g if a < b})
    repouso = {}

    def parado(a, b):
        chave = tuple(sorted((a, b)))
        if chave not in repouso:
            repouso[chave] = cruzam(todos[a], todos[b])
        return repouso[chave]

    achados = {}
    for n, caso in enumerate([{"nome": "montado (modelo)", "tipo": "movimento", "poses": {}}, *casos]):
        movidas = {p: posar(solidos[p], e) for p, e in caso["poses"].items()}
        atual = dict(todos, **movidas)
        for a, b in estritos:
            # com a pose das duas igual à do caso anterior o resultado não muda, mas conferir é barato
            if cruzam(atual[a], atual[b]) and not encaixe(a, b):
                achados.setdefault((a, b), caso["nome"])
        vistos = set()
        for pid, s in movidas.items():
            meus = [g for g in grupos.values() if pid in g]
            for outra, o in atual.items():
                if outra == pid or (outra, pid) in vistos or any(outra in g for g in meus):
                    continue
                vistos.add((pid, outra))
                if not cruzam(s, o):
                    continue
                if caso["tipo"] == "movimento" and (parado(pid, outra) or motivo_acoplamento(pid, outra)):
                    continue
                achados.setdefault((pid, outra), caso["nome"])
        if n % 20 == 0:
            print(f"[auxiliares] caso {n + 1} de {len(casos) + 1}", flush=True)
    return [(a, b, nome) for (a, b), nome in achados.items()]


def regras_vao(pid, y_min_carter):
    vao_motor = dict(x=(630, 2050), y=(y_min_carter - 0.5, None), z=(-700, 700))
    tunel = (-(TUNEL_MEIA - CHAPA_E), TUNEL_MEIA - CHAPA_E)
    sob_chapa = dict(y=(None, CHAPA_Y - CHAPA_E), so_x=CHAPA_X)
    if pid in MOTOR or pid in ("radiador", "bateria", "cabo_bateria"):
        return [("vão do motor", vao_motor)]
    if pid in ("embreagem", "cambio"):
        return [("sob o túnel", dict(y=(None, TUNEL_TOPO - CHAPA_E), z=tunel, so_x=TUNEL_X))]
    # cardã e escapamento: não há mais regra de vão com intervalos fixos; verificar_tunel() confere pelas malhas do túnel
    if pid in ("tubo_escape_diant", "silenciador", "tubo_escape_tras", "ponteira"):
        return [("sob o assoalho", sob_chapa)]
    return []


def corpos_pedidos():
    pedido = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--corpo=")), None)
    if pedido:
        if pedido not in CORPOS or not (MODELOS / ARQUIVO_DO_CORPO[pedido]).is_file():
            sys.exit(f"ERRO: corpo desconhecido ou sem arquivo: {pedido}")
        return [pedido]
    if not (MODELOS / "lataria.glb").is_file():
        sys.exit("ERRO: falta public/models/lataria.glb (blender -b -P blender/gerar_lataria.py)")
    return [c for c in CORPOS if (MODELOS / ARQUIVO_DO_CORPO[c]).is_file()]


# acabamento externo (lote 18): peças procedurais que o node escreve em blender/_check/acabamento_ext.glb
ACABAMENTO_GLB = SAIDA / "acabamento_ext.glb"
# o que se encosta de propósito (junta de borracha, vidro na guarnição, emblema colado, coifa no furo...)
ACABAMENTO_ACOPLADO = [
    (r"^(guarnicao|vedador|raspador|calha|moldura)_", r".*", "borracha ou moldura assentada na borda da chapa"),
    (r"^(vidro|quebra_vento)_", r"^(porta_(diant|tras)_armacao_janela_[ed]|painel_superior_(curvao|traseiro)|teto|coluna_[abc]_[ed])$",
     "vidro encaixado na moldura do vão"),
    (r"^motor_vidro_", r"^regulador_vidro_", "motor parafusado na máquina, com o pinhão no setor"),
    (r"^passa_fio_porta_", r"^porta_(diant|tras)_estrutura_[ed]$", "passa-fio no furo da chapa de dentro da porta"),
    (r"^presilhas_porta_", r"^(porta_(diant|tras)_estrutura_[ed]|chicote_porta_[a-z_]+|regulador_vidro_[a-z_]+)$", "fixação da máquina e do chicote na porta"),
    (r"^chicote_porta_", r"^(chicote_N|conector_N_[12])$", "emenda do chicote da porta com o da carroceria, depois do passa-fio"),
    (r"^coifa_", r"^(painel_corta_fogo|coluna_direcao|pedal_freio|cabo_embreagem)$", "coifa entre o furo e a peça que passa"),
    (r"^(macaneta|emblema|fechadura|retrovisor|antena|grade|farol|farolete|lanterna|luz_placa|para_choque|tira_|terminal_|batente_|suporte_|moldura_)",
     r"^(painel_|porta_|capo|tampa|para_lama|coluna|teto|para_choque|grade|lateral|soleira)", "peça colada ou aparafusada na chapa"),
    (r"^(para_choque|tira_|terminal_|batente_|suporte_)", r"^(para_choque|tira_|terminal_|batente_|suporte_|longarina)", "conjunto do pára-choque"),
    (r"^(grade_|terminal_|suporte_|antena)", r"^(avental|paralama)", "peça aparafusada ou assentada na chapa"),
    (r"^vedadores_dreno", r"^assoalho", "tampão no furo de dreno do assoalho"),
    (r"^coifa_", r"^chicote_", "o chicote passa pela coifa do corta-fogo"),
    (r"^guarnicao_porta", r"^dobradica_porta", "borracha interrompida na dobradiça"),
]


def acabamento_acoplado(a, b):
    for ra, rb, motivo in ACABAMENTO_ACOPLADO:
        if (re.search(ra, a) and re.search(rb, b)) or (re.search(ra, b) and re.search(rb, a)):
            return motivo
    return None


def verificar_acabamento(solidos_painel, paineis, solidos, linha):
    """Cada peça do acabamento contra os painéis e as peças mecânicas: parada, com a porta aberta (as de porta giram com ela),
    com o vidro baixado (curso) e na vista explodida das peças que se movem com os painéis."""
    if not ACABAMENTO_GLB.is_file():
        print(f"[acabamento] sem {ACABAMENTO_GLB}: rode node tools/lote18_exportar.mjs")
        return
    dados = json.loads(PARTS.read_text(encoding="utf-8-sig"))
    meta = {}
    for sis in dados["sistemas"]:
        if sis["id"] != "acabamento":
            continue
        for p in sis["pecas"]:
            ids = [p["id"]] + ([p["id"][:-2] + "_d"] if p.get("espelhar") is not False and p["id"].endswith("_e") else [])
            for i in ids:
                ab = p.get("abertura")
                meta[i] = dict(p, abertura=ab[:-2] + "_d" if ab and ab.endswith("_e") and i.endswith("_d") else ab)
    formas = json.loads((RAIZ / "data" / "acabamento.json").read_text(encoding="utf-8"))["formas"]
    for i, m in meta.items():
        m["curso"] = formas.get(re.sub(r"_d$", "_e", i) if i.endswith("_d") else i, {}).get("curso")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ACABAMENTO_GLB))
    ac = {}
    for ob in bpy.context.scene.objects:
        if ob.name in meta and malhas_de(ob):
            ac[ob.name] = Solido(*malhas_de(ob))
    faltam = sorted(set(meta) - set(ac))
    if faltam:
        sys.exit(f"ERRO: peças do acabamento sem malha: {faltam}")
    # alvos: painéis (rotulados pelo id) e mecânicas
    alvos = {**{q: s for q, s in solidos_painel.items()}, **{q: s for q, s in solidos.items()}}

    def confere(nome, peca, caso, ignora=()):
        for q, s in alvos.items():
            if q in ignora or not caixas_cruzam(peca, s):
                continue
            if not peca.arvore.overlap(s.arvore):
                continue
            motivo = acabamento_acoplado(nome, q) if (caso == "parada" or q.startswith("dobradica")) else None
            mesma = nome in meta and meta[nome].get("abertura") and q in paineis and paineis[q].get("abertura") == meta[nome]["abertura"]
            if motivo is None and caso.startswith("porta a") and mesma:
                motivo = "gira junto com a própria porta"
            # simplificação conhecida, só do vidro: a lataria não tem a fenda da cintura nem vidro curvo, e o vidro plano
            # baixado em linha reta atravessa a chapa de dentro e o reforço
            if motivo is None and caso == "vidro baixado" and mesma and nome.startswith("vidro_porta_") and re.search(r"_(estrutura|reforco)_", q):
                motivo = "simplificação: vidro plano baixado em linha reta"
            linha(nome, "acabamento", q, 0.0, "acoplada" if motivo else "penetra", motivo or f"{caso}: a malha cruza {q}")

    for nome, s in ac.items():
        confere(nome, s, "parada")
    # entre si: só os pares que não são montados um no outro
    nomes = list(ac)
    for i, a in enumerate(nomes):
        for b in nomes[i + 1:]:
            if not caixas_cruzam(ac[a], ac[b]) or not ac[a].arvore.overlap(ac[b].arvore):
                continue
            motivo = acabamento_acoplado(a, b) or (
                "parte do mesmo conjunto" if re.sub(r"_(e|d)$", "", a).split("_")[0] == re.sub(r"_(e|d)$", "", b).split("_")[0] else None)
            linha(a, "acabamento", b, 0.0, "acoplada" if motivo else "penetra", motivo or f"cruza {b}")
    # portas abertas: a peça gira com a abertura e não pode cruzar o que fica parado
    for nome, s in ac.items():
        ab = meta[nome].get("abertura")
        if not ab:
            continue
        for f in (0.5, 1.0):
            g = copia_girada(s, ab, f)
            parados = {q for q, m in paineis.items() if m.get("abertura") == ab}
            confere(nome, g, f"porta a {f:.0%}", ignora=parados)
    # vidros baixados
    for nome, s in ac.items():
        c = meta[nome].get("curso")
        if not c:
            continue
        d = Vector(c)  # o glb do lado D já vem espelhado: o curso dele é o da _e com z invertido
        if nome.endswith("_d"):
            d.z = -d.z
        # só o que sobe com o vidro (grupo "carro" dos reguladores) e o vidro todo; a peça inteira serve de pior caso
        g = copia(s, [v + d for v in s.verts])
        confere(nome, g, "vidro baixado")


def verificar_tunel(solidos, solidos_painel, linha):
    """Cardã dentro do túnel e escapamento ao lado dele, pelas MALHAS (sem intervalos fixos de x):
    o eixo do cardã coincide com o do túnel, o cardã não cruza as paredes nem o topo e sobra folga, e o escapamento
    passa à esquerda (z menor) da capa do túnel sem cruzá-la. Substitui as antigas regras de vão do cardã e do escapamento."""
    tun = solidos_painel.get("tunel_assoalho")
    card = solidos.get("cardan")
    if tun is None or card is None:
        return
    dz = (card.mn.z + card.mx.z) / 2 - (tun.mn.z + tun.mx.z) / 2
    linha("cardan", "tunel", "tunel_assoalho", abs(dz), "ok" if abs(dz) < 1.0 else "fora",
          "" if abs(dz) < 1.0 else f"alinhar o eixo do cardã ao do túnel: mover {-dz:+.1f} mm em z")
    cruza = bool(card.arvore.overlap(tun.arvore))
    linha("cardan", "tunel", "tunel_assoalho", 0.0, "penetra" if cruza else "ok", "a malha do cardã cruza a capa do túnel" if cruza else "")
    # o trecho do cardã sob o comprimento do túnel: tem de caber entre as paredes e abaixo do topo
    r = margem(card, y=(None, tun.mx.y - CHAPA_E), z=(tun.mn.z + CHAPA_E, tun.mx.z - CHAPA_E), so_x=(tun.mn.x, tun.mx.x))
    if r is not None:
        f, eixo, sentido = r
        print(f"[tunel] cardã dentro do túnel: folga mínima {f:.1f} mm (eixo {eixo})")
        linha("cardan", "tunel", "interior do tunel", f, "fora" if f < -0.0005 else "ok",
              "" if f >= -0.0005 else f"mover {'+' if sentido > 0 else '-'}{-f:.1f} mm em {eixo}")
    for pid in ("tubo_escape_diant", "silenciador", "tubo_escape_tras", "ponteira"):
        s = solidos.get(pid)
        if s is None:
            continue
        cruza = bool(s.arvore.overlap(tun.arvore))
        linha(pid, "tunel", "tunel_assoalho", 0.0, "penetra" if cruza else "ok", "o escapamento cruza a capa do túnel" if cruza else "")
        r = margem(s, z=(None, tun.mn.z), so_x=(tun.mn.x, tun.mx.x))
        if r is not None:
            f, eixo, sentido = r
            linha(pid, "tunel", "lado esquerdo do túnel", f, "fora" if f < -0.0005 else "ok",
                  "" if f >= -0.0005 else f"mover {-f:.1f} mm em z (para a esquerda)")


# interior (lote 19): o que se encosta de propósito
INTERIOR_GLB = SAIDA / "interior_ext.glb"
INTERIOR_ACOPLADO = [
    (r"^interruptor_vidro_(diant|tras)_[ed]$", r"^(chicote_N|conector_N_[12])$", "plugue no terminal do interruptor"),
    (r"^apoio_cabeca_diant_", r"^banco_dianteiro_", "hastes do apoio encaixadas no encosto"),
    (r"^alavanca_freio_estacionamento$", r"^manopla_freio_estacionamento$", "manopla encaixada na haste da alavanca"),
    (r"^(coifa|manopla)_alavanca_cambio$", r"^alavanca_cambio$", "a coifa e a manopla envolvem a alavanca e giram com ela"),
    (r"^acabamento_coluna_[abc]_[ed]$", r"^(coluna_[abc]_[ed]|teto|painel_(superior_(curvao|traseiro)|lateral_tras_[ed])|guarnicao_[a-z_]+|vidro_(parabrisa|traseiro)|porta_(diant|tras)_armacao_janela_[ed]|chicote_G|cinto_seguranca_[ed])$",
     "forro colado na face de dentro da coluna e recortado em volta do vidro, da guarnição e da armação"),
    (r"^(alca_teto_|para_sol_|retrovisor_interno)", r"^(forro_teto|teto)$", "preso ao teto por parafusos que atravessam o forro"),
    (r"^forro_teto$", r"^(chicote_G|luz_teto)$", "o chicote da luz do teto passa pelo recorte do forro"),
    (r"^(almofada_painel|banco_traseiro|carpete_assoalho|painel_porta_)", r"^chicote_[A-Z]$", "o chicote corre atrás do revestimento / sob o estofamento e o carpete, pelos recortes dele"),
    (r"^almofada_painel$", r"^(interruptor_|chave_|acendedor|pisca|painel_instrumentos)", "o interruptor, a chave e o quadro passam por furos da almofada"),
    (r"^acabamento_coluna_b_[ed]$", r"^cinto_seguranca_[ed]$", "forro da coluna B atrás da cinta"),
]


def interior_acoplado(a, b):
    for ra, rb, motivo in INTERIOR_ACOPLADO:
        if (re.search(ra, a) and re.search(rb, b)) or (re.search(ra, b) and re.search(rb, a)):
            return motivo
    return None


def deslocamento_explodido(paineis, pid):
    d = paineis[pid].get("explode")
    if d is None and pid.endswith("_d") and pid[:-2] + "_e" in paineis:
        d = paineis[pid[:-2] + "_e"].get("explode")
    if d is None:
        return Vector((0, 0, 0))
    return Vector((d[0], d[1], -d[2] if pid.endswith("_d") else d[2]))


def verificar_interior(solidos_painel, paineis, solidos, linha):
    """O interior procedural (blender/_check/interior_ext.glb, nós "id@pose") contra os painéis, as peças mecânicas, o acabamento
    e ele mesmo: parado, com as portas a 50% e 100% (as peças de porta giram com ela), nos extremos dos bancos, com o porta-luvas
    aberto, o freio puxado, a alavanca nos cantos e na vista explodida (as peças seguem o hospedeiro)."""
    if not INTERIOR_GLB.is_file():
        print(f"[interior] sem {INTERIOR_GLB}: rode node tools/lote19_exportar.mjs")
        return
    dados = json.loads(PARTS.read_text(encoding="utf-8-sig"))
    meta = {}
    for sis in dados["sistemas"]:
        if sis["id"] != "interior":
            continue
        for p in sis["pecas"]:
            ids = [p["id"]] + ([p["id"][:-2] + "_d"] if p.get("espelhar") is not False and p["id"].endswith("_e") else [])
            for i in ids:
                ab, hosp = p.get("abertura"), p.get("hospedeiro")
                d = i.endswith("_d")
                meta[i] = dict(p, abertura=ab[:-2] + "_d" if ab and ab.endswith("_e") and d else ab,
                               hospedeiro=hosp[:-2] + "_d" if hosp and hosp.endswith("_e") and d else hosp)
    ab_ac = {}
    for sis in dados["sistemas"]:
        if sis["id"] == "acabamento":
            for p in sis["pecas"]:
                ab = p.get("abertura")
                ab_ac[p["id"]] = ab
                if p["id"].endswith("_e") and p.get("espelhar") is not False:
                    ab_ac[p["id"][:-2] + "_d"] = ab[:-2] + "_d" if ab and ab.endswith("_e") else ab
    ac = {}
    if ACABAMENTO_GLB.is_file():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(ACABAMENTO_GLB))
        ac = {ob.name: Solido(*malhas_de(ob)) for ob in bpy.context.scene.objects if malhas_de(ob)}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(INTERIOR_GLB))
    poses = {}
    for ob in bpy.context.scene.objects:
        if "@" in ob.name and malhas_de(ob):
            base, pose = ob.name.split("@", 1)
            poses.setdefault(base, {})[pose] = Solido(*malhas_de(ob))
    faltam = sorted(set(meta) - set(poses))
    if faltam:
        sys.exit(f"ERRO: peças do interior sem malha: {faltam}")
    alvos = {**solidos_painel, **solidos}
    repouso = {n: p["repouso"] for n, p in poses.items()}
    achados = set()

    def acha(nome, outra, situacao, texto, folga=0.0):
        chave = (nome, outra) if nome < outra else (outra, nome)
        if chave in achados:
            return
        achados.add(chave)
        linha(nome, "interior", outra, folga, situacao, texto)

    def confere(nome, peca, caso, ignora=(), contra_interior=True):
        for q, s in alvos.items():
            if q in ignora or not caixas_cruzam(peca, s) or not peca.arvore.overlap(s.arvore):
                continue
            motivo = interior_acoplado(nome, q)
            if motivo is None and caso != "parada" and meta[nome].get("abertura") and q in paineis and paineis[q].get("abertura") == meta[nome]["abertura"]:
                motivo = "gira junto com a própria porta"
            acha(nome, q, "acoplada" if motivo else "penetra", motivo or f"{caso}: a malha cruza {q}")
        for q, s in ac.items():
            if q in ignora or not caixas_cruzam(peca, s) or not peca.arvore.overlap(s.arvore):
                continue
            motivo = interior_acoplado(nome, q) or (
                "gira junto com a própria porta" if caso != "parada" and meta[nome].get("abertura") and meta[nome]["abertura"] == ab_ac.get(q) else None)
            if motivo is None and caso != "parada" and meta[nome].get("abertura") and meta[nome]["abertura"] == ab_ac.get(q):
                continue
            acha(nome, q, "acoplada" if motivo else "penetra", motivo or f"{caso}: a malha cruza {q} (acabamento)")
        if not contra_interior:
            return
        for q, s in repouso.items():
            if q == nome or q in ignora or not caixas_cruzam(peca, s) or not peca.arvore.overlap(s.arvore):
                continue
            if meta[nome].get("abertura") and meta[nome].get("abertura") == meta[q].get("abertura"):
                continue
            motivo = interior_acoplado(nome, q)
            acha(nome, q, "acoplada" if motivo else "penetra", motivo or f"{caso}: cruza {q}")

    # parado: contra tudo e entre as peças do interior
    for nome, p in poses.items():
        confere(nome, p["repouso"], "parada")
    # bancos, porta-luvas, freio, alavanca, manivela: cada pose (o que já cruzava parado já foi dito)
    for nome, p in poses.items():
        for pose, s in p.items():
            if pose != "repouso":
                confere(nome, s, pose)
    # portas abertas: as peças de porta giram com ela e não podem cruzar o que fica parado
    for nome, p in poses.items():
        ab = meta[nome].get("abertura")
        if not ab:
            continue
        for f in (0.5, 1.0):
            g = copia_girada(p["repouso"], ab, f)
            parados = {q for q, m in paineis.items() if m.get("abertura") == ab}
            confere(nome, g, f"porta a {f:.0%}", ignora=parados, contra_interior=True)
    # vista explodida: as peças seguem o hospedeiro; só conta o que passa a se cruzar
    mov = {}
    for nome in poses:
        h = meta[nome].get("hospedeiro") or meta[nome].get("abertura")
        d = meta[nome].get("explode")
        if d is not None:  # explode próprio (o forro da porta vai menos longe que a estrutura)
            mov[nome] = Vector((d[0], d[1], -d[2] if nome.endswith("_d") else d[2]))
        else:
            mov[nome] = deslocamento_explodido(paineis, h) if h in paineis else Vector((0, 0, 0))
    movidos = {n: copia(s, [v + mov[n] for v in s.verts]) for n, s in repouso.items()}
    movidos_painel = {q: copia(s, [v + deslocamento_explodido(paineis, q) for v in s.verts]) for q, s in solidos_painel.items()}
    novos = 0
    for n, m in movidos.items():
        for q, mp in movidos_painel.items():
            if not (caixas_cruzam(m, mp) and m.arvore.overlap(mp.arvore)):
                continue
            if caixas_cruzam(repouso[n], solidos_painel[q]) and repouso[n].arvore.overlap(solidos_painel[q].arvore):
                continue
            acha(n, q, "conflito", f"explodida: a peça passa a cruzar {q} (conferir o hospedeiro e o explode)")
            novos += 1
    print(f"[interior] {len(poses)} peças, {sum(len(p) for p in poses.values())} poses; explodida: {novos} cruzamentos novos")


# mecânica (lote 20): as peças procedurais (blender/_check/mecanica20_ext.glb, nós "id@pose") contra tudo
MECANICA_GLB = SAIDA / "mecanica20_ext.glb"
SISTEMAS_MECANICA = ("motor", "susp_tras_borrachas", "arrefecimento", "escapamento_fixacao", "combustivel", "ar_condicionado", "direcao_hidraulica")


ELETRICA_GLB = SAIDA / "eletrica21_ext.glb"
SISTEMAS_ELETRICA = ("eletrica",)  # só as peças procedurais (as do glb são conferidas no laço principal)


def verificar_mecanica20(solidos_painel, paineis, solidos, linha, poses, glb=None, sistemas=None, rotulo="mecanica20", alem=()):
    """Parado e em cada pose (boia, ventilador); com a suspensão traseira nos extremos (as peças das pontas do eixo vão com ele);
    com o termostato aberto e a embreagem acoplada; e na vista explodida do app (cada peça sai do centro do sistema dela)."""
    glb = glb or MECANICA_GLB
    sistemas = sistemas or SISTEMAS_MECANICA
    if not glb.is_file():
        print(f"[{rotulo}] sem {glb}: rode node tools/lote{'21' if rotulo == 'eletrica21' else '20'}_exportar.mjs")
        return
    dados = json.loads(PARTS.read_text(encoding="utf-8-sig"))
    meta = {}
    for sis in dados["sistemas"]:
        for p in sis["pecas"]:
            if sis["id"] not in sistemas or not p.get("forma") or p.get("glb"):
                continue
            for i in [p["id"]] + ([p["id"][:-2] + "_d"] if p.get("espelhar") is not False and p["id"].endswith("_e") else []):
                meta[i] = p
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    formas = {}
    for ob in bpy.context.scene.objects:
        if "@" in ob.name and malhas_de(ob):
            base, pose = ob.name.split("@", 1)
            formas.setdefault(base, {})[pose] = Solido(*malhas_de(ob))
    faltam = sorted(set(meta) - set(formas))
    if faltam:
        sys.exit(f"ERRO: peças de {rotulo} sem malha: {faltam}")
    # outros arquivos de peças procedurais só como alvo (o para-brisa e o painel de instrumentos, para o limpador e a chave)
    extras = {}
    for g in alem:
        if g.is_file():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(g))
            for ob in bpy.context.scene.objects:
                if ("@" not in ob.name or ob.name.endswith("@repouso")) and malhas_de(ob):
                    extras[ob.name.split("@")[0]] = Solido(*malhas_de(ob))
    alvos = {**solidos_painel, **solidos, **{k: v for k, v in extras.items() if k not in formas}}
    repouso = {n: p["repouso"] for n, p in formas.items()}
    cruzam = lambda a, b: caixas_cruzam(a, b) and bool(a.arvore.overlap(b.arvore))
    achados = set()

    def acoplado(a, b):
        return motivo_acoplamento(a, b) or interior_acoplado(a, b)

    def acha(nome, outra, situacao, texto):
        chave = tuple(sorted((nome, outra)))
        if chave not in achados:
            achados.add(chave)
            linha(nome, rotulo, outra, 0.0, situacao, texto)

    def confere(nome, peca, caso):
        for q, s in {**alvos, **repouso}.items():
            if q != nome and cruzam(peca, s):
                motivo = acoplado(nome, q)
                acha(nome, q, "acoplada" if motivo else "penetra", motivo or f"{caso}: a malha cruza {q}")

    for nome, s in repouso.items():
        confere(nome, s, "parada")
    for nome, p in formas.items():
        for pose, s in p.items():
            if pose != "repouso":
                confere(nome, s, pose)

    # suspensão traseira (e qualquer peça com pose do chassi) nos extremos: só conta o que passa a se cruzar
    casos = [c for c in poses["casos"] if any(i in c["poses"] for i in repouso)]
    for n, caso in enumerate(casos):
        movidas = {pid: posar(solidos[pid], e) for pid, e in caso["poses"].items() if pid in solidos}
        for nome in [i for i in repouso if i in caso["poses"]]:
            s = posar(repouso[nome], caso["poses"][nome])
            for q, fixa in {**alvos, **{k: v for k, v in repouso.items() if k != nome and k not in caso["poses"]}}.items():
                if caso["poses"].get(q) == caso["poses"][nome]:
                    continue
                if cruzam(s, movidas.get(q, fixa)) and not cruzam(repouso[nome], alvos.get(q, repouso.get(q))):
                    motivo = acoplado(nome, q)
                    if motivo is None:
                        acha(nome, q, "colide", f"{descrever(caso)}: passa a cruzar {q}")
    print(f"[{rotulo}] {len(formas)} peças procedurais; {len(casos)} casos de suspensão")

    # termostato aberto, embreagem acoplada, polias girando: as peças de malha com pose própria
    for caso in poses.get("mecanica20", []):
        for pid, e in caso["poses"].items():
            if pid not in solidos:
                continue
            s = posar(solidos[pid], e)
            for q, fixa in {**alvos, **repouso}.items():
                if q != pid and cruzam(s, fixa) and not cruzam(solidos[pid], alvos.get(q, repouso.get(q))) and acoplado(pid, q) is None:
                    acha(pid, q, "colide", f"{caso['nome']}: passa a cruzar {q}")

    # vista explodida (controle 100%): cada peça vai para longe do centro do sistema dela
    ex = poses.get("explodida", {})
    mec = {**solidos, **repouso}
    movidas = {n: copia(s, [v + Vector(ex[n]) for v in s.verts]) for n, s in mec.items() if n in ex}
    novos = 0
    for nome in repouso:
        if nome not in movidas:
            continue
        for q, m in movidas.items():
            if q == nome or q not in mec:
                continue
            if cruzam(movidas[nome], m) and not cruzam(mec[nome], mec[q]):
                # o que vai dentro da peça que o leva não cria cruzamento: é o da própria hospedeira
                h = meta[nome].get("hospedeiro")
                if acoplado(nome, q) is None and not (h in movidas and h != q and cruzam(movidas[h], m)):
                    acha(nome, q, "conflito", "explodida: as peças passam a se cruzar")
                    novos += 1
    print(f"[{rotulo}] explodida: {novos} cruzamentos novos")


def verificar(corpo_nome):
    """Confere todas as peças contra o node "monobloco" de <corpo_nome>.glb."""
    arquivo_corpo = ARQUIVO_DO_CORPO[corpo_nome]
    saida = SAIDA / f"interferencias_{corpo_nome}.csv"
    print(f"===== corpo: {arquivo_corpo}")
    dados = json.loads(PARTS.read_text(encoding="utf-8-sig"))
    pecas, paineis = {}, {}
    for s in dados["sistemas"]:
        if s["id"] in ("acabamento", "interior"):
            continue  # procedurais: verificar_acabamento() e verificar_interior() leem blender/_check/*_ext.glb
        for p in s["pecas"]:
            if p.get("forma") and not p.get("glb"):
                continue  # procedurais (lote 20: sistemas novos da mecânica): verificar_mecanica20() lê blender/_check/mecanica20_ext.glb
            ids = [p["id"]]
            if s["id"] == "carroceria":
                # os painéis são a carroceria do corpo "paineis"; nos outros corpos não existem
                if p.get("espelhar") is not False and p["id"].endswith("_e"):
                    ids.append(p["id"][:-2] + "_d")
                for i in ids:
                    ab = p.get("abertura")
                    paineis[i] = dict(p, id=i, sistema=s["id"], abertura=ab[:-2] + "_d" if ab and ab.endswith("_e") and i.endswith("_d") else ab)
                continue
            if p.get("espelhar") is not False and p["id"].endswith("_e"):
                ids.append(p["id"][:-2] + "_d")
            for i in ids:
                pecas[i] = dict(p, id=i, sistema=s["id"])
    solidos, corpo, abertas, solidos_painel = {}, None, [], {}
    # vidros, janelas, cromados, borrachas e interior da lataria.glb: ficam na carroceria em painéis (só a chapa vira painel)
    acessorios, acessorios_aberturas = [], {}
    arquivos = (*PECAS_GLB, "lataria.glb", arquivo_corpo) if corpo_nome == "paineis" else (*PECAS_GLB, arquivo_corpo)
    for arquivo in arquivos:
        if not (MODELOS / arquivo).is_file():
            sys.exit(f"ERRO: falta {MODELOS / arquivo}")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(MODELOS / arquivo))
        for ob in bpy.context.scene.objects:
            if corpo_nome == "paineis" and arquivo == "lataria.glb" and ob.name == "monobloco":
                for m in malhas_de(ob):
                    if m.name.endswith("lataria") or m.name in ("caixas_roda", "interior"):
                        continue
                    pai = m.parent
                    while pai is not None and pai.name not in {a["id"] for a in ABERTURAS} and pai.name != "monobloco":
                        pai = pai.parent
                    if pai is not None and pai.name != "monobloco":
                        acessorios_aberturas.setdefault(pai.name, []).append(Solido(m))
                    else:
                        acessorios.append(Solido(m))
            elif ob.name == "monobloco" and corpo_nome != "paineis":
                # uma malha só (scan) ou um vazio com um filho por material e por abertura (lataria)
                malhas = malhas_de(ob)
                if not malhas:
                    sys.exit("ERRO: o node monobloco não tem malha")
                corpo = Solido(*malhas)
                if corpo_nome == "lataria":
                    for a in ABERTURAS:
                        no = bpy.context.scene.objects.get(a["id"])
                        if no is None:
                            sys.exit(f"ERRO: sem o node {a['id']} em {arquivo_corpo}")
                        abertas += [(a, k / PASSOS_ABERTURA, girar_aberta(no, a, k / PASSOS_ABERTURA))
                                    for k in range(1, PASSOS_ABERTURA + 1)]
            elif corpo_nome == "paineis" and arquivo == arquivo_corpo and ob.name in paineis:
                malhas = malhas_de(ob)
                if malhas:
                    solidos_painel[ob.name] = Solido(*malhas)
            elif ob.name in pecas and pecas[ob.name]["glb"].startswith(arquivo + "#"):
                malhas = malhas_de(ob)
                if malhas:
                    solidos[ob.name] = Solido(*malhas)
    if corpo_nome == "paineis":
        faltam_p = sorted(set(paineis) - set(solidos_painel))
        if faltam_p:
            sys.exit(f"ERRO: painéis sem malha em {arquivo_corpo}: {faltam_p}")
        PAINEIS_ATUAIS.update(solidos_painel)
        corpo = unir([*solidos_painel.values(), *acessorios])
        abertas = aberturas_dos_paineis(solidos_painel, paineis, acessorios_aberturas)
    if corpo is None:
        sys.exit(f"ERRO: sem node monobloco em {arquivo_corpo}")
    pecas.pop("monobloco", None)
    faltam = sorted(set(pecas) - set(solidos))
    if faltam:
        sys.exit(f"ERRO: peças sem malha nos .glb: {faltam}")
    y_min = CARTER_Y_MIN

    linhas = []

    def linha(pid, tipo, outra, folga, situacao, ajuste):
        linhas.append(dict(id=pid, tipo=tipo, outra=outra, folga_mm=f"{folga:.3f}", situacao=situacao, ajuste=ajuste))

    for pid, s in solidos.items():
        exigida = FOLGA_CAPO if pid in MOTOR else 0.0
        f, onde = folga_capo(s, corpo)
        cruza = bool(s.arvore.overlap(corpo.arvore))
        if f is None:
            continue
        ruim = cruza or f < exigida - 0.0005
        if f < exigida:
            ajuste = f"descer {exigida - f:.1f} mm (ponto x={onde.x:.0f} z={onde.z:.0f})"
        elif cruza:
            ajuste = f"malha cruza a chapa: afastar da carroceria (peça x {s.mn.x:.0f}..{s.mx.x:.0f}, " \
                     f"y {s.mn.y:.0f}..{s.mx.y:.0f}, z {s.mn.z:.0f}..{s.mx.z:.0f})"
        else:
            ajuste = ""
        passa = re.search(NA_CHAPA, pid)
        if cruza and corpo_nome == "paineis":
            quem = [q for q, sp in solidos_painel.items() if s.arvore.overlap(sp.arvore)]
            ajuste += " | painéis: " + ", ".join(quem)
            # pedal, haste e coluna de direção atravessam o painel corta-fogo pelos furos dele
            passa = passa or (set(quem) <= {"painel_corta_fogo"} and re.search(ATRAVESSA_CORTA_FOGO, pid))
        situacao = ("na_chapa" if passa else "penetra") if ruim else "ok"
        linha(pid, "carroceria", "monobloco", f, situacao, ajuste)

    ids = list(solidos)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if pecas[a]["sistema"] == pecas[b]["sistema"]:
                continue
            sa, sb = solidos[a], solidos[b]
            prof = [min(sa.mx[k], sb.mx[k]) - max(sa.mn[k], sb.mn[k]) for k in range(3)]
            if min(prof) <= SOBREPOSICAO_MIN:
                continue
            eixo = min(range(3), key=lambda k: prof[k])
            motivo = motivo_acoplamento(a, b)
            contato = toca(sa, sb)
            if motivo and contato:
                situacao, ajuste = "acoplada", motivo
            elif contato:
                sinal = "+" if (sa.mn[eixo] + sa.mx[eixo]) > (sb.mn[eixo] + sb.mx[eixo]) else "-"
                situacao, ajuste = "conflito", f"mover {a} {sinal}{prof[eixo] + SOBREPOSICAO_MIN:.0f} mm em {'xyz'[eixo]}"
            else:
                situacao, ajuste = "so_caixa", "nenhum: as bounding boxes se cruzam, as malhas não"
            linha(a, "sobreposicao", b, -prof[eixo], situacao, ajuste)

    if corpo_nome == "paineis":
        verificar_tunel(solidos, solidos_painel, linha)
    for pid, s in solidos.items():
        for nome, regra in regras_vao(pid, y_min):
            r = margem(s, **regra)
            if r is None:
                continue
            f, eixo, sentido = r
            fora = f < -0.0005
            ajuste = f"mover {'+' if sentido > 0 else '-'}{-f:.1f} mm em {eixo}" if fora else ""
            linha(pid, "vao", nome, f, "fora" if fora else "ok", ajuste)

    # aberturas: em nenhum ponto do curso a chapa que se move pode cruzar uma peça
    piores = {}
    for a, fracao, chapa in abertas:
        for pid, s in solidos.items():
            if s.arvore.overlap(chapa.arvore):
                piores.setdefault((a["id"], pid), (fracao, chapa))
    for (ident, pid), (fracao, chapa) in piores.items():
        quem = ""
        if corpo_nome == "paineis":
            quem = " | painéis: " + ", ".join(q for q, m in paineis.items() if m.get("abertura") == ident and
                                               copia_girada(solidos_painel[q], ident, fracao).arvore.overlap(solidos[pid].arvore))
        passante = corpo_nome == "paineis" and re.search(r"^(chicote_G|interruptor_porta_[ed])$", pid) and             all("estrutura" in q for q in quem.split(": ", 1)[1].split(", "))
        if passante:
            # o chicote da porta e o interruptor atravessam o furo (com passa-fio) da estrutura interna da porta
            linha(ident, "abertura", pid, 0.0, "acoplada", "chicote e interruptor passam pelo furo da estrutura da porta")
            continue
        linha(ident, "abertura", pid, 0.0, "conflito", f"toca a {fracao:.0%} do curso: reduzir o ângulo{quem}")
    for a, fracao, chapa in abertas:
        if a["id"] == "capo" and fracao == 1:
            for pid in ("filtro_ar", "radiador"):
                f, _ = folga_capo(solidos[pid], chapa)
                if f is None:
                    print(f"[aberto] capô a 100%: fora da vertical de {pid}")
                    continue
                linha("capo", "abertura", pid, f, "ok" if f > 0 else "conflito", "" if f > 0 else "capô abaixo da peça")
                print(f"[aberto] capô a 100%: {f:.0f} mm acima de {pid}")

    if corpo_nome == "paineis":
        verificar_explodida(solidos_painel, paineis, linha)
        verificar_acabamento(solidos_painel, paineis, solidos, linha)
        verificar_interior(solidos_painel, paineis, solidos, linha)
        poses = poses_do_app()
        verificar_mecanica20(solidos_painel, paineis, solidos, linha, poses)
        verificar_mecanica20(solidos_painel, paineis, solidos, linha, poses, ELETRICA_GLB, SISTEMAS_ELETRICA, "eletrica21",
                           (SAIDA / "acabamento_ext.glb", SAIDA / "interior_ext.glb", MECANICA_GLB))

    if corpo_nome in ("lataria", "paineis"):
        poses = poses_do_app()
        for (a, b), onde in sorted(varrer_movimento(solidos, corpo, poses["casos"], poses["barraX"]).items()):
            motivo = articulada(a, b)
            # o caso mais brando em que o toque aparece diz quanto o curso aguenta
            brando = min(onde, key=lambda c: abs(c["volante"]) / 540 + sum(map(abs, c["cursos"].values())) / 80)
            linha(a, "movimento", b, 0.0, "articulada" if motivo else "colide",
                  motivo or f"{len(onde)} casos; o mais brando: {descrever(brando)}")

        for a, b, caso in verificar_freios(solidos, corpo, poses["freios"]):
            linha(a, "freios", b, 0.0, "colide", caso)

        for a, b, caso in verificar_auxiliares(solidos, corpo, poses["auxiliares"]):
            linha(a, "auxiliares", b, 0.0, "colide", caso)

    SAIDA.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "tipo", "outra", "folga_mm", "situacao", "ajuste"])
        w.writeheader()
        w.writerows(linhas)

    ruins = [l for l in linhas if l["situacao"] in ("penetra", "conflito", "fora", "colide")]
    for l in ruins:
        print(f"[problema] {l['id']} | {l['tipo']} | {l['outra']} | {l['folga_mm']} | {l['ajuste']}")
    for l in linhas:
        if l["situacao"] == "acoplada":
            print(f"[acoplada] {l['id']} + {l['outra']}: {l['ajuste']}")

    # pilha do motor: folga embaixo (cárter × limite da travessa) e em cima (capô − 30 mm)
    baixo = min(solidos[p].mn.y for p in MOTOR) - y_min
    cima, quem = min((folga_capo(solidos[p], corpo)[0] - FOLGA_CAPO, p) for p in MOTOR)
    print(f"[motor] folga embaixo {baixo:.3f} mm (limite y={y_min:.0f}); folga sob capô−30 {cima:.3f} mm ({quem}); "
          f"para centralizar, mover o conjunto {(cima - baixo) / 2:+.1f} mm em y")
    for p in sorted(MOTOR | {"radiador", "bateria"}):
        f, _ = folga_capo(solidos[p], corpo)
        print(f"[capo] {p}: {f:.3f} mm  y {solidos[p].mn.y:.1f}..{solidos[p].mx.y:.1f}")
    conta = {k: sum(l["situacao"] == k for l in linhas) for k in ("penetra", "conflito", "fora", "colide", "acoplada", "articulada", "na_chapa", "so_caixa")}
    print(f"[ok] {len(linhas)} linhas em {saida}: {conta}")
    return 1 if ruins else 0


def main():
    return max(verificar(c) for c in corpos_pedidos())


if __name__ == "__main__":
    try:
        codigo = main()
    except Exception:
        import traceback

        traceback.print_exc()
        codigo = 2
    sys.exit(codigo)
