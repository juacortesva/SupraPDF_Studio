"""
Pruebas de interfaz gráfica para ImageExtractorPanel (`ui/panels/image_extractor_panel.py`).
"""

import os
import pymupdf as fitz
from PySide6.QtWidgets import QApplication

from ui.panels.image_extractor_panel import ImageExtractorPanel
from ui.main_window import MainWindow
from ui.sidebar import Sidebar


class TestImageExtractorPanelUI:
    """Validación de inicialización y respuesta a interacciones de ImageExtractorPanel."""

    def test_panel_initialization_and_controls(self, qapp):
        panel = ImageExtractorPanel()
        try:
            assert hasattr(panel, "drop_zone")
            assert hasattr(panel, "file_card")
            assert hasattr(panel, "txt_output_dir")
            assert hasattr(panel, "btn_browse_dir")
            assert hasattr(panel, "chk_zip")
            assert hasattr(panel, "btn_extract")
            assert hasattr(panel, "progress_panel")
            assert hasattr(panel, "card_result")

            # Estado inicial
            assert not panel.drop_zone.isHidden()
            assert panel.file_card.isHidden()
            assert panel.btn_extract.isEnabled() is False
            assert panel.card_result.isHidden()
        finally:
            panel.close()

    def test_panel_load_file_and_change_dir(self, qapp, tmp_path):
        sample_pdf = tmp_path / "Catalogo.pdf"
        doc = fitz.open()
        p = doc.new_page(width=300, height=200)
        p.insert_text((50, 50), "Catalogo 2026")
        doc.save(str(sample_pdf))
        doc.close()

        panel = ImageExtractorPanel()
        try:
            panel._load_file([str(sample_pdf)])

            assert panel._current_file == str(sample_pdf)
            assert panel.drop_zone.isHidden()
            assert not panel.file_card.isHidden()
            assert panel.btn_extract.isEnabled() is True
            assert "Catalogo.pdf" in panel.lbl_file_info.text()

            # Cambiar directorio de salida
            custom_dir = str(tmp_path / "custom_output")
            panel.txt_output_dir.setText(custom_dir)
            assert panel.txt_output_dir.text() == custom_dir
        finally:
            panel.close()

    def test_sidebar_and_main_window_registration(self, qapp):
        sidebar = Sidebar()
        try:
            tool_keys = [t[1] for t in sidebar.TOOLS]
            assert "sidebar.image_extractor" in tool_keys
        finally:
            sidebar.close()

        assert "image_extractor" in MainWindow.TOOL_INDEX_MAP
        assert MainWindow.TOOL_INDEX_MAP["image_extractor"] == 10
