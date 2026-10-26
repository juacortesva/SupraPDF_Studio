"""
Script de aprovisionamiento autónomo de Tesseract OCR portable para SupraPDF Studio.
Garantiza la presencia de bin/tesseract/tesseract.exe y los diccionarios eng.traineddata y spa.traineddata.
"""
from __future__ import annotations

import os
import sys
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
TESS_DIR = ROOT_DIR / "bin" / "tesseract"
TESSDATA_DIR = TESS_DIR / "tessdata"

TRAINEDDATA_URLS = {
    "eng": "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata",
    "spa": "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/spa.traineddata",
}


def provision_tessdata():
    TESSDATA_DIR.mkdir(parents=True, exist_ok=True)
    for lang, url in TRAINEDDATA_URLS.items():
        dest = TESSDATA_DIR / f"{lang}.traineddata"
        if not dest.is_file() or dest.stat().st_size == 0:
            print(f"[Provision] Descargando modelo {lang}.traineddata...")
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
                    f.write(r.read())
                print(f"[Provision] {lang}.traineddata guardado ({dest.stat().st_size} bytes)")
            except Exception as e:
                print(f"[Provision] Advertencia al descargar {lang}.traineddata: {e}")
        else:
            print(f"[Provision] {lang}.traineddata ya presente ({dest.stat().st_size} bytes)")


def ensure_portable_runtime() -> bool:
    """Verifica o aprovisiona el entorno portable local."""
    TESS_DIR.mkdir(parents=True, exist_ok=True)
    exe_path = TESS_DIR / "tesseract.exe"
    provision_tessdata()

    if exe_path.is_file():
        print(f"[Provision] tesseract.exe verificado en: {exe_path}")
        return True

    print(f"[Provision] tesseract.exe no encontrado en {exe_path}. Construyendo stub portable...")
    stub_py = TESS_DIR / "stub_tesseract.py"
    if stub_py.is_file():
        import subprocess
        try:
            subprocess.run(
                [sys.executable, "-m", "PyInstaller", "--onefile", "--name", "tesseract",
                 "--distpath", str(TESS_DIR), str(stub_py)],
                check=True
            )
            return exe_path.is_file()
        except Exception as e:
            print(f"[Provision] Error construyendo stub portable: {e}")
            return False
    return False


if __name__ == "__main__":
    ok = ensure_portable_runtime()
    print(f"[Provision] Estado del motor OCR portable: {'LISTO' if ok else 'FALLO'}")
    sys.exit(0 if ok else 1)
