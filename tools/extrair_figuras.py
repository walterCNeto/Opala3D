"""Extrai as paginas das vistas explodidas do manual para public/figs/<fig>.jpg.
Uso: python tools/extrair_figuras.py  (requer pymupdf e pillow)
Le data/catalogo_pecas.json (pdf_pag) e o PDF em refs/manuais/. Saida fora do git."""
import glob, io, json, pathlib, sys
import fitz
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "public" / "figs"
LARGURA_MAX, QUALIDADE = 1600, 75

def main():
    pdfs = glob.glob(str(RAIZ / "refs" / "manuais" / "*Mec*nica*.pdf"))
    if not pdfs:
        sys.exit("PDF do manual da mecanica nao encontrado em refs/manuais/")
    doc = fitz.open(pdfs[0])
    cat = json.loads((RAIZ / "data" / "catalogo_pecas.json").read_text(encoding="utf-8"))
    SAIDA.mkdir(parents=True, exist_ok=True)
    indice = {}
    for f in cat["figuras"]:
        fig, pag = f["fig"], f["pdf_pag"]
        pix = doc[pag - 1].get_pixmap(dpi=150, colorspace=fitz.csGRAY)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        if img.width > LARGURA_MAX:
            img = img.resize((LARGURA_MAX, round(img.height * LARGURA_MAX / img.width)))
        img.save(SAIDA / f"{fig}.jpg", "JPEG", quality=QUALIDADE, optimize=True)
        indice[fig] = {"arquivo": f"figs/{fig}.jpg", "pdf_pag": pag, "titulo": f["titulo"]}
        print(f"[ok] fig {fig} ({img.width}x{img.height})")
    (SAIDA / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(indice)} figuras em {SAIDA}")

if __name__ == "__main__":
    main()
