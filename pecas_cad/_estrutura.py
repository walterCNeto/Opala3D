"""Traçado das longarinas e do assoalho traseiro, no referencial do carro (mm; x frente, y cima,
+z direita). Só dados, sem build123d: o gerar_pecas.py (Blender) também importa.
"""

LONG_MEIA_L = 32.0  # meia largura do perfil caixa
LONG_PAREDE = 3.0
# (x, |z| do eixo, y de baixo, y de cima), da frente para trás
LONGARINA = [
    (1650.0, 290.0, 297.0, 367.0),  # à frente da travessa: barra estabilizadora e braço intermediário
    (900.0, 290.0, 297.0, 367.0),
    (660.0, 450.0, 235.0, 297.0),  # abre para fora e desce até encostar por baixo do assoalho
    (-940.0, 450.0, 235.0, 300.0),
    (-990.0, 450.0, 262.0, 352.0),
    (-1180.0, 480.0, 590.0, 680.0),
    (-1240.0, 485.0, 620.0, 682.0),  # por cima do eixo; a mola traseira assenta por baixo
    (-1450.0, 485.0, 620.0, 682.0),
    (-1790.0, 512.0, 420.0, 482.0),  # ao lado do tanque
    (-2470.0, 512.0, 420.0, 482.0),
]
LONG_FACE_DIANT = LONGARINA[0][1] + LONG_MEIA_L  # |z| da face de fora no trecho dianteiro

# assoalho traseiro: face de baixo em (x, y), do encosto do banco até atrás do tanque
PISO_E = 3.0
PISO_MEIA_L = 560.0
PISO_TRAS = [(-940.0, 297.0), (-940.0, 560.0), (-1150.0, 682.0), (-1560.0, 682.0), (-1790.0, 482.0), (-2445.0, 482.0)]
REBAIXO_X, REBAIXO_MEIA_L, REBAIXO_Y = (-2430.0, -1860.0), 474.0, 500.0  # alojamento do tanque (face de baixo)
TRAVESSA_TRAS = ((-2445.0, -2412.0), (450.0, 483.0))  # (x, y), entre as duas longarinas
