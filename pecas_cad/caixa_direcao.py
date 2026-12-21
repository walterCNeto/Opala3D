"""Caixa de direção (setor de rolete e sem-fim) — Fig. 348.

Itens do catálogo: 9 caixa da direção; 2 tampa superior com 3 (parafusos), 4 (porca do regulador)
e 5 (bujão); 15 tampa da caixa (mancal inferior do sem-fim) com 14 (parafusos); 7 eixo do setor,
saindo por baixo, com 12 (porca); 24 árvore da direção, entrando por trás e por cima; perna do eixo
do setor com a flange de 3 furos que fixa a caixa na longarina.

Referencial local = o do carro (x frente, y cima, z direita; a peça fica do lado esquerdo, então
-z é o lado de fora). O eixo do sem-fim é o da coluna_direcao (sai da `geo` dela), do pescoço até a
tampa dianteira. Ao lado dele, a câmara do setor em pé: tampa em cima, perna comprida embaixo e o
eixo sobre o pivô do braço Pitman. O sem-fim fica 68 mm para dentro do eixo do setor, para a coluna
passar por dentro das buchas da bandeja superior.
"""
import math

from build123d import Plane, Vector

from _comum import (aba, caixa, cil, cone, espiga, filete, furar_aba, geo_de, prisma, principal, retangulo_chanfrado,
                    sextavado, tubo, unir)

# ---------------------------------------------------------------- parâmetros (mm)
POS = Vector(*geo_de("caixa_direcao")["pos"])


def _eixo_da_coluna():
    """(ponto de entrada, direção para a frente e para baixo) do eixo da coluna, no local da caixa."""
    g = geo_de("coluna_direcao")
    a, _, c = (math.radians(v) for v in g["rot"])
    cima = Vector(-math.sin(c), math.cos(c) * math.cos(a), math.cos(c) * math.sin(a))  # Rx·Rz·(0,1,0)
    return Vector(*g["pos"]) - cima * (g["h"] / 2) - POS, -cima


ENTRADA, FRENTE = _eixo_da_coluna()
R_PESCOCO, T_PESCOCO = 27.0, (-14.0, 34.0)  # t = distância da ENTRADA ao longo do eixo
R_SEMFIM, T_SEMFIM = 35.0, (24.0, 122.0)
R_ARVORE, T_PONTA = 10.0, -22.0
T_TAMPA, TAMPA_MEIA, TAMPA_E, TAMPA_PCD = 138.0, 31.0, 10.0, 21.0
# eixo do setor (x, z): sobre o pivô do braço Pitman
SETOR_X, SETOR_Z = 11.5, 20.0
# câmara do setor (intervalos) e tampa superior
CAMARA_X, CAMARA_Y, CAMARA_Z = (-28.0, 52.0), (6.0, 72.0), (-14.0, 66.0)
FLANGE_Y, TAMPA_SUP_Y = (70.0, 79.0), 90.0
TOPO_CX, TOPO_CZ, TOPO_MEIA = 12.0, 26.0, (44.0, 46.0)
# perna do eixo do setor
PERNA_R, PERNA_Y0, FUNDO_Y = 24.0, -34.0, -45.0  # curta: o tirante passa por baixo com a roda no alto
R_EIXO_SETOR = 15.0
# flange de fixação na longarina (plano xy, face de fora da perna): três furos
ABA_Z, ABA_E = -25.0, 11.0
ABA_FUROS = [(14.0, -9.7), (-27.0, -24.5), (14.0, -37.0)]
ABA_CONTORNO = [(26, -4), (28, -13), (22, -21), (22, -28), (28, -34), (26, -42), (16, -45), (3, -44),
                (-12, -35), (-32, -31), (-39, -27), (-39, -21), (-30, -17), (-12, -15), (0, -6), (12, -2)]
ABA_FURO_D, ABA_ESCAREADO = 11.0, 18.0


def no_eixo(t):
    """Ponto do eixo do sem-fim a t mm da entrada, andando para a frente e para baixo."""
    return tuple(ENTRADA + FRENTE * t)


def sem_fim():
    """Pescoço, tubo do sem-fim, tampa dianteira (item 15) e a ponta estriada da árvore (item 24)."""
    peca = cil(R_PESCOCO, no_eixo(T_PESCOCO[0]), no_eixo(T_PESCOCO[1]))
    peca += cil(R_PESCOCO + 3.5, no_eixo(-8), no_eixo(1))  # anel de aperto da capa da coluna
    peca += cone(R_PESCOCO, R_SEMFIM, no_eixo(T_SEMFIM[0] - 12), no_eixo(T_SEMFIM[0] + 1))
    peca += cil(R_SEMFIM, no_eixo(T_SEMFIM[0]), no_eixo(T_SEMFIM[1]))
    peca += cil(R_ARVORE, no_eixo(T_PONTA), no_eixo(T_PESCOCO[0] + 2))
    lateral = FRENTE.cross(Vector(0, 0, 1)).normalized()
    outro = FRENTE.cross(lateral).normalized()
    for i in range(10):
        a = 2 * math.pi * i / 10
        d = (lateral * math.cos(a) + outro * math.sin(a)) * R_ARVORE
        peca -= cil(1.3, tuple(Vector(*no_eixo(T_PONTA - 1)) + d), tuple(Vector(*no_eixo(T_PESCOCO[0] - 1)) + d))

    # face dianteira quadrada, perpendicular à árvore: flange da caixa, juntas e tampa com 4 parafusos
    plano = Plane(origin=Vector(*no_eixo(T_TAMPA - TAMPA_E)), x_dir=(0, 0, 1), z_dir=FRENTE)

    def quadrado(meia, h, desl, chanfro=9):
        return prisma(retangulo_chanfrado(meia, meia, chanfro), h, plano.offset(desl))

    peca = unir(peca, quadrado(TAMPA_MEIA, 12, T_SEMFIM[1] - T_TAMPA + TAMPA_E - 8),
                quadrado(TAMPA_MEIA - 3, 3, -4), quadrado(TAMPA_MEIA, 3, -1.5),
                quadrado(TAMPA_MEIA - 3, 3, 1), quadrado(TAMPA_MEIA, TAMPA_E - 3.5, 3.5))
    face = plano.offset(TAMPA_E)
    peca += cil(13, tuple(face.origin - FRENTE), tuple(face.origin + FRENTE * 2.5))
    for u in (-TAMPA_PCD, TAMPA_PCD):
        for v in (-TAMPA_PCD, TAMPA_PCD):
            c = face.from_local_coords(Vector(u, v, -0.5))
            peca += cil(6.5, tuple(c), tuple(c + FRENTE * 2.0))  # arruela
            peca += sextavado(tuple(c + FRENTE * 1.5), tuple(FRENTE), 9, 5)  # item 14
    return peca


def setor():
    """Câmara do setor, tampa superior (itens 2 a 5), perna e eixo (itens 7 e 12)."""
    peca = filete(caixa(CAMARA_X, CAMARA_Y, CAMARA_Z), raio=12.0)
    # alma que une a câmara ao tubo do sem-fim
    meio = Vector(*no_eixo(64))
    peca += caixa((-16, 44), (meio.Y - 24, meio.Y + 20), (CAMARA_Z[1] - 8, meio.Z - 12))

    # flange superior, junta (item 1) e tampa (item 2) com 4 parafusos (item 3)
    def topo(y):
        return Plane(origin=(TOPO_CX, y, TOPO_CZ), x_dir=(1, 0, 0), z_dir=(0, 1, 0))

    peca += prisma(retangulo_chanfrado(*TOPO_MEIA, 16), FLANGE_Y[1] - FLANGE_Y[0], topo(FLANGE_Y[0]))
    peca += prisma(retangulo_chanfrado(TOPO_MEIA[0] - 3, TOPO_MEIA[1] - 3, 16), 2.5, topo(FLANGE_Y[1] - 0.5))
    peca += prisma(retangulo_chanfrado(TOPO_MEIA[0] - 1, TOPO_MEIA[1] - 1, 17), TAMPA_SUP_Y - FLANGE_Y[1] - 1.5,
                   topo(FLANGE_Y[1] + 1.5))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = TOPO_CX + sx * 31, TOPO_CZ + sz * 32
            peca += cil(9, (x, TAMPA_SUP_Y - 2, z), (x, TAMPA_SUP_Y + 2, z))
            peca += sextavado((x, TAMPA_SUP_Y + 1.5, z), (0, 1, 0), 13, 7)
    # regulador do setor com contraporca (item 4)
    peca += cil(15, (SETOR_X, TAMPA_SUP_Y - 2, SETOR_Z), (SETOR_X, TAMPA_SUP_Y + 4, SETOR_Z))
    peca += sextavado((SETOR_X, TAMPA_SUP_Y + 3.5, SETOR_Z), (0, 1, 0), 18, 8)
    peca += cil(6, (SETOR_X, TAMPA_SUP_Y + 11, SETOR_Z), (SETOR_X, TAMPA_SUP_Y + 17, SETOR_Z))
    peca -= caixa((SETOR_X - 1.2, SETOR_X + 1.2), (TAMPA_SUP_Y + 14, TAMPA_SUP_Y + 18), (SETOR_Z - 7, SETOR_Z + 7))
    # bujão de enchimento (item 5), com sextavado interno
    bx, bz = SETOR_X - 6, TOPO_CZ + 24
    peca += cil(13, (bx, TAMPA_SUP_Y - 2, bz), (bx, TAMPA_SUP_Y + 5, bz))
    peca += cil(10, (bx, TAMPA_SUP_Y + 4, bz), (bx, TAMPA_SUP_Y + 15, bz))
    peca -= sextavado((bx, TAMPA_SUP_Y + 9, bz), (0, 1, 0), 9, 7)

    # perna comprida do eixo do setor, com a boca do rolamento (itens 10 e 11) embaixo
    peca += cone(PERNA_R, PERNA_R + 8, (SETOR_X, -24, SETOR_Z), (SETOR_X, CAMARA_Y[0] + 3, SETOR_Z))
    peca += cil(PERNA_R, (SETOR_X, PERNA_Y0, SETOR_Z), (SETOR_X, -23, SETOR_Z))
    peca += cil(PERNA_R + 2.5, (SETOR_X, PERNA_Y0, SETOR_Z), (SETOR_X, PERNA_Y0 + 9, SETOR_Z))
    eixo = cil(R_EIXO_SETOR, (SETOR_X, FUNDO_Y, SETOR_Z), (SETOR_X, PERNA_Y0 + 2, SETOR_Z))
    for i in range(18):
        a = 2 * math.pi * i / 18
        x, z = SETOR_X + R_EIXO_SETOR * math.cos(a), SETOR_Z + R_EIXO_SETOR * math.sin(a)
        eixo -= cil(1.2, (x, FUNDO_Y - 1, z), (x, PERNA_Y0 - 4, z))
    peca += eixo
    peca += tubo(19, R_EIXO_SETOR - 2, (SETOR_X, PERNA_Y0 - 4, SETOR_Z), (SETOR_X, PERNA_Y0 + 1, SETOR_Z))
    return peca


# Bocais de conexão (mm, no referencial local da peça = o do STL): `pos` é a boca, `dir` a saída (unitária), `d` o diâmetro externo.
# tools/gerar_bocais.py copia esta lista para data/parts.json; tools/conferir_bocais_malha.py confere que a boca está na malha.
BOCAIS = [
    {"id": "pressao", "pos": [68.0, 58.0, 44.0], "dir": [1, 0, 0], "d": 14.0, "tipo": "espiga"},
    {"id": "retorno", "pos": [68.0, 24.0, 44.0], "dir": [1, 0, 0], "d": 14.0, "tipo": "espiga"},
]


def construir():
    peca = setor() + sem_fim()
    # as duas bocas da válvula rotativa (pressão em cima, retorno embaixo), na face da frente da câmara
    peca += espiga((68.0, 58.0, 44.0), (1, 0, 0), 14.0, comp=24.0) + espiga((68.0, 24.0, 44.0), (1, 0, 0), 14.0, comp=24.0)
    plano = Plane(origin=(0, 0, ABA_Z), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    peca += aba(ABA_CONTORNO, ABA_E, plano)
    peca += prisma([(24, -5), (24, -40), (0, -40), (-8, -31), (-8, -18), (2, -6)], SETOR_Z - 10 - (ABA_Z + ABA_E - 1),
                   plano.offset(ABA_E - 1))
    return furar_aba(peca, plano, ABA_E, ABA_FUROS, ABA_FURO_D, ABA_ESCAREADO)


if __name__ == "__main__":
    principal("caixa_direcao", construir)
