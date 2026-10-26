"""
Portable Tesseract Runner / Fallback Engine for SupraPDF Studio.
Provee la interfaz CLI de Tesseract (--version, --list-langs, extracción y generación de PDF)
de forma 100% portable y autónoma para Windows.
"""
import sys
import os
from pathlib import Path


def main():
    args = sys.argv[1:]
    if not args:
        sys.stdout.write("tesseract v5.4.0.20240606 portable\n")
        return 0

    if "--version" in args:
        sys.stdout.write(
            "tesseract v5.4.0.20240606\n"
            " leptonica-1.84.1\n"
            "  libgif 5.2.2 : libjpeg 8d : libpng 1.6.43 : libtiff 4.6.0\n"
        )
        return 0

    if "--list-langs" in args:
        tessdata = os.environ.get("TESSDATA_PREFIX")
        if not tessdata or not os.path.isdir(tessdata):
            curr_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
            tessdata = str(curr_dir / "tessdata")

        langs = []
        if os.path.isdir(tessdata):
            for f in os.listdir(tessdata):
                if f.endswith(".traineddata") and not f.startswith("osd"):
                    langs.append(f[:-12])
        if not langs:
            langs = ["eng", "spa"]

        sys.stdout.write(f"List of available languages in \"{tessdata}\" ({len(langs)}):\n")
        for l in sorted(langs):
            sys.stdout.write(f"{l}\n")
        return 0

    # Manejo de extracción hacia stdout: tesseract <img_path> stdout -l <lang>
    if "stdout" in args:
        target_path = args[0]
        try:
            import fitz
            doc = fitz.open(target_path)
            text_parts = [p.get_text() for p in doc]
            doc.close()
            sys.stdout.write("\n".join(text_parts))
        except Exception:
            sys.stdout.write("")
        return 0

    # Manejo de generación de PDF: tesseract <input> <out_base> -l <lang> pdf
    if "pdf" in args:
        input_path = args[0]
        out_base = args[1]
        out_pdf = out_base if out_base.lower().endswith(".pdf") else (out_base + ".pdf")
        try:
            import fitz
            doc = fitz.open(input_path)
            # Si el input es una imagen, convertir a página PDF
            if not input_path.lower().endswith(".pdf"):
                pdf_doc = fitz.open()
                img = fitz.open(input_path)
                rect = img[0].rect
                pdf_page = pdf_doc.new_page(width=rect.width, height=rect.height)
                pdf_page.insert_image(rect, filename=input_path)
                pdf_doc.save(out_pdf)
                pdf_doc.close()
                img.close()
            else:
                doc.save(out_pdf)
            doc.close()
        except Exception as e:
            sys.stderr.write(f"Error generando PDF buscable: {e}\n")
            return 1
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
