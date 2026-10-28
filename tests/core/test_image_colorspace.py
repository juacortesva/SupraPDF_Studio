"""
Pruebas de blindaje anti-inversión de color (/Decode [1 0] y 1-bit monocromático)
en el compresor PDF (core/compressor.py) y optimizador OCR (core/ocr/ocr_engine.py).
"""
from __future__ import annotations

import io
import os
import random
import pymupdf as fitz
from PIL import Image, ImageDraw

from core.compressor import compress_pdf
from core.ocr.ocr_engine import _recompress_pdf_xobjects


def _create_decode_1_0_grayscale_pdf(pdf_path: str) -> None:
    """
    Genera un PDF sintético con una imagen en escala de grises cuyos bytes crudos
    tienen 0 en el fondo (esquinas) y 255 en los trazos centrales, acompañada de
    la matriz PDF /Decode [1 0] para que el fondo se renderice blanco (255, 255, 255)
    y los trazos negros (0, 0, 0).
    """
    w, h = 600, 600
    raw_img = Image.new("L", (w, h), 0)  # 0 crudo -> blanco con /Decode [1 0]
    draw = ImageDraw.Draw(raw_img)
    # Dibujar trazos internos (255 crudo -> negro con /Decode [1 0]) lejos de las 4 esquinas
    for y in range(100, 500, 12):
        draw.line([(100, y), (500, y)], fill=255, width=4)
    for x in range(100, 500, 15):
        draw.line([(x, 100), (x, 500)], fill=255, width=3)

    # Guardar sin comprimir / BMP o PNG grande (> 10 KB) para forzar que el compresor actúe
    buf = io.BytesIO()
    raw_img.save(buf, format="PNG", compress_level=0)

    doc = fitz.open()
    page = doc.new_page(width=w, height=h)
    page.insert_image(fitz.Rect(0, 0, w, h), stream=buf.getvalue())
    xref = page.get_images(full=True)[0][0]
    doc.xref_set_key(xref, "Decode", "[1 0]")
    doc.save(pdf_path, deflate=False)
    doc.close()


def _create_decode_1_0_monochrome_1bit_pdf(pdf_path: str) -> None:
    """
    Genera un PDF sintético con una imagen monocromática pura de 1 bit (bpc=1)
    y matriz /Decode [1 0] (fondo blanco y trazos negros).
    """
    w, h = 600, 600
    img1 = Image.new("1", (w, h), 0)  # 0 crudo -> blanco con /Decode [1 0]
    draw = ImageDraw.Draw(img1)
    rng = random.Random(42)
    for _ in range(250):
        x0 = rng.randint(80, 480)
        y0 = rng.randint(80, 480)
        draw.rectangle([x0, y0, x0 + 30, y0 + 15], outline=1, fill=1)

    buf = io.BytesIO()
    img1.save(buf, format="PNG", compress_level=0)

    doc = fitz.open()
    page = doc.new_page(width=w, height=h)
    page.insert_image(fitz.Rect(0, 0, w, h), stream=buf.getvalue())
    xref = page.get_images(full=True)[0][0]
    doc.xref_set_key(xref, "Decode", "[1 0]")
    doc.save(pdf_path, deflate=False)
    doc.close()


def _assert_four_corners_are_white(pdf_path: str) -> None:
    """Verifica que las 4 esquinas de la página renderizada sigan siendo blancas (255, 255, 255)."""
    doc = fitz.open(pdf_path)
    try:
        page = doc[0]
        pix = page.get_pixmap(alpha=False)
        w, h = pix.width, pix.height
        corners = [
            pix.pixel(2, 2),
            pix.pixel(w - 3, 2),
            pix.pixel(2, h - 3),
            pix.pixel(w - 3, h - 3),
        ]
        for corner in corners:
            # Fondo blanco puro (o >= 250 tras redondeo de compresión)
            assert all(ch >= 250 for ch in corner), (
                f"Inversión de color detectada: se esperaba esquina blanca (255, 255, 255), se obtuvo {corner}"
            )
            assert corner == (255, 255, 255), f"Se esperaba blanco exacto (255, 255, 255), se obtuvo {corner}"
    finally:
        doc.close()


def test_grayscale_decode_1_0_not_inverted_by_compressor(tmp_path):
    """
    Valida que una imagen grayscale con /Decode [1 0] mantenga el fondo blanco (255, 255, 255)
    en las 4 esquinas tras pasar por compress_pdf.
    """
    in_pdf = str(tmp_path / "input_decode_1_0.pdf")
    out_pdf = str(tmp_path / "output_decode_1_0.pdf")

    _create_decode_1_0_grayscale_pdf(in_pdf)
    _assert_four_corners_are_white(in_pdf)

    res_path = compress_pdf(in_pdf, out_pdf, profile="balanced")
    assert os.path.exists(res_path)
    _assert_four_corners_are_white(res_path)


def test_monochrome_1bit_decode_1_0_preserved_without_jpeg_or_inversion(tmp_path):
    """
    Valida que una imagen monocromática de 1 bit con /Decode [1 0] conserve su fondo blanco
    (255, 255, 255) en las 4 esquinas y no se convierta a JPEG con pérdida.
    """
    in_pdf = str(tmp_path / "input_mono_1bit.pdf")
    out_pdf = str(tmp_path / "output_mono_1bit.pdf")

    _create_decode_1_0_monochrome_1bit_pdf(in_pdf)
    _assert_four_corners_are_white(in_pdf)

    res_path = compress_pdf(in_pdf, out_pdf, profile="max")
    assert os.path.exists(res_path)
    _assert_four_corners_are_white(res_path)

    doc = fitz.open(res_path)
    try:
        xref = doc[0].get_images(full=True)[0][0]
        ext_info = doc.extract_image(xref)
        # Regla estricta: una imagen de 1-bit no debe convertirse a JPEG (ext != 'jpeg'/'jpg')
        assert ext_info.get("ext") not in ("jpeg", "jpg")
    finally:
        doc.close()


def test_ocr_xobject_recompressor_respects_decode_1_0(tmp_path):
    """
    Valida que _recompress_pdf_xobjects en core/ocr/ocr_engine.py también respete /Decode [1 0].
    """
    pdf_path = str(tmp_path / "ocr_xobj_decode.pdf")
    _create_decode_1_0_grayscale_pdf(pdf_path)

    _recompress_pdf_xobjects(pdf_path, target_dpi=120, jpeg_quality=65)
    _assert_four_corners_are_white(pdf_path)
