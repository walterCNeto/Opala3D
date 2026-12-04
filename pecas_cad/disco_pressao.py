"""Disco de pressão da embreagem — Fig. 339 item 28: anel de ferro fundido com o aro de apoio do diafragma
atrás e três lingüetas de arraste. Gira com a tampa e recua quando o pedal é acionado.
Referencial: o do carro centrado em geo.pos (x = 720)."""
import math

from _comum import cil
from _transmissao import C_EMB, ex, perfil_revolvido, principal

VARIOS_SOLIDOS = True
X0, X1 = C_EMB["prato"]
XA = C_EMB["aro_prato_x"]


def construir():
    anel = perfil_revolvido([(ex(X0), 74), (ex(X0), 108), (ex(X1), 108), (ex(X1), 74)])
    aro = perfil_revolvido([(ex(XA), 99), (ex(XA), 106), (ex(X0 + 0.5), 106), (ex(X0 + 0.5), 99)])
    pecas = [anel, aro]
    for k in range(3):  # lingüetas de arraste
        a = 2 * math.pi * k / 3 + math.pi / 6
        pecas.append(cil(6.5, (ex(X0 + 8), 104 * math.cos(a), 104 * math.sin(a)), (ex(X0 + 8), 111 * math.cos(a), 111 * math.sin(a))))
    corpo = pecas[0]
    for p in pecas[1:]:
        corpo = corpo + p
    return corpo

if __name__ == "__main__":
    principal("disco_pressao", construir)
