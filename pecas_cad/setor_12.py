"""Setor da 1ª e 2ª — Fig. 344 item 15 (e a alavanca externa, Fig. 345 item 28): eixo que atravessa a tampa,
braço de fora, cubo e braço de dentro, que empurra a haste de mudança por um pino.
Gira em torno do eixo da alavanca (paralelo a z). Referencial: o do câmbio, na posição neutra."""
import math

from _comum import cil, prisma
from _transmissao import C_CAM, TR, principal
from build123d import Plane

S = C_CAM["setores"]
X0, Y0, ANG = S["x12"], S["y12"], math.radians(-112.0)


VARIOS_SOLIDOS = True  # peças de vários corpos (eixos, anéis, pinos)


def construir():
    ponta = (X0 + 46 * math.cos(ANG), Y0 + 46 * math.sin(ANG))
    n = (-math.sin(ANG), math.cos(ANG))
    peca = cil(8, (X0, Y0, -120), (X0, Y0, S["z"] - 3))  # eixo pela bucha da tampa
    peca += cil(12, (X0, Y0, -117), (X0, Y0, -110))
    braco = Plane(origin=(0, 0, -117), x_dir=(1, 0, 0), z_dir=(0, 0, 1))  # braço de fora
    peca += prisma([(X0 + n[0] * 12, Y0 + n[1] * 12), (ponta[0] + n[0] * 8, ponta[1] + n[1] * 8),
                    (ponta[0] - n[0] * 8, ponta[1] - n[1] * 8), (X0 - n[0] * 12, Y0 - n[1] * 12)], 7, braco)
    peca += cil(11, (*ponta, -120), (*ponta, -110))
    peca -= cil(4.5, (*ponta, -121), (*ponta, -109))
    peca += cil(14, (X0, Y0, S["z"] - 6), (X0, Y0, S["z"] + 6))  # cubo de dentro
    dentro = Plane(origin=(0, 0, S["z"] - 3), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    peca += prisma([(X0 - 7, Y0), (X0 + 7, Y0), (X0 + 5, TR["y"] + 5), (X0 - 5, TR["y"] + 5)], 6, dentro)
    peca += cil(4, (X0, TR["y"], S["z"] - 3), (X0, TR["y"], TR["z12"]))  # pino que pega na haste
    return peca

if __name__ == "__main__":
    principal("setor_12", construir)
