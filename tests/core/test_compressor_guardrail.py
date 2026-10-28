"""
Pruebas exhaustivas para el motor de compresión y guardarraíl de tamaño (v1.1.0 Onyx).
Valida:
  - Reducción sustancial (>= 60%) en PDFs con imágenes de alta resolución sin degradar vectores.
  - Guardarraíl irrompible: un PDF vectorial nunca se infla (output_size <= input_size).
  - Preservación de texto seleccionable y trazados vectoriales.
  - Soporte de perfiles y alias ('max', 'balanced', 'quality', 'high', 'medium', 'low').
"""

import io
import os
import tempfile
import pytest
from PIL import Image, ImageDraw
import pymupdf as fitz

from core.compressor import compress_pdf, COMPRESSION_PROFILES, _resolve_profile


@pytest.fixture
def heavy_image_pdf():
    """Genera un PDF con una imagen grande con degradados y texto vectorial."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name

    img = Image.new("RGB", (1400, 1000), color=(60, 110, 170))
    draw = ImageDraw.Draw(img)
    for i in range(0, 1400, 10):
        draw.line([(i, 0), (1400 - i, 1000)], fill=(i % 255, (i * 3) % 255, (i * 5) % 255), width=2)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    doc = fitz.open()
    p = doc.new_page(width=612, height=792)
    p.insert_image(p.rect, stream=png_bytes)
    p.insert_textbox(fitz.Rect(50, 50, 400, 120), "Texto vectorial sobre imagen pesada", fontsize=16)
    doc.save(pdf_path)
    doc.close()

    yield pdf_path

    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass


@pytest.fixture
def pure_vector_pdf():
    """Genera un PDF exclusivamente vectorial con formas geométricas y texto."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name

    doc = fitz.open()
    p = doc.new_page(width=612, height=792)
    p.draw_rect(fitz.Rect(40, 40, 500, 700), color=(0.1, 0.4, 0.7), width=3)
    p.draw_line(fitz.Point(40, 100), fitz.Point(540, 100), color=(0.1, 0.4, 0.7), width=1)
    p.insert_textbox(
        fitz.Rect(50, 50, 450, 95),
        "Documento Vectorial Puro de Prueba - Sin imágenes rasterizadas",
        fontsize=14
    )
    doc.save(pdf_path)
    doc.close()

    yield pdf_path

    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass


class TestCompressorGuardrail:
    """Valida el comportamiento de compresión y los guardarraíles de tamaño."""

    def test_heavy_pdf_reduces_size_significantly(self, heavy_image_pdf):
        """Verifica que el PDF con imágenes pesadas se reduce significativamente (>= 60%)."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            out_pdf = f.name

        try:
            orig_size = os.path.getsize(heavy_image_pdf)
            compress_pdf(heavy_image_pdf, out_pdf, profile="balanced")

            comp_size = os.path.getsize(out_pdf)
            reduction = (1 - comp_size / orig_size) * 100

            assert comp_size < orig_size
            assert reduction >= 60.0, f"Reducción fue {reduction:.1f}%, esperada >= 60%"

            # Verificar que el texto vectorial se preservó intacto
            doc = fitz.open(out_pdf)
            text = doc[0].get_text()
            doc.close()
            assert "Texto vectorial sobre imagen pesada" in text
        finally:
            if os.path.exists(out_pdf):
                try:
                    os.remove(out_pdf)
                except OSError:
                    pass

    def test_pure_vector_pdf_never_inflates(self, pure_vector_pdf):
        """
        Verifica el guardarraíl irrompible: la compresión NUNCA debe generar un archivo
        más grande que el original para PDFs vectoriales.
        """
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            out_pdf = f.name

        try:
            orig_size = os.path.getsize(pure_vector_pdf)
            compress_pdf(pure_vector_pdf, out_pdf, profile="max")

            comp_size = os.path.getsize(out_pdf)

            # GUARDARRAÍL
            assert comp_size <= orig_size, (
                f"El archivo comprimido ({comp_size} bytes) superó al original ({orig_size} bytes)."
            )

            # Verificar que el texto y trazados vectoriales continúan existiendo
            doc = fitz.open(out_pdf)
            page = doc[0]
            assert "Documento Vectorial Puro" in page.get_text()
            assert len(page.get_drawings()) >= 2
            doc.close()
        finally:
            if os.path.exists(out_pdf):
                try:
                    os.remove(out_pdf)
                except OSError:
                    pass

    def test_profile_aliases_resolution(self):
        """Valida que todos los alias de perfiles resuelven a configuraciones válidas."""
        assert _resolve_profile("max")["label"] == "Máxima compresión"
        assert _resolve_profile("high")["label"] == "Máxima compresión"
        assert _resolve_profile("extreme")["label"] == "Máxima compresión"

        assert _resolve_profile("balanced")["label"] == "Recomendada"
        assert _resolve_profile("medium")["label"] == "Recomendada"

        assert _resolve_profile("quality")["label"] == "Alta calidad"
        assert _resolve_profile("low")["label"] == "Alta calidad"

    def test_same_input_and_output_path(self, pure_vector_pdf):
        """Valida que comprimir sobre la misma ruta de archivo no provoca errores de concurrencia."""
        orig_size = os.path.getsize(pure_vector_pdf)
        compress_pdf(pure_vector_pdf, pure_vector_pdf, profile="balanced")
        new_size = os.path.getsize(pure_vector_pdf)
        assert new_size <= orig_size
