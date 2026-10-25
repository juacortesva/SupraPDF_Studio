"""
Pruebas unitarias para el Visor PDF Nativo C++ (ui/panels/viewer_panel.py).
Certifica el cumplimiento de DEC-004 (Alternativa A: QPdfView / PySide6.QtPdf) y Requisito F21:
- Carga de documentos de alto rendimiento en QPdfDocument.
- Modos de zoom (FitToWidth, FitInView, 1:1, In/Out).
- Búsqueda interactiva de texto vía QPdfSearchModel.
- Integración desacoplada con LazyPanelFactory y puentes de acción.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtTest import QTest
from ui.panels.viewer_panel import ViewerPanel
from ui.lazy_panel_factory import LazyPanelFactory


@pytest.fixture
def temp_viewer_dir():
    with tempfile.TemporaryDirectory(prefix="test_viewer_", ignore_cleanup_errors=True) as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_viewer_pdf(temp_viewer_dir):
    """Genera un archivo PDF sintético multipágina para pruebas del visor."""
    pdf_path = os.path.join(temp_viewer_dir, "documento_visor.pdf")
    doc = fitz.open()

    # Página 1
    p1 = doc.new_page(width=612, height=792)
    p1.insert_text(fitz.Point(72, 100), "SupraPDF Studio Visor Nativo 1.1.0 Onyx. Rendimiento C++.", fontsize=14)

    # Página 2
    p2 = doc.new_page(width=612, height=792)
    p2.insert_text(fitz.Point(72, 100), "Seccion de terminos tecnicos. PalabraClaveBusqueda.", fontsize=12)

    # Página 3
    p3 = doc.new_page(width=612, height=792)
    p3.insert_text(fitz.Point(72, 100), "Página de conclusiones y auditoría.", fontsize=12)

    # Insertar marcadores / esquema
    doc.set_toc([
        [1, "Introducción", 1],
        [1, "Términos", 2],
        [1, "Conclusiones", 3]
    ])

    doc.save(pdf_path)
    doc.close()
    return pdf_path


class TestViewerPanel:
    """Verificación funcional del panel de visualización documental nativo."""

    def test_viewer_panel_initial_state(self, qapp):
        panel = ViewerPanel()
        try:
            assert panel._current_file is None
            assert panel.drop_container.isHidden() is False
            assert panel.viewer_container.isHidden() is True
            assert panel.pdf_document.status() == QPdfDocument.Status.Null
            assert panel.pdf_document.pageCount() == 0
        finally:
            panel.close_document()

    def test_viewer_load_pdf(self, qapp, sample_viewer_pdf):
        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)

            assert panel._current_file == os.path.abspath(sample_viewer_pdf)
            assert panel.drop_container.isHidden() is True
            assert panel.viewer_container.isHidden() is False

            assert panel.pdf_document.status() == QPdfDocument.Status.Ready
            assert panel.pdf_document.pageCount() == 3
            assert panel.spin_page.maximum() == 3
            assert panel.lbl_total_pages.text() == "/ 3"
            assert panel.list_thumbnails.count() == 3
        finally:
            panel.close_document()

    def test_viewer_zoom_modes(self, qapp, sample_viewer_pdf):
        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)

            # Ajuste al Ancho
            panel._zoom_fit_width()
            assert panel.pdf_view.zoomMode() == QPdfView.ZoomMode.FitToWidth

            # Ajuste a Página Completa
            panel._zoom_fit_page()
            assert panel.pdf_view.zoomMode() == QPdfView.ZoomMode.FitInView

            # Restablecer 1:1
            panel._zoom_reset()
            assert panel.pdf_view.zoomMode() == QPdfView.ZoomMode.Custom
            assert panel.pdf_view.zoomFactor() == 1.0

            # Zoom In & Out
            panel._zoom_in()
            assert panel.pdf_view.zoomFactor() > 1.0

            panel._zoom_out()
            assert panel.pdf_view.zoomFactor() <= 1.0
        finally:
            panel.close_document()

    def test_viewer_search_model(self, qapp, sample_viewer_pdf):
        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)

            # Búsqueda de término existente en la página 2
            panel._on_search_text_changed("PalabraClaveBusqueda")
            for _ in range(20):
                QTest.qWait(30)
                if panel.search_model.count() >= 1:
                    break

            assert panel.search_model.count() >= 1
            assert "de" in panel.lbl_match_count.text()

            # Navegación entre coincidencias
            panel._next_match()
            panel._prev_match()

            # Búsqueda de término inexistente
            panel._on_search_text_changed("CadenaInexistenteEnDocumento999")
            for _ in range(20):
                QTest.qWait(30)
                if panel.search_model.count() == 0:
                    break

            assert panel.search_model.count() == 0
            assert "Sin coincidencias" in panel.lbl_match_count.text()
        finally:
            panel.close_document()

    def test_lazy_factory_viewer_integration(self, qapp):
        factory = LazyPanelFactory()
        factory.register_panel("viewer", ViewerPanel, index=1, aliases=["visor", "reader"])

        assert factory.is_instantiated("viewer") is False
        assert factory.is_instantiated(1) is False

        v1 = factory.get_or_create("viewer")
        assert factory.is_instantiated("viewer") is True
        assert isinstance(v1, ViewerPanel)

        v2 = factory.get_or_create(1)
        v3 = factory.get_or_create("visor")

        assert v1 is v2
        assert v2 is v3
        v1.close_document()

    def test_viewer_action_bridges(self, qapp, sample_viewer_pdf):
        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)

            emitted_bridges = []
            panel.action_requested.connect(lambda tool, path: emitted_bridges.append((tool, path)))

            panel._bridge_to_editor()
            panel._bridge_to_metadata()

            assert len(emitted_bridges) == 2
            assert emitted_bridges[0] == ("editor", os.path.abspath(sample_viewer_pdf))
            assert emitted_bridges[1] == ("metadata", os.path.abspath(sample_viewer_pdf))
        finally:
            panel.close_document()
