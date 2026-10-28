"""
Pruebas automatizadas para el motor OCR Nativo de Windows (`Windows.Media.Ocr` / WinRT)
en `core/ocr/windows_ocr.py` (v1.1.0 Onyx).

Valida:
  - Inicialización del motor `get_native_ocr_engine` (o su fallback seguro a `StubTesseractFallbackEngine`).
  - Mapeo de códigos de idioma a BCP-47 ('es' -> 'es-ES', 'en' -> 'en-US').
  - Extracción de palabras con coordenadas (`word.bounding_rect` y `word.text`).
  - Generación de PDF buscable con capa de texto invisible (`render_mode=3`), compresión JPEG-75
    y control estricto de tamaño (< 30% de crecimiento respecto al original).
"""

import io
import os
import pytest
from PIL import Image, ImageDraw
import pymupdf as fitz

from core.ocr.windows_ocr import (
    BCP47_LANGUAGE_MAP,
    BoundingRect,
    OcrWord,
    StubTesseractFallbackEngine,
    create_searchable_pdf_native,
    extract_words_from_image,
    get_native_ocr_engine,
    is_windows_ocr_available,
    map_lang_to_bcp47,
)


class TestWindowsNativeOCR:
    """Suite de validación para Windows.Media.Ocr y su fallback seguro."""

    def test_bcp47_language_mapping(self):
        assert map_lang_to_bcp47("es") == "es-ES"
        assert map_lang_to_bcp47("en") == "en-US"
        assert map_lang_to_bcp47("spa+eng") == "es-ES"
        assert map_lang_to_bcp47("fr") == "fr-FR"
        assert map_lang_to_bcp47("de") == "de-DE"
        assert map_lang_to_bcp47("it") == "it-IT"
        assert map_lang_to_bcp47("pt") == "pt-BR"

    def test_engine_initialization_and_fallback_resilience(self, monkeypatch):
        # 1. Inicialización normal en el entorno
        engine = get_native_ocr_engine("es")
        assert engine is not None

        # 2. Simulación de entorno sin winsdk -> debe retornar StubTesseractFallbackEngine sin crash
        import core.ocr.windows_ocr as win_ocr_mod
        monkeypatch.setattr(win_ocr_mod, "HAS_WINSDK", False)
        fallback_eng = get_native_ocr_engine("en")
        assert isinstance(fallback_eng, StubTesseractFallbackEngine)
        assert fallback_eng.is_fallback is True

    def test_word_extraction_with_bounding_rect_coordinates(self):
        # Crear una imagen de alto contraste renderizada desde PyMuPDF para texto nítido
        doc = fitz.open()
        page = doc.new_page(width=450, height=120)
        page.insert_text((30, 70), "SUPRAPDF ONYX 2026", fontsize=28, fontname="helv")
        pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
        doc.close()

        pil_img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        words = extract_words_from_image(pil_img, lang_code="es")

        assert isinstance(words, list)
        if is_windows_ocr_available():
            assert len(words) >= 1
            first = words[0]
            assert isinstance(first, OcrWord)
            assert hasattr(first, "text") and len(first.text) > 0
            assert hasattr(first, "bounding_rect")
            assert isinstance(first.bounding_rect, BoundingRect)
            assert first.bounding_rect.width > 0
            assert first.bounding_rect.height > 0
            assert first.bounding_rect.x >= 0
            assert first.bounding_rect.y >= 0

            # Verificar desempaquetado y acceso por diccionario
            x, y, w, h, txt = first
            assert txt == first["text"]
            assert w == first["width"]

    def test_searchable_pdf_invisible_layer_and_size_control(self, tmp_path):
        # Crear un PDF escaneado sintético (~300 KB) con texto rasterizado
        src_pdf = tmp_path / "scanned_input.pdf"
        out_pdf = tmp_path / "searchable_output.pdf"

        tmp_doc = fitz.open()
        tp = tmp_doc.new_page(width=612, height=792)
        tp.insert_text((60, 100), "DOCUMENTO OFICIAL SUPRAPDF 2026", fontsize=26, fontname="helv")
        pix = tp.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
        tmp_doc.close()

        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        draw = ImageDraw.Draw(img)
        for y in range(300, img.height - 50, 6):
            for x in range(40, img.width - 40, 24):
                draw.rectangle([x, y, x + 10, y + 3], fill=((x * 7) % 200, (y * 11) % 200, 120))

        buf = io.BytesIO()
        img.save(buf, format="PNG")

        in_doc = fitz.open()
        in_page = in_doc.new_page(width=612, height=792)
        in_page.insert_image(in_page.rect, stream=buf.getvalue())
        in_doc.save(str(src_pdf))
        in_doc.close()

        in_size = os.path.getsize(src_pdf)
        res_path = create_searchable_pdf_native(
            input_path=str(src_pdf),
            output_path=str(out_pdf),
            lang_code="es",
            jpeg_quality=75,
            optimize_size=True,
        )

        assert os.path.exists(res_path)
        out_size = os.path.getsize(res_path)

        # El tamaño final debe tener un factor de crecimiento menor al 30%
        assert out_size < in_size * 1.30, (
            f"El archivo creció demasiado: entrada={in_size} bytes, salida={out_size} bytes"
        )

        if is_windows_ocr_available():
            res_doc = fitz.open(res_path)
            extracted = res_doc[0].get_text().upper()
            res_doc.close()
            assert "DOCUMENTO" in extracted or "OFICIAL" in extracted or "SUPRAPDF" in extracted or "2026" in extracted
