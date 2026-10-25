"""
Pruebas unitarias para el conversor bidireccional de imágenes y PDF (core/converters/image_converter.py).
Certifica la compilación de imágenes (JPEG, PNG con transparencia, WEBP, BMP) a PDF con geometrías
A4/Carta y la rasterización de páginas PDF a imágenes de alta fidelidad.
"""

import os
import tempfile
import pytest
from PIL import Image, ImageDraw

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from core.converters.image_converter import images_to_pdf, pdf_to_images
from core.geometry import PageGeometryConfig, PageOrientation, PageSize, STANDARD_PAGE_SIZES_PT


@pytest.fixture
def temp_workspace():
    """Crea y limpia un directorio temporal para pruebas de conversión."""
    with tempfile.TemporaryDirectory(prefix="test_converter_") as tmpdir:
        yield tmpdir


def _create_synthetic_jpeg(filepath: str, width: int = 400, height: int = 300, color=(200, 50, 50)) -> str:
    """Crea una imagen JPEG sintética en disco."""
    img = Image.new("RGB", (width, height), color=color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, width - 10, height - 10], outline=(255, 255, 255), width=3)
    img.save(filepath, format="JPEG", quality=90)
    return filepath


def _create_synthetic_png_rgba(filepath: str, width: int = 300, height: int = 300) -> str:
    """Crea una imagen PNG sintética con canal alfa transparente."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Dibujar círculo verde semitransparente
    draw.ellipse([20, 20, width - 20, height - 20], fill=(0, 200, 100, 180))
    img.save(filepath, format="PNG")
    return filepath


def _create_synthetic_webp(filepath: str, width: int = 250, height: int = 350) -> str:
    """Crea una imagen WEBP sintética."""
    img = Image.new("RGB", (width, height), (50, 100, 200))
    img.save(filepath, format="WEBP")
    return filepath


class TestImagesToPdf:
    """Pruebas de la función images_to_pdf."""

    def test_pure_jpegs_to_a4_pdf(self, temp_workspace):
        img1 = os.path.join(temp_workspace, "img1.jpg")
        img2 = os.path.join(temp_workspace, "img2.jpg")
        _create_synthetic_jpeg(img1, 500, 400, color=(255, 0, 0))
        _create_synthetic_jpeg(img2, 400, 600, color=(0, 255, 0))

        out_pdf = os.path.join(temp_workspace, "output_a4.pdf")
        geom = PageGeometryConfig(size=PageSize.A4, orientation=PageOrientation.PORTRAIT)

        res_path = images_to_pdf([img1, img2], out_pdf, geometry=geom)
        assert res_path == os.path.abspath(out_pdf)
        assert os.path.exists(out_pdf)
        assert os.path.getsize(out_pdf) > 0

        # Validar estructura del PDF generado con PyMuPDF
        doc = fitz.open(out_pdf)
        try:
            assert len(doc) == 2
            a4_w, a4_h = STANDARD_PAGE_SIZES_PT[PageSize.A4]
            page0 = doc[0]
            assert abs(page0.rect.width - a4_w) < 1.0
            assert abs(page0.rect.height - a4_h) < 1.0
        finally:
            doc.close()

    def test_jpegs_to_letter_landscape_pdf(self, temp_workspace):
        img1 = os.path.join(temp_workspace, "doc_photo.jpg")
        _create_synthetic_jpeg(img1, 800, 600)

        out_pdf = os.path.join(temp_workspace, "output_letter_landscape.pdf")
        geom = PageGeometryConfig(size=PageSize.LETTER, orientation=PageOrientation.LANDSCAPE)

        images_to_pdf([img1], out_pdf, geometry=geom)

        doc = fitz.open(out_pdf)
        try:
            assert len(doc) == 1
            page = doc[0]
            # Carta Landscape: ancho 792, alto 612
            assert abs(page.rect.width - 792.0) < 1.0
            assert abs(page.rect.height - 612.0) < 1.0
        finally:
            doc.close()

    def test_mixed_images_with_transparency(self, temp_workspace):
        """Certifica la normalización de imágenes PNG con canal alfa y WEBP."""
        png_path = os.path.join(temp_workspace, "alpha.png")
        webp_path = os.path.join(temp_workspace, "photo.webp")
        jpg_path = os.path.join(temp_workspace, "scan.jpg")

        _create_synthetic_png_rgba(png_path)
        _create_synthetic_webp(webp_path)
        _create_synthetic_jpeg(jpg_path)

        out_pdf = os.path.join(temp_workspace, "mixed_output.pdf")
        images_to_pdf([png_path, webp_path, jpg_path], out_pdf)

        assert os.path.exists(out_pdf)
        doc = fitz.open(out_pdf)
        try:
            assert len(doc) == 3
        finally:
            doc.close()

    def test_empty_list_raises_error(self, temp_workspace):
        out_pdf = os.path.join(temp_workspace, "fail.pdf")
        with pytest.raises(ValueError, match="La lista de imágenes a convertir no puede estar vacía"):
            images_to_pdf([], out_pdf)

    def test_missing_file_raises_error(self, temp_workspace):
        out_pdf = os.path.join(temp_workspace, "fail.pdf")
        with pytest.raises(FileNotFoundError, match="No se encontró el archivo"):
            images_to_pdf(["archivo_inexistente_12345.png"], out_pdf)

    def test_zero_byte_file_raises_error(self, temp_workspace):
        empty_img = os.path.join(temp_workspace, "corrupt.jpg")
        with open(empty_img, "wb") as f:
            f.write(b"")

        out_pdf = os.path.join(temp_workspace, "fail.pdf")
        with pytest.raises(ValueError, match="está vacío"):
            images_to_pdf([empty_img], out_pdf)


class TestPdfToImages:
    """Pruebas de la función pdf_to_images."""

    @pytest.fixture
    def sample_pdf(self, temp_workspace):
        """Genera un PDF sintético de 2 páginas en tamaño Carta (612x792 pt)."""
        pdf_path = os.path.join(temp_workspace, "sample.pdf")
        doc = fitz.open()
        p1 = doc.new_page(width=612, height=792)
        p1.draw_rect(fitz.Rect(50, 50, 200, 200), color=(1, 0, 0), fill=(1, 0.8, 0.8))

        p2 = doc.new_page(width=612, height=792)
        p2.draw_rect(fitz.Rect(50, 50, 200, 200), color=(0, 0, 1), fill=(0.8, 0.8, 1))

        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def test_render_all_pages_to_png(self, temp_workspace, sample_pdf):
        out_dir = os.path.join(temp_workspace, "rendered_png")
        # 144 DPI (zoom = 144/72 = 2.0x -> dimensiones 1224 x 1584 px)
        files = pdf_to_images(sample_pdf, out_dir, dpi=144, image_format="png")

        assert len(files) == 2
        for f in files:
            assert os.path.exists(f)
            assert f.endswith(".png")

        with Image.open(files[0]) as img:
            assert img.width == 1224
            assert img.height == 1584

    def test_render_to_jpg_and_webp(self, temp_workspace, sample_pdf):
        out_jpg = os.path.join(temp_workspace, "rendered_jpg")
        jpg_files = pdf_to_images(sample_pdf, out_jpg, dpi=72, image_format="jpg")
        assert len(jpg_files) == 2
        assert jpg_files[0].endswith(".jpg")

        out_webp = os.path.join(temp_workspace, "rendered_webp")
        webp_files = pdf_to_images(sample_pdf, out_webp, dpi=72, image_format="webp")
        assert len(webp_files) == 2
        assert webp_files[0].endswith(".webp")

        with Image.open(webp_files[0]) as wimg:
            assert wimg.format == "WEBP"
            assert wimg.width == 612
            assert wimg.height == 792

    def test_render_page_range(self, temp_workspace, sample_pdf):
        """Verifica que se renderice únicamente la página solicitada."""
        out_dir = os.path.join(temp_workspace, "single_page")
        files = pdf_to_images(sample_pdf, out_dir, page_range=[2], image_format="png")
        assert len(files) == 1
        assert "page_002.png" in files[0]

    def test_invalid_parameters_raise_errors(self, temp_workspace, sample_pdf):
        with pytest.raises(FileNotFoundError):
            pdf_to_images("pdf_fantasma_no_existe.pdf", temp_workspace)

        with pytest.raises(ValueError, match="DPI debe ser mayor a 0"):
            pdf_to_images(sample_pdf, temp_workspace, dpi=0)

        with pytest.raises(ValueError, match="no soportado"):
            pdf_to_images(sample_pdf, temp_workspace, image_format="gif")
