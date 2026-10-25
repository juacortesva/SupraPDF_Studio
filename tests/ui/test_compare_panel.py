"""
Pruebas unitarias para el Panel de Comparación de Documentos (ui/panels/compare_panel.py).
Certifica el cumplimiento de DEC-005 (Alternativa B / Requisito F17):
- Carga dual de documentos PDF (Documento A vs Documento B).
- Habilitación reactiva del botón de comparación.
- Ejecución determinista de la comparación y poblado de badges métricos.
- Tabla de desglose página por página con métricas textuales y visuales.
- Exportación del informe diferencial y puentes de navegación con LazyPanelFactory.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from ui.panels.compare_panel import ComparePanel
from ui.lazy_panel_factory import LazyPanelFactory


@pytest.fixture
def temp_compare_dir():
    with tempfile.TemporaryDirectory(prefix="test_ui_comp_", ignore_cleanup_errors=True) as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_compare_pdfs(temp_compare_dir):
    """Crea dos documentos PDF sintéticos con discrepancias controladas."""
    pdf_a = os.path.join(temp_compare_dir, "doc_original.pdf")
    pdf_b = os.path.join(temp_compare_dir, "doc_modificado.pdf")

    # Documento A (Original - 2 páginas)
    doc_a = fitz.open()
    p1_a = doc_a.new_page(width=612, height=792)
    p1_a.insert_text(fitz.Point(72, 100), "Texto base original en pagina uno.", fontsize=12)

    p2_a = doc_a.new_page(width=612, height=792)
    p2_a.insert_text(fitz.Point(72, 100), "Seccion sin cambios en pagina dos.", fontsize=12)
    doc_a.save(pdf_a)
    doc_a.close()

    # Documento B (Modificado - 2 páginas, página 1 alterada)
    doc_b = fitz.open()
    p1_b = doc_b.new_page(width=612, height=792)
    p1_b.insert_text(fitz.Point(72, 100), "Texto completamente modificado y alterado en pagina uno.", fontsize=12)

    p2_b = doc_b.new_page(width=612, height=792)
    p2_b.insert_text(fitz.Point(72, 100), "Seccion sin cambios en pagina dos.", fontsize=12)
    doc_b.save(pdf_b)
    doc_b.close()

    return pdf_a, pdf_b


class TestComparePanel:
    """Verificación de la interfaz y operaciones de ComparePanel."""

    def test_compare_panel_initial_state(self, qapp):
        panel = ComparePanel()
        assert panel._file_a is None
        assert panel._file_b is None
        assert panel.drop_zone_a.isHidden() is False
        assert panel.drop_zone_b.isHidden() is False
        assert panel.info_frame_a.isHidden() is True
        assert panel.info_frame_b.isHidden() is True
        assert panel.btn_compare.isEnabled() is False
        assert panel.results_container.isHidden() is True

    def test_compare_panel_load_files_enables_button(self, qapp, sample_compare_pdfs):
        pdf_a, pdf_b = sample_compare_pdfs
        panel = ComparePanel()

        # Cargar Documento A
        panel._load_doc_a([pdf_a])
        assert panel._file_a == os.path.abspath(pdf_a)
        assert panel.drop_zone_a.isHidden() is True
        assert panel.info_frame_a.isHidden() is False
        assert "doc_original.pdf" in panel.lbl_name_a.text()
        assert panel.btn_compare.isEnabled() is False

        # Cargar Documento B
        panel._load_doc_b([pdf_b])
        assert panel._file_b == os.path.abspath(pdf_b)
        assert panel.drop_zone_b.isHidden() is True
        assert panel.info_frame_b.isHidden() is False
        assert "doc_modificado.pdf" in panel.lbl_name_b.text()
        assert panel.btn_compare.isEnabled() is True

    def test_compare_panel_execution_and_rendering(self, qapp, sample_compare_pdfs):
        pdf_a, pdf_b = sample_compare_pdfs
        panel = ComparePanel()
        panel._load_doc_a([pdf_a])
        panel._load_doc_b([pdf_b])

        completed_events = []
        panel.comparison_completed.connect(lambda d: completed_events.append(d))

        # Ejecución síncrona para certificación de interfaz
        panel.compare_documents(sync=True)

        assert len(completed_events) == 1
        assert panel.results_container.isHidden() is False
        assert panel._current_results is not None

        # 1. Badges métricos
        assert "Coincide" in panel.card_structural.lbl_value.text()
        assert "%" in panel.card_text_sim.lbl_value.text()
        assert "%" in panel.card_vis_diff.lbl_value.text()

        # 2. Filas de tabla
        assert panel.table_diff.rowCount() == 2

        # Fila 1: debe detectar cambios
        item_txt_p1 = panel.table_diff.item(0, 2)
        assert item_txt_p1.text() == "Sí"

        # Fila 2: sin cambios textuales
        item_txt_p2 = panel.table_diff.item(1, 2)
        assert item_txt_p2.text() == "No"

    def test_compare_panel_reset(self, qapp, sample_compare_pdfs):
        pdf_a, pdf_b = sample_compare_pdfs
        panel = ComparePanel()
        panel._load_doc_a([pdf_a])
        panel._load_doc_b([pdf_b])
        panel.compare_documents(sync=True)

        assert panel.results_container.isHidden() is False

        panel._reset_panel()
        assert panel._file_a is None
        assert panel._file_b is None
        assert panel.drop_zone_a.isHidden() is False
        assert panel.drop_zone_b.isHidden() is False
        assert panel.results_container.isHidden() is True
        assert panel.btn_compare.isEnabled() is False
        assert panel.table_diff.rowCount() == 0

    def test_compare_panel_action_bridge_to_viewer(self, qapp, sample_compare_pdfs):
        pdf_a, pdf_b = sample_compare_pdfs
        panel = ComparePanel()
        panel._load_doc_a([pdf_a])
        panel._load_doc_b([pdf_b])
        panel.compare_documents(sync=True)

        bridges = []
        panel.action_requested.connect(lambda tool, path: bridges.append((tool, path)))

        panel._open_diff_in_viewer()
        assert len(bridges) == 1
        assert bridges[0][0] == "viewer"
        assert "diff_" in bridges[0][1]

    def test_lazy_factory_compare_integration(self, qapp):
        factory = LazyPanelFactory()
        factory.register_panel("compare", ComparePanel, index=12, aliases=["comparar", "comparator"])

        assert factory.is_instantiated("compare") is False
        assert factory.is_instantiated(12) is False

        c1 = factory.get_or_create("compare")
        assert factory.is_instantiated("compare") is True
        assert isinstance(c1, ComparePanel)

        c2 = factory.get_or_create(12)
        c3 = factory.get_or_create("comparar")

        assert c1 is c2
        assert c2 is c3
