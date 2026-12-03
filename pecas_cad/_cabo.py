"""Peças comuns aos cabos da bateria: o terminal que abraça o polo e o olhal parafusado."""
from build123d import Vector

from _bateria import TERMINAL_Y
from _comum import caixa, cil, sextavado, tubo

CABO_R = 7.5


def terminal_polo(L, polo, saida):
    """Braçadeira em volta do polo (centro `polo`, no carro, na altura do terminal) com o parafuso e a
    luva do cabo saindo na direção `saida`."""
    p, d = Vector(*polo), Vector(*saida).normalized()
    peca = tubo(16, 7.5, L(tuple(p - Vector(0, 8, 0))), L(tuple(p + Vector(0, 7, 0))))
    peca += cil(CABO_R + 2.5, L(tuple(p + d * 12)), L(tuple(p + d * 36)))
    lado = d.cross(Vector(0, 1, 0)).normalized()
    peca += cil(4, L(tuple(p - d * 17 - lado * 13)), L(tuple(p - d * 17 + lado * 13)))
    peca += cil(6, L(tuple(p - d * 11)), L(tuple(p - d * 19)))
    return peca + sextavado(L(tuple(p - d * 17 + lado * 12)), tuple(lado), 10, 6)


def olhal(L, centro, eixo, furo=0.0):
    """Terminal de olhal no plano perpendicular a `eixo`."""
    c, e = Vector(*centro), Vector(*eixo).normalized()
    a, b = L(tuple(c - e * 2.5)), L(tuple(c + e * 2.5))
    return tubo(13, furo, a, b) if furo else cil(13, a, b)


__all__ = ["CABO_R", "TERMINAL_Y", "caixa", "olhal", "terminal_polo"]
