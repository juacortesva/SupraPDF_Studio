"""
Pruebas automatizadas para la apertura directa de PDFs mediante CLI / «Abrir con...».
Verifica MainWindow(initial_file=...), open_pdf_in_viewer(...) y _handle_cli_args.
"""

import sys
import os
import pytest
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.panels.viewer_panel import ViewerPanel


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def dummy_pdf(tmp_path):
    import pymupdf as fitz
    pdf_file = tmp_path / "documento_test.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Documento de prueba CLI")
    doc.save(str(pdf_file))
    doc.close()
    return str(pdf_file)


def test_mainwindow_initial_file_param(qapp, dummy_pdf):
    # Instanciar MainWindow con initial_file
    win = MainWindow(initial_file=dummy_pdf)
    try:
        # El widget actual debe ser el panel de visor
        current_widget = win.stack.currentWidget()
        assert isinstance(current_widget, ViewerPanel)

        # El visor debe tener cargado el documento
        assert current_widget._current_file == os.path.abspath(dummy_pdf)
        assert current_widget.pdf_document.pageCount() == 1
    finally:
        win.close()


def test_mainwindow_open_pdf_in_viewer_method(qapp, dummy_pdf):
    win = MainWindow()
    try:
        win.open_pdf_in_viewer(dummy_pdf)
        current_widget = win.stack.currentWidget()
        assert isinstance(current_widget, ViewerPanel)
        assert current_widget._current_file == os.path.abspath(dummy_pdf)
    finally:
        win.close()


def test_mainwindow_cli_sys_argv(qapp, dummy_pdf, monkeypatch):
    # Simular sys.argv: ["SupraPDF_Studio.exe", dummy_pdf]
    monkeypatch.setattr(sys, "argv", ["SupraPDF_Studio.exe", dummy_pdf])
    win = MainWindow()
    try:
        current_widget = win.stack.currentWidget()
        assert isinstance(current_widget, ViewerPanel)
        assert current_widget._current_file == os.path.abspath(dummy_pdf)
    finally:
        win.close()


def test_first_run_wizard_bypassed_with_cli_file(qapp, dummy_pdf, monkeypatch):
    win = MainWindow(initial_file=dummy_pdf)
    try:
        assert win._initial_file is not None
        # _check_first_run_wizard debe retornar de inmediato sin abrir diálogo
        win._check_first_run_wizard()
    finally:
        win.close()
