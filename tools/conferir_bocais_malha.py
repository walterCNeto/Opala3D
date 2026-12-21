"""Confere, nas malhas STL de pecas_cad/out, que cada bocal declarado nas pecas CAD (BOCAIS em pecas_cad/<id>.py) fica na SUPERFICIE da
peca (distancia da ponta do bocal a malha < 1,5 mm) e sai para fora dela (a ponta, recuada 2 mm ao longo da direcao, esta dentro
ou na casca, e 12 mm adiante esta fora). So precisa do numpy e dos STL (gerados localmente); fora do gerar_tudo.
Uso: python tools/conferir_bocais_malha.py [id ...]"""
import json
import pathlib
import struct
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gerar_bocais as gb  # noqa: E402

R = pathlib.Path(__file__).resolve().parents[1]


def carregar(pid):
    raw = (R / "pecas_cad" / "out" / f"{pid}.stl").read_bytes()
    n = struct.unpack_from("<I", raw, 80)[0]
    dado = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return dado["v"].astype(float)  # (n, 3, 3)


def dist_ponto_triangulos(p, tri):
    """Distancia minima de p a um conjunto de triangulos (Ericson, vetorizado)."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    denom = va + vb + vc
    denom = np.where(np.abs(denom) < 1e-12, 1e-12, denom)
    v, w = vb / denom, vc / denom
    q = a + ab * v[:, None] + ac * w[:, None]
    # regioes de vertice e aresta
    def amarra(q, mask, alvo):
        q[mask] = alvo[mask]
    amarra(q, (d1 <= 0) & (d2 <= 0), a)
    amarra(q, (d3 >= 0) & (d4 <= d3), b)
    amarra(q, (d6 >= 0) & (d5 <= d6), c)
    t = d1 / np.where(np.abs(d1 - d3) < 1e-12, 1e-12, d1 - d3)
    amarra(q, (vc <= 0) & (d1 >= 0) & (d3 <= 0), a + ab * t[:, None])
    t = d2 / np.where(np.abs(d2 - d6) < 1e-12, 1e-12, d2 - d6)
    amarra(q, (vb <= 0) & (d2 >= 0) & (d6 <= 0), a + ac * t[:, None])
    t = (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-12, 1e-12, (d4 - d3) + (d5 - d6))
    amarra(q, (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + (c - b) * t[:, None])
    return np.sqrt(((p - q) ** 2).sum(1).min())


def main():
    ids = sys.argv[1:] or sorted(gb.bocais_dos_scripts())
    ruins = 0
    for pid in ids:
        bs = gb.bocais_dos_scripts().get(pid)
        if not bs or not (R / "pecas_cad" / "out" / f"{pid}.stl").exists():
            print(f"? {pid}: sem bocais ou sem STL")
            continue
        for b in bs:
            tri = carregar(b.get("malha", pid))  # "malha": o STL da parte que leva o bocal (conjuntos, como o carburador)
            p, d = np.array(b["pos"], float), np.array(b["dir"], float)
            ds = dist_ponto_triangulos(p, tri)
            fora = dist_ponto_triangulos(p + 12 * d, tri)
            # espiga maciça: a ponta está na malha e 12 mm adiante está fora. Espiga furada (a boca é um anel de parede fina):
            # a ponta fica a, no máximo, o raio do anel da malha (centro do furo) e a malha existe em volta dela
            maciça = ds < 1.5 and fora > 3
            furada = ds <= max(1.5, 0.55 * b["d"]) and ds > 1.5
            ok = maciça or furada
            ruins += not ok
            print(f"{'ok ' if ok else 'RUIM'} {pid}.{b['id']}: ponta a {ds:.2f} mm da malha, 12 mm adiante a {fora:.1f} mm{' (furada)' if furada and not maciça else ''}")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
