"""
Pruebas de interfaz gráfica para ImageExtractorPanel (`ui/panels/image_extractor_panel.py`).
"""

import os
import pymupdf as fitz
from PySide6.QtWidgets import QApplication

from core.i18n import i18n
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
            assert hasattr(panel, "btn_open_folder")
            assert hasattr(panel, "btn_open_zip")

            # Estado inicial
            assert not panel.drop_zone.isHidden()
            assert panel.file_card.isHidden()
            assert panel.btn_extract.isEnabled() is False
            assert panel.card_result.isHidden()
            assert panel.btn_open_zip.isHidden()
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

    def test_single_results_card_and_no_duplicate_buttons(self, qapp, tmp_path):
        sample_pdf = tmp_path / "Catalogo.pdf"
        doc = fitz.open()
        p = doc.new_page(width=300, height=200)
        doc.save(str(sample_pdf))
        doc.close()

        out_dir = tmp_path / "out"
        out_dir.mkdir()
        dummy_img1 = out_dir / "Catalogo_p1_0.png"
        dummy_img1.write_bytes(b"PNGDATA")

        panel = ImageExtractorPanel()
        try:
            panel._current_file = str(sample_pdf)
            panel._output_dir = str(out_dir)

            # Caso 1: Imágenes extraídas sin ZIP
            panel.chk_zip.setChecked(False)
            panel._on_worker_finished([str(dummy_img1)])

            assert not panel.card_result.isHidden()
            assert not panel.btn_open_folder.isHidden()
            assert panel.btn_open_zip.isHidden()
            assert "1" in panel.lbl_result_msg.text()
            # Asegurar que progress_panel no muestre botones duplicados
            assert panel.progress_panel.actions_widget.isHidden()

            # Caso 2: Con ZIP creado
            dummy_zip = out_dir / "Catalogo_imagenes.zip"
            dummy_zip.write_bytes(b"ZIPDATA")
            panel.chk_zip.setChecked(True)
            panel._on_worker_finished([str(dummy_img1)])

            assert not panel.card_result.isHidden()
            assert not panel.btn_open_folder.isHidden()
            assert not panel.btn_open_zip.isHidden()
            assert panel._zip_path == str(dummy_zip)
            assert panel.progress_panel.actions_widget.isHidden()

            # Caso 3: Cero imágenes
            panel._on_worker_finished([])
            assert not panel.card_result.isHidden()
            assert panel.btn_open_zip.isHidden()
            assert panel.progress_panel.actions_widget.isHidden()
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
        assert MainWindow.TOOL_INDEX_MAP["image_extractor"] == 11
