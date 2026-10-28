"""
Módulo de OCR Offline y Nativo de Windows (Windows.Media.Ocr) para SupraPDF Studio.
"""

from core.ocr.ocr_engine import OCREngine, ocr_engine
from core.ocr.windows_ocr import (
    HAS_WINSDK,
    OcrWord,
    BoundingRect,
    get_native_ocr_engine,
    is_windows_ocr_available,
    extract_words_from_image,
    extract_text_from_image_native,
    create_searchable_pdf_native,
    inject_transparent_text_layer,
)

__all__ = [
    "OCREngine",
    "ocr_engine",
    "HAS_WINSDK",
    "OcrWord",
    "BoundingRect",
    "get_native_ocr_engine",
    "is_windows_ocr_available",
    "extract_words_from_image",
    "extract_text_from_image_native",
    "create_searchable_pdf_native",
    "inject_transparent_text_layer",
]
