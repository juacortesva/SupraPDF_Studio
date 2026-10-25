"""
Pruebas unitarias para el motor de OCR offline (core/ocr/ocr_engine.py) y herramientas asociadas.
Certifica la detección de binarios, manejo de ausencias y errores, mocking de llamadas CLI
e integración con el ToolRegistry de SupraPDF Studio.
"""

import os
import subprocess
import tempfile
from unittest.mock import MagicMock, patch
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from PIL import Image

from core.ocr.ocr_engine import OCREngine, ocr_engine
from core.tools.registry import ToolRegistry


@pytest.fixture
def temp_ocr_dir():
    with tempfile.TemporaryDirectory(prefix="test_ocr_") as tmpdir:
        yield tmpdir


class TestOCREngineAvailability:
    """Pruebas de detección y diagnóstico del binario de Tesseract."""

    def test_default_system_availability(self):
        """Verifica que el método is_available() opere de forma booleana y segura sin fallar."""
        engine = OCREngine()
        avail = engine.is_available()
        assert isinstance(avail, bool)

    def test_missing_binary_raises_file_not_found(self, temp_ocr_dir):
        """Certifica que al no existir el binario se lancen excepciones FileNotFoundError descriptivas."""
        engine = OCREngine(tesseract_path="C:/ruta/inexistente/tesseract.exe")
        assert engine.is_available() is False

        with pytest.raises(FileNotFoundError, match="Tesseract OCR no disponible|no encontrado"):
            engine.get_tesseract_version()

        fake_img = os.path.join(temp_ocr_dir, "test.png")
        Image.new("RGB", (50, 50), (255, 255, 255)).save(fake_img)

        with pytest.raises(FileNotFoundError, match="Tesseract OCR no disponible|no encontrado"):
            engine.extract_text_from_image(fake_img)

        with pytest.raises(FileNotFoundError, match="Tesseract OCR no disponible|no encontrado"):
            engine.create_searchable_pdf(fake_img, os.path.join(temp_ocr_dir, "out.pdf"))

    def test_custom_path_resolution(self, temp_ocr_dir):
        """Verifica que si existe un ejecutable personalizado, el motor lo resuelva de forma prioritaria."""
        dummy_exe = os.path.join(temp_ocr_dir, "tesseract.exe")
        with open(dummy_exe, "w") as f:
            f.write("DUMMY_BINARY")

        engine = OCREngine(tesseract_path=dummy_exe)
        assert engine.get_tesseract_path() == os.path.abspath(dummy_exe)
        assert engine.is_available() is True


class TestOCREngineMockedExecution:
    """Pruebas de ejecución y parsing CLI de Tesseract mediante subprocesos mockeados."""

    def test_get_tesseract_version_parsing(self):
        engine = OCREngine()
        with patch.object(engine, "get_tesseract_path", return_value="C:/Tesseract/tesseract.exe"):
            mock_res = subprocess.CompletedProcess(
                args=["tesseract", "--version"],
                returncode=0,
                stdout="tesseract v5.3.4.20240505\n leptonica-1.84.1\n",
                stderr=""
            )
            with patch("subprocess.run", return_value=mock_res):
                ver = engine.get_tesseract_version()
                assert ver == "5.3.4.20240505"

    def test_extract_text_from_image_mocked(self, temp_ocr_dir):
        engine = OCREngine()
        sample_img = os.path.join(temp_ocr_dir, "invoice.png")
        Image.new("RGB", (100, 100), (255, 255, 255)).save(sample_img)

        with patch.object(engine, "get_tesseract_path", return_value="C:/Tesseract/tesseract.exe"):
            mock_res = subprocess.CompletedProcess(
                args=["tesseract", sample_img, "stdout"],
                returncode=0,
                stdout="FACTURA DE VENTA N° 1024\nTOTAL: $150.00 USD",
                stderr=""
            )
            with patch("subprocess.run", return_value=mock_res):
                text = engine.extract_text_from_image(sample_img, lang="spa")
                assert "FACTURA DE VENTA" in text
                assert "TOTAL: $150.00" in text

    def test_create_searchable_pdf_from_image_mocked(self, temp_ocr_dir):
        engine = OCREngine()
        sample_img = os.path.join(temp_ocr_dir, "scanned_doc.png")
        Image.new("RGB", (100, 100), (255, 255, 255)).save(sample_img)
        output_pdf = os.path.join(temp_ocr_dir, "searchable_out.pdf")

        def side_effect_subprocess(cmd, *args, **kwargs):
            # El comando de Tesseract genera un archivo con extensión .pdf sobre el output_base
            out_base = cmd[2]
            created_pdf = out_base + ".pdf"
            # Crear un PDF sintético para simular la salida de Tesseract
            doc = fitz.open()
            doc.new_page(width=200, height=200)
            doc.save(created_pdf)
            doc.close()
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        with patch.object(engine, "get_tesseract_path", return_value="C:/Tesseract/tesseract.exe"):
            with patch("subprocess.run", side_effect=side_effect_subprocess):
                res = engine.create_searchable_pdf(sample_img, output_pdf, lang="spa")
                assert res == os.path.abspath(output_pdf)
                assert os.path.exists(output_pdf)
                assert os.path.getsize(output_pdf) > 0


class TestToolRegistryOCRAndImageIntegration:
    """Pruebas de invocación de las herramientas registradas en ToolRegistry."""

    def test_tools_registered_in_registry(self):
        registry = ToolRegistry.get_instance()
        assert registry.has_tool("convert_images_to_pdf")
        assert registry.has_tool("extract_pdf_pages_to_images")
        assert registry.has_tool("ocr_pdf_document")

        ocr_tool = registry.get_tool("ocr_pdf_document")
        assert ocr_tool.category == "ocr"
        assert "input_pdf" in ocr_tool.parameters

    def test_convert_images_to_pdf_tool_execution(self, temp_ocr_dir):
        registry = ToolRegistry.get_instance()
        img1 = os.path.join(temp_ocr_dir, "p1.jpg")
        img2 = os.path.join(temp_ocr_dir, "p2.jpg")
        Image.new("RGB", (100, 100), (255, 0, 0)).save(img1)
        Image.new("RGB", (100, 100), (0, 255, 0)).save(img2)

        out_pdf = os.path.join(temp_ocr_dir, "tool_out.pdf")
        res = registry.execute(
            "convert_images_to_pdf",
            image_paths=[img1, img2],
            output_pdf=out_pdf,
            page_size="A4",
            orientation="PORTRAIT"
        )
        assert res.success is True
        assert os.path.exists(out_pdf)
        assert res.data["page_count"] == 2

    def test_extract_pdf_pages_to_images_tool_execution(self, temp_ocr_dir):
        registry = ToolRegistry.get_instance()
        # Crear un PDF de prueba de 1 página
        sample_pdf = os.path.join(temp_ocr_dir, "test_render.pdf")
        doc = fitz.open()
        doc.new_page(width=300, height=300)
        doc.save(sample_pdf)
        doc.close()

        out_dir = os.path.join(temp_ocr_dir, "extracted_images")
        res = registry.execute(
            "extract_pdf_pages_to_images",
            pdf_path=sample_pdf,
            output_dir=out_dir,
            dpi=72,
            image_format="png"
        )
        assert res.success is True
        assert res.data["image_count"] == 1
        assert len(res.output_files) == 1
        assert os.path.exists(res.output_files[0])

    def test_ocr_tool_execution_when_missing_binary(self, temp_ocr_dir):
        """Verifica que el ToolRegistry capture limpiamente el fallo de binario ausente."""
        registry = ToolRegistry.get_instance()
        sample_pdf = os.path.join(temp_ocr_dir, "sample.pdf")
        doc = fitz.open()
        doc.new_page(width=200, height=200)
        doc.save(sample_pdf)
        doc.close()

        out_pdf = os.path.join(temp_ocr_dir, "searchable.pdf")
        # Si Tesseract no está instalado, la herramienta debe retornar ToolResult(success=False) sin crashear
        if not ocr_engine.is_available():
            res = registry.execute("ocr_pdf_document", input_pdf=sample_pdf, output_pdf=out_pdf)
            assert res.success is False
            assert "Tesseract OCR no disponible" in res.error_message
