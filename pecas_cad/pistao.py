"""Pistão com anéis — Fig. 325-A itens 8 e 7.

Três anéis nas canaletas, saia, cubos do pino e o pino. A mesma malha serve aos seis cilindros
(campo "malha" no parts.json).

Referencial local: origem no centro do pino, y ao longo do cilindro, x ao longo do pino.
"""
from _comum import caixa, cil, principal, tubo
from _motor import ALTURA_PISTAO, DIAMETRO, PINO_R

# ---------------------------------------------------------------- parâmetros (mm)
TOPO, SAIA = ALTURA_PISTAO, -34.0
RAIO = DIAMETRO / 2 - 0.7
ANEIS = [(TOPO - 8.0, 2.4), (TOPO - 14.5, 2.4), (TOPO - 22.5, 4.5)]  # (y, altura); o último é o de óleo
CANALETA = 3.0
VAO_R, CABECA = 42.0, 10.0
BIELA_MEIA = 14.0


def construir():
    peca = cil(RAIO, (0, SAIA, 0), (0, TOPO, 0))
    for y, h in ANEIS:
        peca -= tubo(RAIO + 1, RAIO - CANALETA, (0, y - h / 2 - 0.5, 0), (0, y + h / 2 + 0.5, 0))
        peca += tubo(DIAMETRO / 2 - 0.05, RAIO - CANALETA - 0.2, (0, y - h / 2, 0), (0, y + h / 2, 0))
    # vão interno, menos os dois cubos do pino
    vao = cil(VAO_R, (0, SAIA - 1, 0), (0, TOPO - CABECA, 0))
    for s in (-1, 1):
        vao -= caixa(sorted((s * BIELA_MEIA, s * 50)), (-18, TOPO), (-19, 19))
    peca -= vao
    # pino, vazado
    peca += cil(PINO_R, (-RAIO + 4, 0, 0), (RAIO - 4, 0, 0))
    peca -= cil(6.5, (-RAIO + 3, 0, 0), (RAIO - 3, 0, 0))
    return peca


if __name__ == "__main__":
    principal("pistao", construir)
