"""Lote 22b: o alternador desce (foto do cofre: o compressor sobe para a cota do cabeçote e o alternador fica mais baixo).

Uso:  python tools/lote22b.py      (só a biblioteca padrão; idempotente: grava a cota absoluta, não um deslocamento)

Muda o y do alternador e das peças dele (alt_*) em data/parts.json, o y em data/auxiliares.json e os fios do chicote que saem
do alternador (data/chicote.json, só os pontos dentro do alternador). A correia (pecas_cad/correia.py) lê a posição em
parts.json: regenerar com  python pecas_cad/gerar_todas.py --pecas correia  e rodar o blender/gerar_pecas.py.
"""
import json
import pathlib
import re

R = pathlib.Path(__file__).resolve().parents[1]
Y_ANTIGO, Y_NOVO = 500, 450  # y do eixo do alternador (mm, referencial do carro)
DY = Y_NOVO - Y_ANTIGO
POS = (1495, -240)  # x e z do alternador (não mudam)


def parts():
    f = R / "data" / "parts.json"
    t = f.read_bytes().decode("utf-8")
    fim = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    padrao = re.compile(r'("pos": \[\n\s*1495,\n\s*)(?:500|450)(,\n\s*-240\n\s*\])')
    novo, n = padrao.subn(lambda m: m.group(1) + str(Y_NOVO) + m.group(2), t)
    assert n == 9, f"esperava 9 peças do alternador, achei {n}"
    json.loads(novo)
    f.write_bytes(novo.replace("\n", fim).encode("utf-8"))
    return n


def auxiliares():
    f = R / "data" / "auxiliares.json"
    t = f.read_text(encoding="utf-8")
    novo = re.sub(r'("alternador": \{\s*"pos": \[1495, )(?:500|450)(, -240\])', lambda m: m.group(1) + str(Y_NOVO) + m.group(2), t)
    assert novo != t or f"1495, {Y_NOVO}, -240" in t
    json.loads(novo)
    f.write_text(novo, encoding="utf-8")


def chicote():
    """Os fios do alternador nascem no borne (topo do alternador, y + 72) e o de terra corre pela carcaça: só esses pontos descem."""
    f = R / "data" / "chicote.json"
    t = f.read_bytes().decode("utf-8")
    trocas = [("[1478.0, 572.0, -268.0]", f"[1478.0, {572.0 + DY}, -268.0]"),
              ("[1470.0, 530.0, -230.0], [1440.0, 520.0, -170.0], [1420.0, 520.0, -128.0]",
               f"[1470.0, {530.0 + DY}, -230.0], [1440.0, {520.0 + DY}, -170.0], [1420.0, {520.0 + DY}, -128.0]")]
    n = 0
    for velho, novo in trocas:
        n += t.count(velho)
        t = t.replace(velho, novo)
    json.loads(t)
    f.write_bytes(t.encode("utf-8"))
    return n


if __name__ == "__main__":
    print("peças do alternador:", parts())
    auxiliares()
    print("pontos de fio movidos:", chicote())
