"""
Pruebas automatizadas para la herramienta dedicada de OCR de Alta Precisión y su
pipeline de compresión intrínseca (v1.1.0 Onyx).

Valida:
  - Simulación de OCR sobre un PDF sintético de ~500 KB con imágenes verificando que el
    resultado con capa de texto buscable NO supere 1.5 MB (cero inflación a decenas de MB).
  - Preprocesamiento óptico de imagen (escala de grises y autocontraste adaptativo).
  - Modos de segmentación Tesseract (--psm 6 y --psm 11 con preserve_interword_spaces=1).
  - Registro del panel dedicado OCRPanel en Sidebar, MainWindow y LazyPanelFactory.
"""

import io
import os
import tempfile
import pytest
from PIL import Image, ImageDraw
import pymupdf as fitz

from core.ocr.ocr_engine import (
    OCREngine,
    encode_image_as_jpeg,
    ocr_engine,
    preprocess_image_for_ocr,
)
from core.ocr.ocr_tasks import run_ocr_job
from ui.main_window import MainWindow
from ui.panels.ocr_panel import OCRPanel
from ui.sidebar import Sidebar


@pytest.fixture
def synthetic_500kb_pdf():
    """
    Genera un PDF sintético de ~500 KB con imagen rica en detalles y texto rasterizado
    para simular un documento escaneado o ficha gráfica.
    """
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name

    # Renderizar una página con texto grande de 28pt a imagen y combinar con patrón gráfico (~500 KB)
    tmp_doc = fitz.open()
    tp = tmp_doc.new_page(width=612, height=792)
    tp.insert_text((50, 90), "SUPRAPDF STUDIO ONYX OCR 2026", fontsize=28, fontname="helv", color=(0, 0, 0))
    pix = tp.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
    tmp_doc.close()

    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    draw = ImageDraw.Draw(img)

    # Generar patrón gráfico denso en la mitad inferior para que el PNG pese ~500 KB
    for y in range(400, img.height - 40, 5):
        for x in range(40, img.width - 40, 20):
            c1 = (x * 13 + y * 7) % 200
            c2 = (x * 5 + y * 19) % 200
            c3 = (x * 17 + y * 3) % 200
            draw.rectangle([x, y, x + 9, y + 3], fill=(c1, c2, c3))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_image(page.rect, stream=png_bytes)
    doc.save(pdf_path)
    doc.close()

    yield pdf_path

    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass


class TestOCRDedicatedCompression:
    """Valida el motor OCR de alta precisión y la compresión intrínseca sin inflación."""

    def test_preprocessing_and_psm_tuning(self):
        """Verifica el preprocesamiento de imagen y los flags PSM 6 y PSM 11."""
        rgb = Image.new("RGB", (300, 120), color=(220, 225, 230))
        draw = ImageDraw.Draw(rgb)
        draw.text((20, 40), "Ficha de Actividades 123", fill=(30, 30, 30))

        proc = preprocess_image_for_ocr(rgb)
        assert proc.mode == "L"
        assert proc.size == (300, 120)

        jpeg_bytes = encode_image_as_jpeg(rgb, quality=75)
        assert len(jpeg_bytes) > 0

        assert OCREngine._resolve_psm_args(6) == ["--psm", "6", "-c", "preserve_interword_spaces=1"]
        assert OCREngine._resolve_psm_args(11) == ["--psm", "11", "-c", "preserve_interword_spaces=1"]
        assert OCREngine._resolve_psm_args("sparse") == ["--psm", "11", "-c", "preserve_interword_spaces=1"]

    def test_ocr_on_500kb_pdf_does_not_inflate_beyond_limit(self, synthetic_500kb_pdf):
        """
        Simula un flujo OCR real sobre un PDF sintético de ~500 KB con imágenes y valida
        que el archivo resultante con capa de texto NO supere 1.5 MB.
        """
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            out_pdf = f.name

        try:
            input_size = os.path.getsize(synthetic_500kb_pdf)
            assert input_size >= 100 * 1024  # Al menos > 100 KB (~400-700 KB)

            res_path = run_ocr_job(
                inputs=synthetic_500kb_pdf,
                output_pdf=out_pdf,
                lang="spa+eng",
                psm=11,
                optimize_size=True,
                preprocess=True,
            )

            assert os.path.exists(res_path)
            output_size = os.path.getsize(res_path)

            # Límite estricto: jamás debe superar 1.5 MB (evitando inflaciones a 68 MB)
            max_allowed_bytes = int(1.5 * 1024 * 1024)
            assert output_size <= max_allowed_bytes, (
                f"El PDF OCR resultante pesó {output_size / (1024*1024):.2f} MB, superando el límite de 1.5 MB"
            )

            # Verificar que el documento resultante es válido y contiene capa de texto
            doc = fitz.open(res_path)
            assert len(doc) == 1
            extracted_text = doc[0].get_text().upper()
            doc.close()
            assert "SUPRAPDF" in extracted_text or "ONYX" in extracted_text or "OCR" in extracted_text or "2026" in extracted_text
        finally:
            if os.path.exists(out_pdf):
                try:
                    os.remove(out_pdf)
                except OSError:
                    pass

    def test_ocr_panel_and_sidebar_registration(self, qapp, synthetic_500kb_pdf):
        """Valida el registro de 'ocr' en Sidebar, MainWindow y controles de OCRPanel."""
        sidebar = Sidebar()
        try:
            tool_keys = [t[1] for t in sidebar.TOOLS]
            tool_names = [t[2] for t in sidebar.TOOLS]
            assert "sidebar.ocr" in tool_keys
            assert "Reconocimiento OCR" in tool_names
        finally:
            sidebar.close()

        assert "ocr" in MainWindow.TOOL_INDEX_MAP

        panel = OCRPanel()
        try:
            assert hasattr(panel, "combo_lang")
            assert hasattr(panel, "combo_mode")
            assert hasattr(panel, "chk_optimize_size")
            assert panel.chk_optimize_size.isChecked() is True
            assert panel.combo_mode.count() == 2
            assert panel.combo_mode.itemData(0) == 6
            assert panel.combo_mode.itemData(1) == 11

            # Cargar archivo habilita el botón de ejecución
            assert not panel.btn_run_ocr.isEnabled()
            panel._on_file_selected(synthetic_500kb_pdf)
            assert panel.btn_run_ocr.isEnabled()

            # Validar que update_progress funciona sin AttributeError
            panel.progress_panel.start("Iniciando OCR...", input_path=synthetic_500kb_pdf, tool_id="ocr")
            panel.update_progress(40, "Procesando página 1...")
            assert panel.progress_panel.progress_bar.value() == 40
        finally:
            panel.close()
