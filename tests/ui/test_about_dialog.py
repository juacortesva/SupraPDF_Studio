"""
Pruebas unitarias para AboutDialog (ui/about_dialog.py).
Certifica el cumplimiento de F16 (cero fondos sombreados indeseados) y versión 1.1.0 Onyx.
"""

from PySide6.QtWidgets import QLabel
from ui.about_dialog import AboutDialog
from core.config import APP_VERSION, RELEASE_CODENAME


class TestAboutDialog:
    """Verificación de estilos limpios y datos visibles en AboutDialog."""

    def test_about_dialog_version_branding(self, qapp):
        dlg = AboutDialog()
        assert APP_VERSION == "1.1.0"
        assert RELEASE_CODENAME == "Onyx"
        assert dlg.windowTitle() == "Acerca de SupraPDF Studio"

        # Verificar que el diálogo tenga la regla QLabel { background: transparent; border: none; }
        qss = dlg.styleSheet()
        assert "background: transparent" in qss
        assert "border: none" in qss

        # Verificar que todas las etiquetas hijas tengan fondo transparente
        labels = dlg.findChildren(QLabel)
        assert len(labels) >= 4

        found_ver = False
        for lbl in labels:
            text = lbl.text()
            if "1.1.0" in text and "Onyx" in text:
                found_ver = True
            # Verificar stylesheet individual o herencia
            lbl_style = lbl.styleSheet()
            if lbl_style:
                assert "background: transparent" in lbl_style
                assert "border: none" in lbl_style

        assert found_ver is True

    def test_about_dialog_sections(self, qapp):
        dlg = AboutDialog()
        dlg._show_general_info()
        html_info = dlg.browser.toHtml()
        assert "1.1.0" in html_info
        assert "Onyx" in html_info

        dlg._show_whats_new()
        html_whats_new = dlg.browser.toHtml()
        assert "1.1.0 Onyx" in html_whats_new
