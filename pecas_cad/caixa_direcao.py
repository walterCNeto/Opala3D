"""Caixa de direção (setor de rolete e sem-fim) — Fig. 348.

Itens do catálogo: 9 caixa da direção; 2 tampa superior com 3 (parafusos), 4 (porca do regulador)
e 5 (bujão); 15 tampa da caixa (mancal inferior do sem-fim) com 14 (parafusos); 7 eixo do setor,
saindo por baixo, com 12 (porca); 24 árvore da direção, entrando por trás e por cima; aba lateral
de fixação na longarina com 3 furos.

Referencial local = o do carro (x frente, y cima, z direita; a peça fica do lado esquerdo, então
-z é o lado de fora). O pescoço e a árvore seguem o eixo da coluna_direcao e o eixo do setor fica
sobre o pivô do braço Pitman. No envelope de 160 mm o eixo da árvore sairia quase no fundo da
peça, por isso a tampa dianteira fica mais alta que o prolongamento dele.
"""
import math

from build123d import Plane, Vector

from _comum import (aba, caixa, cil, filete, furar_aba, nervura, prisma, principal, retangulo_chanfrado,
                    sextavado, tubo, unir)

# ---------------------------------------------------------------- parâmetros (mm)
# sem-fim: ponto onde a coluna_direcao termina e direção da árvore (para trás e para cima)
ENTRADA = (-70.0, 0.0, 40.0)
EIXO_ARVORE = (-0.88479, 0.46591, 0.00832)
T_PESCOCO, T_FIM_PESCOCO = -5.0, 62.0  # t = distância da ENTRADA para a frente/baixo
R_PESCOCO, R_ARVORE, T_PONTA = 25.0, 10.0, -16.0
# tampa dianteira (item 15): face perpendicular à árvore, na frente do cabeçote
TAMPA_C = (68.0, -9.0, 26.0)
TAMPA_MEIA, TAMPA_E, TAMPA_PCD = 29.0, 9.0, 20.0
# eixo do setor (x, z): sobre o pivô do braço Pitman
SETOR_X, SETOR_Z = 11.5, 20.0
R_SETOR, R_EIXO_SETOR = 29.0, 15.0
SETOR_Y0, FUNDO_Y = -68.0, -80.0
# cabeçote e tampa superior
CABECA_X, CABECA_Y, CABECA_Z = (-36.0, 57.0), (-27.0, 44.0), (-14.0, 58.0)
TOPO_MEIA, TOPO_Y = (47.0, 46.0), (42.0, 52.0)
TAMPA_SUP_Y = 62.0
TOPO_Z = 14.0
# aba de fixação (plano xy, na face de fora): três furos em triângulo, como no item 9 da figura
ABA_Z, ABA_E = -70.0, 12.0
ABA_CONTORNO = [(38, -14), (46, -28), (40, -40), (30, -48), (40, -62), (36, -74), (22, -80), (6, -76),
                (-4, -66), (-40, -62), (-52, -52), (-48, -40), (-34, -34), (-6, -34), (10, -26), (22, -14)]
ABA_FUROS = [(28, -27), (-37, -49), (22, -66)]
ABA_FURO_D, ABA_ESCAREADO = 12.0, 19.0


def no_eixo(t):
    """Ponto do eixo do sem-fim a t mm da entrada, andando para a frente e para baixo."""
    return tuple(e - d * t for e, d in zip(ENTRADA, EIXO_ARVORE))


def construir():
    frente = tuple(-c for c in EIXO_ARVORE)

    # corpo: cabeçote em volta do sem-fim, perna do eixo do setor e pescoço alinhado com a coluna
    cabeca = filete(caixa(CABECA_X, CABECA_Y, CABECA_Z), raio=11.0)
    setor = cil(R_SETOR, (SETOR_X, SETOR_Y0, SETOR_Z), (SETOR_X, 0, SETOR_Z))
    bucha = cil(R_SETOR + 4, (SETOR_X, SETOR_Y0, SETOR_Z), (SETOR_X, SETOR_Y0 + 10, SETOR_Z))
    pescoco = cil(R_PESCOCO, no_eixo(T_PESCOCO), no_eixo(T_FIM_PESCOCO))
    anel = cil(R_PESCOCO + 3.5, no_eixo(2), no_eixo(12))
    peca = unir(cabeca, setor, bucha, pescoco, anel)

    # item 24: ponta da árvore com estrias
    peca += cil(R_ARVORE, no_eixo(T_PONTA), no_eixo(0))
    lateral = Vector(*EIXO_ARVORE).cross(Vector(0, 0, 1)).normalized()
    outro = Vector(*EIXO_ARVORE).cross(lateral).normalized()
    for i in range(10):
        a = 2 * math.pi * i / 10
        d = (lateral * math.cos(a) + outro * math.sin(a)) * R_ARVORE
        peca -= cil(1.3, tuple(Vector(*no_eixo(T_PONTA - 1)) + d), tuple(Vector(*no_eixo(T_PESCOCO - 3)) + d))

    # item 15: tampa quadrada do mancal do sem-fim, com junta saliente e 4 parafusos (item 14)
    n = Vector(*frente).normalized()
    plano = Plane(origin=Vector(*TAMPA_C) - n * TAMPA_E, x_dir=(0, 0, 1), z_dir=n)
    ressalto = prisma(retangulo_chanfrado(TAMPA_MEIA - 4, TAMPA_MEIA - 4, 9), 30, plano.offset(-27))
    junta = prisma(retangulo_chanfrado(TAMPA_MEIA, TAMPA_MEIA, 8), 3, plano)
    entre = prisma(retangulo_chanfrado(TAMPA_MEIA - 3, TAMPA_MEIA - 3, 8), 3, plano.offset(2.5))
    tampa = prisma(retangulo_chanfrado(TAMPA_MEIA, TAMPA_MEIA, 8), TAMPA_E - 5, plano.offset(5))
    peca = unir(peca, ressalto, junta, entre, tampa)
    face = plano.offset(TAMPA_E)
    peca += cil(13, tuple(face.origin - n), tuple(face.origin + n * 3))
    for u in (-TAMPA_PCD, TAMPA_PCD):
        for v in (-TAMPA_PCD, TAMPA_PCD):
            c = face.from_local_coords(Vector(u, v, -0.5))
            peca += cil(6.5, tuple(c), tuple(c + n * 2.0))  # arruela
            peca += sextavado(tuple(c + n * 1.5), tuple(n), 9, 5)

    # flange superior e tampa (itens 2, 3, 4, 5)
    topo = Plane(origin=(SETOR_X, TOPO_Y[0], TOPO_Z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    peca += prisma(retangulo_chanfrado(*TOPO_MEIA, 17), TOPO_Y[1] - TOPO_Y[0], topo)
    tampa_sup = Plane(origin=(SETOR_X, TOPO_Y[1] + 1.5, TOPO_Z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    peca += prisma(retangulo_chanfrado(TOPO_MEIA[0] - 3, TOPO_MEIA[1] - 3, 17), 2.5, tampa_sup.offset(-2.0))
    peca += prisma(retangulo_chanfrado(TOPO_MEIA[0] - 1, TOPO_MEIA[1] - 1, 18), TAMPA_SUP_Y - TOPO_Y[1] - 2.5,
                   tampa_sup)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = SETOR_X + sx * 32, TOPO_Z + sz * 31
            peca += cil(9, (x, TAMPA_SUP_Y - 2, z), (x, TAMPA_SUP_Y + 2, z))
            peca += sextavado((x, TAMPA_SUP_Y + 1.5, z), (0, 1, 0), 13, 7)  # item 3
    # regulador do setor com contraporca (item 4)
    peca += cil(15, (SETOR_X, TAMPA_SUP_Y - 2, SETOR_Z), (SETOR_X, TAMPA_SUP_Y + 4, SETOR_Z))
    peca += sextavado((SETOR_X, TAMPA_SUP_Y + 3.5, SETOR_Z), (0, 1, 0), 19, 8)
    peca += cil(6, (SETOR_X, TAMPA_SUP_Y + 11, SETOR_Z), (SETOR_X, TAMPA_SUP_Y + 17, SETOR_Z))
    peca -= caixa((SETOR_X - 1.2, SETOR_X + 1.2), (TAMPA_SUP_Y + 14, TAMPA_SUP_Y + 18), (SETOR_Z - 7, SETOR_Z + 7))
    # bujão de enchimento (item 5), com sextavado interno
    bx, bz = SETOR_X - 8, TOPO_Z - 22
    peca += cil(14, (bx, TAMPA_SUP_Y - 2, bz), (bx, TAMPA_SUP_Y + 5, bz))
    peca += cil(11, (bx, TAMPA_SUP_Y + 4, bz), (bx, 80, bz))
    peca -= sextavado((bx, 73, bz), (0, 1, 0), 10, 9)

    # item 7: eixo do setor saindo por baixo, estriado, com a porca (item 12) rente ao fundo
    eixo = cil(R_EIXO_SETOR, (SETOR_X, FUNDO_Y, SETOR_Z), (SETOR_X, SETOR_Y0 + 2, SETOR_Z))
    for i in range(18):
        a = 2 * math.pi * i / 18
        x, z = SETOR_X + R_EIXO_SETOR * math.cos(a), SETOR_Z + R_EIXO_SETOR * math.sin(a)
        eixo -= cil(1.2, (x, FUNDO_Y - 1, z), (x, SETOR_Y0 - 5, z))
    peca += eixo
    peca += tubo(22, R_EIXO_SETOR - 2, (SETOR_X, SETOR_Y0 - 5, SETOR_Z), (SETOR_X, SETOR_Y0 + 1, SETOR_Z))

    # aba de fixação com 3 furos, ligada à perna do setor por um apoio
    plano_aba = Plane(origin=(0, 0, ABA_Z), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    peca += aba(ABA_CONTORNO, ABA_E, plano_aba)
    z0 = ABA_Z + ABA_E - 1
    apoio = [(26, -22), (34, -40), (24, -62), (6, -70), (-8, -58), (-8, -40), (8, -22)]
    peca += prisma(apoio, SETOR_Z - 12 - z0, plano_aba.offset(z0 - ABA_Z))
    peca += nervura((-38, -48, z0), (-4, -48, z0), (-4, -48, 2), 9)
    peca = furar_aba(peca, plano_aba, ABA_E, ABA_FUROS, ABA_FURO_D, ABA_ESCAREADO)
    return peca


if __name__ == "__main__":
    principal("caixa_direcao", construir)
