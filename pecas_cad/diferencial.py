"""Caixa do diferencial com a coroa — Fig. 346 itens 14 (caixa) e 29 (coroa, do par com o pinhão), 17 (parafusos).
Tambor com duas janelas e os dois munhões para os rolamentos; a coroa cônica (41 dentes) aparafusada num flange,
do lado esquerdo. Gira com a coroa, em torno do eixo dos semieixos (z). Referencial: o do carro centrado em
geo.pos (centro do eixo traseiro)."""
import math

from _comum import caixa, cil, sextavado, tubo
from _transmissao import L_COROA, SEN_COROA, ZR, cone_dentado

VARIOS_SOLIDOS = True


def construir():
    coroa = cone_dentado((0, 0, -1), (0, 0, 0), ZR, *L_COROA, math.radians(3.34), (1, 0, 0), SEN_COROA, sentido=-1)
    coroa -= cil(62, (0, 0, -60), (0, 0, -20))  # vazio central da coroa
    caixa_d = tubo(64, 52, (0, 0, -70), (0, 0, 66))
    caixa_d += tubo(92, 64, (0, 0, -45), (0, 0, -38.5))  # flange da coroa
    caixa_d += tubo(40, 30, (0, 0, -110), (0, 0, -70)) + tubo(40, 30, (0, 0, 66), (0, 0, 108))  # munhões dos rolamentos
    for sx in (-1, 1):  # janelas
        caixa_d -= caixa((45, 72) if sx > 0 else (-72, -45), (-38, 38), (-36, 36))
    for y in (-1, 1):  # furos do eixo dos satélites
        caixa_d -= cil(7.5, (0, y * 70, 0), (0, y * 40, 0))
    for k in range(8):  # parafusos da coroa
        a = 2 * math.pi * k / 8 + math.pi / 8
        caixa_d += sextavado((78 * math.cos(a), 78 * math.sin(a), -45), (0, 0, -1), 13.0, 6.0)
    return coroa + caixa_d

if __name__ == "__main__":
    from _transmissao import principal
    principal("diferencial", construir)
