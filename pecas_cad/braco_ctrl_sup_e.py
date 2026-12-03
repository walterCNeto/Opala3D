"""Braço de controle superior da suspensão traseira esquerda — Fig. 351B item 25 (Fig. 351A item 1).

Chapa em pé com a borda dobrada, cintura no meio, os dois olhais com as buchas (1, 23) atravessadas,
os parafusos (2, 27) e dois furos de alívio.

Referencial local de geo (x ao longo do braço).
"""
from _comum import cil, perfil, principal, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
OLHAL_X, OLHAL_R = 168.0, 22.5
CINTURA = 15.0
ALMA_Z, BORDA_Z, BORDA = 4.0, 11.0, 4.5
BUCHA_Z, LUVA_R = 21.0, 11.0


def chapa(dy):
    cima = [(-OLHAL_X, OLHAL_R - dy), (-105, CINTURA - dy), (105, CINTURA - dy), (OLHAL_X, OLHAL_R - dy)]
    return cima + [(x, -y) for x, y in reversed(cima)]


def construir():
    peca = perfil(chapa(0), -BORDA_Z, 2 * BORDA_Z)
    for z in (ALMA_Z, -BORDA_Z - 1):  # rebaixo das duas faces, deixando a borda e a alma
        peca -= perfil(chapa(BORDA), z, BORDA_Z - ALMA_Z + 1)
    for s in (-1, 1):
        x = s * OLHAL_X
        peca += cil(OLHAL_R, (x, 0, -BORDA_Z - 3), (x, 0, BORDA_Z + 3))
        peca += cil(LUVA_R + 5, (x, 0, -BUCHA_Z + 3), (x, 0, BUCHA_Z - 3)) + cil(LUVA_R, (x, 0, -BUCHA_Z), (x, 0, BUCHA_Z))
        peca += sextavado((x, 0, BUCHA_Z - 1), (0, 0, 1), 16, 7)
        peca -= cil(5, (x, 0, -BUCHA_Z - 1), (x, 0, -BUCHA_Z + 12))
    for x in (-60, 60):
        peca -= cil(6.5, (x, 0, -BORDA_Z - 1), (x, 0, BORDA_Z + 1))
    return peca


if __name__ == "__main__":
    principal("braco_ctrl_sup_e", construir)
