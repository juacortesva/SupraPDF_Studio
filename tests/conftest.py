"""
Configuración global de fixtures para la suite de pruebas de SupraPDF Studio.

Responsabilidades:
- Forzar `QT_QPA_PLATFORM=offscreen` por defecto antes de importar PySide6 / crear QApplication
  para evitar ventanas reales en Windows y cuelgues en entornos headless/CI.
- Aislar `settings_manager` hacia un archivo temporal de sesión para que ningún test
  modifique ni dependa de `config/user_settings.json`.
- Bloquear con fallo rápido cualquier diálogo modal/nativo no mockeado (`QMessageBox`,
  `QFileDialog`, `QPrintDialog`, `QInputDialog`) para impedir bloqueos infinitos del event loop.
- Limpiar automáticamente al final de cada test todos los widgets de nivel superior,
  timers activos (`QTimer`), workers/hilos (`QThread`) y documentos abiertos (`ViewerPanel`),
  ejecutando `deleteLater()` + `sendPostedEvents(DeferredDelete)` + `processEvents()`.
"""

from __future__ import annotations

import os
import sys

# Establecer backend headless ANTES de importar cualquier módulo de PySide6
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtPrintSupport import QPrintDialog
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QInputDialog,
    QMessageBox,
    QWidget,
)


def _stop_widget_resources(widget: QWidget) -> None:
    """Detiene timers, workers/hilos y handles abiertos en un widget y sus descendientes."""
    # 1. Detener todos los QTimer hijos del árbol de widgets
    try:
        for timer in widget.findChildren(QTimer):
            try:
                if timer.isActive():
                    timer.stop()
            except RuntimeError:
                pass
    except RuntimeError:
        return

    # 2. Detener workers, hilos de miniaturas y documentos abiertos en el widget y sus hijos
    nodes = [widget]
    try:
        nodes.extend(widget.findChildren(QWidget))
    except RuntimeError:
        pass

    for node in nodes:
        for attr in ("_worker", "_ocr_worker", "_thumb_thread"):
            worker = getattr(node, attr, None)
            if worker is None:
                continue
            try:
                if hasattr(worker, "isRunning") and worker.isRunning():
                    if hasattr(worker, "cancel"):
                        worker.cancel()
                    elif hasattr(worker, "requestInterruption"):
                        worker.requestInterruption()
                    if hasattr(worker, "wait"):
                        worker.wait(2000)
            except RuntimeError:
                pass

        close_doc = getattr(node, "close_document", None)
        if callable(close_doc):
            try:
                close_doc()
            except Exception:
                pass


def cleanup_qt_widgets(app: QApplication | None = None) -> None:
    """
    Cierra y destruye deterministamente todos los widgets de nivel superior sin padre,
    preservando el tooltip singleton administrado por TooltipManager (solo ocultándolo).
    Los popups/menús top-level que sí tienen `parent()` son destruidos automáticamente
    por el árbol de propiedad QObject de su ventana padre (evitando doble liberación).
    """
    app = app or QApplication.instance()
    if app is None:
        return

    try:
        import shiboken6
    except Exception:
        shiboken6 = None

    # Preservar la instancia singleton de SupraToolTip propiedad de TooltipManager
    singleton_tip = None
    try:
        from utils.tooltip import get_tooltip_manager

        mgr = get_tooltip_manager()
        if mgr is not None:
            singleton_tip = getattr(mgr, "tip", None)
    except Exception:
        pass

    def _flush_deletes() -> None:
        # En Qt, processEvents() NO entrega DeferredDelete por sí solo fuera de exec().
        # Enviar explícitamente DeferredDelete garantiza la destrucción real antes del siguiente test.
        for _ in range(2):
            app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            app.processEvents()

    def _teardown_batch(include_popups: bool) -> None:
        for widget in list(app.topLevelWidgets()):
            try:
                if shiboken6 is not None and not shiboken6.isValid(widget):
                    continue
                if singleton_tip is not None and widget is singleton_tip:
                    hide_timer = getattr(widget, "_hide_timer", None)
                    if hide_timer is not None and hide_timer.isActive():
                        hide_timer.stop()
                    widget.hide()
                    continue
                if widget.parent() is not None:
                    widget.hide()
                    continue
                if not include_popups and widget.windowType() == Qt.WindowType.Popup:
                    continue

                _stop_widget_resources(widget)
                widget.hide()
                widget.close()
                widget.deleteLater()
            except RuntimeError:
                pass
        _flush_deletes()

    # Fase 1: destruir ventanas/paneles/diálogos raíz primero. Sus popups internos
    # (p. ej. QCompleter.popup() QListView con parent=None y WindowType.Popup) son
    # liberados por sus dueños C++ evitando double-free en DeferredDelete.
    _teardown_batch(include_popups=False)
    # Fase 2: destruir cualquier popup realmente huérfano que siga vivo tras Fase 1.
    _teardown_batch(include_popups=True)


@pytest.fixture(scope="session")
def qapp():
    """Garantiza la existencia de una única instancia de QApplication en modo offscreen."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv[:1])
    yield app
    cleanup_qt_widgets(app)


@pytest.fixture(scope="session", autouse=True)
def _isolate_settings_manager(tmp_path_factory):
    """
    Aísla `settings_manager` a un JSON temporal durante toda la sesión de pruebas
    para nunca sobrescribir `config/user_settings.json` ni arrastrar idioma/tema previos.
    """
    from core.settings_manager import settings_manager
    from core.i18n import i18n

    tmp_dir = tmp_path_factory.mktemp("suprapdf_test_settings")
    temp_config = str(tmp_dir / "user_settings.json")

    orig_path = settings_manager._config_path
    orig_settings = dict(settings_manager._settings)

    settings_manager._config_path = temp_config
    settings_manager._settings = settings_manager._default_schema()
    settings_manager.save()
    i18n.set_language("es")

    yield temp_config

    settings_manager._config_path = orig_path
    settings_manager._settings = orig_settings


@pytest.fixture(scope="session", autouse=True)
def _isolate_history_repository(tmp_path_factory):
    """
    Aísla `history_repo` y `get_db_path()` hacia una base SQLite temporal durante toda la
    sesión de pruebas para no contaminar el historial real del usuario (%APPDATA%/SupraPDF_Studio/history.db).
    """
    import core.history_repository as hr_module

    tmp_dir = tmp_path_factory.mktemp("suprapdf_test_history")
    temp_db = str(tmp_dir / "history.db")

    orig_get_db_path = hr_module.get_db_path
    orig_db_path = hr_module.history_repo.db_path

    hr_module.get_db_path = lambda: temp_db
    hr_module.history_repo.db_path = temp_db
    hr_module.history_repo._init_db()

    yield temp_db

    hr_module.get_db_path = orig_get_db_path
    hr_module.history_repo.db_path = orig_db_path


@pytest.fixture(autouse=True)
def _guard_blocking_qt_dialogs(monkeypatch):
    """
    Evita congelamientos del event loop por diálogos nativos o modales sin mockear.
    Los tests que esperan un diálogo pueden sobreescribir el método con `monkeypatch.setattr`.
    """
    def _fail_blocking(name: str):
        def _blocked(*args, **kwargs):
            raise RuntimeError(
                f"Llamada bloqueante no mockeada a {name} durante la ejecución de pytest. "
                "Mockea este diálogo explícitamente con monkeypatch."
            )
        return _blocked

    for method in ("exec", "information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, method, _fail_blocking(f"QMessageBox.{method}"))

    for method in (
        "exec",
        "getOpenFileName",
        "getOpenFileNames",
        "getSaveFileName",
        "getExistingDirectory",
    ):
        monkeypatch.setattr(QFileDialog, method, _fail_blocking(f"QFileDialog.{method}"))

    monkeypatch.setattr(QPrintDialog, "exec", _fail_blocking("QPrintDialog.exec"))

    for method in ("exec", "getText", "getInt", "getDouble", "getItem"):
        monkeypatch.setattr(QInputDialog, method, _fail_blocking(f"QInputDialog.{method}"))


@pytest.fixture(autouse=True)
def _cleanup_qt_after_test():
    """Teardown automático: cierra y destruye todos los widgets top-level tras cada test."""
    yield
    cleanup_qt_widgets()
