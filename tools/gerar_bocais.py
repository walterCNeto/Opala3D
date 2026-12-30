"""Bocais de conexão e as linhas presas a eles (data/parts.json, data/linhas.json).

Cada peça com conexão de fluido ganha em parts.json o campo `bocais`: [{id, pos, dir, d, tipo}], com
  pos   a boca (mm), no referencial LOCAL da peça (o do STL: origem em geo.pos, antes de geo.rot; a peça "_d" é o espelho em z da "_e")
  dir   a direção de saída (vetor unitário, para fora da peça)
  d     o diâmetro externo da espiga/rosca/flange (mm)
  tipo  "espiga" (mangueira por cima), "rosca" (porca de tubo rígido ou flexível) ou "flange".
De onde vêm as posições:
  - peças CAD: a lista BOCAIS do próprio script pecas_cad/<id>.py (a boca é o fim da espiga que o script modela; a ponta é a face
    do cilindro). tools/conferir_bocais_malha.py confere, nos STL, que cada boca está na superfície da malha;
  - peças procedurais (condensador, evaporador, tubo de expansão, acumulador, filtro de combustível, reservatório da direção):
    a ponta de uma primitiva da forma em data/mecanica20.json (tabela FORMAS abaixo: índice da primitiva e extremo);
  - componentes de linha (aquecedor, válvula da marcha lenta, só caixas): face da caixa/cilindro (tabela COMPONENTES).
Em linhas.json, `origem` e `destino` das linhas de fluido passam a ser {peca, bocal} (cabos, chicote e respiros ficam com
bocal: null). O traçado começa exatamente na boca de origem, com a tangente igual à direção do bocal nos primeiros 1,5 diâmetros
(quatro pontos colineares), termina do mesmo modo no destino e respeita o raio mínimo; o miolo é uma curva de Hermite (modo
"auto") ou os pontos do miolo que o lote16c já tinha (modo "manter").

Aditivo e idempotente (tools/_dados.py): troca só `bocais` das peças e as pontas/pontos das linhas de LIGACOES; as pontas de
linha que mudaram de peça (ou de sentido) saem em REMOVIDO linhas/<id> esperado para o gerar_tudo aceitar.
Uso: python tools/gerar_bocais.py
"""
import ast
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import _dados as D  # noqa: E402

R = D.R
CAD = R / "pecas_cad"
LINHAS = R / "data" / "linhas.json"
MECANICA = R / "data" / "mecanica20.json"
MANIFESTO_CAD = R / "pecas_cad" / "out" / "manifesto.json"
TIPOS = ("espiga", "rosca", "flange")

# ---------------------------------------------------------------- peças que não são CAD
# peça: [(bocal, forma, índice da primitiva, extremo "a"|"b", tipo)]; a boca é o extremo da primitiva (cilindro) e a saída
# é o eixo dela, para fora; d = 2 r.
FORMAS = {
    "condensador": [("entrada", "condensador", 3, "b", "espiga"), ("saida", "condensador", 4, "b", "espiga")],
    "evaporador": [("entrada_liquido", "evaporador", 1, "b", "espiga"), ("saida", "evaporador", 2, "b", "espiga")],
    "tubo_expansao": [("entrada", "tubo_expansao", 0, "b", "espiga"), ("saida", "tubo_expansao", 0, "a", "espiga")],
    "acumulador_ac": [("entrada", "acumulador_ac", 1, "b", "espiga"), ("saida", "acumulador_ac", 2, "b", "espiga")],
    "filtro_combustivel": [("entrada", "filtro_combustivel", 4, "b", "espiga"), ("saida", "filtro_combustivel", 3, "a", "espiga")],
    "reservatorio_direcao": [("saida", "reservatorio_direcao", 3, "b", "espiga"), ("retorno", "reservatorio_direcao", 4, "b", "espiga")],
}
# componente: [(bocal, pos local à geo.pos nos eixos do carro, direção, d, tipo)]
COMPONENTES = {
    "aquecedor": [("entrada", [50, 40.4, -75], [1, 0, 0], 16.0, "espiga"), ("saida", [50, -45, -45], [1, 0, 0], 16.0, "espiga")],
    "valvula_marcha_lenta": [("carburador", [-24.27, 6, 12], [-0.9708, 0.2425, 0], 5.0, "espiga"), ("coletor", [-24.27, -6, -12], [-0.9708, -0.2425, 0], 5.0, "espiga")],
}

# ---------------------------------------------------------------- as ligações
# linha: (peça origem, bocal origem, peça destino, bocal destino, modo, opções)
#   modo "auto": curva de Hermite entre os bocais (opção "via": pontos de passagem do miolo); "manter": o miolo que a linha já tinha
#   (opções "corta": [n do começo, n do fim] pontos do miolo antigo a descartar; "antes"/"depois": pontos a pôr junto das pontas)
LIGACOES = {
    # freio: cilindro-mestre -> válvula -> flexíveis -> pinças e cilindros de roda
    "freio_dia_mestre_valvula": ("cilindro_mestre", "saida_dianteiro", "valvula_freio", "entrada_dianteiro", "auto", {"rota": [[1034.0, 703.0, -625.4], [1082.0, 703.0, -625.4], [1082.0, 703.0, -541.4], [1010.0, 703.0, -541.4]], "lg": 35.4}),
    "freio_tras_mestre_valvula": ("cilindro_mestre", "saida_traseiro", "valvula_freio", "entrada_traseiro", "auto", {"rota": [[1102.0, 703.0, -629.0], [1102.0, 703.0, -545.0], [1054.0, 703.0, -545.0]], "lg": 39.0}),
    "freio_dia_valvula_e": ("valvula_freio", "saida_dianteiro_e", "flexivel_diant_e", "tubo", "auto", {"rota": [[1215.0, 594.6, -590.0], [1215.0, 642.6, -590.0], [1215.0, 642.6, -482.0]], "lg": 36.4}),
    "freio_dia_valvula_d": ("valvula_freio", "saida_dianteiro_d", "flexivel_diant_d", "tubo", "auto", {"rota": [[1213.0, 705.4, -590.0], [1213.0, 881.4, -590.0], [1213.0, 881.4, 434.0], [1213.0, 577.4, 434.0]], "lg": 36.4, "isenta": ["bandeja_sup_d"]}),
    "freio_tras_valvula_eixo": ("valvula_freio", "saida_traseiro", "flexivel_tras_e", "tubo", "auto", {"rota": [[-1174.0, 594.6, -590.0], [-1174.0, 594.6, -478.0]], "lg": 36.4}),
    "freio_tras_cruzado": ("flexivel_tras_e", "cruzado", "flexivel_tras_d", "cruzado", "auto", {"rota": [], "lg": 36.4}),
    "freio_flex_dia_e": ("flexivel_diant_e", "mangueira", "pinca_e", "entrada", "auto", {"rota": [], "isenta": ["bandeja_sup_e", "travessa_diant", "mola_diant_e", "disco_diant_e", "amort_diant_e"]}),
    "freio_flex_dia_d": ("flexivel_diant_d", "mangueira", "pinca_d", "entrada", "auto", {"rota": [], "isenta": ["bandeja_sup_d", "travessa_diant", "mola_diant_d", "disco_diant_d", "amort_diant_d"]}),
    "freio_flex_tras_e": ("flexivel_tras_e", "mangueira", "cilindro_roda_tras_e", "entrada", "auto", {"rota": [], "isenta": ["cilindro_roda_tras_e", "carcaca_eixo", "tambor_tras_e", "mola_tras_e", "amort_tras_e"]}),
    "freio_flex_tras_d": ("flexivel_tras_d", "mangueira", "cilindro_roda_tras_d", "entrada", "auto", {"rota": [], "isenta": ["cilindro_roda_tras_d", "carcaca_eixo", "tambor_tras_d", "mola_tras_d", "amort_tras_d"]}),
    # combustível: tanque -> bomba -> filtro -> carburador (e o retorno do carburador ao tanque)
    "comb_tanque_bomba": ("tanque", "saida", "bomba_combustivel", "entrada", "auto", {"rota": [[-1827.8, 157.0, -90.0], [1012.2, 157.0, -90.0], [1012.2, 157.0, 190.0]], "lg": 78.0, "isenta": ["bloco", "filtro_oleo"]}),
    "comb_bomba_filtro": ("bomba_combustivel", "saida", "filtro_combustivel", "entrada", "auto", {"rota": [[1160.0, 508.4, 288.0], [1160.0, 628.4, 288.0], [968.0, 628.4, 288.0]], "lg": 65.0, "isenta": ["bloco"]}),
    "comb_filtro_carburador": ("filtro_combustivel", "saida", "carburador", "entrada_combustivel", "auto", {"rota": [[800.0, 440.0, 290.0], [1243.6, 440.0, 290.0], [1243.6, 440.0, -130.0]], "lg": 62.0}),
    "comb_retorno": ("carburador", "retorno", "tanque", "retorno", "auto", {"rota": [[990.0, 739.9, -266.0], [990.0, 157.0, -266.0], [990.0, 157.0, -125.0], [-1780.0, 157.0, -125.0], [-1780.0, 579.0, -125.0], [-1780.0, 579.0, -250.0], [-2020.0, 579.0, -250.0]], "lg": 91.0}),
    # arrefecimento e aquecimento
    "arref_superior": ("corpo_camara_termostato", "saida_radiador", "radiador", "superior", "auto", {"rota": [[1590.1, 780.0, -322.4], [1410.1, 780.0, -322.4], [1410.1, 780.0, -202.4]], "lg": 130.0, "isenta": ["ventilador"]}),
    "arref_inferior": ("radiador", "inferior", "bomba_agua", "entrada_radiador", "auto", {"rota": [[1517.1, 511.0, 220.0], [1389.1, 511.0, 220.0], [1389.1, 511.0, 348.0], [1533.1, 511.0, 348.0], [1533.1, 367.0, 348.0]], "lg": 152.9, "isenta": ["bloco", "bomba_agua", "polia_virabrequim"]}),
    "arref_bypass": ("camara_termostato", "bypass", "bomba_agua", "bypass", "auto", {"reta": True}),
    "arref_reservatorio": ("radiador", "extravasor", "reservatorio_expansao", "extravasor", "auto", {"rota": [[1720.0, 793.0, -330.0], [1787.0, 775.0, -370.0]], "lg": 65.0}),
    "aq_entrada": ("cabecote", "saida_aquecedor", "aquecedor", "entrada", "auto", {"rota": [], "lg": 41.2}),
    "aq_saida": ("aquecedor", "saida", "bomba_agua", "retorno_aquecedor", "auto", {"rota": [[944.8, 509.0, 105.0], [1536.8, 509.0, 105.0], [1536.8, 509.0, 313.0]], "lg": 254.8, "isenta": ["bloco", "bomba_agua"]}),
    # direção hidráulica: bomba -> caixa -> reservatório -> bomba
    "dh_pressao": ("bomba_direcao_hidraulica", "pressao", "caixa_direcao", "pressao", "auto", {"rota": [[1636.0, 522.0, -457.2], [1636.0, 438.0, -457.2], [1588.0, 438.0, -457.2]], "lg": 36.2}),
    "dh_retorno": ("caixa_direcao", "retorno", "reservatorio_direcao", "retorno", "auto", {"rota": [[1616.5, 404.0, -486.0], [1728.5, 404.0, -486.0], [1728.5, 404.0, -358.0], [1728.5, 676.0, -358.0]], "lg": 65.0}),
    "dh_succao": ("reservatorio_direcao", "saida", "bomba_direcao_hidraulica", "succao", "auto", {"rota": [[1394.0, 625.0, -355.0], [1394.0, 559.0, -355.0]], "lg": 29.0}),
    # ar-condicionado: compressor -> condensador -> tubo de orifício -> evaporador -> acumulador -> compressor
    "ac_descarga": ("compressor_ar", "descarga", "condensador", "entrada", "auto", {"rota": [[1551.0, 800.0, 345.0], [1551.0, 795.0, 480.0], [1551.0, 750.0, 532.9], [1551.0, 430.0, 532.9], [1751.0, 430.0, 532.9]], "lg": 24.0}),
    "ac_liquido_evaporador": ("condensador", "saida", "tubo_expansao", "entrada", "auto", {"rota": [[1675.0, 700.0, 378.0], [1675.0, 700.0, 474.0], [895.0, 700.0, 474.0], [895.0, 520.0, 474.0], [799.0, 520.0, 474.0]], "lg": 78.0}),
    "ac_succao_evaporador": ("evaporador", "saida", "acumulador_ac", "entrada", "auto", {"rota": [[1304.0, 500.0, 335.0], [1304.0, 500.0, 175.0], [1304.0, 740.0, 175.0]], "lg": 260.0}),
    "ac_succao": ("acumulador_ac", "saida", "compressor_ar", "succao", "auto", {"rota": [[1490.0, 735.0, 288.0], [1490.0, 670.0, 340.0], [1546.0, 670.0, 340.0]], "lg": 45.0}),
    # vácuo
    "vacuo_servo": ("servo_freio", "vacuo", "coletor_admissao", "vacuo_servo", "auto", {"rota": [[1185.2, 815.0, -490.0], [1185.2, 661.0, -490.0]], "lg": 109.2}),
    "vacuo_avanco": ("carburador", "vacuo_avanco", "dist_vacuo", "vacuo", "auto", {"rota": [[942.0, 736.9, -214.0], [942.0, 820.9, -214.0], [942.0, 820.9, 122.0], [942.0, 616.9, 122.0]], "lg": 78.0, "isenta": ["bloco"]}),
    "vacuo_marcha_lenta_carb": ("carburador", "vacuo_marcha_lenta", "valvula_marcha_lenta", "carburador", "auto", {"rota": [[1244.0, 741.9, -297.1], [1244.0, 741.9, -345.1], [1196.0, 741.9, -345.1], [1196.0, 669.9, -345.1], [1196.0, 669.9, -285.1]], "lg": 37.1}),
    "vacuo_marcha_lenta_coletor": ("coletor_admissao", "vacuo_marcha_lenta", "valvula_marcha_lenta", "coletor", "auto", {"rota": [[1197.0, 668.0, -294.0], [1197.0, 728.0, -294.0], [1197.0, 728.0, -366.0], [1197.0, 680.0, -366.0]], "lg": 39.0}),
}
# sistemas cujas linhas têm de ter bocal nas duas pontas (os respiros, cabos e o chicote ficam com bocal null)
SISTEMAS_COM_BOCAL = {"freio", "combustivel", "arrefecimento", "aquecimento", "direcao_hidraulica", "ar_condicionado", "vacuo"}

# diâmetro externo do bocal x diâmetro da linha: a espiga entra na mangueira (diâmetro nominal da mangueira = o da espiga, ±12 % + 1);
# a rosca é a porca do tubo (do diâmetro do tubo até 2,6 vezes ele); o flange é do diâmetro da linha (±12 % + 1)
FATOR_ARCO = 1.3  # o arco dos cantos é 30 % maior que o raio mínimo (a spline que passa pelo arco o aperta um pouco); o mesmo em src/linhas.ts


# abraçadeiras com número no catálogo (só o que não deixa dúvida sobre a linha e a ponta)
PNS_ABRACADEIRA = {"arref_superior": ["11088881"], "arref_inferior": ["11083901"], "vacuo_servo": ["11087712"]}


def terminal(l, ponta, bocal):
    """O que prende a ponta: abraçadeira na mangueira sobre espiga; porca de conexão no tubo rígido e na ponta roscada."""
    if l["tipo"] == "mangueira" and bocal["tipo"] == "espiga":
        t = {"ponta": ponta, "tipo": "abracadeira", "d": round(max(bocal["d"], l["diametro_mm"]), 2), "estimado": True}
        if l["id"] in PNS_ABRACADEIRA:
            t["pns"] = PNS_ABRACADEIRA[l["id"]]
        return t
    return {"ponta": ponta, "tipo": "porca_conexao", "d": bocal["d"], "estimado": True}


def compativel(tipo, d_bocal, d_linha):
    if tipo == "rosca":
        return d_linha - 1e-6 <= d_bocal <= 2.6 * d_linha + 1e-6
    return abs(d_bocal - d_linha) <= 0.12 * d_linha + 1.0


# ---------------------------------------------------------------- bocais das peças
def bocais_dos_scripts():
    """{id da peça: [bocais]} lidos (sem importar o build123d) da lista literal BOCAIS de pecas_cad/<id>.py."""
    achados = {}
    for arq in sorted(CAD.glob("*.py")):
        arvore = ast.parse(arq.read_text(encoding="utf-8-sig"))
        for no in arvore.body:
            if isinstance(no, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BOCAIS" for t in no.targets):
                achados[arq.stem] = ast.literal_eval(no.value)
    return achados


def unitario(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def normalizar(b, dono):
    assert b["tipo"] in TIPOS, f"{dono}.{b['id']}: tipo {b['tipo']}"
    assert b["d"] > 0, f"{dono}.{b['id']}: diametro"
    return {
        "id": b["id"],
        "pos": [round(float(x), 3) for x in b["pos"]],
        "dir": [round(float(x), 4) for x in unitario(b["dir"])],
        "d": round(float(b["d"]), 3),
        "tipo": b["tipo"],
    }


def bocais_de_formas(pid, mec):
    saida = []
    for bid, forma, i, ext, tipo in FORMAS[pid]:
        prim = mec["formas"][forma]["prims"][i]
        assert prim["p"] == "cil", f"{pid}.{bid}: a primitiva {i} de {forma} não é cilindro"
        a, b = np.array(prim["a"], float), np.array(prim["b"], float)
        ponta, sai = (b, b - a) if ext == "b" else (a, a - b)
        saida.append({"id": bid, "pos": ponta.tolist(), "dir": sai.tolist(), "d": 2 * prim["r"], "tipo": tipo, "_absoluto": True})
    return saida


def rot_matriz(rot):
    """Euler XYZ em graus, como o three.js (R = Rx Ry Rz)."""
    rx, ry, rz = (math.radians(v) for v in (rot or [0, 0, 0]))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


def mundo(peca, b, componente=False):
    """(posição, direção) do bocal b no referencial do carro, na posição de repouso da peça."""
    geo = peca["geo"]
    M = np.eye(3) if componente else rot_matriz(geo.get("rot"))
    return np.array(geo["pos"], float) + M @ np.array(b["pos"], float), M @ unitario(b["dir"])


def espelho(v):
    return np.array([v[0], v[1], -v[2]])


class Mundo:
    """Acha, para um id de peça (ou componente) e um bocal, a posição e direção no carro; a "_d" é o espelho da "_e"."""

    def __init__(self, parts, linhas):
        self.por_id = D.todas(parts)
        self.componentes = linhas["componentes"]

    def dono(self, pid):
        if pid in self.por_id:
            return self.por_id[pid], False, False
        if pid in self.componentes:
            return self.componentes[pid], True, False
        if pid.endswith("_d") and pid[:-2] + "_e" in self.por_id:
            return self.por_id[pid[:-2] + "_e"], False, True
        raise KeyError(pid)

    def bocal(self, pid, bid):
        peca, comp, esp = self.dono(pid)
        b = next((x for x in peca.get("bocais", []) if x["id"] == bid), None)
        if b is None:
            raise KeyError(f"{pid}.{bid}")
        p, d = mundo(peca, b, comp)
        if esp:
            p, d = espelho(p), espelho(d)
        return p, d, b


# ---------------------------------------------------------------- curva (a mesma conta de src/linhas.ts)
def catmull(pts, n):
    """CatmullRomCurve3 centrípeta do three.js: n+1 pontos com parâmetro uniforme."""
    pts = [np.array(p, float) for p in pts]
    L = len(pts)
    saida = []
    for k in range(n + 1):
        t = k / n
        p = (L - 1) * t
        i = min(int(p), L - 2)
        w = p - i
        p1, p2 = pts[i], pts[i + 1]
        p0 = pts[i - 1] if i > 0 else 2 * pts[0] - pts[1]
        p3 = pts[i + 2] if i + 2 < L else 2 * pts[-1] - pts[-2]
        dt0, dt1, dt2 = (max(np.linalg.norm(b - a), 0.0) ** 0.5 for a, b in ((p0, p1), (p1, p2), (p2, p3)))
        if dt1 < 1e-4:
            dt1 = 1.0
        if dt0 < 1e-4:
            dt0 = dt1
        if dt2 < 1e-4:
            dt2 = dt1
        t1 = ((p1 - p0) / dt0 - (p2 - p0) / (dt0 + dt1) + (p2 - p1) / dt1) * dt1
        t2 = ((p2 - p1) / dt1 - (p3 - p1) / (dt1 + dt2) + (p3 - p2) / dt2) * dt1
        c2 = -3 * p1 + 3 * p2 - 2 * t1 - t2
        c3 = 2 * p1 - 2 * p2 + t1 + t2
        saida.append(p1 + t1 * w + c2 * w * w + c3 * w ** 3)
    return saida


def comprimento(pts):
    return sum(float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:]))


def raio_de(a, b, c):
    ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
    dobro = np.linalg.norm(np.cross(b - a, c - a))
    return math.inf if dobro < 1e-9 else ab * bc * ca / (2 * dobro)


def arredondar(pts, raio, graus=20.0):
    pts = [np.array(p, float) for p in pts]
    if len(pts) < 3:
        return pts
    saida = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        u, v = a - p, b - p
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-6 or lv < 1e-6:
            continue
        u, v = u / lu, v / lv
        theta = math.acos(max(-1, min(1, float(u @ v))))
        if theta > math.pi - 1e-3 or theta < 1e-3:
            saida.append(p)
            continue
        tg = math.tan(theta / 2)
        t = min(raio / tg, lu / 2, lv / 2)
        r = t * tg
        t1, t2 = p + u * t, p + v * t
        bis = u + v
        bis /= np.linalg.norm(bis)
        centro = p + bis * (r / math.sin(theta / 2))
        w1, w2 = t1 - centro, t2 - centro
        eixo = np.cross(w1, w2)
        eixo /= np.linalg.norm(eixo)
        var = math.pi - theta
        passos = max(3, math.ceil(var / math.radians(graus)))
        for k in range(passos + 1):
            ang = var * k / passos
            saida.append(centro + w1 * math.cos(ang) + np.cross(eixo, w1) * math.sin(ang) + eixo * float(eixo @ w1) * (1 - math.cos(ang)))
    saida.append(pts[-1])
    return saida


def suavizar(cantos, raio):
    """Os cantos com arco de `raio` e os retos repartidos (a mesma conta de arredondarCantos em src/linhas.ts)."""
    arco = arredondar(cantos, raio, 8.0)
    passo = max(6.0, raio * math.radians(8.0))
    saida = [arco[0]]
    for a, b in zip(arco, arco[1:]):
        n = max(1, math.ceil(float(np.linalg.norm(b - a)) / (2.5 * passo)))
        for k in range(1, n + 1):
            saida.append(a + (b - a) * k / n)
    return saida


def raio_minimo(pts, modo, raio_min):
    p = suavizar(pts, raio_min * FATOR_ARCO) if modo == "canto" else pts
    grosso = catmull(p, 400)
    comp = comprimento(grosso)
    fino = catmull(p, max(8, math.ceil(comp / 4)))
    return min((raio_de(fino[i - 1], fino[i], fino[i + 1]) for i in range(1, len(fino) - 1)), default=math.inf)


# ---------------------------------------------------------------- traçado
def guia_da_linha(l, pa, pb, opc):
    """Comprimento da guia reta de cada ponta: o arco do primeiro canto e ainda 1,5 diâmetro de reta; encurta se a corda não deixa."""
    d, arco = l["diametro_mm"], l["raio_min_mm"] * FATOR_ARCO
    quero = max(2.0 * arco, arco + 1.5 * d + 1.0)
    corda = float(np.linalg.norm(pb - pa))
    return opc.get("lg", max(1.5 * d + 2.0, min(quero, 0.42 * corda)))


def candidatos(pa2, pb2, lg):
    """Miolos possíveis entre as pontas das guias: reta, em L, em Z (os 6 jeitos de andar pelos eixos) e com desvio para fora."""
    saida = [[]]
    eixos = [0, 1, 2]
    import itertools

    def anda(ini, ordem, alvo):
        p, pts = ini.copy(), []
        for e in ordem:
            if abs(p[e] - alvo[e]) > 1e-6:
                p = p.copy()
                p[e] = alvo[e]
                pts.append(p)
        return pts[:-1] if pts and np.allclose(pts[-1], alvo) else pts

    for ordem in itertools.permutations(eixos):
        saida.append(anda(pa2, ordem, pb2))
    for e in eixos:  # desvio: sai da faixa dos dois por um lado e volta
        for sinal in (1, -1):
            alvo = (max(pa2[e], pb2[e]) + lg) if sinal > 0 else (min(pa2[e], pb2[e]) - lg)
            x = pa2.copy()
            x[e] = alvo
            y = pb2.copy()
            y[e] = alvo
            for ordem in itertools.permutations([k for k in eixos if k != e]):
                meio = anda(x, ordem, y)
                saida.append([x, *meio, y] if not meio else [x, *meio, y])
    return saida


def tamanho(pts):
    return sum(float(np.linalg.norm(np.array(b) - np.array(a))) for a, b in zip(pts, pts[1:]))


def montar_linha(l, a, b, modo, opc):
    """Cantos do traçado: a boca, a guia reta na direção do bocal, o miolo, a guia do destino e a boca de destino. O miolo é o que
    a ligação pede (`rota`, ou o miolo antigo em "manter") se respeita o raio mínimo; senão o mais curto dos miolos de
    `candidatos` (com guias cada vez mais compridas) que o respeita. Linha "canto" (tubo dobrado) guarda os cantos (o
    src/linhas.ts arredonda); as outras guardam os arcos já calculados (baixar)."""
    (pa, da), (pb, db) = a[:2], b[:2]
    if opc.get("reta"):  # mangueira curta, de boca a boca
        return [pa, pb], [], float(np.linalg.norm(pb - pa)) / 2
    lg0 = guia_da_linha(l, pa, pb, opc)

    def avalia(interior, lg):
        cantos = [pa, pa + da * lg, *interior, pb + db * lg, pb]
        pts = [np.round(np.array(p), 2) for p in baixar(l, cantos)]
        return cantos, raio_minimo(pts, l["modo"], l["raio_min_mm"]), tamanho(pts)

    pedido = None
    if "rota" in opc:
        pedido = [np.array(p, float) for p in opc["rota"]]
    elif modo == "manter":
        velho = [np.array(p, float) for p in l.get("miolo") or l["pontos"][1:-1]]
        ca, cb = opc.get("corta", [0, 0])
        pedido = velho if l.get("miolo") else velho[ca : len(velho) - cb]
    if pedido is not None:
        cantos, r, _ = avalia(pedido, lg0)
        if r >= 0.97 * l["raio_min_mm"]:
            return cantos, pedido, lg0
    melhor = None
    for f in (1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.5, 8.0):
        lg = lg0 * f if "lg" not in opc else opc["lg"] * f
        for interior in candidatos(pa + da * lg, pb + db * lg, lg):
            cantos, r, comp = avalia(interior, lg)
            ok = r >= 0.97 * l["raio_min_mm"]
            chave = (not ok, comp if ok else -r)
            if melhor is None or chave < melhor[0]:
                melhor = (chave, cantos, interior, lg)
        if melhor and not melhor[0][0]:
            break
    return melhor[1], melhor[2], melhor[3]


def baixar(l, cantos):
    """Os pontos que ficam em linhas.json: os cantos (modo "canto") ou os arcos já arredondados (modo "curva"), com os trechos retos
    repartidos em passos parecidos com os do arco (a Catmull-Rom centrípeta não estoura o raio entre um reto longo e um arco)."""
    return cantos if l["modo"] == "canto" else suavizar(cantos, l["raio_min_mm"] * FATOR_ARCO)


def main():
    parts = D.ler_parts()
    mec = json.loads(MECANICA.read_text(encoding="utf-8-sig"))
    linhas = D.ler(LINHAS)
    por_id = D.todas(parts)
    dos_scripts = bocais_dos_scripts()
    erros = []

    # 1) bocais nas peças
    novos = {}
    for pid, lista in dos_scripts.items():
        if pid not in por_id:
            erros.append(f"pecas_cad/{pid}.py declara BOCAIS, mas {pid} não está em parts.json")
            continue
        novos[pid] = [normalizar(b, pid) for b in lista]
    for pid in FORMAS:
        peca = por_id.get(pid)
        if peca is None:
            erros.append(f"{pid} não está em parts.json")
            continue
        lista = []
        for b in bocais_de_formas(pid, mec):
            pos = (np.array(b["pos"]) - np.array(peca["geo"]["pos"])).tolist()
            lista.append(normalizar({**b, "pos": pos}, pid))
        novos[pid] = lista
    mudou = False
    for pid, lista in novos.items():
        peca = por_id[pid]
        if peca.get("bocais") != lista:
            peca["bocais"] = lista if "bocais" in peca else lista
            mudou = True
        # `bocais` logo depois de `geo`
        if "geo" in peca and list(peca).index("bocais") != list(peca).index("geo") + 1:
            resto = {k: peca.pop(k) for k in list(peca)[list(peca).index("geo") + 1 :] if k != "bocais"}
            b = peca.pop("bocais")
            peca["bocais"] = b
            peca.update(resto)
            mudou = True
    for pid, lista in COMPONENTES.items():
        comp = linhas["componentes"][pid]
        nova = [normalizar({"id": i, "pos": p, "dir": dr, "d": dd, "tipo": t}, pid) for i, p, dr, dd, t in lista]
        if comp.get("bocais") != nova:
            comp["bocais"] = nova
            mudou = True
    # o STL ganhou espigas: a caixa da malha (geo.envelope) passa a ser a do STL (o teste de cad.test.ts exige que a malha caiba e preencha)
    manifesto = json.loads(MANIFESTO_CAD.read_text(encoding="utf-8-sig"))
    for pid in dos_scripts:
        peca, m = por_id.get(pid), manifesto.get(pid)
        if peca is None or m is None or "malha" in peca:
            continue
        geo = peca["geo"]
        dim = [round(b - a, 3) for a, b in zip(m["min"], m["max"])]
        centro = [round((a + b) / 2, 3) for a, b in zip(m["min"], m["max"])]
        env = geo.get("envelope")
        if env == {"dim": dim, "centro": centro}:
            continue
        if env is not None and env["dim"] == geo.get("dim"):
            geo["dim"] = dim
        geo["envelope"] = {"dim": dim, "centro": centro}
        mudou = True
    if mudou and not erros:
        D.gravar_parts(parts)
    parts = D.ler_parts()
    mundo_ = Mundo(parts, linhas)

    # 2) linhas
    removidos = []
    for l in linhas["linhas"]:
        if l["id"] not in LIGACOES:
            for ponta in ("origem", "destino"):
                if isinstance(l[ponta], str):
                    l[ponta] = {"peca": l[ponta], "bocal": None}
            if l["sistema"] in SISTEMAS_COM_BOCAL:
                erros.append(f"{l['id']}: linha de {l['sistema']} sem ligação em LIGACOES")
            continue
        po, bo, pd, bd, modo, opc = LIGACOES[l["id"]]
        try:
            a = mundo_.bocal(po, bo)
            b = mundo_.bocal(pd, bd)
        except KeyError as e:
            erros.append(f"{l['id']}: bocal {e} não existe")
            continue
        for rotulo, (peca, bocal), ponta in (("origem", (po, bo), a), ("destino", (pd, bd), b)):
            if not compativel(ponta[2]["tipo"], ponta[2]["d"], l["diametro_mm"]):
                erros.append(f"{l['id']}: {rotulo} {peca}.{bocal} ({ponta[2]['tipo']} {ponta[2]['d']} mm) não serve à linha de {l['diametro_mm']} mm")
        antes = [(l["origem"]["peca"] if isinstance(l["origem"], dict) else l["origem"]), (l["destino"]["peca"] if isinstance(l["destino"], dict) else l["destino"])]
        cantos, miolo, lg = montar_linha(l, a, b, modo, opc)
        if antes != [po, pd]:
            removidos.append(l["id"])
        for x in opc.get("isenta", []):  # caixas grossas (envelope) que engolem a guia ou a ponta: a linha não conta folga com elas
            if x not in l.setdefault("isenta", []):
                l["isenta"].append(x)
        l["origem"] = {"peca": po, "bocal": bo}
        l["destino"] = {"peca": pd, "bocal": bd}
        l["terminais"] = [terminal(l, "origem", a[2]), terminal(l, "destino", b[2])]
        pontos = baixar(l, cantos)
        l["pontos"] = [[round(float(x), 2) for x in p] for p in pontos]
        l["miolo"] = [[round(float(x), 1) for x in p] for p in miolo]
        l["guia_mm"] = round(float(lg), 1)
        raio = raio_minimo([np.array(p) for p in l["pontos"]], l["modo"], l["raio_min_mm"])
        if raio < 0.95 * l["raio_min_mm"]:
            erros.append(f"{l['id']}: raio mínimo {raio:.1f} mm < {l['raio_min_mm']} mm")
    for l in linhas["linhas"]:  # os que foram religados saem na ordem do arquivo
        pass
    if erros:
        print("\n".join(erros))
        sys.exit(1)
    D.gravar(LINHAS, linhas, "i1")
    for pid in removidos:
        print(f"REMOVIDO linhas/{pid} esperado", file=sys.stderr)
    n = sum(len(v) for v in novos.values()) + sum(len(v) for v in COMPONENTES.values())
    print(f"{n} bocais em {len(novos) + len(COMPONENTES)} peças; {len(LIGACOES)} linhas ligadas a eles")


if __name__ == "__main__":
    main()
