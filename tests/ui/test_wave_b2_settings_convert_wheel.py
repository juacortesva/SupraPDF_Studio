"""
Pruebas UI para Lote B2:
  - Selector de `input_directory` en `SettingsPanel` y conexión en los 3 `QFileDialog` pendientes.
  - Controles inline de `image_to_pdf_margin` y `default_page_size` en `AnyToPdfView` (`ConvertPanel`)
    y retiro de dichos controles desde `SettingsPanel`.
  - Filtro global `ComboBoxWheelGuard` para prevenir cambios accidentales con rueda del ratón.
"""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QComboBox, QFileDialog, QSpinBox, QWidget

from core.settings_manager import settings_manager
from ui.dialogs.repair_dialog import RepairDialog
from ui.dialogs.signature_dialog import SignatureDialog
from ui.panels.convert_panel import ConvertPanel
from ui.panels.image_extractor_panel import ImageExtractorPanel
from ui.panels.settings_panel import SettingsPanel
import utils.helpers as helpers
from utils.wheel_guard import ComboBoxWheelGuard


def _make_wheel_event() -> QWheelEvent:
    return QWheelEvent(
        QPointF(5, 5),
        QPointF(5, 5),
        QPoint(0, 0),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )


def test_settings_panel_input_dir_and_removed_image_pdf_controls(qapp, tmp_path, monkeypatch):
    """SettingsPanel auto-guarda input_directory al instante, limpia _last_open_dir y retira btn_save / margen / página."""
    orig_input = settings_manager.input_directory
    orig_margin = settings_manager.image_to_pdf_margin
    orig_page_size = settings_manager.default_page_size
    orig_last = helpers._last_open_dir
    prev_session_dir = tmp_path / "descargas_previas"
    in_dir = tmp_path / "entrada_usuario"
    prev_session_dir.mkdir()
    in_dir.mkdir()

    try:
        settings_manager.set("image_to_pdf_margin", "large", save_now=True)
        settings_manager.set("default_page_size", "Letter", save_now=True)
        settings_manager.set_input_directory("", save_now=True)
        helpers.remember_last_open_dir(str(prev_session_dir))

        panel = SettingsPanel()
        assert not hasattr(panel, "combo_margin")
        assert not hasattr(panel, "combo_page_size")
        assert not hasattr(panel, "btn_save")
        assert not hasattr(panel, "lbl_config_file")
        assert hasattr(panel, "combo_compression")
        assert hasattr(panel, "input_input_dir")
        assert hasattr(panel, "btn_browse_input")
        assert hasattr(panel, "btn_clear_input_dir")
        assert ".json" not in panel.lbl_subtitle.text().lower()

        # Al elegir carpeta vía Examinar..., se persiste inmediatamente y limpia _last_open_dir
        monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args, **kwargs: str(in_dir))
        panel.btn_browse_input.click()

        assert settings_manager.input_directory == os.path.normpath(str(in_dir))
        assert helpers.get_default_open_dir() == str(in_dir.resolve())
        assert settings_manager.image_to_pdf_margin == "large"
        assert settings_manager.default_page_size == "Letter"

        # Botón limpiar persiste vacío inmediatamente
        panel.btn_clear_input_dir.click()
        assert panel.input_input_dir.text() == ""
        assert settings_manager.input_directory == ""
    finally:
        helpers._last_open_dir = orig_last
        settings_manager.set_input_directory(orig_input, save_now=True)
        settings_manager.set("image_to_pdf_margin", orig_margin, save_now=True)
        settings_manager.set("default_page_size", orig_page_size, save_now=True)


def test_settings_panel_autosave_and_floating_toast(qapp):
    """Los controles de SettingsPanel persisten automáticamente y muestran una cápsula flotante no bloqueante."""
    orig_auto_open = settings_manager.auto_open_output
    orig_scrub = settings_manager.auto_scrub_metadata
    orig_comp = settings_manager.default_compression_ratio

    try:
        settings_manager.set("auto_open_output", True, save_now=True)
        settings_manager.set("auto_scrub_metadata", False, save_now=True)
        settings_manager.set("default_compression_ratio", "medium", save_now=True)

        panel = SettingsPanel()
        panel.resize(900, 640)
        assert panel.toast_banner.parent() is panel
        assert panel.toast_banner.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents) is True
        assert panel.toast_banner.isHidden() is True

        # Cambiar switch auto-guarda al instante y muestra cápsula
        panel.chk_scrub_metadata.setChecked(True)
        assert settings_manager.auto_scrub_metadata is True
        assert panel.toast_banner.isHidden() is False
        assert ".json" not in panel.lbl_toast.text().lower()
        assert panel._toast_timer.isActive() is True

        # Cambiar compresión reinicia el timer y persiste sin botón Guardar
        idx_high = panel.combo_compression.findData("high")
        assert idx_high >= 0
        panel.combo_compression.setCurrentIndex(idx_high)
        assert settings_manager.default_compression_ratio == "high"
        assert panel._toast_timer.isActive() is True

        panel._toast_timer.stop()
    finally:
        settings_manager.set("auto_open_output", orig_auto_open, save_now=True)
        settings_manager.set("auto_scrub_metadata", orig_scrub, save_now=True)
        settings_manager.set("default_compression_ratio", orig_comp, save_now=True)


def test_theme_stylesheet_defines_offline_spinbox_and_combobox_arrows():
    """utils/theme.py define flechas SVG offline para QSpinBox y QComboBox en temas oscuro y claro."""
    from utils.theme import get_theme_stylesheet
    from core.config import get_asset_path

    for mode in ("dark", "light"):
        qss = get_theme_stylesheet(mode)
        assert "QSpinBox::up-button" in qss
        assert "QSpinBox::down-button" in qss
        assert "QSpinBox::up-arrow" in qss
        assert "QSpinBox::down-arrow" in qss
        assert "QComboBox::drop-down" in qss
        assert "QComboBox::down-arrow" in qss
        assert "http://" not in qss and "https://" not in qss

        up_svg = get_asset_path(f"icons/chevron_up_{mode}.svg")
        down_svg = get_asset_path(f"icons/chevron_down_{mode}.svg")
        assert os.path.isfile(up_svg)
        assert os.path.isfile(down_svg)
        assert up_svg.replace("\\", "/") in qss
        assert down_svg.replace("\\", "/") in qss


def test_pending_file_dialogs_use_default_open_dir(qapp, tmp_path, monkeypatch):
    """Los 3 QFileDialog pendientes reciben `get_default_open_dir()` como carpeta inicial."""
    custom_in = tmp_path / "carpeta_entrada"
    custom_in.mkdir()
    expected_dir = str(custom_in.resolve())

    orig_last = helpers._last_open_dir
    orig_input = settings_manager.input_directory
    captured_dirs: list[str] = []

    def fake_open_file_name(parent, caption, directory, file_filter):
        captured_dirs.append(directory)
        return "", ""

    try:
        helpers._last_open_dir = None
        settings_manager.set_input_directory(str(custom_in), save_now=True)
        monkeypatch.setattr(QFileDialog, "getOpenFileName", fake_open_file_name)

        img_panel = ImageExtractorPanel()
        img_panel._choose_new_file()

        repair_dlg = RepairDialog()
        repair_dlg._browse_file()

        sig_dlg = SignatureDialog()
        sig_dlg._import_image()

        assert captured_dirs == [expected_dir, expected_dir, expected_dir]
    finally:
        helpers._last_open_dir = orig_last
        settings_manager.set_input_directory(orig_input, save_now=True)


def test_convert_panel_inline_margin_and_page_size_persistence_and_usage(qapp, tmp_path, monkeypatch):
    """AnyToPdfView inicializa, persiste y pasa `image_to_pdf_margin` y `default_page_size` al convertir."""
    orig_margin = settings_manager.image_to_pdf_margin
    orig_page_size = settings_manager.default_page_size

    try:
        settings_manager.set("image_to_pdf_margin", "small", save_now=True)
        settings_manager.set("default_page_size", "Letter", save_now=True)

        panel = ConvertPanel()
        view = panel.view_to_pdf
        assert view.combo_margin.currentData() == "small"
        assert view.combo_page_size.currentData() == "Letter"

        # Cambiar controles inline y verificar persistencia inmediata en settings_manager
        idx_large = view.combo_margin.findData("large")
        idx_fit = view.combo_page_size.findData("Fit_Image")
        assert idx_large >= 0 and idx_fit >= 0
        view.combo_margin.setCurrentIndex(idx_large)
        view.combo_page_size.setCurrentIndex(idx_fit)

        assert settings_manager.image_to_pdf_margin == "large"
        assert settings_manager.default_page_size == "Fit_Image"

        # Una nueva instancia de ConvertPanel carga la última selección persistida
        panel2 = ConvertPanel()
        assert panel2.view_to_pdf.combo_margin.currentData() == "large"
        assert panel2.view_to_pdf.combo_page_size.currentData() == "Fit_Image"

        # Verificar que _start_convert pasa los valores seleccionados al worker
        sample_img = tmp_path / "sample.png"
        sample_img.write_bytes(b"\x89PNG\r\n\x1a\n")
        view._add_files([str(sample_img)])

        captured_worker_kwargs = {}

        class DummySignal:
            def connect(self, _slot):
                pass

        class DummyWorker:
            def __init__(self, fn, *args, **kwargs):
                captured_worker_kwargs["fn"] = fn
                captured_worker_kwargs["args"] = args
                captured_worker_kwargs["kwargs"] = kwargs
                self.progress = DummySignal()
                self.status_message = DummySignal()
                self.finished = DummySignal()

            def start(self):
                pass

            def isRunning(self):
                return False

        monkeypatch.setattr("ui.panels.convert_panel.PDFWorker", DummyWorker)
        view._start_convert()

        assert captured_worker_kwargs["kwargs"]["margin_mode"] == "large"
        assert captured_worker_kwargs["kwargs"]["page_size_mode"] == "Fit_Image"
    finally:
        settings_manager.set("image_to_pdf_margin", orig_margin, save_now=True)
        settings_manager.set("default_page_size", orig_page_size, save_now=True)


def test_combobox_wheel_guard_blocks_closed_and_allows_open_or_other_widgets(qapp):
    """ComboBoxWheelGuard ignora wheel con popup cerrado y permite wheel con popup abierto o en otros widgets."""
    guard = ComboBoxWheelGuard()

    combo = QComboBox()
    combo.addItems(["A4", "Letter", "Fit_Image"])
    combo.setCurrentIndex(0)
    combo.installEventFilter(guard)

    # 1. Popup cerrado -> ignora wheel y no cambia índice
    ev_closed = _make_wheel_event()
    ev_closed.accept()
    filtered_closed = guard.eventFilter(combo, ev_closed)
    assert filtered_closed is True
    assert ev_closed.isAccepted() is False
    assert combo.currentIndex() == 0

    # 2. Popup abierto -> permite wheel
    combo.show()
    combo.showPopup()
    qapp.processEvents()
    assert combo.view().isVisible() is True
    ev_open = _make_wheel_event()
    ev_open.accept()
    filtered_open = guard.eventFilter(combo, ev_open)
    assert filtered_open is False
    combo.hidePopup()

    # 3. Otro widget (QSpinBox / QWidget) -> permite wheel
    spin = QSpinBox()
    ev_spin = _make_wheel_event()
    assert guard.eventFilter(spin, ev_spin) is False

    plain = QWidget()
    ev_plain = _make_wheel_event()
    assert guard.eventFilter(plain, ev_plain) is False

    # 4. Otro tipo de evento sobre QComboBox -> no se bloquea
    non_wheel = QEvent(QEvent.Type.Enter)
    assert guard.eventFilter(combo, non_wheel) is False
