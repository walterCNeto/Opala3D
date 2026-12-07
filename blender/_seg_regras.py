"""Regras de segmentação da lataria (só numpy: roda no Python do Blender e no do sistema).

Cada região de data/paineis.json é uma lista de condições sobre o CENTRO de cada triângulo (mm, referencial do carro:
x frente, y cima, +z direita); todas valem ao mesmo tempo. Condições:
  {"eixo": "x", "de": a, "ate": b}                 faixa no eixo (com "abs": true, vale |valor|)
  {"contorno": "nome", "lado": 1}                    lado positivo (1) ou negativo (-1) de um plano ou linha de junção
  {"mascara": "nome"}                                triângulos marcados numa máscara que o chamador calcula (ex.: os que
                                                     ficam atrás de uma porta)
  {"ou": [[cond, ...], [cond, ...]]}                  vale se alguma das listas inteiras valer
Os contornos vêm de "contornos" do JSON:
  {"tipo": "plano", "ponto": [x, y, z], "normal": [nx, ny, nz]}
  {"tipo": "linha", "a": [x, y], "b": [x, y]}      reta no plano x-y (perfil), estendida em z; lado + = acima/à frente
Os painéis são testados na ordem do arquivo e cada triângulo fica com o primeiro que o aceita.
"""
import numpy as np

EIXOS = {"x": 0, "y": 1, "z": 2}


def _distancia(contorno, c):
    if contorno["tipo"] == "plano":
        n = np.asarray(contorno["normal"], float)
        n = n / np.linalg.norm(n)
        return (c - np.asarray(contorno["ponto"], float)) @ n
    a, b = np.asarray(contorno["a"], float), np.asarray(contorno["b"], float)
    d = b - a
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d)  # à esquerda de a→b
    return (c[:, [0, 1]] - a) @ n


def aceita(regiao, contornos, c, mascaras=None):
    """Máscara dos centros c (N, 3) que cumprem todas as condições da região."""
    ok = np.ones(len(c), bool)
    for cond in regiao:
        if "ou" in cond:
            alguma = np.zeros(len(c), bool)
            for alternativa in cond["ou"]:
                alguma |= aceita(alternativa, contornos, c, mascaras)
            ok &= alguma
        elif "eixo" in cond:
            v = c[:, EIXOS[cond["eixo"]]]
            v = np.abs(v) if cond.get("abs") else v
            ok &= (v >= cond.get("de", -np.inf)) & (v <= cond.get("ate", np.inf))
        elif "mascara" in cond:
            ok &= mascaras[cond["mascara"]]
        else:
            d = _distancia(contornos[cond["contorno"]], c)
            ok &= (d >= 0) if cond.get("lado", 1) > 0 else (d < 0)
    return ok


def segmentar(centros, paineis, contornos, fonte, mascaras=None):
    """Índice do painel de cada triângulo da malha `fonte` (-1 = nenhum) e a lista de ids, na ordem.

    Painel de par ("lado": "e") é testado no espelho (z → -|z|): as duas metades da malha caem no mesmo índice, e quem
    monta o painel esquerdo fica só com os triângulos de z < 0 (o direito é o espelho exato dele)."""
    dono = np.full(len(centros), -1, int)
    espelho = centros.copy()
    espelho[:, 2] = -np.abs(espelho[:, 2])
    ids = []
    for p in paineis:
        if p.get("fonte") != fonte or "regiao" not in p:
            continue
        ids.append(p["id"])
        livre = dono < 0
        c = espelho if p.get("lado") == "e" else centros
        dono[livre & aceita(p["regiao"], contornos, c, mascaras)] = len(ids) - 1
    return dono, ids


def _condicoes(regiao):
    for cond in regiao:
        if "ou" in cond:
            for alternativa in cond["ou"]:
                yield from _condicoes(alternativa)
        else:
            yield cond


def planos_de_corte(paineis, contornos):
    """Planos (ponto, normal) por onde a malha é cortada antes de segmentar: os limites das condições de faixa e os
    contornos usados. Com isso a divisa entre dois painéis cai exatamente na linha de junção, e não no meio de um
    triângulo grande."""
    planos = []
    usados = set()
    for p in paineis:
        for cond in _condicoes(p.get("regiao", [])):
            if "eixo" in cond:
                i = EIXOS[cond["eixo"]]
                for lado in ("de", "ate"):
                    # z = 0 é só a escolha do lado esquerdo: a malha já é simétrica ali
                    if lado in cond and not (i == 2 and cond[lado] == 0):
                        for sinal in ((1, -1) if cond.get("abs") else (1,)):
                            q = [0.0, 0.0, 0.0]
                            q[i] = sinal * cond[lado]
                            n = [0.0, 0.0, 0.0]
                            n[i] = 1.0
                            planos.append((tuple(q), tuple(n)))
            elif "contorno" in cond:
                usados.add(cond["contorno"])
    for nome in sorted(usados):
        c = contornos[nome]
        if c["tipo"] == "plano":
            planos.append((tuple(c["ponto"]), tuple(c["normal"])))
        else:
            a, b = c["a"], c["b"]
            planos.append(((a[0], a[1], 0.0), (-(b[1] - a[1]), b[0] - a[0], 0.0)))
    return list(dict.fromkeys(planos))
