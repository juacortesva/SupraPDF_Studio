"""
Pruebas unitarias para el motor limpio de traducción de PDFs y TranslatorPanel (v1.1.0 Onyx).
Cubre:
  - translate_pdf_document: traducción offline limpia sin marcas de agua ni cabeceras parasitarias.
  - Preservación de dimensiones de página, dibujos vectoriales y bloques de texto.
  - Traducción específica de 'Hello world, this is a design activity document'.
  - Integración de TranslatorPanel en la UI y API de salida sin AttributeError.
"""

import os
import tempfile
import pytest
import pymupdf as fitz

from core.translation.doc_translator import translate_pdf_document, doc_translator
from core.doc_translator import translate_pdf_document as alias_translate_pdf
from ui.panels.translator_panel import TranslatorPanel
from ui.output_name_widget import SmartOutputNameWidget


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

    def test_translate_design_activity_document_preserves_vectors(self):
        """Valida la traducción de frase clave y preservación de vectores sin pérdida de layout."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f_in:
            in_pdf = f_in.name
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f_out:
            out_pdf = f_out.name

        try:
            doc = fitz.open()
            page = doc.new_page(width=500, height=400)
            # Dibujar un marco vectorial
            page.draw_rect(fitz.Rect(20, 20, 480, 380), color=(0.2, 0.4, 0.8), width=2)
            # Insertar texto
            page.insert_textbox(
                fitz.Rect(40, 40, 460, 90),
                "Hello world, this is a design activity document",
                fontsize=12,
                fontname="helv"
            )
            doc.save(in_pdf)
            doc.close()

            translate_pdf_document(in_pdf, out_pdf, source_lang="en", target_lang="es")

            res_doc = fitz.open(out_pdf)
            txt = res_doc[0].get_text().lower()
            drawings = res_doc[0].get_drawings()
            res_doc.close()

            # Validar que los vectores se preservaron intactos
            assert len(drawings) >= 1
            # Validar que las frases clave fueron traducidas al español
            assert "hola mundo" in txt
            assert "documento" in txt
            assert "actividad" in txt or "diseño" in txt
        finally:
            for p in (in_pdf, out_pdf):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass

    def test_alias_module_export(self):
        """Valida que core.doc_translator re-exporta translate_pdf_document."""
        assert alias_translate_pdf is translate_pdf_document


class TestTranslatorPanelUI:
    """Valida la inicialización del panel visual TranslatorPanel y la API de nombres de salida."""

    def test_smart_output_name_widget_api_compatibility(self, qapp):
        """Valida que SmartOutputNameWidget expone tanto get_filename como get_file_name."""
        w = SmartOutputNameWidget()
        w.set_suggested_name("TestDocument", ".pdf")
        assert w.get_filename() == "TestDocument.pdf"
        assert w.get_file_name() == "TestDocument.pdf"
        w.close()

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

        # Verificar que resolve_output_path y get_file_name no provocan AttributeError
        out_path = panel.output_name_bar.resolve_output_path(sample_pdf, category="pdf")
        assert out_path.endswith(".pdf")
        assert panel.output_name_bar.get_file_name().endswith(".pdf")

        panel.close()

    def test_translator_panel_update_progress_no_attribute_error(self, qapp, sample_pdf):
        """Valida que TranslatorPanel.update_progress y ProgressPanel.update_progress responden sin lanzar AttributeError."""
        panel = TranslatorPanel()
        try:
            panel._on_file_selected(sample_pdf)
            panel.progress_panel.start("Iniciando traducción...", input_path=sample_pdf, tool_id="translator")
            panel.update_progress(25, "Traduciendo página 1 de 2...")
            assert panel.progress_panel.progress_bar.value() == 25
            assert "Traduciendo página 1" in panel.progress_panel.status_label.text()

            panel._on_progress(75, "Casi listo...")
            assert panel.progress_panel.progress_bar.value() == 75
            assert "Casi listo" in panel.progress_panel.status_label.text()
        finally:
            panel.close()
