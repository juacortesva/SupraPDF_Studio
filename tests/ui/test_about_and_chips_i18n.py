"""
Tests de internacionalización para AboutDialog y los chips de sugerencias del Asistente IA.
"""

import pytest
from PySide6.QtWidgets import QApplication

from ui.about_dialog import AboutDialog
from ui.panels.ai_chat_panel import AIChatPanel
from core.i18n import i18n


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def test_about_dialog_localization_and_retranslate(qapp):
    i18n.set_language("es")
    dlg = AboutDialog()
    assert "Acerca de" in dlg.windowTitle()
    assert "Versión" in dlg.ver_lbl.text()
    assert dlg.btn_info.text() == "Acerca de"
    assert "Licencia" in dlg.btn_license.text()
    assert "Términos" in dlg.btn_privacy.text()
    assert "Cerrar" in dlg.btn_close.text()

    # Cambiar dinámicamente a inglés
    i18n.set_language("en")
    assert "About" in dlg.windowTitle()
    assert "Version" in dlg.ver_lbl.text()
    assert dlg.btn_info.text() == "About"
    assert "License" in dlg.btn_license.text()
    assert "Terms" in dlg.btn_privacy.text()
    assert "Close" in dlg.btn_close.text()

    # Revertir a español
    i18n.set_language("es")
    assert "Acerca de" in dlg.windowTitle()
    assert "Versión" in dlg.ver_lbl.text()


def test_ai_chat_panel_chips_dynamic_localization(qapp):
    i18n.set_language("es")
    panel = AIChatPanel()
    assert panel.lbl_chips.text() == "Sugerencias rápidas:"
    es_labels = [btn.text() for btn in panel._chip_buttons]
    assert "Resume los puntos clave de este documento" in es_labels
    assert "¿Cuáles son las fechas y cifras más importantes?" in es_labels

    # Cambiar dinámicamente a inglés
    i18n.set_language("en")
    assert panel.lbl_chips.text() == "Quick suggestions:"
    en_labels = [btn.text() for btn in panel._chip_buttons]
    assert "Summarize key points of this document" in en_labels
    assert "What are the most important dates and figures?" in en_labels

    # Revertir a español
    i18n.set_language("es")
    assert panel.lbl_chips.text() == "Sugerencias rápidas:"
    assert "Resume los puntos clave de este documento" in [btn.text() for btn in panel._chip_buttons]
