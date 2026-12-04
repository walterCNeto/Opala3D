"""Tampa (platô) da embreagem — Fig. 339 item 14 (conjunto com o volante), com os anéis de apoio do
diafragma (item 10), os rebites e os 6 parafusos (30) com arruelas de pressão (29). Aparafusada no
volante, gira com ele. Referencial: o do carro centrado em geo.pos (x = 720); eixo = eixo do motor."""
import math

from _comum import cil, sextavado
from _transmissao import C_EMB, ex, perfil_revolvido, principal

VARIOS_SOLIDOS = True
F = C_EMB["face_volante"]
XF, ESP = C_EMB["x_fulcro_frente"], C_EMB["espessura_diafragma"]
RF = C_EMB["r_fulcro"]
PAREDE = (F - 49.0, F - 47.0)  # 693.5 .. 695.5


def construir():
    # chapa estampada: flange no volante, parede cilíndrica e fundo com a abertura central
    tampa = perfil_revolvido([(ex(F), 110), (ex(F), 125), (ex(F - 2), 125), (ex(F - 2), 112), (ex(PAREDE[0]), 112),
                              (ex(PAREDE[0]), 60), (ex(PAREDE[1]), 60), (ex(PAREDE[1]), 110)])
    # anéis de apoio do diafragma (fulcro), atrás e na frente dele
    tras = perfil_revolvido([(ex(PAREDE[1] - 0.5), RF - 2), (ex(PAREDE[1] - 0.5), RF + 2), (ex(XF - ESP - 0.5), RF + 2),
                             (ex(XF - ESP - 0.5), RF - 2)])
    frente = perfil_revolvido([(ex(XF + 0.5), RF - 2), (ex(XF + 0.5), RF + 2), (ex(XF + 2.5), RF + 2), (ex(XF + 2.5), RF - 2)])
    pecas = [tampa, tras, frente]
    for k in range(9):  # rebites do diafragma
        a = 2 * math.pi * k / 9
        y, z = RF * math.cos(a), RF * math.sin(a)
        pecas.append(cil(2.6, (ex(PAREDE[0]) - 1.5, y, z), (ex(XF + 2.5), y, z)))
    for k in range(6):  # parafusos no volante
        a = math.pi / 6 + 2 * math.pi * k / 6
        y, z = 118.5 * math.cos(a), 118.5 * math.sin(a)
        pecas.append(sextavado((ex(F - 2), y, z), (-1, 0, 0), 12.0, 5.0))
    corpo = pecas[0]
    for p in pecas[1:]:
        corpo = corpo + p
    return corpo

if __name__ == "__main__":
    principal("embreagem", construir)
