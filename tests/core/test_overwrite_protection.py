"""
Pruebas unitarias para el helper anti-sobrescritura `get_unique_output_path`
y su aplicación en puntos clave de salida (Lote B1 - #7).
"""

import io
import os
from pathlib import Path
from PIL import Image
import pymupdf as fitz

from utils.helpers import get_unique_output_path
from core.converters.image_converter import images_to_pdf, pdf_to_images
from core.image_extractor import extract_images_from_pdf
from ui.output_name_widget import SmartOutputNameWidget


class TestGetUniqueOutputPath:
    """Pruebas del helper global get_unique_output_path."""

    def test_returns_unchanged_when_path_does_not_exist(self, tmp_path):
        target_str = str(tmp_path / "documento.pdf")
        assert get_unique_output_path(target_str) == target_str

        target_path = tmp_path / "otro_documento.pdf"
        res = get_unique_output_path(target_path)
        assert isinstance(res, str)
        assert res == str(target_path)

    def test_single_collision_appends_one_before_extension(self, tmp_path):
        existing = tmp_path / "informe.pdf"
        existing.write_bytes(b"%PDF-1.4")

        result = get_unique_output_path(existing)
        assert result == str(tmp_path / "informe (1).pdf")

    def test_multiple_collisions_increment_counter(self, tmp_path):
        (tmp_path / "contrato.pdf").write_bytes(b"v0")
        (tmp_path / "contrato (1).pdf").write_bytes(b"v1")
        (tmp_path / "contrato (2).pdf").write_bytes(b"v2")

        result = get_unique_output_path(str(tmp_path / "contrato.pdf"))
        assert result == str(tmp_path / "contrato (3).pdf")

    def test_file_without_extension_collisions(self, tmp_path):
        base = tmp_path / "LEEME"
        assert get_unique_output_path(base) == str(base)

        base.write_text("v0", encoding="utf-8")
        assert get_unique_output_path(base) == str(tmp_path / "LEEME (1)")

        (tmp_path / "LEEME (1)").write_text("v1", encoding="utf-8")
        assert get_unique_output_path(base) == str(tmp_path / "LEEME (2)")

    def test_file_with_multiple_dots_preserves_last_extension(self, tmp_path):
        target = tmp_path / "reporte.2026.final.pdf"
        target.write_bytes(b"data")

        assert get_unique_output_path(target) == str(tmp_path / "reporte.2026.final (1).pdf")


class TestOverwriteGuardCallers:
    """Pruebas de integración del helper anti-sobrescritura en puntos clave."""

    def test_smart_output_name_widget_avoids_overwrite(self, qapp, tmp_path):
        widget = SmartOutputNameWidget(default_filename="salida.pdf", default_ext=".pdf")
        try:
            widget._custom_dir = str(tmp_path)

            first = widget.resolve_output_path()
            assert first == os.path.join(str(tmp_path), "salida.pdf")

            Path(first).write_bytes(b"existing")
            second = widget.resolve_output_path()
            assert second == os.path.join(str(tmp_path), "salida (1).pdf")
        finally:
            widget.close()

    def test_image_converter_avoids_overwriting_pdf_and_images(self, tmp_path):
        img_path = tmp_path / "foto.jpg"
        Image.new("RGB", (120, 90), color=(30, 120, 200)).save(str(img_path), format="JPEG")

        target_pdf = tmp_path / "compilado.pdf"
        out1 = images_to_pdf([str(img_path)], str(target_pdf))
        out2 = images_to_pdf([str(img_path)], str(target_pdf))

        assert out1 == os.path.abspath(str(target_pdf))
        assert out2 == os.path.abspath(str(tmp_path / "compilado (1).pdf"))
        assert os.path.exists(out1) and os.path.exists(out2)

        img_dir = tmp_path / "exported_imgs"
        batch1 = pdf_to_images(out1, str(img_dir), base_name="pag", dpi=72, image_format="png")
        batch2 = pdf_to_images(out1, str(img_dir), base_name="pag", dpi=72, image_format="png")

        assert batch1[0].endswith("pag_001.png")
        assert batch2[0].endswith("pag_001 (1).png")
        assert os.path.exists(batch1[0]) and os.path.exists(batch2[0])

    def test_image_extractor_avoids_overwriting_images_and_zip(self, tmp_path):
        buf = io.BytesIO()
        Image.new("RGB", (80, 60), color=(200, 80, 40)).save(buf, format="PNG")
        png_bytes = buf.getvalue()

        pdf_path = tmp_path / "album.pdf"
        doc = fitz.open()
        page = doc.new_page(width=300, height=200)
        page.insert_image(fitz.Rect(20, 20, 120, 100), stream=png_bytes)
        doc.save(str(pdf_path))
        doc.close()

        out_dir = tmp_path / "imgs"
        first_imgs = extract_images_from_pdf(str(pdf_path), str(out_dir), create_zip=True)
        second_imgs = extract_images_from_pdf(str(pdf_path), str(out_dir), create_zip=True)

        assert len(first_imgs) == 1
        assert len(second_imgs) == 1
        assert first_imgs[0] != second_imgs[0]
        assert second_imgs[0].endswith(" (1).png")
        assert (out_dir / "album_imagenes.zip").exists()
        assert (out_dir / "album_imagenes (1).zip").exists()
