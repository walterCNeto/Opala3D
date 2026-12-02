"""Cotas comuns do motor 250 (6 em linha): cilindros, mancais, válvulas, dutos e plano da correia."""
import json

from build123d import Vector

from _comum import PARTS, cil, cone, geo_de

_MOTOR = json.loads(PARTS.read_text(encoding="utf-8-sig"))["veiculo"]["motor"]
DIAMETRO, CURSO = _MOTOR["diametro_mm"], _MOTOR["curso_mm"]
ENTRE_CILINDROS = 111.76  # 4,4"
# x dos cilindros (do 1º, na frente, ao 6º) e dos 7 mancais, relativos a geo.pos do bloco
CILINDROS = [ENTRE_CILINDROS * (2.5 - i) for i in range(6)]
MANCAIS = [ENTRE_CILINDROS * (3 - i) for i in range(7)]
MANCAIS[0], MANCAIS[-1] = 334.0, -334.0  # os das pontas ficam dentro das paredes
VALVULA_ADM, VALVULA_ESC = 43.65, 38.1  # diâmetro das cabeças
# ordem das válvulas da frente para trás: E I | I E | E I | I E | E I | I E
VALVULA_DX = 24.0
ESCAPE_X = [c + (VALVULA_DX if i % 2 == 0 else -VALVULA_DX) for i, c in enumerate(CILINDROS)]
ADMISSAO_X = [c - (VALVULA_DX if i % 2 == 0 else -VALVULA_DX) for i, c in enumerate(CILINDROS)]
# dutos na face esquerda do cabeçote: 6 de escape e 3 de admissão (aos pares)
DUTOS_ADM = [(ADMISSAO_X[i] + ADMISSAO_X[i + 1]) / 2 for i in (0, 2, 4)]
DUTO_Y = 668.0  # altura (no carro) do centro dos dutos
FACE_COLETORES = -125.0  # z (no carro) da face do cabeçote

EIXO_Y = geo_de("virabrequim")["pos"][1]

# ---------------------------------------------------------------- correia
PLANO_CORREIA = 1562.0  # x (no carro) do plano médio das três polias
CANAL_LARGURA, CANAL_FUNDO = 20.0, 11.0
POLIAS = {  # id: (y, z, raio externo)
    "polia_virabrequim": (EIXO_Y, 0.0, 85.0),
    "bomba_agua": (geo_de("bomba_agua")["pos"][1], geo_de("bomba_agua")["pos"][2], 52.0),
    "alternador": (geo_de("alternador")["pos"][1], geo_de("alternador")["pos"][2], 35.0),
}


def aro_em_v(x, raio, y=0.0, z=0.0):
    """Aro de polia com canal em V, eixo x, centrado em (x, y, z)."""
    w = CANAL_LARGURA
    a, b, c, d = x - w / 2, x - w * 0.28, x + w * 0.28, x + w / 2

    def p(v):
        return (v, y, z)

    aro = cil(raio, p(a), p(b)) + cone(raio, raio - CANAL_FUNDO, p(b), p(x))
    return aro + cone(raio - CANAL_FUNDO, raio, p(x), p(c)) + cil(raio, p(c), p(d))


def local(geo_id):
    """Converte um ponto do carro para o referencial local (sem rotação) da peça."""
    pos = Vector(*geo_de(geo_id)["pos"])
    return lambda x, y, z: (x - pos.X, y - pos.Y, z - pos.Z)
