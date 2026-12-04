"""Gera as peças (out/<id>.stl) e mantém out/manifesto.json, uma peça por subprocesso.

Uso:  python pecas_cad/gerar_todas.py                  (só o que não tem STL; igual a --so-faltantes)
      python pecas_cad/gerar_todas.py --pecas a,b,c    (regenera só essas)
Para refazer uma peça depois de mudar o script (ou uma biblioteca _*.py), use --pecas.
Cada subprocesso é encerrado se passar do tempo limite ou se a memória livre cair abaixo do mínimo.
Sem o build123d no Python atual, os subprocessos usam o do venv .venv-cad (ver README).
"""
import argparse
import importlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VENV = AQUI.parent / ".venv-cad"
SAIDA = AQUI / "out"
MANIFESTO = SAIDA / "manifesto.json"

TEMPO_LIMITE = 120  # s por peça
MEMORIA_MINIMA = 1536  # MB livres


def python_cad():
    if importlib.util.find_spec("build123d"):
        return sys.executable
    for p in (VENV / "Scripts" / "python.exe", VENV / "bin" / "python"):
        if p.is_file():
            return str(p)
    sys.exit("ERRO: build123d não instalado. Ver 'Peças paramétricas' no README.")


def memoria_livre():
    """MB de memória física disponível (None se o sistema não informar)."""
    if os.name == "nt":
        import ctypes

        class Estado(ctypes.Structure):
            _fields_ = [("tamanho", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ("total", "livre", "tp", "lp", "tv", "lv", "ev")]

        e = Estado()
        e.tamanho = ctypes.sizeof(e)
        return e.livre // 2**20 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e)) else None
    try:
        for linha in Path("/proc/meminfo").read_text().splitlines():
            if linha.startswith("MemAvailable:"):
                return int(linha.split()[1]) // 1024
    except OSError:
        pass
    return None


def matar(proc):
    # no Windows o python.exe do venv é um lançador: é preciso derrubar a árvore toda
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.kill()
    proc.wait()


def gerar_uma(pid):
    """Corpo do subprocesso: constrói a peça, exporta o STL e imprime o resumo na última linha."""
    sys.path.insert(0, str(AQUI))
    sys.dont_write_bytecode = True
    comum = importlib.import_module("_comum")
    modulo = importlib.import_module(pid)
    r = comum.principal(pid, modulo.construir, getattr(modulo, "VARIOS_SOLIDOS", False))
    print(json.dumps(r))


def em_subprocesso(py, pid, limite):
    """(resumo, None) ou (None, motivo da falha). Um STL incompleto nunca fica em out/."""
    stl = SAIDA / f"{pid}.stl"
    stl.unlink(missing_ok=True)
    inicio, motivo = time.monotonic(), None
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen([py, str(Path(__file__).resolve()), "--uma", pid], stdout=log,
                                stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        try:
            while proc.poll() is None:
                livre = memoria_livre()
                if time.monotonic() - inicio > limite:
                    motivo = f"passou de {limite} s"
                elif livre is not None and livre < MEMORIA_MINIMA:
                    motivo = f"memória livre caiu a {livre} MB"
                if motivo:
                    break
                time.sleep(0.25)
        finally:
            if proc.poll() is None:
                matar(proc)
        log.seek(0)
        linhas = log.read().decode("utf-8", "replace").strip().splitlines()
    if motivo or proc.returncode != 0:
        stl.unlink(missing_ok=True)
        return None, motivo or "\n".join(linhas[-12:])
    for linha in linhas[:-1]:
        print(linha)
    return json.loads(linhas[-1]), None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument("--so-faltantes", action="store_true", help="gera só as peças sem STL (padrão)")
    modo.add_argument("--pecas", help="ids separados por vírgula: regenera só essas")
    modo.add_argument("--uma", help=argparse.SUPPRESS)
    ap.add_argument("--tempo", type=int, default=TEMPO_LIMITE, help="tempo limite por peça, em segundos")
    args = ap.parse_args()
    if args.uma:
        return gerar_uma(args.uma)

    scripts = sorted(p.stem for p in AQUI.glob("*.py")
                     if not p.name.startswith("_") and p.name != Path(__file__).name)
    if args.pecas:
        fila = [p.strip() for p in args.pecas.split(",") if p.strip()]
        desconhecidas = [p for p in fila if p not in scripts]
        if desconhecidas:
            sys.exit(f"ERRO: sem script para {', '.join(desconhecidas)}")
    else:
        fila = [p for p in scripts if not (SAIDA / f"{p}.stl").is_file()]

    SAIDA.mkdir(exist_ok=True)
    # sobra de uma peça removida não pode entrar no opala.glb
    for velho in SAIDA.glob("*.stl"):
        if velho.stem not in scripts:
            velho.unlink()
    manifesto = json.loads(MANIFESTO.read_text(encoding="utf-8")) if MANIFESTO.is_file() else {}
    manifesto = {k: v for k, v in manifesto.items() if (SAIDA / f"{k}.stl").is_file()}

    def gravar():
        MANIFESTO.write_text(json.dumps(dict(sorted(manifesto.items())), indent=1), encoding="utf-8")

    gravar()
    py, falhas = python_cad() if fila else None, {}
    print(f"{len(fila)} peça(s) a gerar", flush=True)
    for i, pid in enumerate(fila, 1):
        livre = memoria_livre()
        if livre is not None and livre < MEMORIA_MINIMA:
            sys.exit(f"PARADO antes de {pid}: só {livre} MB livres")
        print(f"[{i}/{len(fila)}] {pid} (livres: {livre} MB)", flush=True)
        inicio = time.monotonic()
        r, erro = em_subprocesso(py, pid, args.tempo)
        manifesto.pop(pid, None)
        if erro:
            falhas[pid] = erro
            print(f"[falha] {pid}: {erro}", flush=True)
        else:
            manifesto[r.pop("id")] = r
            print(f"    {time.monotonic() - inicio:.1f} s", flush=True)
        gravar()

    sem_resumo = [p for p in scripts if (SAIDA / f"{p}.stl").is_file() and p not in manifesto]
    if sem_resumo:
        print(f"[aviso] STL sem entrada no manifesto (use --pecas): {','.join(sem_resumo)}")
    print(f"[ok] {len(fila) - len(falhas)} geradas, {len(falhas)} falhas, {len(manifesto)} no manifesto")
    if falhas:
        sys.exit(f"falharam: {', '.join(falhas)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
