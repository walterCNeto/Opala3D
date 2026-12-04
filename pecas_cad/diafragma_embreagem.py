"""Mola de diafragma da embreagem — Fig. 339 item 10: cone de chapa com 18 dedos radiais. O rolamento de
encosto empurra as pontas dos dedos; o cone gira em torno do anel de apoio e o aro recua, soltando o
disco de pressão (no app: escala em x em torno do plano do anel). Gira com a tampa.
Referencial: o do carro centrado em geo.pos (x = 720)."""
import math

from _comum import prisma
from _transmissao import C_EMB, ex, perfil_revolvido, plano_x, principal

VARIOS_SOLIDOS = True
XF, ESP, RF = C_EMB["x_fulcro_frente"], C_EMB["espessura_diafragma"], C_EMB["r_fulcro"]
RP, RA, DP = C_EMB["r_ponta"], C_EMB["r_aro"], C_EMB["desloc_ponta"]
INCL = DP / (RF - RP)  # dx por mm de raio


def frente(r):
    return XF + INCL * (r - RF)


def construir():
    cone = perfil_revolvido([(ex(frente(RP) - ESP), RP), (ex(frente(RP)), RP), (ex(frente(RA)), RA), (ex(frente(RA) - ESP), RA)])
    for k in range(18):  # fendas entre os dedos
        a = 2 * math.pi * k / 18
        d, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        r0, r1, w = RP - 4, RF - 4, 1.6
        cont = [(r0 * d[0] - w * n[0], r0 * d[1] - w * n[1]), (r1 * d[0] - w * n[0], r1 * d[1] - w * n[1]),
                (r1 * d[0] + w * n[0], r1 * d[1] + w * n[1]), (r0 * d[0] + w * n[0], r0 * d[1] + w * n[1])]
        cone -= prisma(cont, 40, plano_x(ex(frente(RP) - 10)))
    return cone

if __name__ == "__main__":
    principal("diafragma_embreagem", construir)
