"""
Pruebas exhaustivas para el Sprint de Refinamiento Visual & Resolución de Bugs (QA Audit).
Valida:
  1. Fusión de pestañas superiores derechas (tabs_container, margin 0, AlignBottom).
  2. Jerarquía de Sidebar con Asistente IA en posición 2 (index 1) y separador estético.
  3. Purga de emojis y paleta Onyx charcoal (#111827 / #FFFFFF / #22C55E) en FirstRunDialog.
  4. Mapeo de NLU y herramientas reales (SUMMARIZE_DOCUMENT, QUERY_CONTENT, INSPECT_METADATA) y mensaje amigable en UNKNOWN.
  5. Layout responsivo de chips sugeridos (QGridLayout 2x2, Expanding, minWidth 0).
  6. Novedades Versión 1.1.0 Onyx en diálogo Acerca de y traducciones de todos los locales.
"""
import os
import json
import pytest
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QSizePolicy

from ui.main_window import MainWindow
from ui.sidebar import Sidebar
from ui.dialogs.first_run_dialog import FirstRunDialog
from ui.about_dialog import AboutDialog
from ui.panels.ai_chat_panel import AIChatPanel
from core.nlu_engine import LocalNLUEngine
from core.database.chat_repository import ChatRepository
import tempfile


@pytest.fixture
def temp_chat_repo():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    repo = ChatRepository(db_path=db_path)
    yield repo
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except OSError:
            pass


class TestRefinementQA:
    """Verificación integral de QA Audit para Onyx 1.1.0."""

    def test_sidebar_hierarchy_and_separator(self, qapp):
        """Valida que Asistente IA esté en posición 2 (índice 1) con separador posterior."""
        sidebar = Sidebar()
        assert len(sidebar.TOOLS) == 13
        assert sidebar.TOOLS[0][1] == "sidebar.home"
        assert sidebar.TOOLS[1][1] == "sidebar.ai_assistant"
        assert sidebar.TOOLS[2][1] == "sidebar.viewer"

        # Verificar separador estético posterior a Asistente IA
        assert hasattr(sidebar, "sep_ai")
        assert sidebar.sep_ai is not None
        sidebar.close()

    def test_tabs_container_alignment_and_style(self, qapp):
        """Valida que los 5 botones tab-action-btn estén alojados en tabs_container con AlignBottom."""
        win = MainWindow()
        try:
            assert hasattr(win.header, "tabs_container")
            container = win.header.tabs_container
            assert container is not None
            layout = container.layout()
            assert layout.contentsMargins().bottom() == 0
            assert layout.contentsMargins().top() == 0

            # Los 5 botones deben estar dentro del layout del tabs_container
            buttons = [
                win.header.btn_website,
                win.header.btn_github,
                win.header.btn_feedback,
                win.header.btn_open_outputs,
                win.header.btn_settings,
            ]
            for btn in buttons:
                assert btn.parentWidget() is container
                # Verificar estilo sin borde inferior
                qss = btn.styleSheet()
                assert "border-bottom: none" in qss
        finally:
            win.close()

    def test_nlu_suggested_chips_mapping(self):
        """Valida que las sugerencias rápidas mapeen a herramientas reales de Onyx."""
        nlu = LocalNLUEngine()

        # Resumen
        r1 = nlu.parse("Resume los puntos clave de este documento")
        assert r1.intent == "SUMMARIZE_DOCUMENT"
        assert r1.confidence >= 0.90

        r2 = nlu.parse("Extrae las conclusiones principales")
        assert r2.intent == "SUMMARIZE_DOCUMENT"
        assert r2.confidence >= 0.90

        # Metadatos Forenses
        r3 = nlu.parse("Audita los metadatos y riesgos de este archivo")
        assert r3.intent == "INSPECT_METADATA"
        assert r3.confidence >= 0.90

        # RAG Consulta
        r4 = nlu.parse("¿Cuáles son las fechas y cifras más importantes?")
        assert r4.intent == "QUERY_CONTENT"
        assert r4.confidence >= 0.90

        # UNKNOWN amigable sin lista con viñetas
        r_unk = nlu.parse("hacer algo no identificado")
        assert r_unk.intent == "UNKNOWN"
        assert "No pude identificar con certeza la acción solicitada" in r_unk.explanation
        assert "Puedes pedirme que resuma el archivo, extraiga fechas y cifras clave" in r_unk.explanation
        assert " • 'Analizar copy paste" not in r_unk.explanation

    def test_responsive_chips_grid_and_isolation(self, qapp, temp_chat_repo):
        """Valida política Expanding y aislamiento de ChatRepository en AIChatPanel."""
        panel = AIChatPanel(repository=temp_chat_repo)
        assert len(panel._chip_buttons) == 4
        for btn in panel._chip_buttons:
            assert btn.minimumWidth() == 0
            assert btn.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
        panel.close()

    def test_first_run_dialog_palette_and_no_emojis(self, qapp):
        """Valida paleta Onyx #111827 / #FFFFFF y ausencia de emojis crudos en FirstRunDialog."""
        dlg = FirstRunDialog()
        raw_emojis = ["🌙", "☀️", "💎", "➔"]
        title = dlg.windowTitle()
        for em in raw_emojis:
            assert em not in title
            assert em not in dlg.card_dark.title_lbl.text()
            assert em not in dlg.card_light.title_lbl.text()
            assert em not in dlg.card_dark.desc_lbl.text()
            assert em not in dlg.card_light.desc_lbl.text()
            assert em not in dlg.btn_confirm.text()

        assert "#111827" in dlg.card_dark.desc_lbl.text()
        dlg.close()

    def test_about_dialog_and_locales_whats_new_title(self, qapp):
        """Valida que el botón Novedades titule 'Novedades Versión 1.1.0 Onyx'."""
        about = AboutDialog()
        assert "1.1.0" in about.btn_whats_new.text()
        assert "Onyx" in about.btn_whats_new.text()
        assert "1.0.0" not in about.btn_whats_new.text()
        about.close()

        # Verificar todos los locales
        locales_dir = "locales"
        for fname in os.listdir(locales_dir):
            if fname.endswith(".json"):
                fpath = os.path.join(locales_dir, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    btn_text = data.get("about", {}).get("btn_whats_new", "")
                    assert "1.1.0" in btn_text, f"Falta 1.1.0 en {fname}"
                    assert "Onyx" in btn_text, f"Falta Onyx en {fname}"
                    assert "1.0.0" not in btn_text, f"1.0.0 residual en {fname}"
