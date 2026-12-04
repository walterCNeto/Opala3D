"""Rolamento da caixa do diferencial (lado esquerdo) — Fig. 346 item 12 (e 16, o do lado oposto, espelho):
rolamento de rolos cônicos no munhão da caixa, apoiado na sede. Fixo. Referencial: o do carro centrado em
geo.pos (centro do eixo traseiro)."""
from _comum import cil, cone, tubo

VARIOS_SOLIDOS = True


def construir():
    pista_ext = cone(60, 56, (0, 0, -102), (0, 0, -78)) - cil(50, (0, 0, -103), (0, 0, -77))
    pista_int = tubo(46, 40, (0, 0, -100), (0, 0, -76))
    rolos = tubo(51.5, 46, (0, 0, -98), (0, 0, -80))
    return pista_ext + pista_int + rolos

if __name__ == "__main__":
    from _transmissao import principal
    principal("rolamento_dif_e", construir)
