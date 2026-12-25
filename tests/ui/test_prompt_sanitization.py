"""
Pruebas de validación quirúrgica para la suite legal, URL canónica,
títulos por defecto de hilos de chat y barra de archivo de salida en Asistente IA.
"""
import pytest
from PySide6.QtWidgets import QApplication
from core.config import GITHUB_REPO_URL, GITHUB_ISSUES_URL
from core.i18n import i18n, tr
from ui.about_dialog import AboutDialog
from ui.chat_threads_widget import ChatThreadsWidget
from ui.panels.ai_chat_panel import AIChatPanel


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def test_canonical_github_releases_url(qapp):
    """Verifica que la URL canónica de GitHub apunta estrictamente al repo de releases oficial."""
    assert GITHUB_REPO_URL == "https://github.com/juacortesva/suprapdf-studio-releases"
    assert GITHUB_ISSUES_URL == "https://github.com/juacortesva/suprapdf-studio-releases/issues"


def test_chat_thread_dynamic_default_titles(qapp):
    """Verifica que los títulos por defecto de conversaciones se adaptan al idioma activo."""
    widget = ChatThreadsWidget()
    
    # 1. Simular conversación con título por defecto en BD
    fake_conv = {"id": "test-c1", "title": "Nueva conversación", "is_pinned": False, "updated_at": "2026-10-29 12:00:00"}
    widget.repo.list_conversations = lambda limit=100: [fake_conv]

    # En español
    i18n.set_language("es")
    widget.refresh_list()
    assert widget.list_widget.count() == 1
    assert widget.list_widget.item(0).text() == "Nueva conversación"

    # En inglés
    i18n.set_language("en")
    assert widget.list_widget.item(0).text() == "New conversation"

    # En ruso
    i18n.set_language("ru")
    assert widget.list_widget.item(0).text() == "Новый диалог"

    # En francés
    i18n.set_language("fr")
    assert widget.list_widget.item(0).text() == "Nouvelle conversation"

    # En portugués
    i18n.set_language("pt")
    assert widget.list_widget.item(0).text() == "Nova conversa"

    # En chino
    i18n.set_language("zh")
    assert widget.list_widget.item(0).text() == "新对话"

    # Conversación con título personalizado NO debe alterarse
    custom_conv = {"id": "test-c2", "title": "Mi Caso Forense", "is_pinned": False, "updated_at": "2026-10-29 12:00:00"}
    widget.repo.list_conversations = lambda limit=100: [custom_conv]
    widget.refresh_list()
    assert widget.list_widget.item(0).text() == "Mi Caso Forense"

    # Revertir
    i18n.set_language("es")
    widget.close()


def test_ai_chat_panel_output_file_widget_localization(qapp):
    """Verifica la internacionalización de la barra de archivo de salida en AIChatPanel."""
    i18n.set_language("es")
    panel = AIChatPanel()
    assert panel.output_name_bar.lbl_label.text() == "Archivo de salida:"
    assert "Documento_Procesado" in panel.output_name_bar.name_input.text()

    # En inglés
    i18n.set_language("en")
    assert panel.output_name_bar.lbl_label.text() == "Output file:"
    assert "Processed_Document" in panel.output_name_bar.name_input.text()

    # En ruso
    i18n.set_language("ru")
    assert panel.output_name_bar.lbl_label.text() == "Выходной файл:"
    assert "Обработанный_документ" in panel.output_name_bar.name_input.text()

    # En francés
    i18n.set_language("fr")
    assert panel.output_name_bar.lbl_label.text() == "Fichier de sortie :"
    assert "Document_Traite" in panel.output_name_bar.name_input.text()

    # Revertir
    i18n.set_language("es")
    panel.close()


def test_about_dialog_legal_notices_and_no_verdant_residual(qapp):
    """Verifica los encabezados legales Onyx 1.1.0 y la purga de Verdant v1.0.3."""
    i18n.set_language("es")
    dlg = AboutDialog()
    
    # 1. Encabezado de autor y derechos
    assert "SupraPDF Studio v1.1.0 Onyx (2026) - Copyright (c) 2026 Juan Cortés" in dlg.author_lbl.text()

    # 2. Pestaña de Licencia GNU AGPL-3.0
    dlg._show_license()
    lic_text = dlg.browser.toPlainText()
    assert "SupraPDF Studio v1.1.0 Onyx (2026)" in lic_text
    assert "Copyright (c) 2026 Juan David Cortés Vaca" in lic_text
    assert "GNU AGPL-3.0" in lic_text
    assert "https://github.com/juacortesva/suprapdf-studio-releases" in lic_text

    # 3. Pestaña de Términos y Privacidad
    dlg._show_privacy()
    priv_text = dlg.browser.toPlainText()
    assert "SupraPDF Studio v1.1.0 Onyx (2026) - Copyright (c) 2026 Juan David Cortés Vaca" in priv_text
    assert "https://github.com/juacortesva/suprapdf-studio-releases" in priv_text

    # 4. Pestaña Novedades sin 'Versión 1.0.3 Verdant'
    dlg._show_whats_new()
    whats_new_html = dlg.browser.toHtml()
    assert "Versión 1.0.3 Verdant" not in whats_new_html

    dlg.close()
