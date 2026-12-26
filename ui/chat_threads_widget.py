"""
Widget de panel lateral para gestión de hilos de chat y búsqueda FTS5 (Sprint 9B - AI02 / AI04).
Conectado a ChatRepository (SQLite WAL + disparadores automáticos FTS5).
"""
from typing import Optional, List, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QLabel,
    QMenu, QInputDialog, QMessageBox, QFrame, QToolButton,
    QStyledItemDelegate, QStyleOptionViewItem, QStyle
)
from PySide6.QtCore import Qt, Signal, QSize, QRect, QRectF
from PySide6.QtGui import QColor, QPainter, QBrush, QFont
import qtawesome as qta
from core.database.chat_repository import ChatRepository
from core.i18n import i18n, tr
from utils.theme import get_resolved_theme, get_icon, TOOL_COLORS, configure_floating_menu

ACCENT = TOOL_COLORS.get("ai_assistant", "#22C55E")
ROLE_FULL_TITLE = Qt.ItemDataRole.UserRole + 1


class ChatThreadItemDelegate(QStyledItemDelegate):
    """Dibuja hilos de conversación con elisión responsiva (Qt.ElideRight) respecto al viewport real."""

    _PAD_X = 8
    _PAD_Y = 4
    _ICON_SIZE = 14
    _ICON_GAP = 8
    _RIGHT_GUTTER = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_dark = get_resolved_theme() == "dark"

    def set_dark(self, is_dark: bool):
        self._is_dark = bool(is_dark)

    def compute_available_text_width(self, option: QStyleOptionViewItem, has_icon: bool = True) -> int:
        row_w = option.rect.width()
        widget = option.widget
        if widget is not None and hasattr(widget, "viewport") and widget.viewport() is not None:
            vp_w = widget.viewport().width()
            if vp_w > 0:
                row_w = min(row_w, vp_w) if row_w > 0 else vp_w
        icon_reserve = (self._ICON_SIZE + self._ICON_GAP) if has_icon else 0
        avail = row_w - (self._PAD_X * 2) - icon_reserve - self._RIGHT_GUTTER
        return max(24, avail)

    @staticmethod
    def elide_title(text: str, font_metrics, avail_width: int) -> str:
        return font_metrics.elidedText(text or "", Qt.TextElideMode.ElideRight, max(24, avail_width))

    def sizeHint(self, option, index) -> QSize:
        widget = option.widget
        vw = widget.viewport().width() if widget is not None and hasattr(widget, "viewport") and widget.viewport() is not None else 180
        return QSize(max(60, vw), 34)

    def paint(self, painter: QPainter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        is_selected = bool(opt.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(opt.state & QStyle.StateFlag.State_MouseOver)

        bg_rect = QRectF(opt.rect).adjusted(1.0, 1.0, -1.0, -1.0)
        if is_selected:
            bg_col = QColor("#143D2A") if self._is_dark else QColor("#DCFCE7")
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(bg_col))
            painter.drawRoundedRect(bg_rect, 6.0, 6.0)
        elif is_hovered:
            bg_col = QColor("#27272A") if self._is_dark else QColor("#F1F5F9")
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(bg_col))
            painter.drawRoundedRect(bg_rect, 6.0, 6.0)

        has_icon = not opt.icon.isNull()
        x = opt.rect.left() + self._PAD_X
        if has_icon:
            iy = opt.rect.top() + (opt.rect.height() - self._ICON_SIZE) // 2
            icon_rect = QRect(x, iy, self._ICON_SIZE, self._ICON_SIZE)
            opt.icon.paint(painter, icon_rect, Qt.AlignmentFlag.AlignCenter)
            x += self._ICON_SIZE + self._ICON_GAP

        font = QFont(opt.font)
        font.setPointSizeF(9.0)
        font.setWeight(QFont.Weight.DemiBold if is_selected else QFont.Weight.Normal)
        painter.setFont(font)

        if is_selected:
            txt_col = QColor("#22C55E") if self._is_dark else QColor("#15803D")
        else:
            txt_col = QColor("#E4E4E7") if self._is_dark else QColor("#334155")
        painter.setPen(txt_col)

        avail_w = self.compute_available_text_width(opt, has_icon=has_icon)
        raw_text = opt.text or index.data(ROLE_FULL_TITLE) or ""
        elided = self.elide_title(raw_text, painter.fontMetrics(), avail_w)

        text_rect = QRect(x, opt.rect.top(), avail_w, opt.rect.height())
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextSingleLine,
            elided,
        )
        painter.restore()


class ChatThreadsWidget(QWidget):
    """Panel lateral de historial de conversaciones con búsqueda FTS5 y operaciones ACID."""

    conversation_selected = Signal(str)  # conversation_id
    conversation_created = Signal(str)   # new conversation_id
    conversation_deleted = Signal(str)   # deleted conversation_id
    collapse_requested = Signal()

    def __init__(self, repository: Optional[ChatRepository] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.repo = repository or ChatRepository()
        self._current_conv_id: Optional[str] = None
        self.setMinimumWidth(200)
        self.setMaximumWidth(360)
        self.resize(240, self.height())

        self._setup_ui()
        self.refresh_list()
        self.update_theme(get_resolved_theme())
        i18n.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel lateral de hilos al cambiar de idioma."""
        if hasattr(self, "lbl_header"):
            self.lbl_header.setText(tr("ai_assistant.threads_title", "Chats"))
        if hasattr(self, "btn_collapse"):
            tip = tr("ai_assistant.tooltip_collapse_threads", "Ocultar chats")
            self.btn_collapse.setToolTip(tip)
            self.btn_collapse.setAccessibleName(tip)
        self.btn_new_chat.setText(tr("ai_assistant.new_conversation", "+ Nueva Conversación"))
        self.search_input.setPlaceholderText(tr("ai_assistant.search_placeholder", "Buscar en historial..."))
        self.refresh_list(self.search_input.text() if hasattr(self, "search_input") else "")

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 0. Cabecera compacta del panel lateral de Chats con botón de contraer
        header_row = QHBoxLayout()
        header_row.setContentsMargins(2, 0, 0, 0)
        header_row.setSpacing(6)

        self.icon_header = QLabel()
        self.icon_header.setPixmap(get_icon("fa5s.comments", color=ACCENT).pixmap(14, 14))
        self.icon_header.setStyleSheet("background: transparent; border: none;")
        header_row.addWidget(self.icon_header)

        self.lbl_header = QLabel(tr("ai_assistant.threads_title", "Chats"))
        self.lbl_header.setStyleSheet("font-size: 9.5pt; font-weight: 700; color: #E4E4E7; background: transparent; border: none;")
        header_row.addWidget(self.lbl_header)
        header_row.addStretch()

        self.btn_collapse = QToolButton()
        self.btn_collapse.setObjectName("btn_collapse_threads")
        self.btn_collapse.setFixedSize(26, 26)
        self.btn_collapse.setIconSize(QSize(13, 13))
        self.btn_collapse.setCursor(Qt.CursorShape.PointingHandCursor)
        collapse_tip = tr("ai_assistant.tooltip_collapse_threads", "Ocultar chats")
        self.btn_collapse.setToolTip(collapse_tip)
        self.btn_collapse.setAccessibleName(collapse_tip)
        self.btn_collapse.clicked.connect(self.collapse_requested.emit)
        header_row.addWidget(self.btn_collapse)

        layout.addLayout(header_row)

        # 1. Botón + Nueva Conversación
        self.btn_new_chat = QPushButton(tr("ai_assistant.new_conversation", "+ Nueva Conversación"))
        self.btn_new_conversation = self.btn_new_chat
        self.btn_new_chat.setIcon(get_icon("fa5s.plus", color="#FFFFFF"))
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
        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(self.sep)

        # 3. Lista de Conversaciones (con elisión responsiva Qt.ElideRight y sin scroll horizontal)
        self.list_widget = QListWidget()
        self.list_widget.setFrameShape(QFrame.Shape.NoFrame)
        self.list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_widget.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list_widget.setUniformItemSizes(True)
        self.list_widget.setMouseTracking(True)
        self.item_delegate = ChatThreadItemDelegate(self.list_widget)
        self.list_widget.setItemDelegate(self.item_delegate)
        self.list_widget.verticalScrollBar().rangeChanged.connect(
            lambda _min, _max: self.list_widget.viewport().update()
        )
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: transparent;
                border: none;
                outline: none;
            }
        """)
        layout.addWidget(self.list_widget, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "list_widget") and self.list_widget.viewport() is not None:
            self.list_widget.scheduleDelayedItemsLayout()
            self.list_widget.viewport().update()

    def get_elided_display_text(self, index_or_row) -> str:
        """Retorna el texto visible elidido actual para un ítem de la lista (útil para UI y tests)."""
        if isinstance(index_or_row, int):
            idx = self.list_widget.model().index(index_or_row, 0)
        else:
            idx = index_or_row
        if not idx.isValid():
            return ""
        opt = QStyleOptionViewItem()
        opt.widget = self.list_widget
        opt.rect = self.list_widget.visualRect(idx)
        if opt.rect.width() <= 0 and self.list_widget.viewport() is not None:
            opt.rect = QRect(0, 0, self.list_widget.viewport().width(), 34)
        font = QFont(self.list_widget.font())
        font.setPointSizeF(9.0)
        opt.font = font
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(font)
        item = self.list_widget.item(idx.row())
        has_icon = item is not None and not item.icon().isNull()
        avail_w = self.item_delegate.compute_available_text_width(opt, has_icon=has_icon)
        raw_text = item.text() if item is not None else (idx.data(ROLE_FULL_TITLE) or "")
        return self.item_delegate.elide_title(raw_text, fm, avail_w)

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
                item.setData(ROLE_FULL_TITLE, display_title)
                updated_lbl = tr("ai_assistant.tooltip_updated", "Actualizado: {date}").format(
                    date=conv["updated_at"][:19]
                )
                item.setToolTip(f"{display_title}\n{updated_lbl}")
                if conv["is_pinned"]:
                    item.setIcon(get_icon("fa5s.thumbtack", color=ACCENT))
                else:
                    item.setIcon(get_icon("fa5s.comment-alt", color="#71717A"))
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
                item.setData(ROLE_FULL_TITLE, display_title)
                match_lbl = tr("ai_assistant.tooltip_match", "Coincidencia: {snippet}").format(snippet=m["snippet"])
                item.setToolTip(f"{display_title}\n{match_lbl}")
                item.setIcon(get_icon("fa5s.search", color=ACCENT))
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
        configure_floating_menu(menu)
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
        is_light = mode == "light"
        if hasattr(self, "item_delegate"):
            self.item_delegate.set_dark(not is_light)
        if is_light:
            self.setStyleSheet("""
                ChatThreadsWidget {
                    background-color: #F8FAFC;
                    border-right: 1px solid #E2E8F0;
                }
            """)
            if hasattr(self, "lbl_header"):
                self.lbl_header.setStyleSheet("font-size: 9.5pt; font-weight: 700; color: #0F172A; background: transparent; border: none;")
            if hasattr(self, "icon_header"):
                self.icon_header.setPixmap(get_icon("fa5s.comments", color="#16A34A").pixmap(14, 14))
            if hasattr(self, "btn_collapse"):
                self.btn_collapse.setIcon(get_icon("fa5s.chevron-left", color="#475569"))
                self.btn_collapse.setStyleSheet("""
                    QToolButton {
                        background-color: transparent;
                        border: 1px solid transparent;
                        border-radius: 6px;
                        padding: 0px;
                    }
                    QToolButton:hover {
                        background-color: #E2E8F0;
                        border-color: #22C55E;
                    }
                """)
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #E2E8F0; max-height: 1px; border: none;")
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
            """)
        else:
            self.setStyleSheet("""
                ChatThreadsWidget {
                    background-color: #141416;
                    border-right: 1px solid #27272A;
                }
            """)
            if hasattr(self, "lbl_header"):
                self.lbl_header.setStyleSheet("font-size: 9.5pt; font-weight: 700; color: #F4F4F5; background: transparent; border: none;")
            if hasattr(self, "icon_header"):
                self.icon_header.setPixmap(get_icon("fa5s.comments", color=ACCENT).pixmap(14, 14))
            if hasattr(self, "btn_collapse"):
                self.btn_collapse.setIcon(get_icon("fa5s.chevron-left", color="#94A3B8"))
                self.btn_collapse.setStyleSheet("""
                    QToolButton {
                        background-color: transparent;
                        border: 1px solid transparent;
                        border-radius: 6px;
                        padding: 0px;
                    }
                    QToolButton:hover {
                        background-color: #27272A;
                        border-color: #22C55E;
                    }
                """)
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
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
            """)
        if self.list_widget.viewport() is not None:
            self.list_widget.viewport().update()
