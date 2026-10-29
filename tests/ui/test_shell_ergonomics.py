"""
Pruebas de ergonomía del Shell exterior, pestañas inferiores y Brand Footer (Sprint 9A - UX05 / UX06).
Verifica:
  - 5 botones inferiores emergentes de solo icono centrados, con tooltips y border-bottom: none.
  - Enrutamiento canónico a URLs oficiales (suprapdf.studio, suprapdf.studio/feedback, GitHub).
  - Exclusión de Configuración del Sidebar (13 herramientas estrictamente operativas).
  - Brand Footer Onyx interactivo en la base del Sidebar que dispara AboutDialog.
  - Apertura de Configuración vía engranaje clásico fa5s.cog e instanciación perezosa.
"""
import pytest
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QPushButton, QFrame

from ui.main_window import MainWindow
from ui.sidebar import Sidebar
from ui.panels.settings_panel import SettingsPanel
from core.config import (
    OFFICIAL_WEBSITE_URL, FEEDBACK_WEB_URL, GITHUB_REPO_URL, APP_VERSION, RELEASE_CODENAME
)
from core.i18n import i18n


class TestShellErgonomics:
    """Suite de validación de ergonomía de shell, pestañas inferiores y barra lateral."""

    def test_bottom_tabs_exist_and_icon_only(self, qapp):
        """Verifica que los 5 botones inferiores existen, son de solo icono y tienen tooltips descriptivos."""
        i18n.set_language("es")
        win = MainWindow()
        try:
            header = win.header
            buttons = [
                header.btn_website,
                header.btn_github,
                header.btn_feedback,
                header.btn_open_outputs,
                header.btn_settings,
            ]
            assert len(buttons) == 5

            # Todos los botones deben ser QPushButton de solo icono (text == "")
            for btn in buttons:
                assert isinstance(btn, QPushButton)
                assert btn.text() == "", f"El botón {btn} debe ser de solo icono sin texto residual"
                assert not btn.icon().isNull(), f"El botón {btn} debe tener un icono asignado"

            # Verificación de tooltips canónicos
            assert "https://suprapdf.studio" in header.btn_website.toolTip()
            assert "Sitio Web Oficial" in header.btn_website.toolTip()
            assert "GitHub" in header.btn_github.toolTip()
            assert "Código Fuente" in header.btn_github.toolTip()
            assert "Comentarios o Sugerencias" in header.btn_feedback.toolTip()
            assert "Carpeta de Salidas" in header.btn_open_outputs.toolTip()
            assert "Ajustes y Preferencias" in header.btn_settings.toolTip()
        finally:
            win.close()

    def test_canonical_urls_and_routing(self, qapp, monkeypatch):
        """Verifica que las URLs canónicas son correctas y los botones activan la navegación externa."""
        assert OFFICIAL_WEBSITE_URL == "https://suprapdf.studio"
        assert FEEDBACK_WEB_URL == "https://suprapdf.studio/feedback"
        assert GITHUB_REPO_URL == "https://github.com/juacortesva/suprapdf-studio-releases"

        opened_urls = []

        def mock_open_url(url: QUrl):
            opened_urls.append(url.toString())
            return True

        monkeypatch.setattr(QDesktopServices, "openUrl", mock_open_url)

        win = MainWindow()
        try:
            # 1. Clic en Sitio Web
            win.btn_website.click()
            assert "https://suprapdf.studio" in opened_urls

            # 2. Clic en GitHub
            win.btn_github.click()
            assert "https://github.com/juacortesva/suprapdf-studio-releases" in opened_urls

            # 3. Clic en Feedback Web
            win.btn_feedback.click()
            assert "https://suprapdf.studio/feedback" in opened_urls

            # 4. Invocación de _open_feedback_dialog directa
            win._open_feedback_dialog()
            assert opened_urls.count("https://suprapdf.studio/feedback") == 2
        finally:
            win.close()

    def test_sidebar_excludes_settings_as_document_tool(self, qapp):
        """Verifica que el Sidebar contiene 16 herramientas operativas documentales y oculta OCR si no hay beta."""
        from core.settings_manager import settings_manager
        settings_manager.set("enable_beta_features", False, save_now=False)
        sidebar = Sidebar()
        try:
            assert len(sidebar.TOOLS) == 16
            tool_keys = [t[1] for t in sidebar.TOOLS]
            assert "sidebar.settings" not in tool_keys
            assert "settings" not in tool_keys
            assert "sidebar.repair" in tool_keys
            assert "sidebar.image_extractor" in tool_keys
            assert "sidebar.ocr" in tool_keys

            tool_names = [t[2] for t in sidebar.TOOLS]
            assert "Configuración" not in tool_names
            assert "Reparar PDF" in tool_names
            assert "Extraer Imágenes" in tool_names

            # Los botones visuales son 16 en total
            assert len(sidebar._buttons) == 16
            for btn in sidebar._buttons:
                assert btn.label_text != "Configuración"

            # Con beta desactivado, el botón de OCR debe estar oculto
            ocr_btn = [b for b, t in zip(sidebar._buttons, sidebar.TOOLS) if t[1] == "sidebar.ocr"][0]
            assert ocr_btn.isHidden() is True

            # Con beta activado, el botón de OCR debe mostrarse con badge BETA
            settings_manager.set("enable_beta_features", True, save_now=False)
            sidebar.update_beta_visibility()
            assert not ocr_btn.isHidden()
            assert ocr_btn.badge_label.text() == "BETA"
            assert not ocr_btn.badge_label.isHidden()
        finally:
            settings_manager.set("enable_beta_features", False, save_now=False)
            sidebar.close()

    def test_repair_tool_navigation_and_lazy_instantiation(self, qapp):
        """Verifica que Reparar PDF navega a RepairPanel como herramienta oficial de primer nivel."""
        win = MainWindow()
        try:
            assert win.lazy_factory.is_instantiated("repair") is False
            win.navigate_to_tool("repair")
            assert win.lazy_factory.is_instantiated("repair") is True
            repair_panel = win.stack.currentWidget()
            from ui.panels.repair_panel import RepairPanel
            assert isinstance(repair_panel, RepairPanel)
            assert win.sidebar.get_current_index() == 7
        finally:
            win.close()

    def test_brand_footer_exists_and_triggers_about_dialog(self, qapp, monkeypatch):
        """Verifica que el Brand Footer en la base del Sidebar muestra la tarjeta Onyx y dispara AboutDialog."""
        sidebar = Sidebar()
        try:
            assert hasattr(sidebar, "brand_footer")
            assert isinstance(sidebar.brand_footer, QFrame)
            assert sidebar.brand_footer.cursor().shape() == Qt.CursorShape.PointingHandCursor

            assert f"SupraPDF {RELEASE_CODENAME} v{APP_VERSION}" in sidebar.lbl_brand_name.text()
            assert "● 100% Offline" in sidebar.lbl_brand_privacy.text()

            # Monitoreo de señal about_requested y apertura de AboutDialog
            signal_emitted = []
            sidebar.about_requested.connect(lambda: signal_emitted.append(True))

            about_dialog_opened = []

            class MockAboutDialog:
                def __init__(self, parent=None):
                    about_dialog_opened.append(True)

                def exec(self):
                    return 1

            monkeypatch.setattr("ui.about_dialog.AboutDialog", MockAboutDialog)

            # Simular clic en el brand_footer
            sidebar._on_brand_footer_clicked(None)

            assert len(signal_emitted) == 1, "La señal about_requested debió emitirse al hacer clic en el Brand Footer"
            # Si no hay receptores adicionales, open_about_dialog se llama como fallback
            sidebar.open_about_dialog()
            assert len(about_dialog_opened) >= 1, "AboutDialog debió instanciarse"
        finally:
            sidebar.close()

    def test_bottom_tab_style_has_border_bottom_none(self, qapp):
        """Verifica que el estilo QSS de las pestañas inferiores incluye 'border-bottom: none' (UX05)."""
        win = MainWindow()
        try:
            style = win.btn_website.styleSheet()
            assert "border-bottom: none" in style.lower(), "El estilo QSS debe fundirse en la base con border-bottom: none"
            assert "border-top: 1px solid" in style.lower()
        finally:
            win.close()

    def test_settings_gear_button_opens_settings_panel(self, qapp):
        """Verifica que el botón de engranaje fa5s.cog abre el panel de Configuración vía Lazy Loading."""
        win = MainWindow()
        try:
            # Estado inicial: SettingsPanel no instanciado
            assert win.lazy_factory.is_instantiated("settings") is False

            # Clic en el botón inferior de configuración
            win.btn_settings.click()

            # Ahora debe estar instanciado y ser el widget activo en el stack
            assert win.lazy_factory.is_instantiated("settings") is True
            sett_panel = win.stack.currentWidget()
            assert isinstance(sett_panel, SettingsPanel)

            # Los botones del sidebar documental deben deseleccionarse
            for btn in win.sidebar._buttons:
                assert btn.is_active() is False
        finally:
            win.close()
