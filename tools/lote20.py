"""Lote 20: mecânica restante — suspensão traseira (buchas, isoladores e batentes), arrefecimento, escapamento, combustível,
ar-condicionado C64 e direção hidráulica N40.

Uso:  python pecas_cad/gerar_todas.py --pecas compressor_ar,polia_compressor_ar,embreagem_compressor_ar,bomba_direcao_hidraulica,
                                              polia_bomba_direcao,camara_termostato,valvula_termostatica,corpo_camara_termostato,reservatorio_expansao
      python tools/lote20.py              formas (data/mecanica20.json) e os sistemas em data/parts.json
      node tools/lote20_exportar.mjs      mede cada forma (limites) e escreve blender/_check/mecanica20_ext.glb
      python tools/lote20.py              de novo, com os limites
      NAO_GRAVAR_PARTS=1 blender -b -t 2 -P blender/gerar_pecas.py   (as peças de malha) e npm run otimizar-glb

Duas famílias de peça:
  * fundidas e usinadas (compressor, polias, embreagem, bomba da direção, câmara do termostato, válvula, corpo, reservatório de
    expansão): malhas build123d em pecas_cad/ -> STL -> glb; aqui entram só o geo (caixa medida no manifesto) e o glb;
  * chapas, borrachas, tubos e perfis: primitivas de src/acabamento_geom.ts (em mm, referencial do carro, só o lado E; o D é o espelho),
    com `anim` por grupo para o que se mexe (boia do tanque, ventilador do evaporador).
O catálogo (data/catalogo_gm.json, privado) só confere os números: o JSON gravado traz só números e itens. O número GM só é ligado
quando, entre os itens que aplicam ao carro, a descrição e o lado dão UM número; nenhuma peça nova é "confirmada": todas `estimado`.
"""
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import _dados as D  # noqa: E402
import lote18 as L  # noqa: E402

R = L.R
PARTS = L.PARTS
SAIDA = R / "data" / "mecanica20.json"
LINHAS = R / "data" / "linhas.json"
MANIFESTO = json.loads((R / "pecas_cad" / "out" / "manifesto.json").read_text(encoding="utf-8"))
ANT = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {"limites": {}}
LIMITES = ANT.get("limites", {})
caixa, cil, esfera, rev, ext = L.caixa, L.cil, L.esfera, L.rev, L.ext
pn_unico, item_ref, ponto, lados = L.pn_unico, L.item_ref, L.ponto, L.lados

SISTEMAS = {
    "susp_tras_borrachas": "Suspensão traseira: buchas, isoladores e batentes",
    "arrefecimento": "Arrefecimento",
    "escapamento_fixacao": "Escapamento: juntas, cintas e braçadeiras",
    "combustivel": "Combustível",
    "ar_condicionado": "Ar-condicionado",
    "direcao_hidraulica": "Direção hidráulica",
}
# o lote 21 põe o acumulador do A/C no sistema do ar-condicionado e a forma dele neste mecanica20.json (o app lê as formas da mecânica
# de um arquivo só): o lote 20 deixa as duas coisas como estão
IDS_DE_OUTROS_LOTES = ("acumulador_ac", "bomba_oleo", "pescador_oleo", "valvula_alivio_oleo", "conexao_filtro_oleo", "tubo_vareta_oleo",
                       "vareta_oleo", "galerias_oleo", "junta_cabecote", "junta_tampa_valvulas", "junta_carter", "junta_coletores",
                       "retentor_dianteiro", "retentor_traseiro", "guias_valvulas", "pratos_mola_valvula", "travas_valvula",
                       "prisioneiros_balancim", "porcas_balancim", "valvula_pcv", "mangueira_pcv")  # os do lote 23
# ids que este gerador pode tirar do parts.json sem erro; nenhum
REMOCOES_ESPERADAS = set()
PECAS = []  # procedurais
MALHAS = []  # build123d
RAD = math.pi / 180


EXTRA_FUNCAO = {'isolador_sup_mola_e': 'Sem ele a espira bateria metal contra metal a cada buraco. Com o tempo a borracha endurece e a mola passa a estalar ao subir e descer.', 'batente_mola_e': 'Quando a roda sobe demais ele encosta no eixo e vai endurecendo aos poucos. Assim a mola não fecha de uma vez e o eixo não bate na carroceria.', 'bucha_sup_amort_e': 'A borracha deixa a ponta inclinar quando o eixo sobe de um lado só. Folga ou rachadura nela aparece como batida seca na traseira.', 'bucha_braco_inf_dian_e': 'É por ela que o braço gira quando o eixo sobe e desce. Quando cede, o eixo anda para os lados e o carro perde a estabilidade em curva.', 'bucha_braco_sup_dian_e': 'O braço superior controla o giro do eixo na frenagem e na arrancada. A bucha mole deixa o diferencial se mexer mais do que devia.', 'bucha_braco_sup_tras_e': 'Como o suporte é do eixo, ela sobe e desce junto com ele. Trabalha torcida toda vez que as duas rodas se movem de forma diferente.', 'bucha_barra_lateral_chassi': 'A outra ponta fica no eixo, e a barra faz o papel de limitar o balanço lateral. Aqui o catálogo não traz uma barra Panhard própria.', 'defletor_radiador': 'Sem ele o ventilador puxa ar do espaço em volta e não só pela colmeia. Por isso o rendimento do arrefecimento cai muito se ele estiver quebrado ou faltando.', 'tampa_radiador': 'Ela abre uma válvula de alívio quando a pressão passa do limite e outra deixa o ar voltar quando o líquido esfria. Nunca se abre com o motor quente.', 'suporte_radiador_e': 'Os dois coxins seguram o radiador pela base e deixam as vibrações do motor longe da colmeia. Borracha gasta faz o radiador balançar e trinca os bocais.', 'camara_termostato': 'Aparafusada na frente do cabeçote, é por ela que a água quente sai em direção ao radiador. Também tem a saída pequena do circuito curto, que volta direto para a bomba.', 'valvula_termostatica': 'Uma cera dentro dela dilata com o calor e empurra a válvula para cima, em torno dos 82 °C. Fechada, a água faz o circuito curto e o motor esquenta mais depressa.', 'corpo_camara_termostato': 'Fecha a câmara por cima e leva o bocal da mangueira superior. É por ele que a água quente, depois de passar pela válvula aberta, segue para o radiador.', 'junta_flange_escape': 'É uma junta metálica fina que se deforma ao apertar os parafusos. Vazamento aqui aparece como chiado e cheiro de gás perto do motor.', 'suspensor_silenciador': 'Os suspensores de borracha deixam o silenciador balançar sem passar a vibração ao assoalho. Se rasgam, o escape cai e arrasta no chão.', 'cinta_silenciador': 'A cinta abraça o corpo do silenciador e o prende ao suspensor. Ela é de chapa e enferruja primeiro por causa da umidade que o escape condensa.', 'bracadeira_u_escape': 'Dois parafusos apertam o tubo contra a sela e fecham a emenda entre os trechos. Se afrouxa, o escape fica mais barulhento e solta fumaça na emenda.', 'gargalo_combustivel': 'Leva o álcool do bocal na lateral até o tanque e tem um respiro que deixa o ar sair enquanto abastece. Entupido, o bico da bomba desarma a todo momento.', 'tampa_combustivel': 'Veda o bocal e impede que o álcool respingue ou evapore no uso. É fechada por uma rosca curta que trava com um quarto de volta.', 'suporte_compressor_ar': 'É uma chapa presa no bloco que mantém o compressor alinhado com a polia da manivela. Um furo oblongo permite esticar a correia.', 'correia_compressor_ar': 'Dois canais em V dão aderência na polia da manivela e na do compressor. Frouxa, ela patina e o ar do carro sai morno.', 'suporte_condensador_e': 'Prendem o condensador na frente do radiador, com borracha nos pontos de apoio. Assim ele aguenta as pancadas da estrada sem rachar os tubos.', 'defletor_condensador_e': 'A tira de borracha tapa a folga entre a colmeia e a carroceria. O ar então passa pela colmeia e não pelas laterais.', 'caixa_evaporador_entrada': 'Recebe o ar do ventilador e o encaminha para a colmeia do evaporador. Fica sob o painel, no lado do passageiro.', 'caixa_evaporador_saida': 'Depois de gelado, o ar sai por aqui e vai para as saídas do painel. A caixa também tem um dreno que joga fora a água condensada.', 'motor_ventilador_evaporador': 'Gira o rotor que sopra ar pela colmeia gelada. Sua velocidade muda com a chave do painel e só tem corrente com a ignição ligada.', 'tubo_expansao': 'Estreita o caminho do fluido em alta pressão, que se expande e esfria ao chegar no evaporador. Um filtro de tela evita que sujeira entupa o orifício.', 'polia_compressor_ar': 'Ela gira solta no mancal sempre que o motor funciona. Só quando a embreagem aperta o prato contra ela o eixo do compressor passa a girar.', 'embreagem_compressor_ar': 'Uma bobina magnética puxa o prato contra a polia e liga o compressor. Sem corrente o prato volta e o compressor para, mesmo com o motor girando.', 'suporte_bomba_direcao': 'Prende a bomba no bloco e deixa um pequeno ajuste para esticar a correia. A chapa tem de ser rígida: se flexiona, a correia perde tensão.', 'correia_bomba_direcao': 'Ela liga a polia da manivela à da bomba por dois canais. Se patina, a direção fica pesada principalmente com o carro parado.', 'polia_bomba_direcao': 'A polia de dois canais é prensada no eixo da bomba, que gira o tempo todo com o motor. A bomba só ganha pressão quando a direção é esterçada.'}


def montar(pid, nome, sistema, secao, pn, pn_d, itens, pontos, funcao, hospedeiro, espelhar):
    lado_e = pid.endswith("_e")
    d = {"id": pid, "nome": nome, "sistema": sistema, "secao_gm": secao}
    if pn:
        d["pn_gm"] = [pn[0]]
        itens = [pn[1]] + [i for i in (itens or []) if i != pn[1]] if pn[1] else itens
    if lado_e:
        d["pn_gm_d"] = [pn_d[0]] if pn_d else []
        if pn_d and pn_d[1]:
            itens = (itens or []) + [i for i in [pn_d[1]] if i not in (itens or [])]
    itens = [i for i in (itens or []) if i]
    if itens:
        d["itens_gm"] = itens
    if pontos:
        d["pontos_fixacao"] = pontos
    if funcao:
        d["funcao"] = funcao if pid not in EXTRA_FUNCAO else funcao.rstrip(" .") + ". " + EXTRA_FUNCAO[pid]
    elif pid in EXTRA_FUNCAO:
        d["funcao"] = EXTRA_FUNCAO[pid]
    # `hospedeiro` só serve às peças da carroceria (herdam etapa e explode do painel); a mecânica sai pelo explode do sistema
    d["espelhar"] = lado_e if espelhar is None else espelhar
    return d


def peca(pid, nome, sistema, secao, prims, *, pn=None, pn_d=None, itens=None, pontos=None, espelhar=None, funcao=None, anim=None,
         hospedeiro=None):
    d = montar(pid, nome, sistema, secao, pn, pn_d, itens, pontos, funcao, hospedeiro, espelhar)
    d["prims"] = prims
    if anim:
        d["anim"] = anim
    PECAS.append(d)
    return d


def malha(pid, nome, sistema, secao, pos, *, pn=None, itens=None, pontos=None, funcao=None, hospedeiro=None):
    """Peça de malha CAD: geo = caixa do STL (pecas_cad/out/manifesto.json) no referencial local com origem em `pos`."""
    m = MANIFESTO[pid]
    dim = [round(v, 3) for v in m["dim"]]
    centro = [round((a + b) / 2, 3) for a, b in zip(m["min"], m["max"])]
    d = montar(pid, nome, sistema, secao, pn, None, itens, pontos, funcao, hospedeiro, False)
    d["geo"] = {"tipo": "box", "dim": dim, "pos": list(pos), "envelope": {"dim": dim, "centro": centro}}
    d["glb"] = f"opala.glb#{pid}"
    d["glb_transform"] = "node"
    d["estimado"] = True
    MALHAS.append(d)
    return d


def g(prim, grupo):
    prim["g"] = grupo
    return prim


def rot(fonte, c, eixo, de, ate):
    return {"fonte": fonte, "rot": {"c": [round(v, 1) for v in c], "eixo": eixo, "de": de, "ate": ate}}


def desl(fonte, de, ate):
    return {"fonte": fonte, "desl": {"de": de, "ate": ate}}


def somar(a, b):
    return [x + y for x, y in zip(a, b)]


# ======================================================================= 1. Suspensão traseira (fig. 275)
ST = "Suspensão traseira"
SS = "susp_tras_borrachas"
XM, ZM = -1333.5, -520.0  # eixo da mola E
XA, ZA = -1213.5, -560.0  # eixo do amortecedor E
peca("isolador_sup_mola_e", "Isolador superior da mola traseira E", SS, ST,
     [cil([XM, 620, ZM], [XM, 634, ZM], 70, "borracha", ri=42)],
     pn=pn_unico(ST, r"ISOLADOR superior da mola", item=9), hospedeiro="mola_tras_e",
     funcao="Anel de borracha entre a espira de cima da mola e a carroceria: isola o ruído e centra a mola no assento.")
peca("isolador_inf_mola_e", "Isolador inferior da mola traseira E", SS, ST,
     [cil([XM, 334, ZM], [XM, 342, ZM], 70, "borracha", ri=45)],
     itens=[item_ref(ST, r"ISOLADOR inferior da mola", 11)], hospedeiro="mola_tras_e",
     funcao="Anel de borracha sob a mola, no assento do eixo; acompanha o eixo quando a suspensão trabalha. O catálogo traz dois números, então o número não é ligado.")
batente = [[26, 0], [26, 8], [20, 10], [26, 14], [26, 24], [20, 26], [26, 30], [24, 42], [17, 54], [15, 60]]
peca("batente_mola_e", "Batente de fim de curso (mola dissipadora) E", SS, ST,
     [rev([XM, 620, ZM], [0, -1, 0], batente, "borracha", seg=20)],
     pn=pn_unico(ST, r"MOLA do amortecedor traseiro", item=5), hospedeiro="mola_tras_e",
     funcao="Bloco de borracha celular preso à carroceria, dentro da mola: no fim do curso para cima ele é comprimido antes de a suspensão bater no limite.")
for lado in (0,):
    peca("bucha_sup_amort_e", "Bucha superior do amortecedor traseiro E", SS, ST,
         [cil([XA - 20, 636, ZA], [XA + 20, 636, ZA], 16, "borracha", ri=7)],
         pn=pn_unico(ST, r"BUCHA traseiro superior do amortecedor", item=7), hospedeiro="amort_tras_e",
         funcao="Olhal de borracha que prende o amortecedor à carroceria e deixa a ponta inclinar.")
    peca("bucha_inf_amort_e", "Bucha inferior do amortecedor traseiro E", SS, ST,
         [cil([XA - 20, 264, ZA], [XA + 20, 264, ZA], 16, "borracha", ri=7)],
         itens=[item_ref(ST, r"BUCHA traseiro inferior do amortecedor", 2)], hospedeiro="amort_tras_e",
         funcao="Olhal de borracha na base do amortecedor, presa ao eixo. O catálogo traz dois números, então o número não é ligado.")
YB, ZB = 236.5, -520.0
peca("bucha_braco_inf_dian_e", "Bucha dianteira do braço inferior E", SS, ST,
     [cil([-795, YB, ZB - 38], [-795, YB, ZB + 38], 21, "borracha", ri=11)],
     pn=pn_unico(ST, r"BUCHA inferior dianteiro do bra.o", item=23), hospedeiro="braco_ctrl_inf_e",
     funcao="Bucha de borracha no olhal da frente do braço inferior (preso à carroceria): o braço gira em torno dela quando o eixo sobe e desce.")
peca("bucha_braco_inf_tras_e", "Bucha traseira do braço inferior E", SS, ST,
     [cil([-1305, YB, ZB - 38], [-1305, YB, ZB + 38], 21, "borracha", ri=11)],
     itens=[item_ref(ST, r"BUCHA inferior traseiro do bra.o", 22)], hospedeiro="braco_ctrl_inf_e",
     funcao="Bucha de borracha do olhal de trás do braço inferior, no suporte do eixo (acompanha o eixo). O catálogo traz dois números, então o número não é ligado.")
EIXO_SUP = (math.sin(20 * RAD), 0.0, math.cos(20 * RAD))  # o braço superior está girado 20° em y


def olhal(c, r, ri, comp):
    a = [c[i] - EIXO_SUP[i] * comp / 2 for i in range(3)]
    b = [c[i] + EIXO_SUP[i] * comp / 2 for i in range(3)]
    return cil(a, b, r, "borracha", ri=ri)


pn_bsup = pn_unico(ST, r"BUCHA superior do bra.o da suspens", item=13)
peca("bucha_braco_sup_dian_e", "Bucha dianteira do braço superior E", SS, ST, [olhal([-992, 420, -387.5], 17, 8, 56)],
     pn=pn_bsup, hospedeiro="braco_ctrl_sup_e",
     funcao="Bucha do olhal da frente do braço superior, na carroceria; o catálogo dá um número só para as quatro buchas do braço superior.")
peca("bucha_braco_sup_tras_e", "Bucha traseira do braço superior E", SS, ST, [olhal([-1308, 420, -272.5], 17, 8, 56)],
     pn=pn_bsup, hospedeiro="braco_ctrl_sup_e",
     funcao="Bucha do olhal de trás do braço superior, no suporte do eixo (acompanha o eixo).")
peca("bucha_barra_lateral_eixo", "Bucha da barra lateral (ponta do eixo)", SS, ST,
     [cil([-1282, 355, -545], [-1218, 355, -545], 24, "borracha", ri=10)], espelhar=False, hospedeiro="barra_lateral",
     itens=[item_ref(ST, r"BUCHA da barra estabilizadora", 26)],
     funcao="Bucha da ponta da barra lateral no suporte do eixo (acompanha o eixo). O catálogo chama a peça de barra estabilizadora e traz dois números.")
peca("bucha_barra_lateral_chassi", "Bucha da barra lateral (ponta da carroceria)", SS, ST,
     [cil([-1282, 355, 545], [-1218, 355, 545], 24, "borracha", ri=10)], espelhar=False, hospedeiro="barra_lateral",
     itens=[item_ref(ST, r"BUCHA da barra estabilizadora", 26)],
     funcao="Bucha da ponta da barra lateral presa à carroceria: segura o eixo de lado enquanto os braços o deixam subir e descer.")

# ======================================================================= 2. Escapamento (fig. 102)
ES = "Sistema de escapamento do motor"
SE = "escapamento_fixacao"
peca("junta_flange_escape", "Junta do flange do tubo de escape dianteiro", SE, ES,
     [caixa([960, 594.5, -185], [88, 3, 88], "metal")], espelhar=False,
     pn=pn_unico(ES, r"JUNTA do flange do tubo", item=5), hospedeiro="tubo_escape_diant",
     funcao="Chapa de vedação entre o coletor e o flange do tubo dianteiro: sem ela, o gás quente vaza pela junta.")
peca("suspensor_silenciador", "Suspensor (coxim) do silencioso", SE, ES,
     [caixa([-650, 301, -290], [70, 14, 26], "borracha"), caixa([-650, 310, -290], [70, 4, 40], "metal")], espelhar=False,
     pn=pn_unico(ES, r"SUSPENSOR do silencioso", item=7), hospedeiro="silenciador",
     funcao="Borracha que pendura o silencioso no assoalho e deixa o escape vibrar sem passar o ruído à carroceria.")
peca("cinta_silenciador", "Cinta inferior do silencioso", SE, ES,
     [caixa([-650, 151, -290], [60, 6, 250], "metal"), caixa([-650, 222, -417], [60, 144, 4], "metal"), caixa([-650, 222, -163], [60, 144, 4], "metal")],
     espelhar=False, pn=pn_unico(ES, r"CINTA inferior do silencioso", item=9), hospedeiro="silenciador",
     funcao="Cinta de aço que abraça o silencioso por baixo e sobe nas laterais até o suspensor.")
peca("bracadeira_u_escape", "Braçadeira (U) do tubo no silencioso", SE, ES,
     [cil([-244, 226, -289], [-232, 226, -289], 37, "metal", ri=28.5), caixa([-238, 192, -289], [24, 8, 30], "metal")],
     espelhar=False, pn=pn_unico(ES, r"BRA.ADEIRA do tubo de descarga", item=15), hospedeiro="silenciador",
     funcao="Braçadeira em U que aperta a ponta do tubo dentro do silencioso; o selo é feito só pelo aperto.")

# ======================================================================= 3. Combustível (figs. 59, 64, 66)
RC = "Reservatório de combustível"
MC = "Medidor de combustível do reservatório"
SC = "combustivel"
PIV = [-2040.0, 493.0, -90.0]  # eixo da haste da boia
BOIA_BRACO = [-2090.0, 493.0, -90.0]
peca("boia_combustivel", "Medidor de gasolina (boia e haste)", SC, MC,
     [g(cil([PIV[0], PIV[1], PIV[2]], [BOIA_BRACO[0] + 16, PIV[1], PIV[2]], 2.5, "metal"), "boia"),
      g(cil([BOIA_BRACO[0], PIV[1] - 6, PIV[2]], [BOIA_BRACO[0], PIV[1] + 6, PIV[2]], 20, "plastico"), "boia"),
      g(cil([PIV[0], PIV[1], PIV[2] - 6], [PIV[0], PIV[1], PIV[2] + 6], 4, "metal"), "boia")],
     espelhar=False, anim={"boia": {"transf": [rot("boia_nivel", PIV, [0, 0, -1], -38.0, 34.0)]}},
     funcao="A boia flutua no combustível e a haste gira com o nível; a ponta da haste corre sobre um reostato e o ponteiro do painel lê essa resistência.")
peca("unidade_medidor_combustivel", "Unidade do medidor de combustível (no tanque)", SC, MC,
     [cil([PIV[0], 726, PIV[2]], [PIV[0], 731, PIV[2]], 42, "metal"), cil([PIV[0], 500, PIV[2]], [PIV[0], 731, PIV[2]], 5, "metal"),
      caixa([PIV[0], 494, PIV[2]], [26, 26, 18], "plastico"), caixa([PIV[0] + 30, 733, PIV[2]], [24, 8, 14], "plastico")],
     espelhar=False, itens=[item_ref(MC, r"MEDIDOR de combust", 1), item_ref(MC, r"GUARNI", 2)], hospedeiro="tanque",
     funcao="Flange presa ao tanque que leva a haste da boia e o reostato; o medidor do painel mede a corrente que passa por ele. O catálogo traz um número para o tanque de 65 L e outro para o de 84 L, então o número não é ligado.")
# bocal de abastecimento atrás da placa traseira basculante (confirmado no carro): o gargalo sai da parte de cima da traseira do tanque (x -2528),
# desce pelo furo do painel traseiro e do para-choque e termina com a tampa 9 mm à frente da placa (x -2655), que gira para baixo e dá acesso a ela
PLACA = [-2657.0, 470.0, 0.0]  # centro da placa de licença (400 x 130 mm), na face de trás do para-choque
PIVO_PLACA = [-2657.0, PLACA[1] - 65.0, 0.0]  # dobradiça na borda de baixo, eixo transversal (z)
peca("gargalo_combustivel", "Gargalo e mangueira de abastecimento", SC, RC,
     [cil([-2528, 640, 0], [-2556, 596, 0], 24, "borracha", ri=18), cil([-2556, 596, 0], [-2590, 536, 0], 24, "borracha", ri=18),
      cil([-2590, 536, 0], [-2612, 472, 0], 24, "borracha", ri=18), cil([-2612, 470, 0], [-2636, 470, 0], 28, "metal", ri=20), cil([-2636, 470, 0], [-2640, 470, 0], 34, "metal", ri=20)],
     espelhar=False, pn=pn_unico(RC, r"GARGALO do reservat", item=15), hospedeiro="tanque",
     itens=[item_ref(RC, r"BRA.ADEIRA da mangueira do gargalo", 14), item_ref(RC, r"VEDADOR do gargalo", 16)],
     funcao="Tubo que leva o combustível do bico do posto ao tanque: mangueira de borracha na saída do tanque e bocal de chapa no centro da traseira, atrás da placa de licença basculante (a placa abre para dar acesso à tampa).")
peca("tampa_combustivel", "Tampa do bocal de combustível", SC, RC,
     [cil([-2640, 470, 0], [-2646, 470, 0], 38, "metal"), caixa([-2646, 470, 0], [4, 12, 56], "metal")],
     espelhar=False, hospedeiro="gargalo_combustivel",
     funcao="Fecha o bocal com vedação; não está nas figuras do catálogo consultadas, por isso a forma e o número são estimados.")
PLACA_ANIM = {"placa": {"transf": [rot("placa_traseira", PIVO_PLACA, [0, 0, 1], 0.0, 85.0)]}}  # +z: a borda de cima vai para trás e a placa deita (a face de fora olha para baixo)
peca("placa_traseira_basculante", "Placa de licença traseira basculante", SC, RC,
     [g(caixa(PLACA, [4, 130, 400], "metal"), "placa"), g(caixa([PLACA[0] + 1.0, PLACA[1], 0.0], [2, 118, 388], "marca"), "placa"),
      g(caixa([PLACA[0] + 1.0, PLACA[1] - 62.0, -150.0], [8, 6, 30], "ferro"), "placa"), g(caixa([PLACA[0] + 1.0, PLACA[1] - 62.0, 150.0], [8, 6, 30], "ferro"), "placa"),
      caixa([PLACA[0] + 6.0, PIVO_PLACA[1] - 3.0, -150.0], [8, 8, 40], "ferro"), caixa([PLACA[0] + 6.0, PIVO_PLACA[1] - 3.0, 150.0], [8, 8, 40], "ferro")],
     espelhar=False, hospedeiro="tampa_combustivel", anim=PLACA_ANIM,
     funcao="A placa de licença não é fixa: gira para baixo em duas dobradiças na borda de baixo e deixa à mostra a tampa do bocal de combustível, que fica logo atrás dela. A forma é estimada (a placa lisa, sem caracteres).")
peca("filtro_combustivel", "Filtro de combustível", SC, "Linha do combustível",
     [cil([880, 560, 262], [880, 560, 318], 16, "translucido"), cil([880, 560, 258], [880, 560, 264], 17, "latao"), cil([880, 560, 316], [880, 560, 322], 17, "latao"),
      cil([862, 560, 290], [880, 560, 290], 4.5, "latao"), cil([880, 560, 290], [902, 560, 290], 4.5, "latao")],
     espelhar=False, funcao="Retém a sujeira e a água antes do carburador; o corpo é transparente para ver o estado do elemento. Não consta nas figuras do catálogo consultadas, então a forma e a posição são estimadas.")

# ======================================================================= 4. Arrefecimento (figs. 22, 25, 27)
RR = "Radiador - defletor e mangueiras"
AR = "Arrefecimento do motor"
SA = "arrefecimento"
CENTRO_Y = 583.4  # eixo do ventilador
X_VENT = 1620.0
# defletor (cobertura do ventilador): anel em volta das pás (x 1606 a 1662) e a flange redonda que vai ao radiador; as mangueiras passam por fora dela
peca("defletor_radiador", "Defletor de ar do ventilador (cobertura)", SA, RR,
     [cil([1606, CENTRO_Y, 0], [1662, CENTRO_Y, 0], 240, "plastico", ri=236), cil([1662, CENTRO_Y, 0], [1668, CENTRO_Y, 0], 255, "plastico", ri=236)], espelhar=False,
     pn=pn_unico(RR, r"DEFLETOR de ar do ventilador", item=13), hospedeiro="radiador",
     pontos=[ponto("90354256", [1664, 790, -150], [1, 0, 0], "1/4", 16.0), ponto("90354256", [1664, 790, 150], [1, 0, 0], "1/4", 16.0)],
     funcao="Cobertura em volta do ventilador, presa ao radiador: força o ar a passar pela colmeia em vez de recircular em volta das pás.")
peca("tampa_radiador", "Tampa do radiador (15 libras)", SA, RR,
     [cil([1715, 800, 150], [1715, 808, 150], 28, "metal"), cil([1715, 808, 150], [1715, 816, 150], 20, "metal"), caixa([1715, 820, 150], [10, 6, 40], "metal")],
     espelhar=False, pn=pn_unico(RR, r"TAMPA do gargalo do radiador", item=2), hospedeiro="radiador",
     funcao="Mantém o sistema a cerca de 15 libras: a pressão eleva o ponto de ebulição do líquido; passando do limite, a válvula da tampa sangra para o reservatório de expansão.")
peca("suporte_radiador_e", "Suporte (coxim) inferior do radiador E", SA, RR,
     [caixa([1710, 343, -290], [70, 14, 60], "borracha"), caixa([1710, 331, -290], [90, 8, 80], "metal")],
     pn=pn_unico(RR, r"SUPORTE do radiador", item=4), pn_d=pn_unico(RR, r"SUPORTE do radiador", item=4), hospedeiro="radiador",
     funcao="Coxim de borracha sob o canto do radiador, preso à carroceria: o radiador fica solto de vibração.")
# conjunto da válvula termostática (peças de malha): a câmara fica na frente do cabeçote
TERMO = [1508.0, 700.0, 10.0]
malha("camara_termostato", "Câmara da válvula termostática", SA, AR, TERMO, pn=pn_unico(AR, r"C.MARA da v.lvula termost", item=1),
      hospedeiro="cabecote",
      pontos=[ponto("00122126", [3, 0, -40], [-1, 0, 0], "3/8", 22.0), ponto("00122126", [3, 0, 40], [-1, 0, 0], "3/8", 22.0)],
      funcao="Fundida na frente do cabeçote, guarda a válvula termostática no caminho da água quente; o assento é o anel onde a válvula fecha.")
malha("valvula_termostatica", "Válvula termostática", SA, AR, TERMO, pn=pn_unico(AR, r"V.LVULA termost", item=4), hospedeiro="camara_termostato",
      funcao="A cera do elemento dilata com o calor e empurra o disco para fora do assento por volta de 82 °C: aberta, a água passa ao radiador; fechada, ela só circula no motor pelo by-pass.")
malha("corpo_camara_termostato", "Corpo (tampa) da câmara da válvula", SA, AR, TERMO, pn=pn_unico(AR, r"CORPO da c.mara da v.lvula", item=5), hospedeiro="camara_termostato",
      pontos=[ponto("00179838", [36, 0, -20], [1, 0, 0], "5/16", 20.0), ponto("00179838", [36, 0, 20], [1, 0, 0], "5/16", 20.0)],
      funcao="Fecha a câmara e leva o bocal da mangueira superior do radiador.")
malha("reservatorio_expansao", "Reservatório de expansão", SA, RR, [1660.0, 745.0, -440.0], hospedeiro="radiador",  # do lado do motorista, ao lado do radiador (foto do cofre)
      funcao="Guarda o líquido que dilata com o calor e devolve o que falta ao esfriar. Não consta nas figuras do catálogo consultadas, por isso a posição e a forma são estimadas.")

# ======================================================================= 5. Ar-condicionado C64 (figs. 346, 348)
AC = "Compressor e linha do ar condicionado"
EV = "Montagem do evaporador e condensador do ar condicionado"
SAC = "ar_condicionado"
COMP = [1560.0, 690.0, 190.0]  # na cota da parte de cima do motor (cabeçote y 639 a 765), do lado do passageiro, na frente do cabeçote (foto do cofre)
malha("compressor_ar", "Compressor do ar-condicionado", SAC, AC, COMP, pn=pn_unico(AC, r"COMPRESSOR do ar condicionado", item=1), hospedeiro="bloco",
      funcao="Comprime o gás refrigerante e o empurra ao condensador. Só gira junto com a polia quando a embreagem magnética é acionada: sem ela, a polia roda solta no eixo.")
malha("polia_compressor_ar", "Polia do compressor do ar-condicionado", SAC, AC, COMP, hospedeiro="compressor_ar",
      funcao="Recebe a correia do virabrequim e gira o tempo todo com o motor, mas solta no eixo do compressor (gira sobre o rolamento).")
malha("embreagem_compressor_ar", "Embreagem magnética do compressor (prato)", SAC, AC, COMP, hospedeiro="compressor_ar",
      funcao="Com o A/C ligado, a bobina atrai o prato contra a polia e o eixo do compressor passa a girar com ela; ao desligar, a mola devolve o prato e deixa a folga de cerca de 3 mm.")
# suporte fixo ao bloco e correia própria (plano x = 1574, ao lado da correia do alternador)
peca("suporte_compressor_ar", "Suporte do compressor do ar-condicionado", SAC, AC,
     [caixa([1515, 690, 134], [8, 118, 72], "metal"), cil([1509, 650, 140], [1514, 650, 140], 9, "metal"), cil([1509, 682, 140], [1514, 682, 140], 9, "metal"),
      caixa([1511, 690, 100], [6, 118, 12], "metal")],  # a aba da chapa dobra sobre a quina do cabeçote (z 98)
     espelhar=False, hospedeiro="cabecote",
     funcao="Chapa presa à frente do cabeçote, na altura da tampa de válvulas, que segura as orelhas do compressor alinhado com a polia da manivela; os parafusos de fixação não constam no catálogo consultado.")


def contorno_correia(c1, r1, c2, r2, x, desvio=None):
    """Casca convexa de dois círculos no plano yz (centros (y, z)): pontos da correia esticada em volta das duas polias."""
    pts = []
    for (cy, cz), r in ((c1, r1), (c2, r2)) + ((desvio,) if desvio else ()):
        for k in range(48):
            a = 2 * math.pi * k / 48
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    pts = sorted(set(pts))

    def cruz(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    baixo, cima = [], []
    for p in pts:
        while len(baixo) >= 2 and cruz(baixo[-2], baixo[-1], p) <= 0:
            baixo.pop()
        baixo.append(p)
    for p in reversed(pts):
        while len(cima) >= 2 and cruz(cima[-2], cima[-1], p) <= 0:
            cima.pop()
        cima.append(p)
    return baixo[:-1] + cima[:-1]


def correia(centro_x, c1, r1, c2, r2, largura=5.5, esp=4.0, desvio=None):
    h = contorno_correia(c1, r1, c2, r2, centro_x, desvio)
    prims = []
    for (y0, z0), (y1, z1) in zip(h, h[1:] + h[:1]):
        comp = math.hypot(y1 - y0, z1 - z0)
        ang = math.degrees(math.atan2(-(y1 - y0), z1 - z0))
        prims.append({"p": "caixa", "c": [centro_x, round((y0 + y1) / 2, 1), round((z0 + z1) / 2, 1)], "d": [largura, esp, round(comp + 0.5, 1)], "r": [round(ang, 1), 0, 0], "m": "borracha"})
    return prims


CRANK = (403.4, 0.0)
X_CORREIA, L_CORREIA = 1575.75, 5.5  # plano e largura das correias do compressor e da direção: à frente da borda da polia da bomba d'água (x 1572) e dentro da vista explodida sem tocar o defletor
peca("correia_compressor_ar", "Correia do compressor do ar-condicionado", SAC, AC, correia(X_CORREIA, CRANK, 80.0, (COMP[1], COMP[2]), 49.0), espelhar=False,
     hospedeiro="compressor_ar", funcao="Liga a polia do virabrequim à do compressor, num plano à frente da correia do alternador.")

# condensador na frente do radiador (x 1753 a 1789)
CX = 1771.0
peca("condensador", "Condensador do ar-condicionado", SAC, EV,
     [caixa([CX, 590, 0], [26, 380, 540], "aluminio"), cil([CX, 400, 288], [CX, 780, 288], 17, "aluminio"), cil([CX, 400, -288], [CX, 780, -288], 17, "aluminio"),
      cil([CX, 432, 288], [CX, 432, 305], 8, "aluminio"), cil([CX, 700, 288], [CX, 700, 300], 5, "aluminio")] +
     [caixa([CX, 590 + dy, 0], [28, 3, 536], "cinza") for dy in range(-170, 180, 34)],
     espelhar=False, pn=pn_unico(EV, r"CONDENSADOR do ar condicionado", item=12), hospedeiro="radiador",
     funcao="Radiador do gás: o ar da frente do carro tira o calor do refrigerante comprimido e o faz condensar. O gás quente entra pelo tubo de baixo e sai líquido por cima, rumo ao tubo de orifício e ao evaporador.")
sup_cd = lados(EV, r"SUPORTE do condensador", item=14)
peca("suporte_condensador_e", "Suporte do condensador E", SAC, EV,
     [caixa([CX, 394, -290], [36, 8, 40], "metal"), caixa([CX - 14, 372, -290], [8, 44, 40], "metal")], pn=sup_cd[0], pn_d=sup_cd[1], hospedeiro="condensador",
     pontos=[ponto("11059621", [CX, 394, -300], [0, 1, 0], "M6", 16.0), ponto("11059621", [CX, 394, -280], [0, 1, 0], "M6", 16.0)],
     funcao="Berço inferior que prende o condensador à carroceria.")
peca("defletor_condensador_e", "Defletor de ar do condensador E (borracha)", SAC, EV,
     [caixa([CX, 590, -312], [40, 380, 4], "borracha")], pn=pn_unico(EV, r"DEFLETOR DE AR do condensador", item=13), hospedeiro="condensador",
     funcao="Tira de borracha na lateral do condensador: impede que o ar contorne a colmeia em vez de passar por ela.")
# unidade do evaporador (no cofre, junto ao painel corta-fogo): serpentina, caixas e ventilador
EVX = (585.0, 668.0)
peca("evaporador", "Evaporador do ar-condicionado", SAC, EV,
     [caixa([626.5, 560, 360], [83, 140, 160], "aluminio"), cil([668, 520, 385], [692, 520, 385], 6, "aluminio"), cil([668, 500, 335], [692, 500, 335], 11, "aluminio")] +
     [caixa([626.5, 560 + dy, 360], [85, 2, 164], "cinza") for dy in range(-60, 70, 20)],
     espelhar=False, pn=pn_unico(EV, r"^EVAPORADOR", item=1), hospedeiro="painel_corta_fogo",
     funcao="Serpentina onde o refrigerante líquido evapora e rouba calor do ar da cabine; o ventilador a atravessa e o ar sai frio. O gás sai por baixo, a caminho do compressor.")
peca("caixa_evaporador_entrada", "Caixa de entrada do evaporador", SAC, EV,
     [caixa([590, 638, 360], [50, 4, 180], "plastico"), caixa([590, 482, 360], [50, 4, 180], "plastico"), caixa([590, 560, 272], [50, 160, 4], "plastico"),
      caixa([590, 560, 448], [50, 160, 4], "plastico"), caixa([567, 560, 360], [4, 160, 180], "plastico")],
     espelhar=False, pn=pn_unico(EV, r"CAIXA de entrada do evaporador", item=3), hospedeiro="painel_corta_fogo",
     funcao="Metade da caixa de ar que recebe a corrente do ventilador e a distribui sobre a face do evaporador.")
peca("caixa_evaporador_saida", "Caixa de saída do evaporador", SAC, EV,
     [caixa([644, 638, 360], [56, 4, 180], "plastico"), caixa([644, 482, 360], [56, 4, 180], "plastico"), caixa([644, 560, 272], [56, 160, 4], "plastico"),
      caixa([644, 560, 448], [56, 160, 4], "plastico")],
     espelhar=False, pn=pn_unico(EV, r"CAIXA da sa.da do evaporador", item=2), hospedeiro="painel_corta_fogo",
     funcao="Metade da caixa que leva o ar já resfriado à cabine.")
pa_vent = [590.0, 560.0]
pas = [g(caixa([pa_vent[0] + 38 * math.cos(k * math.pi / 6), pa_vent[1] + 38 * math.sin(k * math.pi / 6), 480], [4, 24, 36], "plastico", r=[0, 0, round(k * 30 + 90, 1)]), "rotor") for k in range(12)]
peca("motor_ventilador_evaporador", "Motor e ventilador do evaporador", SAC, EV,
     [cil([590, 560, 452], [590, 560, 508], 60, "plastico", ri=57), cil([590, 560, 508], [590, 560, 540], 26, "metal"), g(cil([590, 560, 458], [590, 560, 502], 18, "metal"), "rotor")] + pas,
     espelhar=False, pn=pn_unico(EV, r"MOTOR E VENTILADOR do evaporador", item=8), hospedeiro="painel_corta_fogo",
     anim={"rotor": {"transf": [rot("fase_evaporador", [pa_vent[0], pa_vent[1], 480.0], [0, 0, 1], 0.0, 360.0)]}},
     funcao="Ventilador centrífugo que sopra o ar pelo evaporador; só recebe corrente com o A/C ligado.")
peca("tubo_expansao", "Tubo de expansão (orifício calibrado)", SAC, EV,
     [cil([692, 520, 385], [724, 520, 385], 6, "latao"), cil([706, 520, 385], [710, 520, 385], 8, "borracha")],
     espelhar=False, pn=pn_unico(EV, r"TUBO de expans", item=5), hospedeiro="evaporador",
     funcao="Um orifício calibrado no fim da linha de líquido: o refrigerante passa dele ao evaporador e despressuriza, esfriando de uma vez.")

# ======================================================================= 6. Direção hidráulica N40 (fig. 235)
BD = "Bomba da direção hidráulica"
SD = "direcao_hidraulica"
BOMBA = [1542.0, 560.0, -355.0]
malha("bomba_direcao_hidraulica", "Bomba da direção hidráulica (palhetas)", SD, BD, BOMBA, hospedeiro="bloco",
      itens=[item_ref(BD, r"BOMBA da dire", 1)],
      funcao="Bomba de palhetas movida pela correia: empurra o óleo a pressão para a caixa de direção, onde ele ajuda o movimento da cremalheira. O catálogo traz dois números para a bomba, então o número não é ligado.")
malha("polia_bomba_direcao", "Polia da bomba da direção", SD, BD, BOMBA, pn=pn_unico(BD, r"POLIA da bomba da dire", item=9), hospedeiro="bomba_direcao_hidraulica",
      funcao="Gira com o virabrequim pela correia e leva o eixo da bomba.")
peca("suporte_bomba_direcao", "Suporte da bomba da direção hidráulica", SD, BD,
     [caixa([1506, 614, -281], [8, 52, 74], "metal")], espelhar=False, pn=pn_unico(BD, r"SUPORTE da bomba", item=None), hospedeiro="bloco",
     funcao="Chapa que prende a bomba à frente do bloco; o braço de ajuste dá a tensão da correia.")
peca("reservatorio_direcao", "Reservatório do óleo da direção hidráulica", SD, BD,
     [cil([BOMBA[0], 608, BOMBA[2]], [BOMBA[0], 688, BOMBA[2]], 35, "plastico"), cil([BOMBA[0], 688, BOMBA[2]], [BOMBA[0], 700, BOMBA[2]], 38, "metal"),
      cil([BOMBA[0], 700, BOMBA[2]], [BOMBA[0], 718, BOMBA[2]], 3, "metal"),
      cil([BOMBA[0] - 22, 625, BOMBA[2]], [BOMBA[0] - 53, 625, BOMBA[2]], 9, "plastico"),  # saída para a sucção da bomba (mangueira de 18 mm)
      cil([BOMBA[0] + 18, 670, BOMBA[2]], [BOMBA[0] + 49, 670, BOMBA[2]], 7, "plastico")],  # retorno da caixa (mangueira de 14 mm)
     espelhar=False, hospedeiro="bomba_direcao_hidraulica",
     funcao="Guarda o óleo da direção sobre a bomba; a vareta da tampa mostra o nível. Não consta nas figuras do catálogo consultadas, então a forma é estimada.")
peca("correia_bomba_direcao", "Correia da bomba da direção hidráulica", SD, BD, correia(X_CORREIA, CRANK, 80.0, (BOMBA[1], BOMBA[2]), 48.0, desvio=((450.0, -240.0), 43.0)), espelhar=False,
     pn=pn_unico(BD, r"CORREIA", item=None), hospedeiro="bomba_direcao_hidraulica",
     funcao="Liga a polia do virabrequim à da bomba da direção, no mesmo plano da correia do compressor.")


# ---------------------------------------------------------------- pontos de fixação, escrita
def peca_json(p):
    pid = p["id"]
    d = {"id": pid, "nome": p["nome"]}
    pontos = p.get("pontos_fixacao")
    if "geo" in p:  # malha
        geo = p["geo"]
        pos = geo["pos"]
    else:
        lim = LIMITES.get(pid)
        if lim:
            mn, mx = lim["min"], lim["max"]
            pos = [round((a_ + b_) / 2, 3) for a_, b_ in zip(mn, mx)]
            dim = [round(max(b_ - a_, 1.0), 3) for a_, b_ in zip(mn, mx)]
        else:
            pos, dim = [0.0, 700.0, 0.0], [100.0, 100.0, 100.0]
        geo = {"tipo": "box", "dim": dim, "pos": pos}
    if pontos:
        # em relação a geo.pos: as peças de malha já trazem o ponto no referencial do STL; as procedurais, no do carro
        ref = [0, 0, 0] if "geo" in p else pos
        d["pontos_fixacao"] = [dict(q, pos=[round(c - o, 1) for c, o in zip(q["pos"], ref)]) for q in pontos]
    for k in ("pn_gm", "pn_gm_d", "itens_gm", "funcao"):
        if k in p:
            d[k] = p[k]
    d["geo"] = geo
    d["espelhar"] = p["espelhar"]
    if "forma" not in p and "glb" in p:
        d["glb"] = p["glb"]
        d["glb_transform"] = p["glb_transform"]
    if "geo" not in p:
        d["forma"] = pid
    d["estimado"] = True
    d["secao_gm"] = p["secao_gm"]
    return d


def ajustar_mangueiras(parts):
    """As mangueiras do radiador foram refeitas (pecas_cad/mangueiras.py): a caixa do STL entra no geo e no envelope."""
    m = MANIFESTO["mangueiras"]
    dim = [round(v, 3) for v in m["dim"]]
    centro = [round((lo + hi) / 2, 3) for lo, hi in zip(m["min"], m["max"])]
    geo = D.todas(parts)["mangueiras"]["geo"]
    geo["dim"] = dim
    geo["envelope"]["dim"] = dim
    geo["envelope"]["centro"] = centro


def escrever_parts(novas_por_sistema, patches):
    """Os 6 sistemas de SISTEMAS são deste gerador (menos as peças de IDS_DE_OUTROS_LOTES): troca as peças deles no lugar
    (ou no fim) e não toca nos outros sistemas."""
    parts = D.ler_parts()
    for sid, nome in SISTEMAS.items():
        if novas_por_sistema.get(sid) or D.sistema(parts, sid):
            D.trocar_pecas(parts, sid, nome, novas_por_sistema.get(sid, []), exclusivo=True, manter=IDS_DE_OUTROS_LOTES)
    # peças que já existiam: ganham a forma procedural (boia), o número GM (bomba de combustível) ou o item da figura
    for pid, campos in patches.items():
        D.corrigir(parts, pid, campos)
    ajustar_mangueiras(parts)
    D.gravar_parts(parts)
    D.relatar_removidos(REMOCOES_ESPERADAS)


def ajustar_linhas():
    """Troca os componentes estimados do 16c pelas peças reais e liga as linhas aos novos pontos de conexão."""
    d = D.ler(LINHAS)
    for c in ("bomba_direcao", "reservatorio_direcao", "compressor_ar", "condensador", "evaporador", "reservatorio_expansao", "filtro_combustivel"):
        d["componentes"].pop(c, None)
    por = {l["id"]: l for l in d["linhas"]}
    for l in d["linhas"]:
        for k in ("origem", "destino"):
            if l[k] == "bomba_direcao":
                l[k] = "bomba_direcao_hidraulica"
    # arrefecimento: a mangueira superior sai do bocal do corpo da câmara; o by-pass, de um bico da câmara à entrada da bomba
    por["arref_superior"]["origem"] = "corpo_camara_termostato"
    por["arref_superior"]["pontos"] = [[1562, 721, -30], [1568, 745, -90], [1572, 785, -160], [1604, 792, -195], [1640, 790, -218], [1690, 792, -240]]
    por["arref_superior"]["isenta"] = ["camara_termostato", "valvula_termostatica"]
    por["arref_bypass"]["origem"] = "camara_termostato"
    por["arref_bypass"]["pontos"] = [[1530, 690, 58], [1538, 672, 62], [1545, 656, 60]]
    por["arref_bypass"]["isenta"] = ["corpo_camara_termostato", "valvula_termostatica"]
    por["arref_reservatorio"]["pontos"] = [[1705, 790, -300], [1700, 778, -322], [1694, 772, -352], [1688, 764, -384]]
    # direção hidráulica: as bocas da bomba nova e do reservatório novo (sobre a bomba)
    por["dh_pressao"]["pontos"][0] = [1564, 522, -418]
    por["dh_succao"]["pontos"] = [[1508, 636, -338], [1496, 612, -343], [1486, 586, -345], [1480, 560, -345]]
    # ar-condicionado: as bocas do compressor novo; o tubo de orifício fica no fim da linha de líquido (a linha já nasce no 16c, sem filtro secador)
    por["ac_descarga"]["pontos"][0] = [1562, 648, 262]
    por["ac_liquido_evaporador"]["isenta"] = ["tubo_expansao"]
    # o fio do medidor termina na unidade do tanque
    por["chicote_C"]["isenta"] = ["tanque", "unidade_medidor_combustivel"]
    # a linha que acompanha o eixo: cabos do freio de mão (a ponta do cabo vai com a alavanca) e o respiro (a ponta do diferencial)
    for k in ("cabo_estac_e", "cabo_estac_d"):
        por[k]["segue"] = "carcaca_eixo"
        por[k]["segue_expoente"] = 0.3  # o cabo passa por baixo do eixo: depois do primeiro ponto, acompanha o eixo quase por inteiro
    por["respiro_diferencial"]["segue"] = "carcaca_eixo"
    por["respiro_diferencial"]["segue_invertido"] = True
    nota21 = "; lote 21 (tools/lote21.py): acumulador na sucção, tubo de orifício no líquido"  # é do lote 21: fica se já estava
    d["gerado_por"] = "tools/lote16c.py; lote 20 (tools/lote20.py) trocou os componentes estimados pelas peças reais" + (nota21 if nota21 in d["gerado_por"] else "")
    D.gravar(LINHAS, d, "i1")


def validar():
    ids = [p["id"] for p in PECAS + MALHAS]
    assert len(ids) == len(set(ids)), "ids repetidos: " + str({i for i in ids if ids.count(i) > 1})
    for p in PECAS:
        grupos = {pr.get("g") for pr in p["prims"]}
        for gname in p.get("anim", {}):
            assert gname in grupos, f"{p['id']}: anim do grupo {gname} sem primitiva"
    for p in MALHAS:
        assert p["id"] in MANIFESTO, p["id"]


def main():
    validar()
    formas = {}
    for p in PECAS:
        f = {"prims": p["prims"]}
        if p.get("anim"):
            f["anim"] = p["anim"]
        formas[p["id"]] = f
    # a boia já era uma peça (eletrica): só ganha a forma; a bomba de combustível ganha o número
    existentes = {"boia_combustivel"}
    novas = {}
    for p in PECAS + MALHAS:
        if p["id"] in existentes:
            continue
        novas.setdefault(p["sistema"], []).append(peca_json(p))
    ordem = {sid: novas.get(sid, []) for sid in SISTEMAS}
    pn_bomba = pn_unico("Linha do combustível", r"BOMBA de combust.vel completa", item=12)
    patches = {"boia_combustivel": {"forma": "boia_combustivel"}}
    if pn_bomba:
        patches["bomba_combustivel"] = {"pn_gm": [pn_bomba[0]]}
    # os campos "sistema" não fazem parte do JSON da peça
    escrever_parts(ordem, patches)
    out = {
        "versao": 1,
        "descricao": "Formas da mecânica do lote 20: primitivas lidas por src/acabamento_geom.ts, em mm, só o lado E (o D é o espelho z -> -z), com a animação por grupo (fontes em src/mecanica20.ts). Geradas por tools/lote20.py; os limites, por tools/lote20_exportar.mjs.",
        "formas": formas,
        "limites": LIMITES,
    }
    for k in IDS_DE_OUTROS_LOTES:
        if k in ANT.get("formas", {}):
            out["formas"][k] = ANT["formas"][k]
    D.gravar(SAIDA, out, "compacto", final=True)
    ajustar_linhas()
    com_pn = sum(1 for p in PECAS + MALHAS if p.get("pn_gm"))
    fix = sum(len(p.get("pontos_fixacao", [])) for p in PECAS + MALHAS)
    print(f"{len(PECAS)} peças procedurais, {len(MALHAS)} de malha; {com_pn} com PN; {fix} pontos de fixação; bomba de combustível: {pn_bomba and pn_bomba[0]}; limites: {len(LIMITES)}/{len(PECAS)}")


if __name__ == "__main__":
    main()
