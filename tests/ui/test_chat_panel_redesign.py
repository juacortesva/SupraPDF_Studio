"""
Pruebas unitarias y de integración para el rediseño del Asistente IA (Sprint 9B - AI01 a AI04).
Cubre:
  - Onboarding Dialog (AI04): persistencia de QSettings y botón permanente de ayuda.
  - Attachment Dock (AI03): ubicación adyacente a entrada, visibilidad condicional, badge de páginas y remoción.
  - Suggestion Chips (AI03): eliminación de puntos suspensivos (...) y carga limpia.
  - Historial y búsqueda FTS5 (AI02): ChatThreadsWidget conectado a ChatRepository SQLite WAL.
  - Compatibilidad hacia atrás: importación desde ui.panels.chat_panel y ui.panels.ai_chat_panel.
"""
import os
import tempfile
from pathlib import Path
import pytest
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QPushButton, QLineEdit
import pymupdf as fitz

from ui.dialogs.ai_help_dialog import (
    AIHelpDialog, should_show_ai_onboarding, set_show_ai_onboarding
)
from ui.panels.ai_chat_panel import AIChatPanel, AttachmentDockWidget
from ui.panels.chat_panel import AIChatPanel as AliasAIChatPanel, AttachmentDockWidget as AliasDock
from ui.chat_threads_widget import ChatThreadsWidget
from core.database.chat_repository import ChatRepository


@pytest.fixture
def temp_pdf():
    """Genera un archivo PDF temporal con 3 páginas para pruebas de dock de adjuntos."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name

    doc = fitz.open()
    for i in range(3):
        page = doc.new_page(width=300, height=300)
        page.insert_text((50, 50), f"Página de prueba {i + 1}")
    doc.save(pdf_path)
    doc.close()

    yield pdf_path

    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass


@pytest.fixture
def temp_chat_repo():
    """Crea una base de datos SQLite temporal aislada para ChatRepository."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    repo = ChatRepository(db_path=db_path)
    yield repo

    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except OSError:
            pass


class TestAIOnboardingDialog:
    """Pruebas del cuadro de diálogo onboarding y persistencia de configuración (AI04)."""

    def test_onboarding_settings_persistence(self):
        """Verifica que la preferencia 'No volver a mostrar' se guarda en QSettings."""
        settings = QSettings("SupraPDF", "SupraPDF_Studio")
        original_val = settings.value("ai/show_onboarding", None)

        try:
            set_show_ai_onboarding(True)
            assert should_show_ai_onboarding() is True

            set_show_ai_onboarding(False)
            assert should_show_ai_onboarding() is False

            set_show_ai_onboarding(True)
            assert should_show_ai_onboarding() is True
        finally:
            if original_val is not None:
                settings.setValue("ai/show_onboarding", original_val)
            else:
                settings.remove("ai/show_onboarding")

    def test_dialog_instantiation_and_structure(self, qapp):
        """Valida que el diálogo se instancia con sus tarjetas y componentes de control."""
        from core.i18n import i18n
        i18n.set_language("es")
        set_show_ai_onboarding(True)
        dlg = AIHelpDialog()
        assert "Asistente IA" in dlg.windowTitle()
        assert hasattr(dlg, "chk_dont_show")
        assert hasattr(dlg, "btn_close")
        assert not dlg.chk_dont_show.isChecked()
        dlg.close()


class TestAttachmentDockWidget:
    """Pruebas del dock compacto de archivos adjuntos adyacente a la entrada de texto (AI03)."""

    def test_dock_initial_state_collapsed(self, qapp):
        """El dock debe iniciar colapsado/oculto cuando no hay archivo cargado."""
        dock = AttachmentDockWidget()
        assert not dock.isVisible()
        assert not dock.is_attached()
        assert dock.name_lbl.text() == "Sin archivo"

    def test_dock_set_file_shows_page_count_and_name(self, qapp, temp_pdf):
        """Al asociar un archivo PDF, el dock se vuelve visible y muestra badge con número de páginas."""
        dock = AttachmentDockWidget()
        dock.set_file(temp_pdf)

        assert dock.isVisible()
        assert dock.is_attached()
        assert Path(temp_pdf).name in dock.name_lbl.text()
        assert "3 págs" in dock.page_badge.text()
        assert dock.page_badge.isVisible()

    def test_dock_remove_file_emits_signal_and_hides(self, qapp, temp_pdf):
        """Al presionar el botón de eliminar, el dock se limpia, oculta y emite file_removed."""
        dock = AttachmentDockWidget()
        dock.set_file(temp_pdf)
        assert dock.isVisible()

        signal_received = []
        dock.file_removed.connect(lambda: signal_received.append(True))

        dock.btn_remove.click()

        assert len(signal_received) == 1
        assert not dock.isVisible()
        assert not dock.is_attached()
        assert dock.name_lbl.text() == ""


class TestSuggestionChipsCleanText:
    """Pruebas de limpieza tipográfica y ergonomía de chips sugeridos (AI03)."""

    def test_no_trailing_ellipses_in_chips(self, qapp, temp_chat_repo):
        """Verifica que ningún chip del Asistente IA contenga puntos suspensivos (...) al final."""
        panel = AIChatPanel(repository=temp_chat_repo)
        for btn in panel._chip_buttons:
            text = btn.text()
            assert not text.endswith("..."), f"El chip '{text}' contiene puntos suspensivos residuales"
            assert not text.endswith("…"), f"El chip '{text}' contiene el caracter elipsis residual"
        panel.close()

    def test_chip_click_inserts_clean_prompt(self, qapp, temp_chat_repo):
        """Hacer clic en un chip inserta el texto limpio en el campo de entrada sin puntos suspensivos."""
        panel = AIChatPanel(repository=temp_chat_repo)
        assert len(panel._chip_buttons) >= 4

        first_chip = panel._chip_buttons[0]
        first_chip.click()

        inserted_text = panel.txt_input.text()
        assert len(inserted_text) > 0
        assert not inserted_text.endswith("...")
        assert not inserted_text.endswith("…")
        panel.close()


class TestChatThreadsAndFTS5:
    """Pruebas de gestión de hilos y búsqueda FTS5 en el historial persistente (AI02)."""

    def test_threads_widget_crud_and_selection(self, qapp, temp_chat_repo):
        """Verifica creación, listado y selección de hilos en ChatThreadsWidget."""
        widget = ChatThreadsWidget(repository=temp_chat_repo)

        # Crear dos hilos
        id1 = widget.create_conversation("Análisis Financiero Q3")
        id2 = widget.create_conversation("Auditoría Forense Contrato")

        assert widget.list_widget.count() == 2

        selected_ids = []
        widget.conversation_selected.connect(lambda cid: selected_ids.append(cid))

        # Seleccionar el primer hilo
        widget.list_widget.setCurrentRow(1)
        widget._on_item_clicked(widget.list_widget.item(1))

        assert len(selected_ids) == 1
        assert selected_ids[0] in (id1, id2)
        widget.close()

    def test_threads_widget_fts5_search_filtering(self, qapp, temp_chat_repo):
        """Verifica filtrado en tiempo real con motor de búsqueda FTS5."""
        widget = ChatThreadsWidget(repository=temp_chat_repo)

        id1 = widget.create_conversation("Contrato confidencial de arrendamiento")
        id2 = widget.create_conversation("Reporte técnico de arquitectura")

        # Agregar mensaje específico con término indexable FTS5
        temp_chat_repo.add_message(id1, "user", "Por favor buscar la cláusula de confidencialidad penal")
        temp_chat_repo.add_message(id2, "user", "Optimizar la memoria RAM del visor PDF")

        # Filtrar por "confidencialidad"
        widget.search_input.setText("confidencialidad")
        assert widget.list_widget.count() == 1
        item_text = widget.list_widget.item(0).text()
        assert "Contrato confidencial" in item_text

        # Limpiar búsqueda restablece todos los hilos
        widget.search_input.clear()
        assert widget.list_widget.count() == 2
        widget.close()


class TestAIChatPanelIntegration:
    """Pruebas integrales del panel AIChatPanel y retrocompatibilidad de alias."""

    def test_panel_initial_state_clean_welcome(self, qapp, temp_chat_repo):
        """El panel arranca con bienvenida limpia erradicando el muro de texto (AI04)."""
        panel = AIChatPanel(repository=temp_chat_repo)
        assert hasattr(panel, "threads_widget")
        assert hasattr(panel, "attachment_dock")
        assert hasattr(panel, "btn_help")
        assert hasattr(panel, "btn_toggle_threads")

        # Verificar que el dock está oculto
        assert not panel.attachment_dock.isVisible()

        # Verificar bienvenida limpia en el layout de chat
        assert panel.chat_layout.count() >= 1
        panel.close()

    def test_panel_message_persistence_in_repo(self, qapp, temp_pdf, temp_chat_repo):
        """Los mensajes enviados por el usuario se guardan en ChatRepository."""
        panel = AIChatPanel(repository=temp_chat_repo)
        panel._load_file([temp_pdf])

        panel.txt_input.setText("Resume los aspectos clave")
        panel._on_send_clicked()

        assert panel._current_conversation_id is not None
        messages = panel.chat_repo.get_messages(panel._current_conversation_id)
        assert len(messages) >= 1
        assert messages[0]["role"] == "user"
        assert "Resume los aspectos clave" in messages[0]["content"]
        panel.close()


    def test_chips_responsive_grid_and_expanding(self, qapp, temp_chat_repo):
        """Verifica que los chips de sugerencia tengan política Expanding y ancho mínimo 0."""
        from PySide6.QtWidgets import QSizePolicy
        panel = AIChatPanel(repository=temp_chat_repo)
        assert len(panel._chip_buttons) >= 4
        for btn in panel._chip_buttons:
            assert btn.minimumWidth() == 0
            assert btn.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
        panel.close()
    def test_new_chat_button_unified_in_threads_widget(self, qapp, temp_pdf, temp_chat_repo):
        """Verifica que el botón de Nuevo Chat está unificado en threads_widget y no en la cabecera."""
        panel = AIChatPanel(repository=temp_chat_repo)
        panel.show()
        assert not hasattr(panel, "btn_new_chat")
        assert hasattr(panel.threads_widget, "btn_new_conversation")

        # Cargar archivo y simular estado activo
        panel._load_file([temp_pdf])
        assert panel.attachment_dock.is_attached()
        assert panel.attachment_dock.isVisible()

        # Iniciar nuevo chat desde create_new_chat()
        new_id = panel.create_new_chat()
        assert new_id is not None
        assert not panel.attachment_dock.is_attached()
        assert not panel.attachment_dock.isVisible()
        assert panel._current_file is None
        assert panel.chat_layout.count() >= 1

        conv = temp_chat_repo.get_conversation(new_id)
        assert conv is not None
        assert conv["title"] == "Nueva conversación"
        panel.close()

    def test_nlu_numbers_highlighting(self, temp_pdf):
        """Verifica que NLU reconoce 'resaltar de verde los números' y ejecuta highlight_numbers."""
        from core.nlu_agent import DynamicNLUParser
        from core.pdf.content_manipulator import highlight_numbers
        import pymupdf as fitz

        tasks = DynamicNLUParser.parse("resaltar de verde los números de este PDF")
        assert len(tasks) == 1
        t = tasks[0]
        assert t.action == "highlight"
        assert t.criterion == "numbers"
        assert t.color_name == "verde"

        # Aplicar highlight_numbers
        out_pdf = temp_pdf.replace(".pdf", "_num_annot.pdf")
        res = highlight_numbers(temp_pdf, out_pdf)
        assert "matches_count" in res
        assert os.path.exists(out_pdf)

        doc = fitz.open(out_pdf)
        assert len(doc) >= 1
        doc.close()
        if os.path.exists(out_pdf):
            os.remove(out_pdf)

    def test_nlu_ocr_intent_recognition(self):
        """Verifica que NLU reconoce solicitudes de OCR y digitalización."""
        from core.nlu_engine import LocalNLUEngine, get_intent_output_suggestion
        engine = LocalNLUEngine()
        res = engine.parse("por favor aplicar OCR a este documento")
        assert res.intent == "APPLY_OCR"
        assert res.confidence >= 0.90
        sug_stem, sug_ext = get_intent_output_suggestion(res.intent, "DocumentoEscaneado")
        assert sug_stem == "DocumentoEscaneado_OCR"
        assert sug_ext == ".pdf"

    def test_backwards_compatibility_module_alias(self):
        """Verifica que ui.panels.chat_panel exporta los mismos símbolos que ui.panels.ai_chat_panel."""
        assert AliasAIChatPanel is AIChatPanel
        assert AliasDock is AttachmentDockWidget
