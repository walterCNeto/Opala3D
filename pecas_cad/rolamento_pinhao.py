"""Rolamentos do pinhão — Fig. 346 itens 6 e 9 (e o espaçador, 7): dois rolamentos de rolos cônicos no focinho da
carcaça, em volta do eixo do pinhão (inclinado como o do cardã). Fixos.
Referencial: o do carro centrado em geo.pos (centro do eixo traseiro)."""
import math

from build123d import Axis

from _transmissao import INCL, perfil_revolvido

VARIOS_SOLIDOS = True


def construir():
    a = perfil_revolvido([(118, 24.2), (118, 26.4), (138, 26.4), (138, 24.2)])
    b = perfil_revolvido([(150, 24.2), (150, 26.4), (168, 26.4), (168, 24.2)])
    esp = perfil_revolvido([(138, 24.2), (138, 25.2), (150, 25.2), (150, 24.2)])
    return (a + b + esp).rotate(Axis.Z, math.degrees(INCL))

if __name__ == "__main__":
    from _transmissao import principal
    principal("rolamento_pinhao", construir)
