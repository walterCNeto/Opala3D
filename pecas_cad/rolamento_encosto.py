"""Rolamento de encosto da embreagem — Fig. 339 item 34: colar que desliza no tubo-guia do retentor, com o
canal onde pega o garfo e o anel que empurra as pontas do diafragma. Referencial: o do carro centrado em
geo.pos (x = 720), na posição de repouso."""
from _transmissao import C_EMB, ex, perfil_revolvido, principal

VARIOS_SOLIDOS = True
FACE = C_EMB["rolamento_face"]
XG = C_EMB["garfo"]["x"]


def construir():
    # (x, raio): colar com canal de 10 mm para o garfo, corpo e anel de contato (pista externa riscada)
    return perfil_revolvido([(ex(XG - 7), 49), (ex(XG - 7), 56), (ex(XG - 5), 56), (ex(XG - 5), 50.5), (ex(XG + 5), 50.5),
                             (ex(XG + 5), 56), (ex(FACE - 11), 56), (ex(FACE - 11), 54.5), (ex(FACE - 10), 54.5),
                             (ex(FACE - 10), 56), (ex(FACE), 56), (ex(FACE), 49)])

if __name__ == "__main__":
    principal("rolamento_encosto", construir)
