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
from PySide6.QtCore import Qt, QSettings, QMimeData, QUrl, QPointF
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QPushButton, QLineEdit, QFileDialog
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
def temp_pdf_b():
    """Genera un segundo archivo PDF temporal de 2 páginas para pruebas multi-adjunto."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        pdf_path = f.name

    doc = fitz.open()
    for i in range(2):
        page = doc.new_page(width=300, height=300)
        page.insert_text((50, 50), f"Segundo PDF página {i + 1}")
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
        try:
            assert "Asistente IA" in dlg.windowTitle()
            assert hasattr(dlg, "chk_dont_show")
            assert hasattr(dlg, "btn_close")
            assert not dlg.chk_dont_show.isChecked()
        finally:
            dlg.close()
            dlg.deleteLater()
            qapp.processEvents()


class TestAttachmentDockWidget:
    """Pruebas del dock compacto de archivos adjuntos adyacente a la entrada de texto (AI03)."""

    def test_dock_initial_state_collapsed(self, qapp):
        """El dock debe iniciar colapsado/oculto cuando no hay archivo cargado."""
        dock = AttachmentDockWidget()
        try:
            assert not dock.isVisible()
            assert not dock.is_attached()
            assert dock.name_lbl.text() == "Sin archivo"
        finally:
            dock.close()
            dock.deleteLater()
            qapp.processEvents()

    def test_dock_set_file_shows_page_count_and_name(self, qapp, temp_pdf):
        """Al asociar un archivo PDF, el encabezado muestra el conteo sin duplicar el nombre y el chip muestra nombre y páginas."""
        dock = AttachmentDockWidget()
        try:
            dock.set_file(temp_pdf)

            assert dock.isVisible()
            assert dock.is_attached()
            assert "1" in dock.name_lbl.text()
            assert Path(temp_pdf).name not in dock.name_lbl.text()

            chips = dock.get_chip_widgets()
            assert len(chips) == 1
            assert Path(temp_pdf).name in chips[0].lbl_name.text()
            assert "3 págs" in chips[0].lbl_badge.text()
            assert chips[0].lbl_badge.isVisible()
        finally:
            dock.close()
            dock.deleteLater()
            qapp.processEvents()

    def test_dock_flow_layout_wraps_and_caps_height_at_two_rows(self, qapp, tmp_path):
        """Con múltiples adjuntos, FlowLayout desactiva scroll horizontal y acota la altura a <= 2 filas con scroll vertical."""
        files = []
        for idx in range(8):
            f = tmp_path / f"documento_prueba_largo_{idx + 1}.md"
            f.write_text(f"# Documento {idx + 1}\n", encoding="utf-8")
            files.append(str(f))

        dock = AttachmentDockWidget()
        try:
            dock.resize(420, 120)
            dock.set_file(files)
            dock.show()
            qapp.processEvents()

            assert "8" in dock.name_lbl.text()
            assert len(dock.get_chip_widgets()) == 8
            assert dock._chips_scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            assert dock._chips_scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded

            row_h = max(c.sizeHint().height() for c in dock.get_chip_widgets())
            max_expected_h = (row_h * 2) + dock._chips_layout.v_spacing + 12
            assert dock._chips_scroll.height() <= max_expected_h
        finally:
            dock.close()
            dock.deleteLater()
            qapp.processEvents()

    def test_dock_remove_file_emits_signal_and_hides(self, qapp, temp_pdf):
        """Al presionar el botón de eliminar, el dock se limpia, oculta y emite file_removed."""
        dock = AttachmentDockWidget()
        try:
            dock.set_file(temp_pdf)
            assert dock.isVisible()

            signal_received = []
            dock.file_removed.connect(lambda: signal_received.append(True))

            dock.btn_remove.click()

            assert len(signal_received) == 1
            assert not dock.isVisible()
            assert not dock.is_attached()
            assert dock.name_lbl.text() == ""
        finally:
            dock.close()
            dock.deleteLater()
            qapp.processEvents()


class TestSuggestionChipsCleanText:
    """Pruebas de limpieza tipográfica y ergonomía de chips sugeridos (AI03)."""

    def test_no_trailing_ellipses_in_chips(self, qapp, temp_chat_repo):
        """Verifica que ningún chip del Asistente IA contenga puntos suspensivos (...) al final."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            for btn in panel._chip_buttons:
                text = btn.text()
                assert not text.endswith("..."), f"El chip '{text}' contiene puntos suspensivos residuales"
                assert not text.endswith("…"), f"El chip '{text}' contiene el caracter elipsis residual"
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_chip_click_inserts_clean_prompt(self, qapp, temp_chat_repo):
        """Hacer clic en un chip inserta el texto limpio en el campo de entrada sin puntos suspensivos."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            assert len(panel._chip_buttons) >= 4

            first_chip = panel._chip_buttons[0]
            first_chip.click()

            inserted_text = panel.txt_input.text()
            assert len(inserted_text) > 0
            assert not inserted_text.endswith("...")
            assert not inserted_text.endswith("…")
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()


class TestChatThreadsAndFTS5:
    """Pruebas de gestión de hilos y búsqueda FTS5 en el historial persistente (AI02)."""

    def test_threads_widget_crud_and_selection(self, qapp, temp_chat_repo):
        """Verifica creación, listado y selección de hilos en ChatThreadsWidget."""
        widget = ChatThreadsWidget(repository=temp_chat_repo)
        try:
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
        finally:
            widget.close()
            widget.deleteLater()
            qapp.processEvents()

    def test_threads_widget_fts5_search_filtering(self, qapp, temp_chat_repo):
        """Verifica filtrado en tiempo real con motor de búsqueda FTS5."""
        widget = ChatThreadsWidget(repository=temp_chat_repo)
        try:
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
        finally:
            widget.close()
            widget.deleteLater()
            qapp.processEvents()


class TestAIChatPanelIntegration:
    """Pruebas integrales del panel AIChatPanel y retrocompatibilidad de alias."""

    def test_panel_initial_state_clean_welcome(self, qapp, temp_chat_repo):
        """El panel arranca con bienvenida limpia erradicando el muro de texto (AI04)."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            assert hasattr(panel, "threads_widget")
            assert hasattr(panel, "attachment_dock")
            assert hasattr(panel, "btn_help")
            assert hasattr(panel, "btn_toggle_threads")

            # Verificar que el dock está oculto
            assert not panel.attachment_dock.isVisible()

            # Verificar bienvenida limpia en el layout de chat
            assert panel.chat_layout.count() >= 1
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_panel_message_persistence_in_repo(self, qapp, temp_pdf, temp_chat_repo, monkeypatch):
        """Los mensajes enviados por el usuario se guardan en ChatRepository sin dejar workers vivos."""
        from core.worker import PDFWorker

        # Evitar que el test lance un QThread real contra el PDF temporal
        monkeypatch.setattr(PDFWorker, "start", lambda self, *args, **kwargs: None)

        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel._load_file([temp_pdf])

            panel.txt_input.setText("Resume los aspectos clave")
            panel._on_send_clicked()

            assert panel._current_conversation_id is not None
            messages = panel.chat_repo.get_messages(panel._current_conversation_id)
            assert len(messages) >= 1
            assert messages[0]["role"] == "user"
            assert "Resume los aspectos clave" in messages[0]["content"]
        finally:
            if getattr(panel, "_worker", None) is not None and panel._worker.isRunning():
                panel._worker.cancel()
                panel._worker.wait(2000)
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_chips_responsive_grid_and_expanding(self, qapp, temp_chat_repo):
        """Verifica que los chips de sugerencia tengan política Expanding y ancho mínimo 0."""
        from PySide6.QtWidgets import QSizePolicy
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            assert len(panel._chip_buttons) >= 4
            for btn in panel._chip_buttons:
                assert btn.minimumWidth() == 0
                assert btn.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()
    def test_new_chat_button_unified_in_threads_widget(self, qapp, temp_pdf, temp_chat_repo):
        """Verifica que el botón de Nuevo Chat está unificado en threads_widget y no en la cabecera."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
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
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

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


class TestMultiAttachmentAccumulationAndChips:
    """Pruebas de acumulación por clip/drag-and-drop, deduplicación y chips estilo Gmail con X individual."""

    def test_choose_file_accumulates_without_replacing(self, qapp, temp_pdf, temp_pdf_b, temp_chat_repo, monkeypatch):
        """Adjuntar archivo A y luego archivo B vía clip (_choose_file) conserva ambos en _current_files y dock."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()

            selections = iter([([temp_pdf], ""), ([temp_pdf_b], "")])
            monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: next(selections))

            panel._choose_file()
            assert panel._current_files == [temp_pdf]
            assert panel._current_file == temp_pdf
            assert len(panel.attachment_dock.get_chip_widgets()) == 1

            panel._choose_file()
            assert panel._current_files == [temp_pdf, temp_pdf_b]
            assert panel._current_file == temp_pdf
            assert panel.active_session_context["attached_files"] == [temp_pdf, temp_pdf_b]
            assert panel.attachment_dock.isVisible()
            assert len(panel.attachment_dock.get_chip_widgets()) == 2
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_choose_file_deduplicates_existing_attachment(self, qapp, temp_pdf, temp_chat_repo, monkeypatch):
        """Intentar adjuntar el mismo archivo A dos veces no genera duplicados."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()

            alt_case_path = temp_pdf.upper() if os.name == "nt" else temp_pdf
            selections = iter([([temp_pdf], ""), ([alt_case_path], "")])
            monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: next(selections))

            panel._choose_file()
            panel._choose_file()

            assert len(panel._current_files) == 1
            assert len(panel.attachment_dock.get_chip_widgets()) == 1
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_drop_event_accumulates_onto_existing_attachments(self, qapp, temp_pdf, temp_pdf_b, temp_chat_repo):
        """Arrastrar B cuando A ya está cargado conserva tanto A como B."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()
            panel._load_file([temp_pdf])

            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(temp_pdf_b)])
            drop_event = QDropEvent(
                QPointF(10, 10),
                Qt.DropAction.CopyAction,
                mime,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            panel.dropEvent(drop_event)

            assert drop_event.isAccepted()
            assert panel._current_files == [temp_pdf, temp_pdf_b]
            assert panel._current_file == temp_pdf
            assert len(panel.attachment_dock.get_chip_widgets()) == 2
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_individual_chip_close_removes_only_clicked_file(self, qapp, temp_pdf, temp_pdf_b, temp_chat_repo):
        """Click en X individual de A con [A, B] deja solo [B], actualiza _current_file y emite single_file_removed(A)."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()
            panel._load_file([temp_pdf, temp_pdf_b])

            emitted: list[str] = []
            panel.attachment_dock.single_file_removed.connect(lambda fp: emitted.append(fp))

            btn_close_a = panel.attachment_dock.get_chip_close_button(temp_pdf)
            assert btn_close_a is not None
            btn_close_a.click()

            assert emitted == [temp_pdf]
            assert panel._current_files == [temp_pdf_b]
            assert panel._current_file == temp_pdf_b
            assert panel.active_session_context["attached_files"] == [temp_pdf_b]
            assert panel.attachment_dock.isVisible()
            assert panel.attachment_dock.is_attached()
            assert len(panel.attachment_dock.get_chip_widgets()) == 1
            assert "1" in panel.attachment_dock.name_lbl.text()
            assert Path(temp_pdf_b).name not in panel.attachment_dock.name_lbl.text()
            assert Path(temp_pdf_b).name in panel.attachment_dock.get_chip_widgets()[0].lbl_name.text()
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_individual_chip_close_on_last_file_hides_dock(self, qapp, temp_pdf_b, temp_chat_repo):
        """Click en X individual del último archivo [B] vacía la lista, limpia _current_file y oculta el dock."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()
            panel._load_file([temp_pdf_b])

            btn_close_b = panel.attachment_dock.get_chip_close_button(temp_pdf_b)
            assert btn_close_b is not None
            btn_close_b.click()

            assert panel._current_files == []
            assert panel._current_file is None
            assert panel.active_session_context["attached_files"] == []
            assert not panel.attachment_dock.is_attached()
            assert not panel.attachment_dock.isVisible()
            assert len(panel.attachment_dock.get_chip_widgets()) == 0
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_global_btn_remove_clears_all_attachments(self, qapp, temp_pdf, temp_pdf_b, temp_chat_repo):
        """Click en btn_remove global con [A, B] limpia ambos archivos y oculta el dock."""
        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()
            panel._load_file([temp_pdf, temp_pdf_b])
            assert len(panel._current_files) == 2

            panel.attachment_dock.btn_remove.click()

            assert panel._current_files == []
            assert panel._current_file is None
            assert panel.active_session_context["attached_files"] == []
            assert not panel.attachment_dock.is_attached()
            assert not panel.attachment_dock.isVisible()
            assert len(panel.attachment_dock.get_chip_widgets()) == 0
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()

    def test_welcome_bubble_and_messages_update_theme_live(self, qapp, temp_chat_repo):
        """La burbuja de bienvenida y los mensajes ya renderizados cambian su estilo al alternar dark <-> light."""
        from ui.panels.ai_chat_panel import AIMessageBubble, UserMessageBubble

        panel = AIChatPanel(repository=temp_chat_repo)
        try:
            panel.show()

            # Añadir también una burbuja de usuario para verificar ambos tipos
            panel._add_user_message("Hola asistente")

            def _collect_bubbles():
                found = []
                for i in range(panel.chat_layout.count()):
                    item = panel.chat_layout.itemAt(i)
                    if not item:
                        continue
                    if item.widget() is not None and isinstance(item.widget(), (AIMessageBubble, UserMessageBubble)):
                        found.append(item.widget())
                    elif item.layout() is not None:
                        for j in range(item.layout().count()):
                            cw = item.layout().itemAt(j).widget()
                            if cw is not None and isinstance(cw, (AIMessageBubble, UserMessageBubble)):
                                found.append(cw)
                return found

            bubbles = _collect_bubbles()
            ai_bubbles = [b for b in bubbles if isinstance(b, AIMessageBubble)]
            user_bubbles = [b for b in bubbles if isinstance(b, UserMessageBubble)]
            assert len(ai_bubbles) >= 1
            assert len(user_bubbles) >= 1

            panel.update_theme("dark")
            assert "#16201D" in ai_bubbles[0].styleSheet()
            assert "#143D2A" in user_bubbles[0].styleSheet()

            panel.update_theme("light")
            assert "#FFFFFF" in ai_bubbles[0].styleSheet()
            assert "#DCFCE7" in user_bubbles[0].styleSheet()

            panel.update_theme("dark")
            assert "#16201D" in ai_bubbles[0].styleSheet()
            assert "#143D2A" in user_bubbles[0].styleSheet()
        finally:
            panel.close()
            panel.deleteLater()
            qapp.processEvents()
