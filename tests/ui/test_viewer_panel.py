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

from PySide6.QtCore import QPointF, QSize
from PySide6.QtGui import QColor
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox
from ui.main_window import MainWindow
from ui.panels.viewer_panel import ViewerPanel, THUMBNAIL_BATCH_SIZE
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

    def test_viewer_rotate_four_consecutive_steps_preserves_state_and_cleans_temps(
        self, qapp, sample_viewer_pdf, monkeypatch
    ):
        """Valida ciclo 90° -> 180° -> 270° -> 0° sin Permission denied, conservando página, zoom y ruta original."""
        warnings = []
        monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))

        panel = ViewerPanel()
        try:
            original_abs = os.path.abspath(sample_viewer_pdf)
            panel._load_file(sample_viewer_pdf)
            panel.navigator.jump(1, QPointF())
            panel._zoom_reset()
            panel.pdf_view.setZoomFactor(1.5)
            panel.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)

            assert panel.navigator.currentPage() == 1
            assert panel.list_thumbnails.currentRow() == 1

            seen_temps = []

            # Rotaciones 1, 2 y 3: 90°, 180°, 270°
            for expected_angle in (90, 180, 270):
                prev_temp = panel._rotated_temp_file
                panel._rotate_view()

                assert not warnings, f"Se produjo advertencia inesperada al rotar a {expected_angle}°: {warnings}"
                assert panel._rotation_angle == expected_angle
                assert panel._current_file == original_abs
                assert panel.pdf_document.status() == QPdfDocument.Status.Ready
                assert panel._rotated_temp_file is not None
                assert os.path.exists(panel._rotated_temp_file)

                if prev_temp is not None:
                    assert panel._rotated_temp_file != prev_temp
                    assert not os.path.exists(prev_temp)

                seen_temps.append(panel._rotated_temp_file)

                # Verificar ángulo real en el PDF cargado
                with fitz.open(panel._rotated_temp_file) as rotated_doc:
                    assert [p.rotation for p in rotated_doc] == [expected_angle] * 3

                # Verificar orientación real en QPdfDocument (página original 612x792)
                ps = panel.pdf_document.pagePointSize(1)
                if expected_angle in (90, 270):
                    assert ps.width() > ps.height()
                else:
                    assert ps.height() > ps.width()

                # Preservar página, miniatura, zoom y modo de vista
                assert panel.navigator.currentPage() == 1
                assert panel.spin_page.value() == 2
                assert panel.list_thumbnails.currentRow() == 1
                assert panel.pdf_view.zoomMode() == QPdfView.ZoomMode.Custom
                assert panel.pdf_view.zoomFactor() == pytest.approx(1.5)
                assert panel.pdf_view.pageMode() == QPdfView.PageMode.SinglePage

            assert len(set(seen_temps)) == 3

            # Rotación 4: 270° -> 0° (recarga original y borra temporal de 270°)
            temp_270 = panel._rotated_temp_file
            panel._rotate_view()

            assert not warnings
            assert panel._rotation_angle == 0
            assert panel._current_file == original_abs
            assert panel._rotated_temp_file is None
            assert not os.path.exists(temp_270)
            assert panel.pdf_document.status() == QPdfDocument.Status.Ready
            ps_0 = panel.pdf_document.pagePointSize(1)
            assert ps_0.height() > ps_0.width()
            assert panel.navigator.currentPage() == 1
            assert panel.spin_page.value() == 2
            assert panel.list_thumbnails.currentRow() == 1
        finally:
            panel.close_document()

    def test_viewer_load_second_pdf_deletes_previous_rotated_temp(
        self, qapp, sample_viewer_pdf, temp_viewer_dir
    ):
        """Abrir un segundo PDF tras rotar el primero debe eliminar el temporal supra_viewer_rot_*.pdf anterior."""
        second_pdf = os.path.join(temp_viewer_dir, "segundo_visor.pdf")
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        page.insert_text(fitz.Point(72, 100), "Segundo documento PDF", fontsize=12)
        doc.save(second_pdf)
        doc.close()

        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)
            panel._rotate_view()
            first_temp = panel._rotated_temp_file
            assert first_temp is not None and os.path.exists(first_temp)

            panel._load_file(second_pdf)
            assert panel._current_file == os.path.abspath(second_pdf)
            assert panel._rotation_angle == 0
            assert panel._rotated_temp_file is None
            assert not os.path.exists(first_temp)
        finally:
            panel.close_document()

    def test_viewer_rotate_save_failure_is_transactional(
        self, qapp, sample_viewer_pdf, monkeypatch
    ):
        """Un fallo en doc.save() no altera _rotation_angle, borra el temporal fallido y conserva el previo."""
        warnings = []
        monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))

        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)
            panel._rotate_view()
            prev_temp = panel._rotated_temp_file
            assert panel._rotation_angle == 90
            assert prev_temp is not None and os.path.exists(prev_temp)

            created_temps = []
            real_mkstemp = tempfile.mkstemp

            def spy_mkstemp(*args, **kwargs):
                fd, path = real_mkstemp(*args, **kwargs)
                created_temps.append(path)
                return fd, path

            def failing_save(self, *args, **kwargs):
                raise PermissionError("simulated save error")

            monkeypatch.setattr(tempfile, "mkstemp", spy_mkstemp)
            monkeypatch.setattr(fitz.Document, "save", failing_save)

            panel._rotate_view()

            assert len(warnings) == 1
            assert len(created_temps) == 1
            assert not os.path.exists(created_temps[0])
            assert panel._rotation_angle == 90
            assert panel._rotated_temp_file == prev_temp
            assert os.path.exists(prev_temp)
            assert panel.pdf_document.status() == QPdfDocument.Status.Ready
        finally:
            panel.close_document()

    def test_viewer_open_another_button_triggers_dialog_once(self, qapp, monkeypatch):
        """btn_open_another.clicked debe abrir el diálogo de archivo una única vez por clic."""
        calls = []

        def fake_get_open_file_name(*args, **kwargs):
            calls.append((args, kwargs))
            return "", ""

        monkeypatch.setattr(QFileDialog, "getOpenFileName", fake_get_open_file_name)

        panel = ViewerPanel()
        try:
            panel.btn_open_another.click()
            assert len(calls) == 1
        finally:
            panel.close_document()

    def test_viewer_close_document_and_main_window_close_cleanup_rotated_temp(
        self, qapp, sample_viewer_pdf, monkeypatch
    ):
        """close_document() y MainWindow.closeEvent() deben liberar handles y borrar supra_viewer_rot_*.pdf."""
        monkeypatch.setattr(MainWindow, "_record_recent_tool", lambda *args, **kwargs: None)
        # 1. Cierre directo con close_document()
        panel = ViewerPanel()
        panel._load_file(sample_viewer_pdf)
        panel._rotate_view()
        direct_temp = panel._rotated_temp_file
        assert direct_temp is not None and os.path.exists(direct_temp)

        panel.close_document()
        assert panel._rotated_temp_file is None
        assert not os.path.exists(direct_temp)

        # 2. Cierre mediante MainWindow.closeEvent()
        win = MainWindow()
        try:
            win.open_pdf_in_viewer(sample_viewer_pdf)
            viewer = win.panels[win.TOOL_INDEX_MAP["viewer"]]
            viewer._rotate_view()
            win_temp = viewer._rotated_temp_file
            assert win_temp is not None and os.path.exists(win_temp)
        finally:
            win.close()

        assert viewer._rotated_temp_file is None
        assert not os.path.exists(win_temp)

    def test_viewer_print_button_state_and_no_doc_feedback(self, qapp, sample_viewer_pdf, monkeypatch):
        """El botón imprimir inicia deshabilitado, se habilita al cargar, se deshabilita al cerrar y da feedback sin doc."""
        infos = []
        monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: infos.append(args))

        panel = ViewerPanel()
        try:
            assert hasattr(panel, "btn_print")
            assert panel.btn_print.isEnabled() is False

            panel._print_document()
            assert len(infos) == 1

            panel._load_file(sample_viewer_pdf)
            assert panel.btn_print.isEnabled() is True

            panel.close_document()
            assert panel.btn_print.isEnabled() is False
        finally:
            panel.close_document()

    def test_viewer_print_document_range_copies_and_rotated_source(
        self, qapp, sample_viewer_pdf, temp_viewer_dir, monkeypatch
    ):
        """Imprime vía QPrinter(PdfFormat) respetando rango de páginas, copias y archivo temporal rotado sin bloquear handles."""
        out_print_pdf = os.path.join(temp_viewer_dir, "printed_output.pdf")
        warnings = []
        monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))

        class FakePrintDialog:
            DialogCode = QPrintDialog.DialogCode
            PrintDialogOption = QPrintDialog.PrintDialogOption

            def __init__(self, printer, parent=None):
                self._printer = printer

            def setWindowTitle(self, title):
                pass

            def setOption(self, option, on=True):
                pass

            def setMinMax(self, min_p, max_p):
                pass

            def setFromTo(self, from_p, to_p):
                pass

            def exec(self):
                self._printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                self._printer.setOutputFileName(out_print_pdf)
                self._printer.setPrintRange(QPrinter.PrintRange.PageRange)
                self._printer.setFromTo(2, 3)
                self._printer.setCopyCount(2)
                return QPrintDialog.DialogCode.Accepted

        monkeypatch.setattr("ui.panels.viewer_panel.QPrintDialog", FakePrintDialog)

        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)
            panel._rotate_view()
            rotated_path = panel._rotated_temp_file
            assert rotated_path is not None and os.path.exists(rotated_path)

            panel._print_document()

            assert not warnings, f"Advertencia inesperada al imprimir: {warnings}"
            assert os.path.exists(out_print_pdf)
            with fitz.open(out_print_pdf) as printed_doc:
                # 2 páginas en rango (2..3) * 2 copias = 4 páginas impresas
                assert len(printed_doc) == 4
        finally:
            panel.close_document()

        # Verificar que no quedaron handles bloqueados sobre el temporal rotado
        assert not os.path.exists(rotated_path)

    def test_viewer_thumbnails_have_white_background(self, qapp, sample_viewer_pdf):
        """Las miniaturas deben componerse sobre fondo blanco sólido (#FFFFFF) sin transparencia oscura."""
        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)
            assert panel.list_thumbnails.count() == 3

            item = panel.list_thumbnails.item(0)
            pm = item.icon().pixmap(QSize(100, 140))
            assert not pm.isNull()
            img = pm.toImage()
            # Esquina superior izquierda (zona de margen sin texto) debe ser blanca opaca
            corner = img.pixelColor(2, 2)
            assert (corner.red(), corner.green(), corner.blue(), corner.alpha()) == (255, 255, 255, 255)
        finally:
            panel.close_document()

    def test_viewer_thumbnails_progressive_batch_loading_and_cancellation(
        self, qapp, temp_viewer_dir
    ):
        """PDFs extensos cargan miniaturas por lotes vía QTimer y cancelan limpiamente al cambiar de documento."""
        long_pdf = os.path.join(temp_viewer_dir, "largo_20p.pdf")
        doc = fitz.open()
        for i in range(20):
            p = doc.new_page(width=400, height=560)
            p.insert_text(fitz.Point(40, 60), f"Pagina {i + 1}", fontsize=12)
        doc.save(long_pdf)
        doc.close()

        short_pdf = os.path.join(temp_viewer_dir, "corto_2p.pdf")
        doc2 = fitz.open()
        for i in range(2):
            p = doc2.new_page(width=400, height=560)
            p.insert_text(fitz.Point(40, 60), f"Corto {i + 1}", fontsize=12)
        doc2.save(short_pdf)
        doc2.close()

        panel = ViewerPanel()
        try:
            # 1. Carga progresiva completa de 20 páginas
            panel._load_file(long_pdf)
            assert panel.list_thumbnails.count() == THUMBNAIL_BATCH_SIZE
            assert panel._thumb_timer.isActive() is True

            for _ in range(40):
                QTest.qWait(15)
                if not panel._thumb_timer.isActive():
                    break

            assert panel.list_thumbnails.count() == 20
            assert panel._thumb_timer.isActive() is False

            # 2. Cancelación limpia al cambiar de documento a mitad de carga
            panel._load_file(long_pdf)
            assert panel._thumb_timer.isActive() is True
            gen_before = panel._thumb_generation

            panel._load_file(short_pdf)
            QTest.qWait(50)

            assert panel._thumb_generation > gen_before
            assert panel._thumb_timer.isActive() is False
            assert panel.list_thumbnails.count() == 2
        finally:
            panel.close_document()

    def test_no_stale_tesseract_copy_in_viewer_and_tool_description(self, qapp, sample_viewer_pdf, monkeypatch):
        """Verifica que el mensaje OCR del visor y la descripción de ocr_pdf_document no mencionen Tesseract."""
        infos = []
        monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: infos.append(args))

        panel = ViewerPanel()
        try:
            panel._load_file(sample_viewer_pdf)
            monkeypatch.setattr(panel, "_ocr_available", lambda: False)
            panel._start_ocr()
            assert len(infos) == 1
            msg = str(infos[0])
            assert "tesseract" not in msg.lower()
            assert "windows" in msg.lower()
        finally:
            panel.close_document()

        import inspect
        import core.tools.pdf_image_tools as pit
        src = inspect.getsource(pit)
        assert "tesseract" not in src.lower()
