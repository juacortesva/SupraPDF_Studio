"""
Prueba del toggle de características Beta en SettingsPanel y SettingsManager.
"""

from core.settings_manager import settings_manager
from ui.panels.settings_panel import SettingsPanel
from ui.panels.viewer_panel import ViewerPanel
from ui.sidebar import Sidebar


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
            viewer.close()

    finally:
        settings_manager.set("enable_beta_features", False, save_now=True)
        panel.close()
