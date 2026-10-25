"""
Pruebas unitarias para el panel visual de metadatos (ui/panels/metadata_panel.py).
Certifica la carga interactiva de documentos, el poblado de badges y tabla forense,
y la ejecución de las acciones de actualización y sanitización destructiva.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from PySide6.QtWidgets import QMessageBox, QFileDialog
from ui.panels.metadata_panel import MetadataPanel
from core.metadata.metadata_inspector import inspect_metadata


@pytest.fixture
def temp_ui_dir():
    with tempfile.TemporaryDirectory(prefix="test_ui_meta_") as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_pdf_path(temp_ui_dir):
    """Crea un archivo PDF con metadatos conocidos para alimentar MetadataPanel."""
    pdf_path = os.path.join(temp_ui_dir, "test_forense.pdf")
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text(fitz.Point(72, 100), "Documento de prueba para MetadataPanel.", fontsize=12)
    doc.set_metadata({
        "title": "Documento Forense Onyx",
        "author": "Especialista QA",
        "subject": "Auditoría de Seguridad",
        "keywords": "onyx, forensic, 1.1.0"
    })
    doc.save(pdf_path)
    doc.close()
    return pdf_path


class TestMetadataPanel:
    """Verificación de la interfaz y operaciones de MetadataPanel."""

    def test_metadata_panel_initial_state(self, qapp):
        panel = MetadataPanel()
        assert panel._current_file is None
        assert panel._current_metadata is None
        assert panel.drop_zone.isHidden() is False
        assert panel.details_widget.isHidden() is True

    def test_metadata_panel_load_file_populates_table_and_badges(self, qapp, sample_pdf_path):
        panel = MetadataPanel()
        panel._load_file([sample_pdf_path])

        assert panel._current_file == sample_pdf_path
        assert panel.drop_zone.isHidden() is True
        assert panel.details_widget.isHidden() is False

        # Verificar Badges
        assert "1 Páginas" in panel.badge_pages.lbl.text()
        assert "Sin Cifrar" in panel.badge_encryption.lbl.text()
        assert "PDF" in panel.badge_version.lbl.text()

        # Verificar Tabla
        row_count = panel.table.rowCount()
        assert row_count > 0

        # Buscar filas de Título y Autor
        found_title = False
        found_author = False

        for r in range(row_count):
            prop = panel.table.item(r, 1).text()
            val = panel.table.item(r, 2).text()
            if "Título" in prop and "Documento Forense Onyx" in val:
                found_title = True
            if "Autor" in prop and "Especialista QA" in val:
                found_author = True

        assert found_title is True
        assert found_author is True

    def test_metadata_panel_filter(self, qapp, sample_pdf_path):
        panel = MetadataPanel()
        panel._load_file([sample_pdf_path])

        # Filtrar por "Autor"
        panel.txt_filter.setText("Autor")
        visible_rows = [r for r in range(panel.table.rowCount()) if not panel.table.isRowHidden(r)]
        assert len(visible_rows) >= 1

        # Filtrar por término inexistente
        panel.txt_filter.setText("TerminoInexistenteXYZ")
        visible_none = [r for r in range(panel.table.rowCount()) if not panel.table.isRowHidden(r)]
        assert len(visible_none) == 0

        # Limpiar filtro
        panel.txt_filter.setText("")
        visible_all = [r for r in range(panel.table.rowCount()) if not panel.table.isRowHidden(r)]
        assert len(visible_all) == panel.table.rowCount()

    def test_metadata_panel_save_and_sanitize_actions(self, qapp, temp_ui_dir, sample_pdf_path, monkeypatch):
        panel = MetadataPanel()
        panel._load_file([sample_pdf_path])

        saved_out = os.path.join(temp_ui_dir, "saved_metadata.pdf")
        sanitized_out = os.path.join(temp_ui_dir, "sanitized_metadata.pdf")

        # Mock de diálogos de usuario para pruebas no interactivas
        monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
        monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)

        signals_emitted = []
        panel.action_completed.connect(lambda tool, path: signals_emitted.append((tool, path)))

        # 1. Probar Guardar Metadatos
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (saved_out, "PDF"))
        panel._on_save_metadata_clicked()

        assert os.path.exists(saved_out)
        assert len(signals_emitted) == 1
        assert signals_emitted[0] == ("metadata_update", saved_out)

        # 2. Probar Sanitización Forense
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (sanitized_out, "PDF"))
        panel._on_sanitize_clicked()

        assert os.path.exists(sanitized_out)
        assert len(signals_emitted) == 2
        assert signals_emitted[1] == ("metadata_sanitize", sanitized_out)

        # Confirmar que el archivo sanitizado realmente no tenga metadatos
        clean_meta = inspect_metadata(sanitized_out)
        assert "Title" not in clean_meta["info"] or clean_meta["info"]["Title"] == ""

    def test_metadata_panel_change_file(self, qapp, sample_pdf_path):
        panel = MetadataPanel()
        panel._load_file([sample_pdf_path])
        assert panel.details_widget.isHidden() is False

        panel._on_change_file_clicked()
        assert panel._current_file is None
        assert panel.details_widget.isHidden() is True
        assert panel.drop_zone.isHidden() is False
