"""
Pruebas unitarias para AboutDialog (ui/about_dialog.py).
Certifica el cumplimiento de F16 (cero fondos sombreados indeseados), versión 1.1.2 Onyx,
resolución de documentos legales en docs/legal/ en los 6 idiomas y dimensiones elásticas
sin desborde horizontal de botones.
"""
import os
import json
from PySide6.QtWidgets import QLabel, QSizePolicy
from ui.about_dialog import AboutDialog
from core.config import APP_VERSION, RELEASE_CODENAME
from core.i18n import i18n


class TestAboutDialog:
    """Verificación de estilos limpios, datos visibles, docs legales y responsividad en AboutDialog."""

    def test_about_dialog_version_branding(self, qapp):
        dlg = AboutDialog()
        assert APP_VERSION == "1.1.2"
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
            if "1.1.2" in text and "Onyx" in text:
                found_ver = True
            # Verificar stylesheet individual o herencia
            lbl_style = lbl.styleSheet()
            if lbl_style:
                assert "background: transparent" in lbl_style
                assert "border: none" in lbl_style

        assert found_ver is True
        dlg.close()

    def test_about_dialog_sections(self, qapp):
        dlg = AboutDialog()
        dlg._show_general_info()
        html_info = dlg.browser.toHtml()
        assert "1.1.2" in html_info
        assert "Onyx" in html_info

        dlg._show_whats_new()
        html_whats_new = dlg.browser.toHtml()
        assert "1.1.0 Onyx" in html_whats_new
        dlg.close()

    def test_about_dialog_buttons_sizing_and_concise_label(self, qapp):
        """Valida que los 4 botones de navegación sean elásticos y no colapsen el layout."""
        dlg = AboutDialog()
        assert dlg.minimumWidth() >= 600
        assert dlg.width() >= 600

        nav_buttons = [dlg.btn_info, dlg.btn_license, dlg.btn_privacy, dlg.btn_whats_new]
        for btn in nav_buttons:
            assert btn.minimumWidth() == 0
            assert btn.sizePolicy().horizontalPolicy() in (
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Expanding
            )

        # Verificar aliases
        assert dlg.btn_about is dlg.btn_info
        assert dlg.btn_terms is dlg.btn_privacy

        # Etiqueta concisa de novedades
        txt = dlg.btn_whats_new.text()
        assert "v1.1.2" in txt
        assert len(txt) <= 24, f"Texto demasiado largo ('{txt}') puede causar truncamiento"

        # Verificar todos los locales
        locales_dir = "locales"
        for fname in os.listdir(locales_dir):
            if fname.endswith(".json"):
                fpath = os.path.join(locales_dir, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    btn_text = data.get("about", {}).get("btn_whats_new", "")
                    assert "1.1.2" in btn_text, f"Falta 1.1.2 en {fname}"
                    assert len(btn_text) <= 25, f"Texto demasiado largo en {fname}: '{btn_text}'"

        dlg.close()

    def test_about_dialog_legal_docs_resolution_all_languages(self, qapp):
        """Valida _show_license(), _show_privacy() y _show_third_party() con docs/legal/ en los 6 idiomas."""
        original_lang = i18n.current_language
        dlg = AboutDialog()
        try:
            for lang in ("es", "en", "fr", "pt", "ru", "zh"):
                i18n.set_language(lang)
                dlg._show_license()
                lic_txt = dlg.browser.toPlainText()
                assert "AGPL-3.0" in lic_txt, f"Licencia no cargada para idioma {lang}"
                assert "1.1.2" in lic_txt, f"Versión 1.1.2 ausente en docs/legal/LICENSE_{lang}.txt"

                dlg._show_privacy()
                priv_txt = dlg.browser.toPlainText()
                assert "AGPL-3.0" in priv_txt, f"Términos/privacidad no cargados para idioma {lang}"
                assert "1.1.2" in priv_txt, f"Versión 1.1.2 ausente en docs/legal/TERMS_AND_PRIVACY_{lang}.md"

            dlg._show_third_party()
            tp_txt = dlg.browser.toPlainText()
            assert "PySide6" in tp_txt
            assert "PyMuPDF" in tp_txt
        finally:
            i18n.set_language(original_lang)
            dlg.close()
