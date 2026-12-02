"""Tampa do cabeçote (dos balancins) — Fig. 325-B item 5.

Itens do catálogo: chapa estampada, com a aba da junta (29) e as presilhas; 3 os dois parafusos de
fixação, com 2 (arruelas de fixação); 4 tampa do bocal de óleo, na frente.

Referencial local = o do carro, centrado em geo.pos (x frente, y cima, +z direita).
"""
import math

from _comum import caixa, cil, cone, filete, principal, retangulo_chanfrado, secoes, sextavado

# ---------------------------------------------------------------- parâmetros (mm)
MEIO_X, MEIO_Z, BASE = 325.0, 100.0, -30.0
ABA_E, CHAPA = 4.0, 3.0
# (y, meia x, meia z, chanfro) das seções da estampagem
PERFIL = [(-27.0, 321.0, 90.0, 34.0), (-2.0, 318.0, 82.0, 34.0), (6.0, 308.0, 70.0, 30.0), (16.0, 302.0, 62.0, 28.0)]
TOPO = PERFIL[-1][0]
PARAFUSOS_X = (-150.0, 150.0)
BOCAL_X, BOCAL_Z = 232.0, 18.0


def contorno(y, mx, mz, c):
    return [(x, y, z) for x, z in retangulo_chanfrado(mx, mz, c)]


def casca(folga):
    """Estampagem; folga > 0 encolhe, para o vão interno."""
    perfil = [(y - folga, mx - folga, mz - folga, c) for y, mx, mz, c in PERFIL]
    if folga:
        perfil[0] = (BASE - 1, *perfil[0][1:])
    return secoes(*(contorno(*s) for s in perfil))


def construir():
    peca = secoes(contorno(BASE, MEIO_X, MEIO_Z, 38), contorno(BASE + ABA_E, MEIO_X, MEIO_Z, 38))
    peca += casca(0)
    # friso estampado e as duas almofadas dos parafusos
    peca += filete(caixa((-120, 120), (TOPO - 2, TOPO + 3.5), (-24, 24)), raio=2.0)
    for x in PARAFUSOS_X:
        peca += cil(27, (x, TOPO - 3, 0), (x, TOPO + 2, 0))
    peca -= casca(CHAPA)
    # presilhas da aba
    for x in (-250, -90, 90, 250):
        for s in (-1, 1):
            peca += caixa((x - 14, x + 14), (BASE, BASE + 7), sorted((s * 86, s * MEIO_Z)))
    for x in PARAFUSOS_X:
        peca += cil(10, (x, TOPO - 8, 0), (x, TOPO + 2, 0))
        peca += cil(15, (x, TOPO + 1.5, 0), (x, TOPO + 4.5, 0))  # item 2
        peca += sextavado((x, TOPO + 4, 0), (0, 1, 0), 14, 8)  # item 3
    # item 4: bocal e tampa recartilhada
    peca += cil(21, (BOCAL_X, TOPO - 5, BOCAL_Z), (BOCAL_X, TOPO + 4, BOCAL_Z))
    tampa = cil(31, (BOCAL_X, TOPO + 3.5, BOCAL_Z), (BOCAL_X, TOPO + 10, BOCAL_Z))
    for i in range(20):
        a = 2 * math.pi * i / 20
        x, z = BOCAL_X + 32 * math.cos(a), BOCAL_Z + 32 * math.sin(a)
        tampa -= cil(2.4, (x, TOPO + 3, z), (x, TOPO + 11, z))
    peca += tampa + cone(24, 17, (BOCAL_X, TOPO + 9.5, BOCAL_Z), (BOCAL_X, TOPO + 14, BOCAL_Z))
    return peca


if __name__ == "__main__":
    principal("tampa_valvulas", construir)
