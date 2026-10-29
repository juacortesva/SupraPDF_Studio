"""
Widget de panel lateral para gestión de hilos de chat y búsqueda FTS5 (Sprint 9B - AI02 / AI04).
Conectado a ChatRepository (SQLite WAL + disparadores automáticos FTS5).
"""
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QLabel,
    QMenu, QInputDialog, QMessageBox, QFrame
)
from PySide6.QtCore import Qt, Signal, QSize
import qtawesome as qta
from core.database.chat_repository import ChatRepository
from core.i18n import i18n, tr
from utils.theme import get_resolved_theme, TOOL_COLORS

ACCENT = TOOL_COLORS.get("ai_assistant", "#22C55E")


class ChatThreadsWidget(QWidget):
    """Panel lateral de historial de conversaciones con búsqueda FTS5 y operaciones ACID."""

    conversation_selected = Signal(str)  # conversation_id
    conversation_created = Signal(str)   # new conversation_id
    conversation_deleted = Signal(str)   # deleted conversation_id

    def __init__(self, repository: Optional[ChatRepository] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.repo = repository or ChatRepository()
        self._current_conv_id: Optional[str] = None
        self.setFixedWidth(240)

        self._setup_ui()
        self.refresh_list()
        self.update_theme(get_resolved_theme())
        i18n.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel lateral de hilos al cambiar de idioma."""
        self.btn_new_chat.setText(tr("ai_assistant.new_conversation", "+ Nueva Conversación"))
        self.search_input.setPlaceholderText(tr("ai_assistant.search_placeholder", "Buscar en historial..."))
        self.refresh_list(self.search_input.text() if hasattr(self, "search_input") else "")

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 1. Botón + Nueva Conversación
        self.btn_new_chat = QPushButton(tr("ai_assistant.new_conversation", "+ Nueva Conversación"))
        self.btn_new_conversation = self.btn_new_chat
        self.btn_new_chat.setIcon(qta.icon("fa5s.plus", color="#FFFFFF"))
        self.btn_new_chat.setMinimumHeight(34)
        self.btn_new_chat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new_chat.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: none;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9pt;
                font-weight: 600;
                padding: 4px 12px;
            }}
            QPushButton:hover {{
                background-color: #16A34A;
            }}
        """)
        self.btn_new_chat.clicked.connect(lambda: self.create_conversation())
        layout.addWidget(self.btn_new_chat)

        # 2. Barra de Búsqueda FTS5
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(tr("ai_assistant.search_placeholder", "Buscar en historial..."))
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedHeight(30)
        self.search_input.addAction(qta.icon("fa5s.search", color="#71717A"), QLineEdit.ActionPosition.LeadingPosition)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #18181B;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 8.5pt;
                padding: 2px 8px;
            }
            QLineEdit:focus {
                border: 1px solid #22C55E;
            }
        """)
        self.search_input.textChanged.connect(self._on_search_text_changed)
        layout.addWidget(self.search_input)

        # Separador sutil
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(sep)

        # 3. Lista de Conversaciones
        self.list_widget = QListWidget()
        self.list_widget.setFrameShape(QFrame.Shape.NoFrame)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: transparent;
                border: none;
                outline: none;
            }
            QListWidget::item {
                padding: 6px 8px;
                border-radius: 6px;
                color: #E4E4E7;
                font-size: 9pt;
            }
            QListWidget::item:hover {
                background-color: #27272A;
            }
            QListWidget::item:selected {
                background-color: #143D2A;
                color: #22C55E;
                font-weight: 600;
            }
        """)
        layout.addWidget(self.list_widget, 1)

    def refresh_list(self, query: str = ""):
        """Actualiza los hilos visibles consumiendo list_conversations o search_messages FTS5."""
        self.list_widget.clear()
        clean_q = query.strip()
        default_titles = {
            "nueva conversación", "nueva conversacion", "new conversation",
            "nouvelle conversation", "nova conversa", "новый диалог", "新对话"
        }

        if not clean_q:
            conversations = self.repo.list_conversations(limit=100)
            for conv in conversations:
                pin_icon = "📌 " if conv["is_pinned"] else ""
                raw_title = (conv.get("title") or "").strip()
                if not raw_title or raw_title.lower() in default_titles:
                    display_title = tr("ai_assistant.default_conversation_title", "Nueva conversación")
                else:
                    display_title = raw_title
                title = f"{pin_icon}{display_title}"
                item = QListWidgetItem(title)
                item.setData(Qt.ItemDataRole.UserRole, conv["id"])
                item.setToolTip(f"{display_title}\nActualizado: {conv['updated_at'][:19]}")
                if conv["is_pinned"]:
                    item.setIcon(qta.icon("fa5s.thumbtack", color=ACCENT))
                else:
                    item.setIcon(qta.icon("fa5s.comment-alt", color="#71717A"))
                self.list_widget.addItem(item)
                if conv["id"] == self._current_conv_id:
                    self.list_widget.setCurrentItem(item)
        else:
            # Búsqueda FTS5 en mensajes
            matches = self.repo.search_messages(clean_q, limit=50)
            seen_conv_ids = set()
            for m in matches:
                cid = m["conversation_id"]
                if cid in seen_conv_ids:
                    continue
                seen_conv_ids.add(cid)
                raw_title = (m.get("conversation_title") or "").strip()
                if not raw_title or raw_title.lower() in default_titles:
                    display_title = tr("ai_assistant.default_conversation_title", "Nueva conversación")
                else:
                    display_title = raw_title
                title = f"🔍 {display_title}"
                item = QListWidgetItem(title)
                item.setData(Qt.ItemDataRole.UserRole, cid)
                item.setToolTip(f"Coincidencia: {m['snippet']}")
                item.setIcon(qta.icon("fa5s.search", color=ACCENT))
                self.list_widget.addItem(item)

    def _on_search_text_changed(self, text: str):
        self.refresh_list(text)

    def _on_item_clicked(self, item: QListWidgetItem):
        conv_id = item.data(Qt.ItemDataRole.UserRole)
        if conv_id and conv_id != self._current_conv_id:
            self._current_conv_id = conv_id
            self.conversation_selected.emit(conv_id)

    def create_conversation(self, title: str = None) -> str:
        """Crea un nuevo hilo, lo selecciona y emite la señal."""
        default_title = tr("ai_assistant.default_conversation_title", "Nueva conversación")
        if isinstance(title, bool) or not title:
            title = default_title
        conv_id = self.repo.create_conversation(title=title)
        self._current_conv_id = conv_id
        self.refresh_list()
        self.conversation_created.emit(conv_id)
        self.conversation_selected.emit(conv_id)
        return conv_id

    def set_current_conversation_id(self, conv_id: str):
        self._current_conv_id = conv_id
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == conv_id:
                self.list_widget.setCurrentItem(item)
                break

    def get_current_conversation_id(self) -> Optional[str]:
        return self._current_conv_id

    def _show_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if not item:
            return

        conv_id = item.data(Qt.ItemDataRole.UserRole)
        conv = self.repo.get_conversation(conv_id)
        if not conv:
            return

        menu = QMenu(self)
        is_pinned = conv["is_pinned"]
        pin_text = tr("ai_assistant.unpin_conversation", "Desfijar de la parte superior") if is_pinned else tr("ai_assistant.pin_conversation", "Fijar al inicio")
        act_pin = menu.addAction(qta.icon("fa5s.thumbtack", color=ACCENT), pin_text)
        act_rename = menu.addAction(qta.icon("fa5s.edit", color="#38BDF8"), tr("ai_assistant.rename_conversation", "Renombrar conversación..."))
        act_delete = menu.addAction(qta.icon("fa5s.trash-alt", color="#EF4444"), tr("ai_assistant.delete_conversation", "Eliminar conversación"))

        chosen = menu.exec(self.list_widget.mapToGlobal(pos))
        if chosen == act_pin:
            self.repo.toggle_pin_conversation(conv_id)
            self.refresh_list(self.search_input.text())
        elif chosen == act_rename:
            new_title, ok = QInputDialog.getText(
                self,
                tr("ai_assistant.rename_dialog_title", "Renombrar Conversación"),
                tr("ai_assistant.rename_dialog_prompt", "Nuevo título:"),
                text=conv["title"]
            )
            if ok and new_title.strip():
                self.repo.update_conversation_title(conv_id, new_title.strip())
                self.refresh_list(self.search_input.text())
        elif chosen == act_delete:
            dialog_msg = tr(
                "ai_assistant.delete_dialog_msg",
                "¿Deseas eliminar definitivamente '{title}'?\nEsta acción no se puede deshacer."
            ).replace("{title}", conv["title"])
            res = QMessageBox.question(
                self,
                tr("ai_assistant.delete_dialog_title", "Eliminar Conversación"),
                dialog_msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if res == QMessageBox.StandardButton.Yes:
                self.repo.delete_conversation(conv_id)
                self.conversation_deleted.emit(conv_id)
                if self._current_conv_id == conv_id:
                    self._current_conv_id = None
                self.refresh_list(self.search_input.text())

    def update_theme(self, mode: str):
        if mode == "light":
            self.setStyleSheet("""
                ChatThreadsWidget {
                    background-color: #F8FAFC;
                    border-right: 1px solid #E2E8F0;
                }
            """)
            self.search_input.setStyleSheet("""
                QLineEdit {
                    background-color: #FFFFFF;
                    border: 1px solid #CBD5E1;
                    border-radius: 6px;
                    color: #0F172A;
                    font-size: 8.5pt;
                    padding: 2px 8px;
                }
                QLineEdit:focus {
                    border: 1px solid #22C55E;
                }
            """)
            self.list_widget.setStyleSheet("""
                QListWidget {
                    background-color: transparent;
                    border: none;
                    outline: none;
                }
                QListWidget::item {
                    padding: 6px 8px;
                    border-radius: 6px;
                    color: #334155;
                    font-size: 9pt;
                }
                QListWidget::item:hover {
                    background-color: #F1F5F9;
                }
                QListWidget::item:selected {
                    background-color: #DCFCE7;
                    color: #15803D;
                    font-weight: 600;
                }
            """)
        else:
            self.setStyleSheet("""
                ChatThreadsWidget {
                    background-color: #141416;
                    border-right: 1px solid #27272A;
                }
            """)
            self.search_input.setStyleSheet("""
                QLineEdit {
                    background-color: #18181B;
                    border: 1px solid #27272A;
                    border-radius: 6px;
                    color: #FFFFFF;
                    font-size: 8.5pt;
                    padding: 2px 8px;
                }
                QLineEdit:focus {
                    border: 1px solid #22C55E;
                }
            """)
            self.list_widget.setStyleSheet("""
                QListWidget {
                    background-color: transparent;
                    border: none;
                    outline: none;
                }
                QListWidget::item {
                    padding: 6px 8px;
                    border-radius: 6px;
                    color: #E4E4E7;
                    font-size: 9pt;
                }
                QListWidget::item:hover {
                    background-color: #27272A;
                }
                QListWidget::item:selected {
                    background-color: #143D2A;
                    color: #22C55E;
                    font-weight: 600;
                }
            """)
