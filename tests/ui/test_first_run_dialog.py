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


@pytest.fixture(autouse=True)
def preserve_qsettings():
    """Restaura los valores originales de QSettings tras cada prueba para evitar efectos secundarios."""
    settings = QSettings("SupraPDF", "SupraPDF_Studio")
    orig_first_run = settings.value("general/first_run_completed", None)
    orig_theme = settings.value("general/theme", None)
    orig_root_theme = settings.value("theme", None)

    yield settings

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

    # Restaurar tema por defecto Dark Onyx
    theme_manager.set_theme("dark")


class TestFirstRunThemeWizard:
    """Suite de validación del Asistente de Selección de Tema en Primer Inicio."""

    def test_default_theme_is_dark_recommended(self, qapp, preserve_qsettings):
        """El diálogo debe iniciar por defecto con la opción Dark (Onyx) preseleccionada."""
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()

        assert dlg.get_selected_theme() == "dark"
        assert dlg.card_dark.is_selected() is True
        assert dlg.card_light.is_selected() is False
        assert dlg.card_dark._recommended is True
        dlg.close()

    def test_select_dark_and_confirm_persists(self, qapp, preserve_qsettings):
        """Al confirmar con Dark seleccionado, se persiste en QSettings y se aplica en ThemeManager."""
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()

        dlg.card_dark.clicked.emit("dark")
        dlg.btn_confirm.click()

        settings = QSettings("SupraPDF", "SupraPDF_Studio")
        assert settings.value("general/first_run_completed", type=bool) is True
        assert settings.value("general/theme") == "dark"
        assert theme_manager.is_dark is True
        assert not is_first_run()

    def test_select_light_and_confirm_applies_and_persists(self, qapp, preserve_qsettings):
        """Al seleccionar Light y confirmar, ThemeManager cambia a light y se persiste first_run_completed."""
        preserve_qsettings.setValue("general/first_run_completed", False)
        dlg = FirstRunDialog()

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
        assert card.is_selected() is False

        card.set_selected(True)
        assert card.is_selected() is True

        emitted_keys = []
        card.clicked.connect(lambda k: emitted_keys.append(k))
        card.clicked.emit("dark")
        assert emitted_keys == ["dark"]
        card.close()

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
