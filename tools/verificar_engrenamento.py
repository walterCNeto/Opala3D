"""Confere, no CAD, que os pares de engrenagens da transmissão engrenam girando: gira cada corpo do ângulo
que o app (src/transmissao.ts) dá e mede o volume em comum entre as malhas (deve ser quase zero).

Uso:  .venv-cad/Scripts/python.exe tools/verificar_engrenamento.py        (leva cerca de um minuto)
Sai com código 1 se algum par interpenetrar mais que o limite.
"""
import importlib
import math
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "pecas_cad"))
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")

from build123d import Axis, Vector  # noqa: E402

import _transmissao as T  # noqa: E402

LIMITE = 40.0  # mm³ de interpenetração tolerada (a folga de ponta dos dentes é de 0,25 módulo)


def peca(nome):
    return importlib.import_module(nome).construir()


def girar(solido, origem, eixo, graus):
    return solido.rotate(Axis(Vector(*origem), Vector(*eixo)), graus)


def comum(a, b):
    try:
        return sum(s.volume for s in (a & b).solids())
    except Exception:  # booleana recusada: conta como falha
        return float("inf")


def par(nome, a, b, eixo_a, eixo_b, razao, passos=14, volta=2 * math.pi):
    """b gira `razao` vezes o ângulo de a (com sinal)."""
    pior = 0.0
    for k in range(passos):
        t = volta * k / passos / max(1, 1)
        va = comum(girar(a, *eixo_a, math.degrees(t)), girar(b, *eixo_b, math.degrees(t * razao)))
        pior = max(pior, va)
    print(f"{nome:42s} pior interpenetração: {pior:9.1f} mm³")
    return pior


def main():
    ruins = []
    X = (1, 0, 0)
    eixo_p = ((0, 0, 0), X)
    eixo_s = ((0, T.SEC_Y, T.SEC_Z), X)
    trem = peca("trem_secundario")
    # um passo de dente em torno do eixo é o bastante: gira só o equivalente a um passo da engrenagem menor
    pares = [
        ("piloto x trem (entrada)", peca("eixo_piloto"), trem, eixo_p, eixo_s, -T.ZP / T.ZC0, 2 * math.pi / T.ZP),
        ("1ª x trem", peca("engrenagem_1a"), trem, eixo_p, eixo_s, -T.ZO[1] / T.ZC[1], 2 * math.pi / T.ZO[1]),
        ("2ª x trem", peca("engrenagem_2a"), trem, eixo_p, eixo_s, -T.ZO[2] / T.ZC[2], 2 * math.pi / T.ZO[2]),
        ("3ª x trem", peca("engrenagem_3a"), trem, eixo_p, eixo_s, -T.ZO[3] / T.ZC[3], 2 * math.pi / T.ZO[3]),
    ]
    for nome, a, b, ea, eb, razao, volta in pares:
        pior = par(nome, a, b, ea, eb, razao, volta=volta)  # b gira `razao` vezes o ângulo de a
        if pior > LIMITE:
            ruins.append(nome)

    # ré: a engrenagem da ré do eixo principal, já deslizada para engrenar, com a intermediária e com o trem
    x_re = T.X["re_engatada"][0] - T.X["re_ocioso"][0]
    re = peca("engrenagem_re").translate((x_re, 0, 0))
    inter = peca("engrenagem_intermediaria_re")
    eixo_i = ((0, T.INT_Y, T.INT_Z), X)
    for nome, a, b, ea, eb, razao in (
        ("ré x intermediária", re, inter, eixo_p, eixo_i, -T.ZOR / T.ZI),
        ("intermediária x trem (ré)", inter, trem, eixo_i, eixo_s, -T.ZI / T.ZCR),
    ):
        pior = par(nome, a, b, ea, eb, razao, volta=2 * math.pi / T.ZI)
        if pior > LIMITE:
            ruins.append(nome)

    # diferencial: pinhão e coroa (a coroa gira +15/41 do pinhão), satélites e planetárias
    O = (0, 0, 0)
    coroa, pinhao = peca("diferencial"), peca("pinhao_diferencial")
    pior = par("pinhão x coroa", pinhao, coroa, (O, T.EIXO_PINHAO), (O, (0, 0, 1)), T.ZPN / T.ZR, volta=2 * math.pi / T.ZPN)
    if pior > LIMITE:
        ruins.append("pinhão x coroa")
    sat_a, plan = peca("satelite_dif_a"), peca("planetaria_e")
    # a caixa parada: a planetária esquerda gira e o satélite gira em torno do pino
    pior = par("planetária x satélite", plan, sat_a, (O, (0, 0, 1)), (O, (0, 1, 0)), T.ZPL / T.ZS, volta=2 * math.pi / T.ZPL)
    if pior > LIMITE:
        ruins.append("planetária x satélite")
    print("OK" if not ruins else f"FALHOU: {ruins}")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
