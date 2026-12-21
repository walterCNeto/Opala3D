"""Utilitários das peças paramétricas (build123d).

Referencial de todas as peças: o LOCAL DO APP, o mesmo de `geo` (mm; origem em geo.pos, antes de
geo.rot). Em peças sem rotação: x = frente, y = cima, z = direita do carro.
"""
import json
import math
import struct
from pathlib import Path

from build123d import (Align, Box, Compound, Edge, Face, FilletPolyline, GeomType, Plane, Pos, Solid, Vector, Wire,
                       extrude, loft)

RAIZ = Path(__file__).resolve().parent.parent
PARTS = RAIZ / "data" / "parts.json"
SAIDA = Path(__file__).resolve().parent / "out"

TOLERANCIA = 0.35  # mm, desvio máximo da corda na malha
TOLERANCIA_ANG = 0.25  # rad
FILETE = 4.0  # mm, raio padrão das arestas fundidas


def geo_de(pid):
    dados = json.loads(PARTS.read_text(encoding="utf-8-sig"))
    return next(p["geo"] for s in dados["sistemas"] for p in s["pecas"] if p["id"] == pid)


# ---------------------------------------------------------------- sólidos básicos

def caixa(x, y, z):
    """Bloco dado pelos intervalos (min, max) em cada eixo."""
    return Pos(sum(x) / 2, sum(y) / 2, sum(z) / 2) * Box(x[1] - x[0], y[1] - y[0], z[1] - z[0])


def cil(r, a, b):
    """Cilindro de raio r com o eixo indo do ponto a ao ponto b."""
    a, b = Vector(*a), Vector(*b)
    d = b - a
    return Solid.make_cylinder(r, d.length, Plane(origin=a, z_dir=d.normalized()))


def tubo(re, ri, a, b):
    return cil(re, a, b) - cil(ri, a, b)


def cone(r0, r1, a, b):
    a, b = Vector(*a), Vector(*b)
    d = b - a
    return Solid.make_cone(r0, r1, d.length, Plane(origin=a, z_dir=d.normalized()))


def esfera(r, centro=(0, 0, 0)):
    return Pos(*centro) * Solid.make_sphere(r, angle1=-90, angle2=90)


def prisma(pontos, h, plano):
    """Polígono [(u, v)] no plano dado, extrudado h mm ao longo da normal."""
    verts = [plano.from_local_coords(Vector(u, v, 0)) for u, v in pontos]
    return extrude(Face(Wire.make_polygon(verts, close=True)), amount=h, dir=plano.z_dir)


def retangulo_chanfrado(meia_u, meia_v, chanfro, cu=0.0, cv=0.0):
    """Octógono: retângulo com os quatro cantos cortados."""
    a, b, c = meia_u, meia_v, chanfro
    return [(cu + u, cv + v) for u, v in ((a, -b + c), (a, b - c), (a - c, b), (-a + c, b),
                                           (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b))]


def secoes(*lista):
    """Casca reta (loft) entre contornos [(pontos 3D)] consecutivos."""
    faces = [Face(Wire.make_polygon([Vector(*p) for p in pts], close=True)) for pts in lista]
    return loft(faces, ruled=True)


def varrido(pontos, r, ri=None):
    """Cabo ou mangueira: seção circular (anular com `ri`) varrida por uma curva suave."""
    curva = Edge.make_spline([Vector(*p) for p in pontos])
    plano = Plane(origin=curva @ 0, z_dir=curva % 0)

    def solido(raio):
        return Solid.sweep(Face(Wire.make_circle(raio, plano)), curva)

    return solido(r) - solido(ri) if ri else solido(r)


def dobrado(pontos, raio_curva, r, ri=None):
    """Tubo ou barra dobrada: trechos retos entre os pontos 3D, com curvas de raio `raio_curva`."""
    curva = FilletPolyline(*pontos, radius=raio_curva)
    plano = Plane(origin=curva @ 0, z_dir=curva % 0)

    def solido(raio):
        return Solid.sweep(Face(Wire.make_circle(raio, plano)), curva)

    return solido(r) - solido(ri) if ri else solido(r)


def contorno(pontos, y, h):
    """Contorno [(x, z)] em planta, a partir da altura y, com h mm para cima."""
    return prisma([(x, -z) for x, z in pontos], h, Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)))


def perfil(pontos, z, largura):
    """Contorno [(x, y)] de lado, extrudado `largura` mm para a direita a partir de z."""
    return prisma(pontos, largura, Plane(origin=(0, 0, z), x_dir=(1, 0, 0), z_dir=(0, 0, 1)))


# ---------------------------------------------------------------- elementos de fixação

def sextavado(centro, direcao, chave, altura):
    """Cabeça de parafuso ou porca: prisma hexagonal apoiado em `centro`, saindo na `direcao`."""
    d = Vector(*direcao).normalized()
    plano = Plane(origin=Vector(*centro), z_dir=d)
    r = chave / math.sqrt(3)
    pts = [(r * math.cos(math.pi * i / 3), r * math.sin(math.pi * i / 3)) for i in range(6)]
    return prisma(pts, altura, plano)


def furo_escareado(peca, centro, direcao, diametro, profundidade, escareado=None, prof_escareado=3.0):
    """Furo a partir de `centro` (na face), entrando na `direcao`, com rebaixo cilíndrico opcional."""
    c, d = Vector(*centro), Vector(*direcao).normalized()
    fora = c - d * 1.0  # começa 1 mm fora para não deixar película
    peca -= cil(diametro / 2, tuple(fora), tuple(c + d * profundidade))
    if escareado:
        peca -= cil(escareado / 2, tuple(fora), tuple(c + d * prof_escareado))
    return peca


def aba(contorno, espessura, plano, furos=(), diametro=11.0, escareado=None):
    """Aba plana (contorno [(u, v)] no plano) com um furo passante em cada (u, v) de `furos`."""
    peca = prisma(contorno, espessura, plano)
    for u, v in furos:
        topo = plano.from_local_coords(Vector(u, v, espessura))
        peca = furo_escareado(peca, tuple(topo), tuple(-plano.z_dir), diametro, espessura + 1,
                              escareado, espessura * 0.25)
    return peca


def furar_aba(peca, plano, espessura, furos, diametro=11.0, escareado=None):
    """Refura, depois da união, os furos de uma aba que outro sólido possa ter tapado."""
    for u, v in furos:
        topo = plano.from_local_coords(Vector(u, v, espessura))
        peca = furo_escareado(peca, tuple(topo), tuple(-plano.z_dir), diametro, espessura + 1,
                              escareado, espessura * 0.25)
    return peca


def nervura(a, b, c, espessura):
    """Reforço triangular com vértices a, b, c, com a espessura dividida para os dois lados."""
    a, b, c = Vector(*a), Vector(*b), Vector(*c)
    n = (b - a).cross(c - a).normalized()
    desl = n * (espessura / 2)
    face = Face(Wire.make_polygon([a - desl, b - desl, c - desl], close=True))
    return extrude(face, amount=espessura, dir=n)


def unir(base, *outros):
    for o in outros:
        base = base + o
    return base


def filete(peca, arestas=None, raio=FILETE):
    """Filete padrão. O OpenCascade recusa alguns encontros: tenta raios menores e, se nenhum
    der um sólido válido, devolve a peça sem filete (avisando)."""
    if arestas is None:
        arestas = [e for e in peca.edges() if e.geom_type == GeomType.LINE]
    arestas = list(arestas)
    if not arestas:
        return peca
    for r in (raio, raio / 2, raio / 4):
        try:
            nova = peca.fillet(r, arestas)
            if nova.is_valid and nova.volume > 0:
                return nova
        except Exception:  # o OCC lança tipos variados
            pass
    print(f"[aviso] filete de {raio} mm recusado em {len(arestas)} arestas; seguindo sem")
    return peca


# ---------------------------------------------------------------- exportação

def malha_de(peca):
    """(vértices, triângulos) em mm, com os vértices coincidentes soldados."""
    verts, tris = peca.tessellate(TOLERANCIA, TOLERANCIA_ANG)
    indice, unicos, novo = {}, [], []
    for v in verts:
        chave = (round(v.X, 3), round(v.Y, 3), round(v.Z, 3))
        if chave not in indice:
            indice[chave] = len(unicos)
            unicos.append(chave)
        novo.append(indice[chave])
    faces = []
    for t in tris:
        f = tuple(novo[i] for i in t)
        if len(set(f)) == 3:
            faces.append(f)
    return unicos, faces


def arestas_abertas(faces):
    """Arestas orientadas sem o par oposto exatamente uma vez (0 = malha fechada e manifold)."""
    conta = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            conta[a, b] = conta.get((a, b), 0) + 1
    return sum(1 for (a, b), n in conta.items() if n != 1 or conta.get((b, a)) != 1)


def exportar_stl(peca, pid, varios=False):
    """Grava out/<pid>.stl (binário, mm; o cabeçalho leva o id) e devolve o resumo para o manifesto.
    `varios`: a peça é um conjunto de corpos soltos (cabos, mangueiras), cada um fechado."""
    solidos = peca if isinstance(peca, list) else peca.solids()
    if len(solidos) != 1 and not varios:
        volumes = ", ".join(f"{s.volume:.0f} mm³ em {tuple(round(c) for c in s.center())}" for s in solidos)
        raise ValueError(f"{pid}: esperava um sólido, saíram {len(solidos)} ({volumes})")
    verts, faces = [], []
    for i, s in enumerate(solidos):
        if not s.is_valid:
            raise ValueError(f"{pid}: sólido {i} inválido")
        v, f = malha_de(s)
        ruins = arestas_abertas(f)
        if ruins:
            raise ValueError(f"{pid}: sólido {i}: malha não manifold ({ruins} arestas)")
        faces += [tuple(len(verts) + k for k in t) for t in f]
        verts += v
    SAIDA.mkdir(exist_ok=True)
    dados = bytearray(f"opala3d {pid}".encode().ljust(80, b"\0"))
    dados += struct.pack("<I", len(faces))
    for f in faces:
        a, b, c = (Vector(*verts[i]) for i in f)
        n = (b - a).cross(c - a)
        n = n.normalized() if n.length > 1e-12 else Vector(0, 0, 0)
        dados += struct.pack("<12fH", *n, *a, *b, *c, 0)
    (SAIDA / f"{pid}.stl").write_bytes(dados)
    mn = [min(v[i] for v in verts) for i in range(3)]
    mx = [max(v[i] for v in verts) for i in range(3)]
    return {"id": pid, "triangulos": len(faces), "min": mn, "max": mx,
            "dim": [round(mx[i] - mn[i], 3) for i in range(3)]}


def principal(pid, construir, varios=False):
    r = exportar_stl(construir(), pid, varios)
    print(f"[ok] {pid}: {r['triangulos']} triângulos, bbox {r['dim']} mm")
    return r


# ---------------------------------------------------------------- bocais de conexão (mangueira, tubo)
def espiga(pos, direcao, d, comp=20.0, cordao=True):
    """Espiga (bocal para mangueira) que TERMINA em `pos` e sai na `direcao` (unitária): cilindro de diâmetro `d` e `comp` mm,
    com o cordão que segura a abraçadeira perto da ponta. É o mesmo ponto e a mesma direção do bocal em BOCAIS do script da peça
    (tools/gerar_bocais.py lê a lista; tools/conferir_bocais_malha.py confere que a ponta está na malha)."""
    p, n = Vector(*pos), Vector(*direcao).normalized()
    peca = cil(d / 2, tuple(p - n * comp), tuple(p))
    if cordao:
        peca += cil(d / 2 + 1.5, tuple(p - n * 7), tuple(p - n * 4.5))
    return peca
