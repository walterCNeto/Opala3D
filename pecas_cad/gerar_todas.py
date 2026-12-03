"""Roda todos os scripts de peça, exporta out/<id>.stl e grava out/manifesto.json.

Uso:  python pecas_cad/gerar_todas.py
Sem o build123d no Python atual, reexecuta com o do venv .venv-cad (ver README).
"""
import importlib
import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VENV = AQUI.parent / ".venv-cad"


def python_do_venv():
    for p in (VENV / "Scripts" / "python.exe", VENV / "bin" / "python"):
        if p.is_file():
            return p
    return None


def main():
    try:
        import build123d  # noqa: F401
    except ImportError:
        py = python_do_venv()
        if py is None or Path(sys.prefix).resolve() == VENV.resolve():
            sys.exit("ERRO: build123d não instalado. Ver 'Peças paramétricas' no README.")
        sys.exit(subprocess.run([str(py), str(Path(__file__).resolve())]).returncode)

    sys.path.insert(0, str(AQUI))
    sys.dont_write_bytecode = True
    comum = importlib.import_module("_comum")
    comum.SAIDA.mkdir(exist_ok=True)
    # sobra de uma peça removida ou de uma execução que falhou não pode entrar no opala.glb
    for velho in comum.SAIDA.glob("*.stl"):
        velho.unlink()
    manifesto = {}
    for script in sorted(AQUI.glob("*.py")):
        if script.name.startswith("_") or script.name == Path(__file__).name:
            continue
        modulo = importlib.import_module(script.stem)
        r = comum.principal(script.stem, modulo.construir, getattr(modulo, "VARIOS_SOLIDOS", False))
        manifesto[r.pop("id")] = r
    (comum.SAIDA / "manifesto.json").write_text(json.dumps(manifesto, indent=1), encoding="utf-8")
    print(f"[ok] {len(manifesto)} peças em {comum.SAIDA}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
