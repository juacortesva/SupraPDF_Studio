"""
Tests de barrido de internacionalización (i18n) en los 6 idiomas oficiales
y validación de flujo de progreso continuo en extracción de imágenes.
"""

import json
import os
import tempfile
import pytest
import pymupdf as fitz
from PySide6.QtWidgets import QApplication

from core.i18n import I18nManager, i18n
from ui.drop_zone import DropZone
from ui.panels.visual_editor_panel import VisualEditorPanel
from ui.panels.editor_panel import EditorPanel
from ui.dialogs.ai_help_dialog import AICapabilitiesDialog, AIHelpDialog
from ui.about_dialog import AboutDialog
from ui.panels.image_extractor_panel import ImageExtractorPanel, _run_extraction
from core.image_extractor import extract_images_from_pdf


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


LANGUAGES = ["es", "en", "fr", "pt", "ru", "zh"]

REQUIRED_SECTIONS = {
    "drop_zone": [
        "drag_single", "drag_files", "support_hint", "drop_to_load",
        "change_hint", "select_file", "pdf_filter"
    ],
    "visual_editor": [
        "btn_export", "pages", "move_up", "move_down", "rotate_page",
        "delete_page", "prev_page", "next_page", "tool_select", "tool_pencil",
        "tool_text", "tool_rect", "tool_circle", "tool_line", "tool_arrow",
        "tool_star", "change_color", "undo", "clear", "signature",
        "header_footer", "copy_text", "zoom_out", "zoom_in", "zoom_fit",
        "mode_select"
    ],
    "ai_capabilities": [
        "dialog_title", "head_title", "head_subtitle",
        "card_rag_title", "card_rag_desc",
        "card_metadata_title", "card_metadata_desc",
        "card_extractor_title", "card_extractor_desc",
        "card_visual_title", "card_visual_desc",
        "card_summary_title", "card_summary_desc",
        "chk_dont_show", "btn_accept"
    ],
    "about": [
        "btn_about", "btn_license", "btn_privacy", "btn_whats_new",
        "btn_github", "btn_website", "version_offline", "author_license",
        "desc_p1", "principles_title", "principle_offline", "principle_native",
        "principle_multilingual", "principle_tools", "footer_credits",
        "license_missing", "privacy_missing"
    ]
}


class TestLocalesSynchronizedSweep:
    """Verifica que todos los archivos de traducción contengan las claves requeridas sin valores nulos."""

    @pytest.mark.parametrize("lang", LANGUAGES)
    def test_locale_file_has_all_keys(self, lang):
        locale_path = os.path.join("locales", f"{lang}.json")
        assert os.path.exists(locale_path), f"Locale file '{locale_path}' does not exist"

        with open(locale_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for section, keys in REQUIRED_SECTIONS.items():
            assert section in data, f"Section '{section}' missing from {locale_path}"
            for k in keys:
                assert k in data[section], f"Key '{section}.{k}' missing from {locale_path}"
                val = data[section][k]
                assert val is not None and str(val).strip() != "", (
                    f"Key '{section}.{k}' in {locale_path} is empty or null"
                )


class TestDynamicComponentsRetranslate:
    """Verifica que los componentes de UI actualicen sus textos dinámicamente con I18nManager."""

    def test_drop_zone_dynamic_retranslation(self, qapp):
        mgr = I18nManager.get_instance()
        mgr.set_language("es")

        dz = DropZone(single_file=False)
        assert dz.main_label.text() == "Arrastra aquí tus archivos"

        # Cambiar a inglés
        mgr.set_language("en")
        assert dz.main_label.text() == "Drag your files here"

        # Cambiar a francés
        mgr.set_language("fr")
        assert dz.main_label.text() == "Glissez vos fichiers ici"

        # Revertir a español
        mgr.set_language("es")
        assert dz.main_label.text() == "Arrastra aquí tus archivos"
        dz.close()

    def test_visual_editor_dynamic_retranslation(self, qapp):
        mgr = I18nManager.get_instance()
        mgr.set_language("es")

        editor = VisualEditorPanel()
        assert editor.btn_save_all.text() == "Guardar / Exportar PDF"
        assert editor.lbl_pages_count.text() == "PÁGINAS"
        assert editor.btn_rotate_page.toolTip() == "Rotar página 90°"

        # Cambiar a inglés
        mgr.set_language("en")
        assert editor.btn_save_all.text() == "Save / Export PDF"
        assert editor.lbl_pages_count.text() == "PAGES"
        assert editor.btn_rotate_page.toolTip() == "Rotate page 90°"

        # Cambiar a portugués
        mgr.set_language("pt")
        assert editor.btn_save_all.text() == "Salvar / Exportar PDF"
        assert editor.btn_rotate_page.toolTip() == "Girar página 90°"

        # Revertir a español
        mgr.set_language("es")
        assert editor.btn_save_all.text() == "Guardar / Exportar PDF"
        editor.close()

    def test_ai_capabilities_dialog_dynamic_retranslation(self, qapp):
        mgr = I18nManager.get_instance()
        mgr.set_language("es")

        dlg = AICapabilitiesDialog()
        assert dlg.windowTitle() == "¿Qué puedo hacer con el Asistente IA?"
        assert dlg.lbl_head_title.text() == "Capacidades del Asistente IA Onyx"
        assert dlg.btn_accept.text() == "¡Entendido!"

        # Verificar que la tarjeta de extracción de recursos existe y no hay traducción obsoleta
        extractor_card = next((c for c in dlg.cards if "Recursos" in c.title_lbl.text() or "Extractor" in c.key_title), None)
        assert extractor_card is not None
        assert "Extracción Nativa de Recursos" in extractor_card.title_lbl.text()
        assert not any("Traducción Estructurada" in c.title_lbl.text() for c in dlg.cards)

        # Cambiar a inglés
        mgr.set_language("en")
        assert dlg.windowTitle() == "What can I do with the AI Assistant?"
        assert dlg.btn_accept.text() == "Got it!"
        assert "Native Resource Extraction" in extractor_card.title_lbl.text()

        # Revertir a español
        mgr.set_language("es")
        assert dlg.windowTitle() == "¿Qué puedo hacer con el Asistente IA?"
        dlg.close()


class TestImageExtractionProgressFlow:
    """Verifica que la extracción de imágenes emita señales fluidas de 0 a 100 sin congelarse."""

    def test_extract_images_progress_flow_with_images(self, tmp_path):
        # Crear un PDF sintético con 2 imágenes incrustadas
        doc = fitz.open()
        p1 = doc.new_page(width=300, height=300)
        p1.insert_text((30, 30), "Página con imagen 1")

        # Crear pixmap e incrustarlo
        pix1 = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 80, 80), 0)
        pix1.clear_with(200)
        p1.insert_image(fitz.Rect(50, 50, 150, 150), pixmap=pix1)

        p2 = doc.new_page(width=300, height=300)
        p2.insert_text((30, 30), "Página con imagen 2")
        pix2 = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 60), 0)
        pix2.clear_with(150)
        p2.insert_image(fitz.Rect(50, 50, 120, 120), pixmap=pix2)

        pdf_path = str(tmp_path / "doc_with_images.pdf")
        doc.save(pdf_path)
        doc.close()

        out_dir = str(tmp_path / "extracted_images")
        progress_values = []
        status_msgs = []

        def on_progress(val, msg=""):
            progress_values.append(val)

        def on_status(msg):
            status_msgs.append(msg)

        extracted = _run_extraction(
            pdf_path=pdf_path,
            out_dir=out_dir,
            compress_zip=True,
            progress_callback=on_progress,
            status_callback=on_status
        )

        assert len(extracted) == 2
        assert len(progress_values) > 0
        assert progress_values[-1] == 100, f"Progress did not finish at 100: {progress_values}"
        assert all(os.path.exists(p) for p in extracted)
        # Verificar ZIP
        zip_path = os.path.join(out_dir, "doc_with_images_imagenes.zip")
        assert os.path.exists(zip_path)

    def test_extract_images_progress_flow_zero_images(self, tmp_path):
        # PDF sin imágenes
        doc = fitz.open()
        p = doc.new_page(width=200, height=200)
        p.insert_text((20, 20), "Solo texto sin imágenes.")
        pdf_path = str(tmp_path / "text_only.pdf")
        doc.save(pdf_path)
        doc.close()

        out_dir = str(tmp_path / "empty_extracted")
        progress_values = []

        def on_progress(val, msg=""):
            progress_values.append(val)

        extracted = _run_extraction(
            pdf_path=pdf_path,
            out_dir=out_dir,
            compress_zip=False,
            progress_callback=on_progress
        )

        assert extracted == []
        assert len(progress_values) > 0
        assert progress_values[-1] == 100
