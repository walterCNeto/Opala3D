"""Eixo dos satélites (a cruzeta de um eixo só) — Fig. 346 item 25, com as arruelas de encosto (22 e 23): pino que
atravessa a caixa e os dois satélites; vai junto com a caixa. Referencial: o do carro centrado em geo.pos."""
from _comum import cil

VARIOS_SOLIDOS = True


def construir():
    pino = cil(7, (0, -66, 0), (0, 66, 0))
    for s in (-1, 1):
        pino += cil(11, (0, s * 51.5, 0), (0, s * 53.5, 0))  # arruela de encosto
        pino += cil(8.6, (0, s * 62, 0), (0, s * 69, 0))  # cabeça do pino na caixa
    return pino

if __name__ == "__main__":
    from _transmissao import principal
    principal("eixo_satelites", construir)
