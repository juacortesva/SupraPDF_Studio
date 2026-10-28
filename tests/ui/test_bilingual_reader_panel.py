"""
Pruebas automatizadas de interfaz para `BilingualReaderPanel` (`ui/panels/bilingual_reader_panel.py`).

Valida:
  - Instanciación limpia de `BilingualReaderPanel` y su registro en `Sidebar` y `MainWindow`.
  - Carga de archivo PDF y activación de la tarjeta de archivo activo (`file_card`).
  - Selectores de idioma origen y destino (`es`, `en`, `fr`, `de`, `it`, `pt`).
  - Visor central `QTextBrowser` (`text_browser` / `markdown_viewer`) y botones de exportación
    (`[ Copiar Texto ]`, `[ Guardar .md ]`, `[ Guardar .txt ]`, `[ Exportar .docx ]`, `[ Generar PDF Maquetado ]`)
    sin errores de atributos en Qt.
"""

import os
import pytest
from PySide6.QtWidgets import QApplication, QTextBrowser, QPushButton
import pymupdf as fitz

from ui.panels.bilingual_reader_panel import BilingualReaderPanel
from ui.sidebar import Sidebar
from ui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def sample_pdf(tmp_path):
    pdf_path = tmp_path / "reader_ui_test.pdf"
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 100), "Hello world! This is a confidential document.", fontsize=12)
    doc.save(str(pdf_path))
    doc.close()
    return str(pdf_path)


class TestBilingualReaderPanelUI:
    """Valida la interfaz gráfica y las acciones de exportación de BilingualReaderPanel."""

    def test_sidebar_and_mainwindow_mapping(self, qapp):
        sidebar = Sidebar()
        try:
            keys = [t[1] for t in sidebar.TOOLS]
            names = [t[2] for t in sidebar.TOOLS]
            assert "sidebar.bilingual_reader" in keys
            assert "Lector Bilingüe" in names
        finally:
            sidebar.close()

        assert "bilingual_reader" in MainWindow.TOOL_INDEX_MAP
        assert "translator" in MainWindow.TOOL_INDEX_MAP
        assert MainWindow.TOOL_INDEX_MAP["bilingual_reader"] == MainWindow.TOOL_INDEX_MAP["translator"]

    def test_panel_instantiation_and_export_buttons(self, qapp, sample_pdf, tmp_path):
        panel = BilingualReaderPanel()
        try:
            # 1. Verificar selectores de idiomas obligatorios (es, en, fr, de, it, pt)
            src_codes = [panel.combo_src.itemData(i) for i in range(panel.combo_src.count())]
            tgt_codes = [panel.combo_tgt.itemData(i) for i in range(panel.combo_tgt.count())]
            for required_lang in ("es", "en", "fr", "de", "it", "pt"):
                assert required_lang in src_codes
                assert required_lang in tgt_codes

            # 2. Verificar visor central QTextBrowser
            assert hasattr(panel, "text_browser")
            assert isinstance(panel.text_browser, QTextBrowser)

            # 3. Verificar barra de acciones de exportación inferior
            for btn_attr in (
                "btn_copy_text",
                "btn_save_md",
                "btn_save_txt",
                "btn_export_docx",
                "btn_export_pdf",
            ):
                assert hasattr(panel, btn_attr), f"Falta el botón '{btn_attr}' en BilingualReaderPanel"
                btn = getattr(panel, btn_attr)
                assert isinstance(btn, QPushButton)

            # 4. Cargar un archivo PDF y validar tarjeta de archivo activo
            assert not panel.btn_translate.isEnabled()
            panel._load_file(sample_pdf)
            assert panel.btn_translate.isEnabled()
            assert panel._current_file == sample_pdf
            assert not panel.file_card.isHidden()
            assert panel.drop_zone.isHidden()

            # 5. Probar exportación directa desde el panel a .md, .txt, .docx y .pdf
            md_out = str(tmp_path / "panel_out.md")
            txt_out = str(tmp_path / "panel_out.txt")
            docx_out = str(tmp_path / "panel_out.docx")
            pdf_out = str(tmp_path / "panel_out.pdf")

            assert panel.export_markdown(md_out) == md_out
            assert os.path.exists(md_out)

            assert panel.export_txt(txt_out) == txt_out
            assert os.path.exists(txt_out)

            assert panel.export_docx(docx_out) == docx_out
            assert os.path.exists(docx_out)

            assert panel.export_layout_pdf(pdf_out) == pdf_out
            assert os.path.exists(pdf_out)

            copied = panel.copy_text_to_clipboard()
            assert "## Página 1" in copied
        finally:
            panel.close()
