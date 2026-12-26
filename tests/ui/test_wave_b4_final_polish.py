"""
Pruebas focalizadas para Lote B4 (cierre funcional de v1.1.2 "Onyx"):
  1. HistoryPanel: cancelar y confirmar "Limpiar Historial" sobre BD aislada,
     estado vacío, señal history_cleared -> HomePanel y manejo de errores.
  2. AIChatPanel (#16): colapsar/expandir panel lateral de Chats (botón cabecera y
     botón de barra lateral) aprovechando el ancho liberado y preservando adjuntos #15;
     burbuja de bienvenida inicial con actualización en caliente de tema y de idioma.
  3. Barrido i18n B4: paridad simétrica y valores no vacíos en los 6 locales/*.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QMessageBox

import core.history_repository as hr_module
from core.database.chat_repository import ChatRepository
from core.i18n import i18n
from ui.panels.ai_chat_panel import AIChatPanel, AIMessageBubble, UserMessageBubble
from ui.panels.history_panel import HistoryPanel
from ui.panels.home_panel import HomePanel, RecentActivityItem
from utils.theme import set_current_theme


@pytest.fixture
def isolated_chat_repo(tmp_path):
    db_path = str(tmp_path / "b4_chat_test.db")
    repo = ChatRepository(db_path=db_path)
    yield repo
    repo.close()


# ──────────────────────────────────────────────────────────────────────────────
# 1. HistoryPanel: Limpiar Historial (cancelar, confirmar, estado vacío y Home)
# ──────────────────────────────────────────────────────────────────────────────

class TestHistoryPanelClearHistory:
    """Verifica el flujo completo de 'Limpiar Historial' sobre la BD aislada de pytest."""

    def test_cancel_clear_history_preserves_records(self, qapp, monkeypatch):
        """Cancelar el diálogo de confirmación no elimina registros ni altera la tabla."""
        hr_module.history_repo.clear_history()
        hr_module.history_repo.add_record(tool_id="merge", output_path="doc1.pdf", status="SUCCESS")
        hr_module.history_repo.add_record(tool_id="split", output_path="doc2.pdf", status="SUCCESS")

        monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.No)

        panel = HistoryPanel()
        try:
            assert panel.table.rowCount() == 2
            assert panel.lbl_empty_state.isHidden() is True

            cleared_signals = []
            panel.history_cleared.connect(lambda: cleared_signals.append(True))

            panel.btn_clear.click()

            assert len(hr_module.history_repo.get_history(limit=20)) == 2
            assert panel.table.rowCount() == 2
            assert panel.lbl_empty_state.isHidden() is True
            assert cleared_signals == []
        finally:
            panel.close()
            hr_module.history_repo.clear_history()

    def test_confirm_clear_history_deletes_db_updates_ui_and_home_panel(self, qapp, monkeypatch):
        """Confirmar borra en SQLite, vacía la tabla, muestra estado vacío y refresca HomePanel."""
        orig_lang = i18n.current_language
        hr_module.history_repo.clear_history()
        hr_module.history_repo.add_record(tool_id="compress", output_path="a.pdf", status="SUCCESS")
        hr_module.history_repo.add_record(tool_id="security", output_path="b.pdf", status="SUCCESS")

        monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)

        home = HomePanel()
        panel = HistoryPanel()
        panel.history_cleared.connect(home.refresh_recent_activity)
        try:
            i18n.set_language("es")
            home.refresh_recent_activity()
            qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            qapp.processEvents()
            assert len(home.findChildren(RecentActivityItem)) == 2
            assert panel.table.rowCount() == 2
            assert "2" in panel.lbl_stats.text()

            panel.btn_clear.click()
            qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            qapp.processEvents()

            assert hr_module.history_repo.get_history(limit=20) == []
            assert panel.table.rowCount() == 0
            assert panel.lbl_stats.text() == "Operaciones registradas: 0"
            assert panel.lbl_empty_state.isHidden() is False
            assert panel.lbl_empty_state.text() == "No hay operaciones registradas en el historial."

            # HomePanel conectado refresca inmediatamente su Actividad Reciente
            assert len(home.findChildren(RecentActivityItem)) == 0

            # Retraducción actualiza el estado vacío
            i18n.set_language("en")
            assert panel.lbl_empty_state.text() == "No operations recorded in history."
        finally:
            panel.close()
            home.close()
            i18n.set_language(orig_lang)

    def test_clear_history_handles_repository_error_gracefully(self, qapp, monkeypatch):
        """Un fallo del repositorio muestra aviso localizado y no lanza excepción sin capturar."""
        monkeypatch.setattr(QMessageBox, "question", lambda *args, **kwargs: QMessageBox.StandardButton.Yes)
        warnings = []
        monkeypatch.setattr(QMessageBox, "warning", lambda _p, title, msg: warnings.append((title, msg)))
        monkeypatch.setattr(
            hr_module.history_repo,
            "clear_history",
            lambda: (_ for _ in ()).throw(RuntimeError("disk locked")),
        )

        panel = HistoryPanel()
        try:
            panel.btn_clear.click()
            assert len(warnings) == 1
            assert "disk locked" in warnings[0][1]
        finally:
            panel.close()


# ──────────────────────────────────────────────────────────────────────────────
# 2. AIChatPanel (#16): Colapsar/Expandir Chats + Burbuja bienvenida tema/i18n
# ──────────────────────────────────────────────────────────────────────────────

class TestAIChatPanelWaveB4:
    """Pruebas del colapso del panel lateral de Chats y actualización viva de la bienvenida."""

    def test_toggle_collapse_and_expand_threads_panel_reclaims_width(self, qapp, isolated_chat_repo):
        """Colapsar el panel de Chats libera ancho para el área conversacional y expandir lo restaura."""
        orig_lang = i18n.current_language
        panel = AIChatPanel(repository=isolated_chat_repo)
        try:
            i18n.set_language("es")
            panel.resize(1000, 680)
            panel.show()
            qapp.processEvents()

            # Estado inicial expandido
            assert panel.threads_widget.isHidden() is False
            assert panel.btn_toggle_threads.isChecked() is True
            initial_chat_w = panel.chat_pane.width()
            initial_threads_w = panel.threads_widget.width()
            assert initial_threads_w >= 200

            # Colapsar desde el botón de cabecera
            panel.btn_toggle_threads.click()
            qapp.processEvents()

            assert panel.threads_widget.isHidden() is True
            assert panel.btn_toggle_threads.isChecked() is False
            assert panel.chat_pane.width() > initial_chat_w
            assert panel.btn_send.isVisible() is True
            assert panel.txt_input.isVisible() is True
            assert panel.btn_toggle_threads.toolTip() == "Mostrar chats"

            # Re-expandir desde el botón de cabecera
            panel.btn_toggle_threads.click()
            qapp.processEvents()

            assert panel.threads_widget.isHidden() is False
            assert panel.btn_toggle_threads.isChecked() is True
            assert panel.threads_widget.width() >= 200
            assert panel.btn_toggle_threads.toolTip() == "Ocultar chats"

            # Colapsar usando el botón dedicado dentro de ChatThreadsWidget
            panel.threads_widget.btn_collapse.click()
            qapp.processEvents()
            assert panel.threads_widget.isHidden() is True
            assert panel.btn_toggle_threads.isChecked() is False
        finally:
            panel.close()
            i18n.set_language(orig_lang)

    def test_welcome_bubble_live_theme_switch_and_subsequent_messages(self, qapp, isolated_chat_repo):
        """Cambiar de tema en caliente actualiza la bienvenida y mensajes posteriores sin romper estilos."""
        panel = AIChatPanel(repository=isolated_chat_repo)
        try:
            panel.show()
            set_current_theme("dark", qapp)
            qapp.processEvents()

            bubbles = list(panel._iter_chat_bubbles())
            assert len(bubbles) == 1
            initial_welcome = bubbles[0]
            assert isinstance(initial_welcome, AIMessageBubble)
            assert initial_welcome._is_welcome is True
            assert "#16201D" in initial_welcome.styleSheet()
            assert "#22C55E" in initial_welcome.lbl_ai.styleSheet()

            # 1. Cambio en caliente oscuro -> claro -> oscuro sobre la burbuja de bienvenida inicial
            set_current_theme("light", qapp)
            qapp.processEvents()
            assert "#FFFFFF" in initial_welcome.styleSheet()
            assert "#0F172A" in initial_welcome.msg_lbl.styleSheet()
            assert "#15803D" in initial_welcome.lbl_ai.styleSheet()
            assert "#DCFCE7" in initial_welcome.badge.styleSheet()

            set_current_theme("dark", qapp)
            qapp.processEvents()
            assert "#16201D" in initial_welcome.styleSheet()
            assert "#22C55E" in initial_welcome.lbl_ai.styleSheet()

            # 2. Añadir mensajes posteriores (crea hilo activo) y verificar actualización conjunta
            panel._add_user_message("Analiza este PDF")
            reply = panel._add_ai_message("Análisis listo", intent_badge="RESUMEN")
            qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            qapp.processEvents()

            live_bubbles = list(panel._iter_chat_bubbles())
            ai_bubbles = [b for b in live_bubbles if isinstance(b, AIMessageBubble)]
            user_bubbles = [b for b in live_bubbles if isinstance(b, UserMessageBubble)]
            assert len(ai_bubbles) >= 2
            assert len(user_bubbles) == 1
            active_welcome = next(b for b in ai_bubbles if b._is_welcome)

            # Cambio en caliente a tema claro con todos los mensajes activos
            set_current_theme("light", qapp)
            qapp.processEvents()

            assert "#FFFFFF" in active_welcome.styleSheet()
            assert "#0F172A" in active_welcome.msg_lbl.styleSheet()
            assert "#15803D" in active_welcome.lbl_ai.styleSheet()
            assert "#FFFFFF" in reply.styleSheet()
            assert "#DCFCE7" in user_bubbles[0].styleSheet()

            # Regreso en caliente a tema oscuro
            set_current_theme("dark", qapp)
            qapp.processEvents()

            assert "#16201D" in active_welcome.styleSheet()
            assert "#16201D" in reply.styleSheet()
            assert "#143D2A" in user_bubbles[0].styleSheet()
        finally:
            panel.close()
            set_current_theme("dark", qapp)

    def test_welcome_bubble_and_chat_controls_retranslate_live(self, qapp, isolated_chat_repo):
        """Cambiar el idioma actualiza en vivo la burbuja de bienvenida, cabecera de Chats y tooltips."""
        orig_lang = i18n.current_language
        panel = AIChatPanel(repository=isolated_chat_repo)
        try:
            i18n.set_language("es")
            welcome = next(b for b in panel._iter_chat_bubbles() if isinstance(b, AIMessageBubble))
            assert "¿En qué puedo ayudarte hoy?" in welcome.msg_lbl.text()
            assert "Listo" in welcome.badge.text()
            assert "Asistente IA" in welcome.lbl_ai.text()
            assert panel.threads_widget.lbl_header.text() == "Chats"
            assert panel.btn_toggle_threads.toolTip() == "Ocultar chats"

            i18n.set_language("en")
            assert "How can I help you today?" in welcome.msg_lbl.text()
            assert "Ready" in welcome.badge.text()
            assert "AI Assistant" in welcome.lbl_ai.text()
            assert panel.threads_widget.lbl_header.text() == "Chats"
            assert panel.btn_toggle_threads.toolTip() == "Hide chats"

            i18n.set_language("fr")
            assert "Comment puis-je vous aider" in welcome.msg_lbl.text()
            assert "Prêt" in welcome.badge.text()
            assert panel.threads_widget.lbl_header.text() == "Discussions"
            assert panel.btn_toggle_threads.toolTip() == "Masquer les discussions"

            i18n.set_language("zh")
            assert panel.threads_widget.lbl_header.text() == "对话"
            assert panel.btn_toggle_threads.toolTip() == "隐藏对话"
        finally:
            panel.close()
            i18n.set_language(orig_lang)

    def test_left_anchored_toggle_and_icon_only_action_buttons(self, qapp, isolated_chat_repo):
        """Toggle de Chats anclado a la izquierda del área de chat y botones superiores solo-icono."""
        orig_lang = i18n.current_language
        panel = AIChatPanel(repository=isolated_chat_repo)
        try:
            i18n.set_language("es")
            panel.resize(1000, 680)
            panel.show()
            qapp.processEvents()

            # 1. Los tres botones superiores son solo-icono (sin texto visible) con icono, tooltip y accessibleName
            for btn in (panel.btn_toggle_threads, panel.btn_help, panel.btn_clear_chat):
                assert btn.text() == ""
                assert not btn.icon().isNull()
                assert btn.toolTip().strip() != ""
                assert btn.accessibleName() == btn.toolTip()

            # Ninguno usa "Historial" para no confundir con HistoryPanel
            assert "historial" not in panel.btn_toggle_threads.toolTip().lower()
            assert "limpiar" in panel.btn_clear_chat.toolTip().lower()

            # 2. Coherencia espacial: btn_toggle_threads está en el borde izquierdo de chat_pane
            toggle_x = panel.btn_toggle_threads.mapTo(panel.chat_pane, panel.btn_toggle_threads.rect().topLeft()).x()
            title_x = panel.lbl_title.mapTo(panel.chat_pane, panel.lbl_title.rect().topLeft()).x()
            help_x = panel.btn_help.mapTo(panel.chat_pane, panel.btn_help.rect().topLeft()).x()
            clear_x = panel.btn_clear_chat.mapTo(panel.chat_pane, panel.btn_clear_chat.rect().topLeft()).x()
            assert toggle_x < title_x < help_x < clear_x
            assert toggle_x <= 32

            # Al colapsar Chats, el toggle sigue anclado en el borde izquierdo del área de chat
            panel.btn_toggle_threads.click()
            qapp.processEvents()
            collapsed_toggle_x = panel.btn_toggle_threads.mapTo(panel, panel.btn_toggle_threads.rect().topLeft()).x()
            assert collapsed_toggle_x <= 32
            assert panel.btn_toggle_threads.toolTip() == "Mostrar chats"
        finally:
            panel.close()
            i18n.set_language(orig_lang)

    def test_long_conversation_title_elides_responsively_with_full_tooltip(self, qapp, isolated_chat_repo):
        """Títulos largos en la lista de Chats se eliden con '...' según el viewport y muestran tooltip completo."""
        long_title = (
            "Auditoría Forense Completa de Contratos Internacionales y Análisis Exhaustivo de Metadatos 2026"
        )
        isolated_chat_repo.create_conversation(title=long_title)

        panel = AIChatPanel(repository=isolated_chat_repo)
        try:
            panel.resize(960, 640)
            panel.show()
            panel.threads_widget.resize(210, 500)
            panel.threads_widget.refresh_list()
            qapp.processEvents()

            lw = panel.threads_widget.list_widget
            assert lw.count() == 1
            item = lw.item(0)
            assert long_title in item.toolTip()

            elided = panel.threads_widget.get_elided_display_text(0)
            assert elided != long_title
            assert elided.endswith("…") or elided.endswith("...")
            assert len(elided) < len(long_title)
        finally:
            panel.close()


# ──────────────────────────────────────────────────────────────────────────────
# 3. B4.1: Checkbox AIHelpDialog, Popups QComboBox y Tema Diferido en MainWindow
# ──────────────────────────────────────────────────────────────────────────────

class TestWaveB41PolishAndThemePerformance:
    """Verifica fondo transparente en checkbox, popups QComboBox y sincronización de tema diferida."""

    def test_ai_help_dialog_checkbox_has_transparent_background_both_themes(self, qapp):
        """El checkbox del diálogo '¿Qué puedo hacer?' no hereda caja opaca en tema oscuro ni claro."""
        from ui.dialogs.ai_help_dialog import AIHelpDialog
        from utils.theme import get_theme_stylesheet

        for mode in ("dark", "light"):
            qss = get_theme_stylesheet(mode)
            assert "background-color: transparent;" in qss
            set_current_theme(mode, qapp)
            dlg = AIHelpDialog()
            try:
                chk_ss = dlg.chk_dont_show.styleSheet()
                assert "background-color: transparent" in chk_ss
                assert "border: none" in chk_ss
                assert "QCheckBox::indicator" in chk_ss
            finally:
                dlg.close()
        set_current_theme("dark", qapp)

    def test_home_panel_and_main_window_light_mode_startup_contrast(self, qapp):
        """Arranque claro: HomePanel usa texto oscuro, fondo transparente en saludo y ámbar legible en frase splash."""
        from ui.main_window import MainWindow

        set_current_theme("light", qapp)
        win = MainWindow()
        try:
            win.show()
            qapp.processEvents()

            home = win.home_panel
            for lbl in (home.lbl_greeting, home.lbl_recent_tools, home.lbl_recent_section):
                ss = lbl.styleSheet()
                assert "#111827" in ss
                assert "#FFFFFF" not in ss
                assert "background: transparent" in ss
                assert "border: none" in ss
            assert "#B45309" in home.lbl_splash.styleSheet()
            assert "#FCD34D" not in home.lbl_splash.styleSheet()
            assert "#CBD5E1" in home.sep.styleSheet()
            assert "#F8FAFC" in home.container.styleSheet()

            # En modo oscuro, lbl_greeting conserva fondo transparente (sin banda sombreada) y splash mantiene amarillo
            set_current_theme("dark", qapp)
            qapp.processEvents()
            assert "background: transparent" in home.lbl_greeting.styleSheet()
            assert "border: none" in home.lbl_greeting.styleSheet()
            assert "#FCD34D" in home.lbl_splash.styleSheet()
        finally:
            win.close()
            set_current_theme("dark", qapp)

    def test_global_search_placeholder_translated_at_startup(self, qapp):
        """El placeholder del buscador global usa tr(...) desde el arranque inicial (sin quedar en español)."""
        from ui.main_window import MainWindow

        orig_lang = i18n.current_language
        i18n.set_language("pt")
        win = MainWindow()
        try:
            placeholder = win.header.search_input.placeholderText()
            assert placeholder != "Buscar herramienta o documento... (Ctrl+K)"
            assert "Ctrl+K" in placeholder
            assert "ferramenta" in placeholder.lower() or "documento" in placeholder.lower()
        finally:
            win.close()
            i18n.set_language(orig_lang)

    def test_onyx_combo_popup_opens_syncs_model_and_selects_in_both_themes(self, qapp):
        """Al abrir un QComboBox (oscuro/claro) aparece OnyxComboPopup con el mismo modelo, sin setMask ni popup nativo."""
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QComboBox
        import utils.theme as theme_mod
        from utils.theme import (
            configure_combobox_popup,
            get_theme_stylesheet,
            _NoFocusComboItemDelegate,
        )
        from ui.widgets.onyx_combo_popup import OnyxComboPopup, get_active_combobox_popup

        assert not hasattr(theme_mod, "_apply_rounded_popup_mask")

        expected_bg = {"dark": "#1E1E22", "light": "#FFFFFF"}
        expected_bdr = {"dark": "#27272A", "light": "#CBD5E1"}

        for mode in ("dark", "light"):
            set_current_theme(mode, qapp)
            qss = get_theme_stylesheet(mode)
            assert "QComboBoxPrivateContainer" not in qss

            combo = QComboBox()
            items = ["Opción A", "Opción B", "Opción C"]
            combo.addItems(items)
            combo.resize(200, 34)
            combo.move(80, 80)
            combo.show()
            configure_combobox_popup(combo)
            qapp.processEvents()

            changed_indices = []
            combo.currentIndexChanged.connect(changed_indices.append)

            QTest.mouseClick(combo, Qt.MouseButton.LeftButton)
            qapp.processEvents()

            popup = get_active_combobox_popup()
            assert isinstance(popup, OnyxComboPopup)
            assert popup.isVisible() is True
            assert popup.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground) is True
            flags = popup.windowFlags()
            assert bool(flags & Qt.WindowType.Popup)
            assert bool(flags & Qt.WindowType.FramelessWindowHint)
            assert bool(flags & Qt.WindowType.NoDropShadowWindowHint)

            # Sin setMask y sin dejar abierto el popup nativo de Qt
            assert popup.mask().isEmpty() is True
            assert combo.view().isVisible() is False

            # Colores de tema en caliente y delegado sin foco punteado
            colors = popup.theme_colors()
            assert colors["bg"] == expected_bg[mode]
            assert colors["border"] == expected_bdr[mode]
            assert isinstance(popup.list_view.itemDelegate(), _NoFocusComboItemDelegate)

            # Mismo modelo y mismos ítems que el QComboBox
            assert popup.list_view.model() is combo.model()
            assert popup.list_view.rootIndex() == combo.rootModelIndex()
            popup_items = [
                popup.list_view.model().index(r, combo.modelColumn(), combo.rootModelIndex()).data()
                for r in range(combo.count())
            ]
            assert popup_items == items

            # Geometría: ancho >= combo.width() y separación exacta de 4 px debajo del combo
            assert popup.width() >= combo.width()
            combo_bottom_y = combo.mapToGlobal(QPoint(0, combo.height())).y()
            assert popup.y() - combo_bottom_y == 4

            # Seleccionar el tercer ítem con clic actualiza currentIndex() y cierra el popup
            idx2 = combo.model().index(2, combo.modelColumn(), combo.rootModelIndex())
            rect2 = popup.list_view.visualRect(idx2)
            QTest.mouseClick(popup.list_view.viewport(), Qt.MouseButton.LeftButton, pos=rect2.center())
            qapp.processEvents()

            assert combo.currentIndex() == 2
            assert changed_indices == [2]
            assert popup.isVisible() is False
            combo.close()
        set_current_theme("dark", qapp)

    def test_onyx_combo_popup_flips_above_with_4px_gap_when_near_bottom(self, qapp):
        """Si no cabe debajo en availableGeometry(), OnyxComboPopup se abre exactamente 4 px arriba del combo."""
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QComboBox
        from ui.widgets.onyx_combo_popup import OnyxComboPopup, get_active_combobox_popup

        set_current_theme("dark", qapp)
        screen = QGuiApplication.primaryScreen()
        assert screen is not None
        avail = screen.availableGeometry()

        combo = QComboBox()
        combo.addItems(["Uno", "Dos", "Tres", "Cuatro", "Cinco"])
        combo.resize(180, 34)
        combo.move(avail.left() + 60, avail.bottom() - combo.height() - 6)
        combo.show()
        combo.setFocus()
        qapp.processEvents()

        QTest.keyClick(combo, Qt.Key.Key_Space)
        qapp.processEvents()

        popup = get_active_combobox_popup()
        assert isinstance(popup, OnyxComboPopup)
        assert popup.isVisible() is True
        assert popup.mask().isEmpty() is True
        assert combo.view().isVisible() is False

        combo_top_y = combo.mapToGlobal(QPoint(0, 0)).y()
        assert combo_top_y - (popup.y() + popup.height()) == 4

        combo.hidePopup()
        qapp.processEvents()
        assert popup.isVisible() is False
        combo.close()

    def test_onyx_combo_popup_escape_keyboard_nav_and_hide_popup(self, qapp):
        """Escape cierra sin cambiar la selección; teclado navega/confirma; setPopupVisible/hidePopup funcionan."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QComboBox
        from ui.widgets.onyx_combo_popup import get_active_combobox_popup, is_combobox_popup_visible

        set_current_theme("dark", qapp)
        combo = QComboBox()
        combo.addItems(["Primero", "Segundo", "Tercero"])
        combo.setCurrentIndex(1)
        combo.resize(180, 34)
        combo.move(100, 100)
        combo.show()
        combo.setFocus()
        qapp.processEvents()

        # 1. Abrir con Down, moverse y cancelar con Escape -> no cambia currentIndex
        QTest.keyClick(combo, Qt.Key.Key_Down)
        qapp.processEvents()
        popup = get_active_combobox_popup()
        assert popup is not None and popup.isVisible() is True
        assert popup.list_view.currentIndex().row() == 1

        QTest.keyClick(popup.list_view, Qt.Key.Key_Down)
        qapp.processEvents()
        assert popup.list_view.currentIndex().row() == 2

        QTest.keyClick(popup.list_view, Qt.Key.Key_Escape)
        qapp.processEvents()
        assert popup.isVisible() is False
        assert combo.currentIndex() == 1

        # 2. Abrir con F4, navegar con Home/End y confirmar con Return
        QTest.keyClick(combo, Qt.Key.Key_F4)
        qapp.processEvents()
        popup = get_active_combobox_popup()
        assert popup is not None and popup.isVisible() is True

        QTest.keyClick(popup.list_view, Qt.Key.Key_End)
        QTest.keyClick(popup.list_view, Qt.Key.Key_Return)
        qapp.processEvents()
        assert popup.isVisible() is False
        assert combo.currentIndex() == 2

        # 3. API setPopupVisible / hidePopup
        combo.setPopupVisible(True)
        qapp.processEvents()
        assert is_combobox_popup_visible(combo) is True
        assert combo.view().isVisible() is False

        combo.hidePopup()
        qapp.processEvents()
        assert is_combobox_popup_visible(combo) is False
        combo.close()

    def test_combobox_dropdown_is_transparent_and_preserves_rounded_border_both_themes(self, qapp):
        """QComboBox::drop-down es transparente, sin divisor vertical ni caja opaca que corte el borde en foco."""
        import re
        from PySide6.QtWidgets import QComboBox
        from utils.theme import get_theme_stylesheet

        for mode in ("dark", "light"):
            set_current_theme(mode, qapp)
            qss = get_theme_stylesheet(mode)

            m = re.search(r"QComboBox::drop-down\s*\{([^}]*)\}", qss)
            assert m is not None, f"Falta bloque QComboBox::drop-down en tema {mode}"
            dd_block = m.group(1)
            assert "subcontrol-origin: padding;" in dd_block
            assert "subcontrol-position: top right;" in dd_block
            assert "background-color: transparent;" in dd_block
            assert "border: none;" in dd_block
            assert "border-left: none;" in dd_block
            assert "border-left: 1px" not in dd_block

            # Ningún estado de ::drop-down debe pintar fondo opaco ni borde
            m_states = re.search(r"QComboBox::drop-down:hover[^{]*\{([^}]*)\}", qss)
            assert m_states is not None
            states_block = m_states.group(1)
            assert "background-color: transparent;" in states_block
            assert "border: none;" in states_block

            # Verificación renderizada en offscreen: en foco, el borde derecho continuo es verde (#22C55E)
            combo = QComboBox()
            combo.addItems(["Elemento con texto suficientemente largo", "Opción 2"])
            combo.resize(220, 34)
            combo.show()
            combo.setFocus()
            qapp.processEvents()

            im = combo.grab().toImage()
            right_edge = im.pixelColor(im.width() - 1, im.height() // 2)
            left_edge = im.pixelColor(0, im.height() // 2)
            # Ambos bordes laterales (izquierdo y derecho) deben ser continuos en verde foco
            assert right_edge.green() > right_edge.red() + 40
            assert left_edge.green() > left_edge.red() + 40
            combo.close()
        set_current_theme("dark", qapp)

    def test_deferred_theme_sync_updates_hidden_panels_on_show_and_avoids_qmenu_leak(self, qapp):
        """Paneles ocultos difieren update_theme y actualizan al mostrarse (incl. burbuja de bienvenida IA)."""
        from PySide6.QtWidgets import QMenu
        from ui.main_window import MainWindow

        set_current_theme("dark", qapp)
        win = MainWindow()
        try:
            win.show()
            ai_panel = win.lazy_factory.get_or_create("ai_assistant")
            hist_panel = win.lazy_factory.get_or_create("history")
            win.open_settings()
            qapp.processEvents()

            # Cambiar tema estando en SettingsPanel (ai_panel y hist_panel ocultos)
            set_current_theme("light", qapp)
            qapp.processEvents()

            assert ai_panel._theme_dirty is True
            assert hist_panel._theme_dirty is True

            # Navegar a AIChatPanel debe sincronizar tema y burbuja de bienvenida inmediatamente
            win.navigate_to_tool("ai_assistant")
            qapp.processEvents()
            assert ai_panel._theme_dirty is False
            welcome = next(b for b in ai_panel._iter_chat_bubbles() if isinstance(b, AIMessageBubble))
            assert "#FFFFFF" in welcome.styleSheet()
            assert "#0F172A" in welcome.msg_lbl.styleSheet()

            # Navegar a HistoryPanel debe sincronizar tema y NO filtrar QMenu huérfanos en recargas
            win.navigate_to_tool("history")
            qapp.processEvents()
            assert hist_panel._theme_dirty is False
            menus_before = len([c for c in hist_panel.children() if isinstance(c, QMenu)])
            hist_panel.load_history()
            hist_panel.load_history()
            menus_after = len([c for c in hist_panel.children() if isinstance(c, QMenu)])
            assert menus_after == menus_before == 0
        finally:
            win.close()
            set_current_theme("dark", qapp)


# ──────────────────────────────────────────────────────────────────────────────
# 3. Paridad de claves B4 en los 6 idiomas
# ──────────────────────────────────────────────────────────────────────────────

def test_b4_i18n_keys_symmetric_parity_all_6_locales():
    """Verifica que todas las nuevas claves B4 existan y sean no vacías en es/en/fr/pt/ru/zh."""
    langs = ["es", "en", "fr", "pt", "ru", "zh"]
    expected_keys = [
        ("panels", "history", "empty_state"),
        ("panels", "history", "clear_error_msg"),
        ("ai_assistant", "threads_title"),
        ("ai_assistant", "tooltip_collapse_threads"),
        ("ai_assistant", "tooltip_expand_threads"),
        ("ai_assistant", "tooltip_updated"),
        ("ai_assistant", "tooltip_match"),
        ("ai_chat_panel", "dialog_select_files"),
        ("ai_chat_panel", "filter_all_supported"),
        ("ai_chat_panel", "invalid_pdf_title"),
        ("ai_chat_panel", "risk_low"),
        ("ai_chat_panel", "risk_medium"),
        ("ai_chat_panel", "risk_high"),
        ("ai_chat_panel", "meta_author"),
        ("ai_chat_panel", "meta_creator"),
        ("ai_chat_panel", "meta_producer"),
        ("ai_chat_panel", "meta_modified"),
        ("ai_chat_panel", "fonts_detected"),
        ("ai_chat_panel", "fonts_none"),
        ("ai_chat_panel", "hidden_text_label"),
        ("ai_chat_panel", "hidden_text_alert"),
        ("ai_chat_panel", "hidden_text_none"),
        ("ai_chat_panel", "duplicates_label"),
        ("ai_chat_panel", "duplicates_found"),
        ("ai_chat_panel", "duplicates_none"),
        ("output_widget", "prefix_label"),
        ("output_widget", "dir_selected_btn"),
        ("output_widget", "dir_selected_tooltip"),
    ]

    for lang in langs:
        data = json.loads((Path("locales") / f"{lang}.json").read_text(encoding="utf-8"))
        for key_path in expected_keys:
            node = data
            for part in key_path:
                assert part in node, f"Falta clave {'.'.join(key_path)} en locales/{lang}.json"
                node = node[part]
            assert isinstance(node, str) and node.strip() != "", (
                f"Valor vacío para {'.'.join(key_path)} en locales/{lang}.json"
            )
