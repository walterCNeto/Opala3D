"""Trem de engrenagens do eixo secundário — Fig. 343 item 39 (com o eixo 36): um corpo só, com a
engrenagem de entrada (20 dentes), as da 3ª, 2ª e 1ª e a da ré. Gira em sentido contrário ao eixo piloto.
Referencial: o do câmbio; o eixo fica em (y, z) = secundário."""
from _transmissao import FASE, MOD_RE, RAIO_RE, SEC_Y, SEC_Z, X, ZC, ZC0, ZCR, ZO, ZP, eixo_x, engrenagem, principal, raios_par

VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    cy, cz = SEC_Y, SEC_Z
    peca = eixo_x(10.5, 4, 226, cy, cz)
    for x in (6, 218):  # mancais
        peca += eixo_x(14, x - 4, x + 6, cy, cz)
    _, rc0 = raios_par(ZP, ZC0)
    peca += engrenagem(ZC0, rc0, *X["piloto"], FASE["c0"], cy, cz)
    for g in (3, 2, 1):
        _, rc = raios_par(ZO[g], ZC[g])
        peca += engrenagem(ZC[g], rc, *X[f"g{g}"], FASE[f"c{g}"], cy, cz)
    # entre as engrenagens, colares que dão corpo ao eixo
    for a, b in ((74, 116), (132, 138), (154, 198), (32, 58)):
        peca += eixo_x(15.5, a, b, cy, cz)
    peca += engrenagem(ZCR, RAIO_RE["c"], 16, 32, FASE["cr"], cy, cz)
    return peca

if __name__ == "__main__":
    principal("trem_secundario", construir)
