"""
Tareas OCR de alto nivel para la UI (Requisito F07).

Capa fina sobre `core.ocr.ocr_engine.OCREngine` pensada para ejecutarse dentro de `PDFWorker`
(recibe `progress_callback` / `status_callback`) y compartida por el Visor, el panel dedicado de OCR
y el panel de Conversiones.
"""

from __future__ import annotations

import os
import tempfile
from typing import Callable, Dict, List, Optional, Sequence, Union

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    fitz = None

from core.ocr.ocr_engine import ocr_engine as _default_engine

DEFAULT_LANG = "spa+eng"

# Nombres legibles para los códigos de Tesseract más habituales.
LANGUAGE_NAMES: Dict[str, str] = {
    "spa": "Español",
    "eng": "Inglés",
    "fra": "Francés",
    "deu": "Alemán",
    "por": "Portugués",
    "ita": "Italiano",
    "cat": "Catalán",
    "rus": "Ruso",
    "chi_sim": "Chino simplificado",
}


class OCRUnavailableError(RuntimeError):
    """Tesseract no está instalado/accesible."""


def get_language_options(engine=None) -> List[tuple[str, str]]:
    """
    Opciones (código_tesseract, etiqueta) para los selectores de idioma de la UI.
    Si no hay Tesseract (o no informa idiomas) se ofrecen los valores por defecto del producto.
    """
    engine = engine or _default_engine
    installed = engine.get_available_languages() if engine.is_available() else []
    if not installed:
        installed = ["spa", "eng"]

    options: List[tuple[str, str]] = []
    if "spa" in installed and "eng" in installed:
        options.append(("spa+eng", "Español + Inglés"))
    for code in installed:
        options.append((code, LANGUAGE_NAMES.get(code, code)))
    return options


def run_ocr_job(
    inputs: Union[str, Sequence[str]],
    output_pdf: str,
    lang: str = DEFAULT_LANG,
    psm: Union[int, str] = 6,
    optimize_size: bool = True,
    preprocess: bool = True,
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
    engine=None,
) -> str:
    """
    Convierte uno o varios documentos (PDF escaneado / imágenes) en un único PDF buscable
    con preprocesamiento de alta precisión y compresión intrínseca JPEG.

    Devuelve la ruta absoluta del PDF generado. Lanza `OCRUnavailableError` si Tesseract no existe.
    """
    engine = engine or _default_engine
    if not engine.is_available():
        raise OCRUnavailableError(
            "Tesseract OCR no está disponible. Instálalo o configura su ruta en Ajustes para usar el OCR."
        )

    paths = [inputs] if isinstance(inputs, str) else list(inputs)
    if not paths:
        raise ValueError("No se indicó ningún archivo para el OCR.")

    out_dir = os.path.dirname(os.path.abspath(output_pdf))
    os.makedirs(out_dir, exist_ok=True)

    if len(paths) == 1:
        return engine.create_searchable_pdf(
            paths[0],
            output_pdf,
            lang=lang,
            psm=psm,
            optimize_size=optimize_size,
            preprocess=preprocess,
            progress_callback=progress_callback,
            status_callback=status_callback,
        )

    if fitz is None:  # pragma: no cover
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")

    total = len(paths)
    with tempfile.TemporaryDirectory(prefix="supra_ocr_batch_") as tmp:
        partials: List[str] = []
        for idx, src in enumerate(paths):
            if status_callback:
                status_callback(f"OCR: archivo {idx + 1} de {total} ({os.path.basename(src)})...")

            base = idx * 100 // total
            span = 100 // total

            def _scaled(pct: int, _base: int = base, _span: int = span):
                if progress_callback:
                    progress_callback(min(99, _base + pct * _span // 100))

            part = os.path.join(tmp, f"part_{idx:03d}.pdf")
            engine.create_searchable_pdf(
                src,
                part,
                lang=lang,
                psm=psm,
                optimize_size=optimize_size,
                preprocess=preprocess,
                progress_callback=_scaled,
            )
            partials.append(part)

        merged = fitz.open()
        try:
            for part in partials:
                with fitz.open(part) as sub:
                    merged.insert_pdf(sub)
            merged.save(
                output_pdf,
                garbage=4,
                clean=True,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
            )
        finally:
            merged.close()

    if progress_callback:
        progress_callback(100)
    return os.path.abspath(output_pdf)
