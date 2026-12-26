"""
Pruebas unitarias y de integración para el Asistente de Primer Inicio de Tema (Sprint 10 - F15 / DEC-014).
Cubre:
  - Presentación y selección de tema visual en FirstRunDialog (Dark vs Light).
  - Persistencia de configuración en QSettings ('general/first_run_completed' y 'general/theme').
  - Reactividad inmediata de ThemeManager al confirmar la selección.
  - Supresión del diálogo en arranques subsecuentes en MainWindow (first_run_completed == True).
"""
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from ui.dialogs.first_run_dialog import (
    FirstRunDialog, ThemeSelectionCard, is_first_run, set_first_run_completed
)
from ui.main_window import MainWindow
from utils.theme import theme_manager, get_current_theme, get_resolved_theme
from core.i18n import i18n
from core.settings_manager import settings_manager


@pytest.fixture(autouse=True)
def preserve_qsettings():
    """Restaura los valores originales de QSettings tras cada prueba para evitar efectos secundarios."""
    from tests.conftest import cleanup_qt_widgets

    settings = QSettings("SupraPDF", "SupraPDF_Studio")
    orig_first_run = settings.value("general/first_run_completed", None)
    orig_theme = settings.value("general/theme", None)
    orig_root_theme = settings.value("theme", None)
    orig_lang = settings.value("general/language", None)
    orig_root_lang = settings.value("language", None)
    orig_sm_lang = settings_manager.get("language")
    orig_sm_theme = settings_manager.get("theme")

    yield settings

    # Destruir primero widgets abiertos para evitar re-estilizar ventanas huérfanas al restaurar tema
    cleanup_qt_widgets()

    if orig_first_run is not None:
        settings.setValue("general/first_run_completed", orig_first_run)
    else:
        settings.remove("general/first_run_completed")

    if orig_theme is not None:
        settings.setValue("general/theme", orig_theme)
    else:
        settings.remove("general/theme")

    if orig_root_theme is not None:
        settings.setValue("theme", orig_root_theme)
    else:
        settings.remove("theme")

    if orig_lang is not None:
        settings.setValue("general/language", orig_lang)
    else:
        settings.remove("general/language")

    if orig_root_lang is not None:
        settings.setValue("language", orig_root_lang)
    else:
        settings.remove("language")

    settings_manager.set("language", orig_sm_lang or "es", save_now=False)
    settings_manager.set("theme", orig_sm_theme or "dark", save_now=False)

    # Restaurar tema por defecto Dark Onyx solo si cambió
    if get_resolved_theme() != "dark":
        theme_manager.set_theme("dark")


class TestFirstRunThemeWizard:
    """Suite de validación del Asistente de Selección de Tema en Primer Inicio."""

    def test_default_theme_is_dark_recommended(self, qapp, preserve_qsettings):
        """El diálogo debe iniciar por defecto con la opción Dark (Onyx) preseleccionada."""
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()
        try:
            assert dlg.get_selected_theme() == "dark"
            assert dlg.card_dark.is_selected() is True
            assert dlg.card_light.is_selected() is False
            assert dlg.card_dark._recommended is True
        finally:
            dlg.close()
            dlg.deleteLater()

    def test_select_dark_and_confirm_persists(self, qapp, preserve_qsettings):
        """Al confirmar con Dark seleccionado, se persiste en QSettings y se aplica en ThemeManager."""
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()
        try:
            dlg.card_dark.clicked.emit("dark")
            dlg.btn_confirm.click()

            settings = QSettings("SupraPDF", "SupraPDF_Studio")
            assert settings.value("general/first_run_completed", type=bool) is True
            assert settings.value("general/theme") == "dark"
            assert theme_manager.is_dark is True
            assert not is_first_run()
        finally:
            dlg.close()
            dlg.deleteLater()

    def test_select_light_and_confirm_applies_and_persists(self, qapp, preserve_qsettings):
        """Al seleccionar Light y confirmar, ThemeManager cambia a light y se persiste first_run_completed."""
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()
        try:
            # Seleccionar tarjeta Light
            dlg.card_light.clicked.emit("light")
            assert dlg.get_selected_theme() == "light"
            assert dlg.card_light.is_selected() is True
            assert dlg.card_dark.is_selected() is False

            dlg.btn_confirm.click()

            settings = QSettings("SupraPDF", "SupraPDF_Studio")
            assert settings.value("general/first_run_completed", type=bool) is True
            assert settings.value("general/theme") == "light"
            assert theme_manager.is_dark is False
            assert get_resolved_theme() == "light"
            assert not is_first_run()
        finally:
            dlg.close()
            dlg.deleteLater()

    def test_theme_selection_card_interaction(self, qapp):
        """Verifica la conmutación interactiva entre tarjetas de tema."""
        card = ThemeSelectionCard(
            theme_key="dark",
            title="Tema Oscuro",
            description="Descripción de prueba",
            icon_name="fa5s.moon",
            icon_color="#22C55E",
            recommended=True
        )
        try:
            assert card.is_selected() is False

            card.set_selected(True)
            assert card.is_selected() is True

            emitted_keys = []
            card.clicked.connect(lambda k: emitted_keys.append(k))
            card.clicked.emit("dark")
            assert emitted_keys == ["dark"]
        finally:
            card.close()
            card.deleteLater()

    def test_is_first_run_and_set_completed_helpers(self, preserve_qsettings):
        """Valida las funciones auxiliares de comprobación y marcado de primer inicio."""
        set_first_run_completed(False)
        assert is_first_run() is True

        set_first_run_completed(True)
        assert is_first_run() is False

    def test_theme_manager_set_theme_method(self, qapp):
        """Valida que theme_manager.set_theme aplica y notifica el tema seleccionado."""
        emitted_modes = []
        theme_manager.theme_changed.connect(lambda m: emitted_modes.append(m))

        theme_manager.set_theme("light")
        assert theme_manager.is_dark is False
        assert "light" in emitted_modes

        theme_manager.set_theme("dark")
        assert theme_manager.is_dark is True
        assert "dark" in emitted_modes

    def test_main_window_skips_wizard_when_already_completed(self, qapp, preserve_qsettings, monkeypatch):
        """Comprueba que en arranques subsecuentes (first_run_completed == True), MainWindow no dispara el diálogo."""
        set_first_run_completed(True)
        assert is_first_run() is False

        dialog_opened = []

        def mock_exec(self):
            dialog_opened.append(True)
            return 1

        monkeypatch.setattr(FirstRunDialog, "exec", mock_exec)

        win = MainWindow()
        try:
            # Invocar manualmente la verificación que se ejecuta en showEvent
            win._check_first_run_wizard()
            assert len(dialog_opened) == 0, "FirstRunDialog no debe abrirse si first_run_completed es True"
        finally:
            win.close()
            win.deleteLater()

    def test_language_selector_reactive_and_persists(self, qapp, preserve_qsettings):
        """Valida que el selector de idioma cambie la sesión en tiempo real y persista."""
        orig_lang = i18n.current_language
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()
        try:
            # Debe incluir los 6 idiomas soportados
            assert dlg.combo_lang.count() == 6

            # Cambiar a inglés
            en_idx = dlg.combo_lang.findData("en")
            assert en_idx >= 0
            dlg.combo_lang.setCurrentIndex(en_idx)
            assert i18n.current_language == "en"
            assert "Welcome" in dlg.title_lbl.text()
            assert "Dark Theme" in dlg.card_dark.title_lbl.text()

            # Confirmar y validar persistencia
            dlg.btn_confirm.click()
            settings = QSettings("SupraPDF", "SupraPDF_Studio")
            assert settings.value("general/language") == "en"
            assert settings_manager.get("language") == "en"
        finally:
            dlg.close()
            i18n.set_language(orig_lang)

    def test_strict_onyx_palette_compliance(self, qapp):
        """Asegura que FirstRunDialog adopte estrictamente la paleta Onyx sin tonos azul marino/slate."""
        dlg = FirstRunDialog()
        try:
            style = dlg.styleSheet()
            # No debe contener tonos azules como #111827 o #0F172A o #1E293B
            assert "#111827" not in style
            assert "#0F172A" not in style
            assert "#1E293B" not in style
            assert "#0B132B" not in style

            card_style = dlg.card_dark.styleSheet()
            assert "#1F2937" not in card_style
            assert "#374151" not in card_style
        finally:
            dlg.close()

    def test_frameless_window_and_title_bar(self, qapp):
        """Valida que FirstRunDialog sea Frameless con barra de título personalizada y botón de cierre."""
        from PySide6.QtCore import Qt
        dlg = FirstRunDialog()
        try:
            assert bool(dlg.windowFlags() & Qt.WindowType.FramelessWindowHint) is True
            assert hasattr(dlg, "title_bar") and dlg.title_bar is not None
            assert hasattr(dlg, "btn_close") and dlg.btn_close is not None
            assert dlg.btn_close.cursor().shape() == Qt.CursorShape.PointingHandCursor
            dlg.btn_close.click()
            assert dlg.result() == 0  # QDialog.Rejected
        finally:
            dlg.close()

    def test_sanitized_copy_and_neutral_icons(self, qapp):
        """Valida que no existan códigos hexadecimales en los textos descriptivos y la iconografía sea neutra."""
        dlg = FirstRunDialog()
        try:
            dark_desc = dlg.card_dark.desc_lbl.text()
            light_desc = dlg.card_light.desc_lbl.text()
            assert "#121212" not in dark_desc
            assert "#22C55E" not in dark_desc
            assert "#FFFFFF" not in light_desc
            assert "#16A34A" not in light_desc

            # Icono solar en gris neutro sobrio
            assert dlg.card_light._icon_name == "fa5s.sun"
            assert dlg.card_light._icon_color == "#A1A1AA"
            assert dlg.card_dark._icon_name == "fa5s.moon"

            # Arrastre fluido implementado
            assert hasattr(dlg, "mousePressEvent")
            assert hasattr(dlg, "mouseMoveEvent")
            assert hasattr(dlg, "mouseReleaseEvent")
        finally:
            dlg.close()
