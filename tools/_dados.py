"""Leitura e gravação dos JSON de data/ pelos geradores (tools/lote*.py), de forma ADITIVA.

Regras que todos os geradores seguem (ver tools/gerar_tudo.md):
  - cada gerador troca só o que é dele: as peças dos ids que ele gera (ou o sistema inteiro, se o sistema é só dele);
    os demais sistemas e ids de data/parts.json passam intactos;
  - a peça que já existe é trocada no mesmo lugar e na mesma ordem de campos; a nova vai para o fim do sistema;
  - o que sai do arquivo (id que o gerador deixou de gerar) é anotado em REMOVIDOS e impresso, para o gerar_tudo conferir;
  - o arquivo é regravado só quando o conteúdo muda, no mesmo formato (recuo, BOM, fim de linha e newline final) que já tinha.
"""
import json
import pathlib
import sys

R = pathlib.Path(__file__).resolve().parents[1]
PARTS = R / "data" / "parts.json"

# campos de uma peça que são de OUTRO gerador (o gerar_pecas.py/lote 14 grava o glb; o lote 16b grava os pontos de fixação
# das peças que os lotes 17-21 não geram): a peça regerada guarda o que já tinha neles quando o gerador não os traz.
PRESERVAR = ("glb", "glb_transform", "glb_proprio")

REMOVIDOS = []  # (sistema, id, pedido): o que o gerador tirou nesta execução; pedido=True quando ele mandou tirar (remover=/tirar_*)


def _bruto(caminho):
    p = pathlib.Path(caminho)
    return p.read_bytes() if p.exists() else b""


def ler(caminho):
    return json.loads(_bruto(caminho).decode("utf-8-sig"))


def gravar(caminho, obj, estilo="i1", final=None):
    """Grava `obj` em JSON no `estilo` ("i1": recuo de 1 espaço; "compacto"), na codificação do arquivo que já existe.
    Devolve True se o conteúdo mudou."""
    bruto = _bruto(caminho)
    bom = bruto[:3] == b"\xef\xbb\xbf"
    crlf = b"\r\n" in bruto
    if final is None:
        final = bruto.endswith(b"\n") if bruto else True
    if estilo == "i1":
        texto = json.dumps(obj, ensure_ascii=False, indent=1)
    elif estilo == "compacto":
        texto = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    else:
        raise ValueError(estilo)
    if final:
        texto += "\n"
    if crlf:
        texto = texto.replace("\n", "\r\n")
    novo = (b"\xef\xbb\xbf" if bom else b"") + texto.encode("utf-8")
    if novo == bruto:
        return False
    pathlib.Path(caminho).write_bytes(novo)
    return True


def gravar_texto(caminho, texto):
    """Texto já formatado pelo gerador (formato próprio do arquivo): mantém o fim de linha que o arquivo já tinha."""
    bruto = _bruto(caminho)
    if b"\r\n" in bruto:
        texto = texto.replace("\r\n", "\n").replace("\n", "\r\n")
    novo = texto.encode("utf-8")
    if novo == bruto:
        return False
    pathlib.Path(caminho).write_bytes(novo)
    return True


# ---------------------------------------------------------------- parts.json
def ler_parts():
    return ler(PARTS)


def gravar_parts(d):
    return gravar(PARTS, d, "i1")


def sistema(d, sid):
    return next((s for s in d["sistemas"] if s["id"] == sid), None)


def todas(d):
    return {p["id"]: p for s in d["sistemas"] for p in s["pecas"]}


def ordem_bloco(p):
    """Ordem de campos dos lotes 17-21: id, pontos_fixacao, depois o resto."""
    p = dict(p)
    out = {"id": p.pop("id")}
    if "pontos_fixacao" in p:
        out["pontos_fixacao"] = p.pop("pontos_fixacao")
    out.update(p)
    return out


def mesclar(velha, nova, preservar=PRESERVAR, ordem=ordem_bloco):
    """A peça gerada (`nova`) no lugar da `velha`: valores novos, campos na ordem da velha, e os campos de `preservar`
    que só a velha tem."""
    if velha is None:
        return ordem(nova)
    out = {}
    for k in velha:
        if k in nova:
            out[k] = nova[k]
        elif k in preservar:
            out[k] = velha[k]
    for k, v in nova.items():
        if k not in out:
            out[k] = v
    return out


def trocar_pecas(d, sid, nome, novas, remover=(), exclusivo=False, manter=(), preservar=PRESERVAR, ordem=ordem_bloco):
    """Põe `novas` (dicts de peça) no sistema `sid` (criado no fim de "sistemas" se não existir).
    As que já existem são trocadas no lugar; as outras vão para o fim do sistema. `remover`: ids que saem.
    `exclusivo`: o sistema é só deste gerador, então o que ele não gera mais sai também (menos os ids de `manter`, de outro lote)."""
    s = sistema(d, sid)
    if s is None:
        s = {"id": sid, "nome": nome, "pecas": []}
        d["sistemas"].append(s)
    ids_novas = [p["id"] for p in novas]
    assert len(ids_novas) == len(set(ids_novas)), f"ids repetidos em {sid}"
    por_id = {p["id"]: p for p in novas}
    saida = []
    vistos = set()
    for p in s["pecas"]:
        pid = p["id"]
        if pid in por_id:
            saida.append(mesclar(p, por_id[pid], preservar, ordem))
            vistos.add(pid)
        elif pid in remover or (exclusivo and pid not in manter):
            REMOVIDOS.append((sid, pid, pid in remover))
        else:
            saida.append(p)
    for p in novas:
        if p["id"] not in vistos:
            saida.append(mesclar(None, p, preservar, ordem))
    s["pecas"] = saida
    s["nome"] = nome
    return s


def tirar_pecas(d, sid, ids):
    """Tira as peças `ids` do sistema `sid` (se existirem)."""
    s = sistema(d, sid)
    if s is None:
        return
    for p in s["pecas"]:
        if p["id"] in ids:
            REMOVIDOS.append((sid, p["id"], True))
    s["pecas"] = [p for p in s["pecas"] if p["id"] not in ids]


def tirar_sistema(d, sid):
    """Tira o sistema `sid` inteiro (só os sistemas que o gerador já não usa)."""
    s = sistema(d, sid)
    if s is not None:
        REMOVIDOS.extend((sid, p["id"], True) for p in s["pecas"])
        d["sistemas"] = [x for x in d["sistemas"] if x["id"] != sid]


def corrigir(d, pid, campos):
    """Põe `campos` na peça `pid` (onde estiver), sem mudar a ordem dos que já existem."""
    p = todas(d).get(pid)
    if p is None:
        raise SystemExit(f"peça {pid} não está em parts.json")
    for k, v in campos.items():
        p[k] = v
    return p


def relatar_removidos(esperados=()):
    """Uma linha por id tirado, que o gerar_tudo lê. Esperado = o gerador mandou tirar ou o id está na lista dele
    (REMOCOES_ESPERADAS); o resto (peça que o gerador deixou de gerar sem avisar) o gerar_tudo recusa."""
    for sid, pid, pedido in REMOVIDOS:
        print(f"REMOVIDO {sid}/{pid} {'esperado' if pedido or pid in esperados else 'inesperado'}", file=sys.stderr)
