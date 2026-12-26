"""
Prueba del toggle de características Beta en SettingsPanel y SettingsManager.
"""

from core.settings_manager import settings_manager
from ui.panels.settings_panel import SettingsPanel
from ui.panels.viewer_panel import ViewerPanel
from ui.sidebar import Sidebar
from ui.main_window import MainWindow


def test_settings_beta_features_toggle(qapp):
    # Asegurar estado base False guardado en disco
    settings_manager.set("enable_beta_features", False, save_now=True)
    panel = SettingsPanel()
    try:
        assert hasattr(panel, "chk_beta_features")
        assert panel.chk_beta_features.isChecked() is False

        # Activar el switch
        panel.chk_beta_features.setChecked(True)
        panel.save_preferences()

        assert settings_manager.get("enable_beta_features") is True
        assert settings_manager.enable_beta_features is True

        # Validar que ViewerPanel reacciona
        viewer = ViewerPanel()
        try:
            assert not viewer.btn_ocr.isHidden()
            # Desactivar
            settings_manager.set("enable_beta_features", False, save_now=True)
            viewer.update_beta_visibility()
            assert viewer.btn_ocr.isHidden() is True
        finally:
            viewer.close_document()
            viewer.close()
            viewer.deleteLater()

    finally:
        if hasattr(panel, "_toast_timer") and panel._toast_timer.isActive():
            panel._toast_timer.stop()
        settings_manager.set("enable_beta_features", False, save_now=True)
        panel.close()
        panel.deleteLater()


def test_header_menu_ocr_visibility_toggle(qapp):
    """Verifica que la acción OCR en el menú Herramientas responda dinámicamente al toggle de beta."""
    settings_manager.set("enable_beta_features", False, save_now=True)
    win = MainWindow()
    try:
        assert hasattr(win.header, "action_ocr")
        assert win.header.action_ocr is not None
        assert win.header.action_ocr.isVisible() is False

        # Activar funciones Beta
        settings_manager.set("enable_beta_features", True, save_now=True)
        win.header.update_beta_visibility()
        assert win.header.action_ocr.isVisible() is True

        # Desactivar funciones Beta
        settings_manager.set("enable_beta_features", False, save_now=True)
        win.header.update_beta_visibility()
        assert win.header.action_ocr.isVisible() is False
    finally:
        win.close()
        win.deleteLater()
