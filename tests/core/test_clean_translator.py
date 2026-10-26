"""
Pruebas unitarias para el motor limpio de traducción de PDFs y TranslatorPanel (v1.1.0 Onyx).
Cubre:
  - translate_pdf_document: traducción offline limpia sin marcas de agua ni cabeceras parasitarias.
  - Preservación de dimensiones de página y bloques de texto.
  - Integración de TranslatorPanel en la UI.
"""

import os
import tempfile
import pytest
import pymupdf as fitz

from core.translation.doc_translator import translate_pdf_document, doc_translator
from core.doc_translator import translate_pdf_document as alias_translate_pdf
from ui.panels.translator_panel import TranslatorPanel


@pytest.fixture
def sample_pdf():
    """Genera un PDF de prueba con 2 páginas y texto en inglés."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name

    doc = fitz.open()
    p1 = doc.new_page(width=500, height=400)
    p1.insert_text((50, 60), "Hello world! This is a confidential document.", fontsize=11)
    p1.insert_text((50, 100), "The company has complete quality control.", fontsize=11)

    p2 = doc.new_page(width=600, height=800)
    p2.insert_text((60, 80), "Executive report and terms and conditions.", fontsize=12)

    doc.save(pdf_path)
    doc.close()

    yield pdf_path

    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass


class TestCleanTranslatorEngine:
    """Valida la generación limpia de PDFs traducidos sin elementos espurios."""

    def test_translate_pdf_document_no_parasitic_headers(self, sample_pdf):
        """Verifica que el PDF traducido NO contiene '[Traducción Offline]' ni cabeceras falsas."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            out_pdf = f.name

        try:
            res_path = translate_pdf_document(
                input_pdf=sample_pdf,
                output_pdf=out_pdf,
                source_lang="en",
                target_lang="es"
            )
            assert os.path.exists(res_path)

            doc = fitz.open(res_path)
            assert len(doc) == 2

            # Validar dimensiones preservadas
            assert doc[0].rect.width == 500
            assert doc[0].rect.height == 400
            assert doc[1].rect.width == 600
            assert doc[1].rect.height == 800

            # Extraer todo el texto del documento traducido
            full_text = ""
            for p in doc:
                full_text += p.get_text() + "\n"
            doc.close()

            # Asegurar erradicación total de cabeceras parasitarias
            assert "Traducción Offline" not in full_text
            assert "Extracto Origen" not in full_text
            assert "Offline]" not in full_text
            assert "EN -> ES" not in full_text

            # Asegurar que hubo traducción léxica
            lower_text = full_text.lower()
            assert "documento" in lower_text or "informe" in lower_text or "calidad" in lower_text
        finally:
            if os.path.exists(out_pdf):
                try:
                    os.remove(out_pdf)
                except OSError:
                    pass

    def test_alias_module_export(self):
        """Valida que core.doc_translator re-exporta translate_pdf_document."""
        assert alias_translate_pdf is translate_pdf_document


class TestTranslatorPanelUI:
    """Valida la inicialización del panel visual TranslatorPanel."""

    def test_translator_panel_components(self, qapp, sample_pdf):
        panel = TranslatorPanel()
        assert hasattr(panel, "drop_zone")
        assert hasattr(panel, "combo_src")
        assert hasattr(panel, "combo_tgt")
        assert hasattr(panel, "btn_translate")
        assert hasattr(panel, "output_name_bar")
        assert hasattr(panel, "progress_panel")
        assert hasattr(panel, "card_result")

        # Inicialmente el botón de traducción está deshabilitado
        assert not panel.btn_translate.isEnabled()

        # Al seleccionar archivo se activa
        panel._on_file_selected(sample_pdf)
        assert panel.btn_translate.isEnabled()
        assert panel._current_file == sample_pdf

        # Intercambio de idiomas
        panel.combo_src.setCurrentIndex(1)  # es
        panel.combo_tgt.setCurrentIndex(1)  # en
        panel._swap_languages()
        panel.close()
