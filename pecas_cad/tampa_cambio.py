"""Tampa lateral da caixa de câmbio — Fig. 344 item 10, com os 6 parafusos (23) e as buchas das alavancas.
Referencial: o do câmbio (geo.pos x = 430)."""
from cambio import tampa as construir
from _transmissao import principal

VARIOS_SOLIDOS = True

if __name__ == "__main__":
    principal("tampa_cambio", construir)
