"""
Pruebas de estandarización de señales en PDFWorker (.status, .progress, .finished, .error)
y actualización visual de tarjeta de archivo cargado en TranslatorPanel.
"""
from __future__ import annotations

import pymupdf as fitz
import pytest
from PySide6.QtWidgets import QApplication

from core.worker import PDFWorker
from ui.panels.translator_panel import TranslatorPanel


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_pdfworker_has_all_required_signals_and_emits_cleanly(qapp):
    """
    Valida que instanciar PDFWorker cuenta con las señales .status, .progress,
    .finished y .error, y que emitir en cualquiera de ellas no arroja AttributeError.
    """
    worker = PDFWorker(lambda **kw: "ok")

    assert hasattr(worker, "status")
    assert hasattr(worker, "progress")
    assert hasattr(worker, "finished")
    assert hasattr(worker, "error")

    received_progress = []
    received_status = []
    received_finished = []
    received_errors = []

    worker.progress.connect(lambda pct, msg="": received_progress.append((pct, msg)))
    worker.status.connect(lambda msg: received_status.append(msg))
    worker.finished.connect(lambda res: received_finished.append(res))
    worker.error.connect(lambda err: received_errors.append(err))

    # Emitir en todas las señales sin que arroje AttributeError ni TypeError
    worker.progress.emit(45, "Procesando página 1...")
    worker.progress.emit(60)
    worker.status.emit("Sincronizando estado...")
    worker.finished.emit("salida.pdf")
    worker.error.emit("Error simulado")

    assert (45, "Procesando página 1...") in received_progress
    # Emitir en .status también debe propagarse a .progress para consistencia total
    assert (60, "Sincronizando estado...") in received_progress
    assert "Sincronizando estado..." in received_status
    assert "salida.pdf" in received_finished
    assert "Error simulado" in received_errors


def test_translator_panel_updates_loaded_file_card_on_selection(qapp, tmp_path):
    """
    Valida que al seleccionar o soltar un archivo en TranslatorPanel se oculta el
    banner inicial de arrastrar y se muestra la tarjeta de archivo cargado con nombre y tamaño.
    """
    sample_pdf = tmp_path / "Contrato_Prueba.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello world")
    doc.save(str(sample_pdf))
    doc.close()

    panel = TranslatorPanel()
    assert not panel.drop_zone.isHidden()
    assert panel.file_card.isHidden()

    panel._on_files_selected([str(sample_pdf)])

    assert panel.drop_zone.isHidden()
    assert not panel.file_card.isHidden()
    assert "Archivo cargado:" in panel.lbl_file_info.text()
    assert "Contrato_Prueba.pdf" in panel.lbl_file_info.text()
    assert panel.btn_translate.isEnabled()
