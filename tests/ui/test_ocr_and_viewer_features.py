import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
import pymupdf as fitz

from ui.panels.viewer_panel import ViewerPanel
from ui.panels.editor_panel import EditorPanel
from ui.panels.convert_panel import ConvertPanel
from core.ocr.ocr_engine import ocr_engine, OCREngine
from core.ocr.ocr_tasks import get_language_options, DEFAULT_LANG
from unittest.mock import patch as mock_patch
from pathlib import Path
from utils.tooltip import show_message, TooltipManager, SupraToolTip
from utils.theme import get_tooltip_colors
from core.settings_manager import settings_manager


@pytest.fixture
def sample_pdf(tmp_path):
    fp = tmp_path / "test_doc.pdf"
    doc = fitz.open()
    page1 = doc.new_page()
    page1.insert_text((72, 100), "SupraPDF Studio Onyx - Primera Pagina de Prueba", fontsize=12)
    page2 = doc.new_page()
    page2.insert_text((72, 100), "Segunda Pagina con TerminoEspecial para Busqueda", fontsize=12)
    doc.save(str(fp))
    doc.close()
    return str(fp)


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_viewer_panel_text_selection_and_no_cyan(qapp, sample_pdf):
    panel = ViewerPanel()
    try:
        panel._load_file(sample_pdf)
        assert panel.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse
        assert hasattr(panel, "_selection_overlay")
        assert panel._selection_overlay is not None

        # Verificar que no hay acentos residuales #06B6D4 en el visor
        tb_style = panel.toolbar_widget.styleSheet()
        side_style = panel.side_panel.styleSheet()
        tabs_style = panel.tabs_side.styleSheet()
        assert "#06B6D4" not in tb_style
        assert "#06b6d4" not in tb_style
        assert "#06B6D4" not in side_style
        assert "#06B6D4" not in tabs_style

        # Botón OCR integrado (reactivo a preferencia beta)
        assert hasattr(panel, "btn_ocr")
        settings_manager.set("enable_beta_features", True, save_now=False)
        panel.update_beta_visibility()
        assert not panel.btn_ocr.isHidden()
        settings_manager.set("enable_beta_features", False, save_now=False)
        panel.update_beta_visibility()
        assert panel.btn_ocr.isHidden()

        # Selección de toda la página
        panel._select_all_page_text()
        text = panel.selected_text()
        assert "SupraPDF Studio Onyx" in text
    finally:
        settings_manager.set("enable_beta_features", False, save_now=False)
        panel.close_document()


def test_viewer_search_crash_resilience(qapp, sample_pdf):
    panel = ViewerPanel()
    try:
        # 1. Búsqueda con documento no inicializado no causa crash
        panel._on_search_text_changed("algo")
        assert panel.lbl_match_count.text() == "0 coincidencias"
        panel._next_match()
        panel._prev_match()

        # 2. Cargar documento y ráfagas de búsqueda rápida
        panel._load_file(sample_pdf)
        for term in ["S", "Su", "Sup", "Supr", "Supra", "TerminoEspecial"]:
            panel._on_search_text_changed(term)
            QTest.qWait(5)

        for _ in range(25):
            QTest.qWait(20)
            if panel.search_model.count() >= 1:
                break

        assert panel.search_model.count() >= 1
        assert "de" in panel.lbl_match_count.text()

        # Navegación hacia adelante y atrás segura
        panel._next_match()
        panel._prev_match()
    finally:
        settings_manager.set("enable_beta_features", False, save_now=False)
        panel.close_document()


def test_editor_copy_page_text(qapp, sample_pdf):
    panel = EditorPanel()
    try:
        assert hasattr(panel, "btn_copy_text")
        # Sin documento cargado
        panel._copy_page_text()

        # Con documento cargado
        panel._load_file([sample_pdf])
        panel._copy_page_text()
        clipboard_text = QGuiApplication.clipboard().text()
        assert "SupraPDF Studio Onyx" in clipboard_text
    finally:
        if panel._thumb_thread and panel._thumb_thread.isRunning():
            panel._thumb_thread.wait(2000)


def test_convert_panel_clean_bidirectional_flows(qapp):
    panel = ConvertPanel()
    assert hasattr(panel, "btn_flow_to_pdf")
    assert hasattr(panel, "btn_flow_from_pdf")
    assert not hasattr(panel, "btn_flow_ocr")
    assert not hasattr(panel, "view_ocr")
    assert panel.stack.count() == 2

    # Conmutar entre los dos flujos
    panel._switch_flow(1)
    assert panel.stack.currentIndex() == 1
    assert panel.btn_flow_from_pdf.isChecked()
    panel._switch_flow(0)
    assert panel.stack.currentIndex() == 0
    assert panel.btn_flow_to_pdf.isChecked()


def test_ocr_tasks_language_options():
    options = get_language_options()
    assert len(options) >= 3
    codes = [code for code, _ in options]
    assert "spa+eng" in codes
    assert "spa" in codes
    assert "eng" in codes
    assert DEFAULT_LANG == "spa+eng"


def test_custom_tooltip_system(qapp):
    bg_dark, txt_dark, bdr_dark = get_tooltip_colors("dark")
    assert bg_dark == "#181E24"
    assert txt_dark == "#F8FAFC"

    bg_light, txt_light, bdr_light = get_tooltip_colors("light")
    assert bg_light == "#FFFFFF"
    assert txt_light == "#0F172A"

    tip = SupraToolTip()
    tip.show_text("Prueba de tooltip Onyx", QPoint(100, 100))
    assert tip.text() == "Prueba de tooltip Onyx"
    tip.hide()


def test_portable_tesseract_path_resolution():
    """Valida que ocr_engine detecte correctamente la ruta portable en bin/tesseract."""
    path = ocr_engine.get_tesseract_path()
    assert path is not None
    assert Path(path).is_file()
    assert path.lower().replace("\\", "/").endswith("bin/tesseract/tesseract.exe")

    # Disponibilidad autónoma sin instalación global
    assert ocr_engine.is_tesseract_available() is True
    assert ocr_engine.is_available() is True

    # Comprobación del prefijo de tessdata y modelos disponibles
    tessdata_env = os.environ.get("TESSDATA_PREFIX")
    assert tessdata_env is not None
    assert Path(tessdata_env).is_dir()
    assert (Path(tessdata_env) / "eng.traineddata").is_file()
    assert (Path(tessdata_env) / "spa.traineddata").is_file()

    langs = ocr_engine.get_available_languages()
    assert "eng" in langs
    assert "spa" in langs


def test_portable_tesseract_independence_from_program_files():
    """Certifica que Tesseract se resuelva positivamente sin instalaciones globales en Program Files."""
    # Simulamos que shutil.which no encuentra tesseract en el PATH del sistema
    with mock_patch("shutil.which", return_value=None):
        engine = OCREngine()
        resolved_path = engine.get_tesseract_path()
        assert resolved_path is not None
        assert "bin" in resolved_path and "tesseract.exe" in resolved_path
        assert engine.is_tesseract_available() is True


def test_viewer_search_cleanup_on_new_file(qapp, sample_pdf, tmp_path):
    """Valida que al realizar una búsqueda en un archivo A y abrir un archivo B, el visor no arroje excepción y la búsqueda quede limpia."""
    file_b = tmp_path / "segundo_documento.pdf"
    doc_b = fitz.open()
    pg = doc_b.new_page()
    pg.insert_text((72, 100), "Contenido completamente distinto del documento B", fontsize=12)
    doc_b.save(str(file_b))
    doc_b.close()

    panel = ViewerPanel()
    try:
        panel.load_document(sample_pdf)
        panel._toggle_search_bar(True)
        panel.search_bar.setText("TerminoEspecial")

        for _ in range(25):
            QTest.qWait(20)
            if panel.search_model.count() >= 1:
                break

        assert panel.search_model.count() >= 1
        assert len(panel.search_results) >= 1
        assert panel.current_search_index >= 0

        # Abrir de inmediato el archivo B mientras la búsqueda está activa
        panel.load_document(str(file_b))
        QTest.qWait(30)

        assert panel.search_bar.text() == ""
        assert panel.search_results == []
        assert panel.current_search_index == -1
        assert panel.search_model.searchString() == ""
        assert panel.lbl_match_count.text() == "0 coincidencias"
        assert panel._current_file == str(file_b.resolve())
    finally:
        settings_manager.set("enable_beta_features", False, save_now=False)
        panel.close_document()
