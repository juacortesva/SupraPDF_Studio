"""
Pruebas automatizadas para el extractor de imágenes embebidas (`core/image_extractor.py`).
"""

import io
import os
import zipfile
import pytest
from PIL import Image
import pymupdf as fitz

from core.image_extractor import extract_images_from_pdf, normalize_image_colors


class TestImageExtractor:
    """Suite de validación de backend para extracción de imágenes en PDF."""

    def test_extract_images_from_synthetic_pdf(self, tmp_path):
        # 1. Crear una imagen PNG sintética de prueba
        img_w, img_h = 200, 100
        pil_img = Image.new("RGB", (img_w, img_h), color=(255, 99, 71))
        img_bytes_io = io.BytesIO()
        pil_img.save(img_bytes_io, format="PNG")
        png_bytes = img_bytes_io.getvalue()

        # 2. Insertar la imagen en un PDF con PyMuPDF
        pdf_path = tmp_path / "documento_con_imagen.pdf"
        doc = fitz.open()
        page = doc.new_page(width=400, height=300)
        page.insert_image(fitz.Rect(50, 50, 250, 150), stream=png_bytes)
        doc.save(str(pdf_path))
        doc.close()

        # 3. Extraer imágenes con extract_images_from_pdf
        output_dir = tmp_path / "extracted_images"
        extracted = extract_images_from_pdf(str(pdf_path), str(output_dir), create_zip=True)

        assert isinstance(extracted, list)
        assert len(extracted) == 1

        extracted_file = extracted[0]
        assert os.path.exists(extracted_file)
        assert extracted_file.endswith(".png")

        # Comprobar que el archivo extraído se puede abrir como imagen válida
        with Image.open(extracted_file) as im:
            assert im.size == (img_w, img_h)

        # Comprobar que se generó el ZIP
        zip_path = output_dir / f"{pdf_path.stem}_imagenes.zip"
        assert zip_path.exists()
        with zipfile.ZipFile(str(zip_path), "r") as zf:
            assert len(zf.namelist()) == 1
            assert zf.namelist()[0] == os.path.basename(extracted_file)

    def test_extract_images_when_no_images_in_pdf(self, tmp_path):
        pdf_path = tmp_path / "sin_imagenes.pdf"
        doc = fitz.open()
        page = doc.new_page(width=400, height=300)
        page.insert_text((50, 50), "Texto sin ninguna imagen")
        doc.save(str(pdf_path))
        doc.close()

        output_dir = tmp_path / "empty_out"
        extracted = extract_images_from_pdf(str(pdf_path), str(output_dir))
        assert extracted == []
