"""
Popup flotante vectorial Onyx para QComboBox (Lote B4.4).

Reemplaza el contenedor nativo `QComboBoxPrivateContainer` + `setMask` por un
widget flotante `WA_TranslucentBackground` dibujado con `QPainter` y
`Antialiasing`, esquinas redondeadas limpias de 8 px, borde 1 px y separación
de 4 px respecto al `QComboBox` (sin solapamiento con el borde de foco verde).
"""

from __future__ import annotations

import time
import weakref
from typing import Optional

from PySide6.QtCore import QEvent, QModelIndex, QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QListView,
    QVBoxLayout,
    QWidget,
)

POPUP_GAP_PX = 4
CARD_RADIUS_PX = 8.0
CARD_PADDING_PX = 5
MIN_ROW_HEIGHT_PX = 30
SCROLLBAR_EXTRA_WIDTH_PX = 12

_POPUPS_BY_COMBO: weakref.WeakKeyDictionary[QComboBox, "OnyxComboPopup"] = weakref.WeakKeyDictionary()
_ACTIVE_POPUP_REF: Optional[weakref.ReferenceType["OnyxComboPopup"]] = None


def _is_qt_valid(obj) -> bool:
    if obj is None:
        return False
    try:
        import shiboken6
        return shiboken6.isValid(obj)
    except Exception:
        return True


def _get_popup_theme_colors(mode: Optional[str] = None) -> dict[str, str]:
    """Obtiene los tokens actuales de color del popup desde el motor de temas."""
    from utils.theme import get_resolved_theme, resolve_theme

    resolved = get_resolved_theme() if mode is None else resolve_theme(mode)
    if resolved == "light":
        return {
            "mode": "light",
            "bg": "#FFFFFF",
            "border": "#CBD5E1",
            "text": "#111827",
            "hover_bg": "#F1F5F9",
            "selected_bg": "#DCFCE7",
            "selected_text": "#15803D",
            "scroll_handle": "#CBD5E1",
            "scroll_hover": "#22C55E",
        }
    return {
        "mode": "dark",
        "bg": "#1E1E22",
        "border": "#27272A",
        "text": "#FFFFFF",
        "hover_bg": "#27272A",
        "selected_bg": "#143D2A",
        "selected_text": "#22C55E",
        "scroll_handle": "#3F3F46",
        "scroll_hover": "#22C55E",
    }


class OnyxComboPopup(QWidget):
    """
    Popup flotante reutilizable para cualquier QComboBox no editable.

    - Ventana frameless translúcida sin sombra nativa Win32.
    - Tarjeta redondeada de 8 px pintada con QPainter + Antialiasing (borde 1 px).
    - QListView transparente interno reutilizando directamente `combo.model()` y `combo.rootModelIndex()`.
    - Posicionado 4 px debajo del combo (o 4 px arriba si no cabe en `availableGeometry()`).
    """

    popup_closed = Signal()

    def __init__(self, combo: QComboBox, parent: Optional[QWidget] = None):
        owner = parent if parent is not None else combo
        super().__init__(
            owner,
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self._combo_ref: weakref.ReferenceType[QComboBox] = weakref.ref(combo)
        self._radius: float = CARD_RADIUS_PX
        self._colors: dict[str, str] = _get_popup_theme_colors()
        self._bg_color: QColor = QColor(self._colors["bg"])
        self._border_color: QColor = QColor(self._colors["border"])
        self._last_combo_toggle_close_ts: float = 0.0

        self.setObjectName("onyx_combo_popup")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoMouseReplay, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setStyleSheet("QWidget#onyx_combo_popup { background: transparent; border: none; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(CARD_PADDING_PX, CARD_PADDING_PX, CARD_PADDING_PX, CARD_PADDING_PX)
        layout.setSpacing(0)

        self.list_view = QListView(self)
        self.list_view.setObjectName("onyx_combo_popup_list")
        self.list_view.setFrameShape(QFrame.Shape.NoFrame)
        self.list_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list_view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.list_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.list_view.setMouseTracking(True)
        self.list_view.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.list_view.setAutoFillBackground(False)
        self.list_view.viewport().setAutoFillBackground(False)
        self.list_view.viewport().setStyleSheet("background: transparent; border: none;")

        from utils.theme import _NoFocusComboItemDelegate
        self.list_view.setItemDelegate(_NoFocusComboItemDelegate(self.list_view))

        self.list_view.clicked.connect(self._on_item_clicked)
        self.list_view.installEventFilter(self)

        layout.addWidget(self.list_view)
        self.apply_theme()

    # ── Propiedades e inspección ──────────────────────────────────────────────

    def combo(self) -> Optional[QComboBox]:
        c = self._combo_ref()
        return c if _is_qt_valid(c) else None

    def theme_colors(self) -> dict[str, str]:
        return dict(self._colors)

    def apply_theme(self, mode: Optional[str] = None) -> None:
        """Refresca en caliente los colores del popup desde el tema resuelto actual."""
        c = _get_popup_theme_colors(mode)
        self._colors = c
        self._bg_color = QColor(c["bg"])
        self._border_color = QColor(c["border"])

        self.list_view.setStyleSheet(f"""
            QListView#onyx_combo_popup_list {{
                background: transparent;
                border: none;
                outline: 0px;
                color: {c['text']};
                padding: 0px;
                margin: 0px;
            }}
            QListView#onyx_combo_popup_list::item {{
                background-color: transparent;
                color: {c['text']};
                border: none;
                outline: 0px;
                border-radius: 5px;
                padding: 6px 10px;
                min-height: 20px;
            }}
            QListView#onyx_combo_popup_list::item:hover {{
                background-color: {c['hover_bg']};
                color: {c['text']};
            }}
            QListView#onyx_combo_popup_list::item:selected {{
                background-color: {c['selected_bg']};
                color: {c['selected_text']};
            }}
            QListView#onyx_combo_popup_list::item:selected:hover {{
                background-color: {c['selected_bg']};
                color: {c['selected_text']};
            }}
            QListView#onyx_combo_popup_list QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 2px 0px 2px 2px;
                border-radius: 3px;
            }}
            QListView#onyx_combo_popup_list QScrollBar::handle:vertical {{
                background: {c['scroll_handle']};
                border-radius: 3px;
                min-height: 20px;
            }}
            QListView#onyx_combo_popup_list QScrollBar::handle:vertical:hover {{
                background: {c['scroll_hover']};
            }}
            QListView#onyx_combo_popup_list QScrollBar::add-line:vertical,
            QListView#onyx_combo_popup_list QScrollBar::sub-line:vertical,
            QListView#onyx_combo_popup_list QScrollBar::add-page:vertical,
            QListView#onyx_combo_popup_list QScrollBar::sub-page:vertical {{
                background: transparent;
                height: 0px;
            }}
        """)
        self.list_view.viewport().setStyleSheet("background: transparent; border: none;")
        self.update()

    # ── Apertura, cierre y sincronización ────────────────────────────────────

    def setPopupVisible(self, visible: bool) -> None:
        if visible:
            self.open_for_combo()
        else:
            self.close_popup()

    def open_for_combo(self) -> None:
        """Sincroniza modelo/selección/tema, posiciona con 4 px de separación y muestra el popup."""
        global _ACTIVE_POPUP_REF

        combo = self.combo()
        if combo is None or not combo.isEnabled() or combo.count() <= 0:
            return

        # Cerrar cualquier otro OnyxComboPopup abierto
        prev = get_active_combobox_popup()
        if prev is not None and prev is not self:
            prev.close_popup()

        # Garantizar que el popup nativo de Qt no quede abierto en paralelo
        try:
            native_view = combo.view()
            if native_view is not None and native_view.isVisible():
                QComboBox.hidePopup(combo)
        except Exception:
            pass

        # Refrescar tema en caliente
        self.apply_theme()

        # Reutilizar directamente el modelo y raíz del QComboBox
        model = combo.model()
        root_idx = combo.rootModelIndex()
        col = combo.modelColumn()

        self.list_view.setFont(combo.font())
        self.list_view.setIconSize(combo.iconSize())
        if self.list_view.model() is not model:
            self.list_view.setModel(model)
        self.list_view.setRootIndex(root_idx)
        self.list_view.setModelColumn(col)

        # Sincronizar selección actual
        curr_row = combo.currentIndex()
        if 0 <= curr_row < combo.count() and model is not None:
            curr_idx = model.index(curr_row, col, root_idx)
            if curr_idx.isValid():
                self.list_view.setCurrentIndex(curr_idx)
                self.list_view.scrollTo(curr_idx, QAbstractItemView.ScrollHint.PositionAtCenter)

        # Calcular dimensiones y posición respetando availableGeometry() y gap de 4 px
        self._reposition_for_combo(combo)

        _ACTIVE_POPUP_REF = weakref.ref(self)
        self.show()
        self.raise_()
        self.list_view.setFocus(Qt.FocusReason.PopupFocusReason)
        self.update()

    def close_popup(self, restore_focus: bool = False) -> None:
        """Cierra el popup limpiamente sin modificar la selección del combo."""
        if self.isVisible():
            self.hide()
        if restore_focus:
            combo = self.combo()
            if combo is not None and combo.isVisible() and combo.isEnabled():
                combo.setFocus(Qt.FocusReason.PopupFocusReason)

    def _compute_content_size(self, combo: QComboBox) -> tuple[int, int, bool]:
        """Calcula ancho ideal (>= combo.width()), alto ideal y si requiere scrollbar."""
        model = combo.model()
        root_idx = combo.rootModelIndex()
        col = combo.modelColumn()
        count = combo.count()
        max_visible = max(1, combo.maxVisibleItems())
        visible_rows = min(count, max_visible)
        needs_scroll = count > max_visible

        fm = self.list_view.fontMetrics()
        default_row_h = max(MIN_ROW_HEIGHT_PX, fm.height() + 14)
        icon_w = combo.iconSize().width() if not combo.iconSize().isEmpty() else 16

        max_item_w = 0
        total_h = 0
        for row in range(count):
            idx = model.index(row, col, root_idx) if model is not None else QModelIndex()
            text = idx.data(Qt.ItemDataRole.DisplayRole) if idx.isValid() else combo.itemText(row)
            text_str = "" if text is None else str(text)
            item_w = fm.horizontalAdvance(text_str) + 28
            deco = idx.data(Qt.ItemDataRole.DecorationRole) if idx.isValid() else None
            if deco is not None:
                item_w += icon_w + 8
            if item_w > max_item_w:
                max_item_w = item_w

            if row < visible_rows:
                hint_h = self.list_view.sizeHintForRow(row)
                total_h += max(default_row_h, hint_h if hint_h > 0 else default_row_h)

        hint_col_w = self.list_view.sizeHintForColumn(col)
        if hint_col_w > 0:
            max_item_w = max(max_item_w, hint_col_w + 16)

        chrome = 2 * CARD_PADDING_PX + 2
        extra_scroll = SCROLLBAR_EXTRA_WIDTH_PX if needs_scroll else 0
        width = max(combo.width(), max_item_w + chrome + extra_scroll)
        height = max(default_row_h + chrome, total_h + chrome)
        return width, height, needs_scroll

    def _reposition_for_combo(self, combo: QComboBox) -> None:
        """Posiciona el popup 4 px debajo del combo (o 4 px arriba si no cabe abajo)."""
        popup_w, popup_h, needs_scroll = self._compute_content_size(combo)

        combo_top_left = combo.mapToGlobal(QPoint(0, 0))
        combo_bottom_left = combo.mapToGlobal(QPoint(0, combo.height() + POPUP_GAP_PX))
        combo_center = combo.mapToGlobal(combo.rect().center())

        screen = (
            QGuiApplication.screenAt(combo_center)
            or combo.screen()
            or QGuiApplication.primaryScreen()
        )

        x = combo_bottom_left.x()
        y = combo_bottom_left.y()

        if screen is not None:
            avail = screen.availableGeometry()
            # Limitar ancho al área disponible de la pantalla
            if popup_w > avail.width():
                popup_w = avail.width()

            # Ajuste horizontal dentro de availableGeometry()
            if x + popup_w - 1 > avail.right():
                x = avail.right() - popup_w + 1
            if x < avail.left():
                x = avail.left()

            # Ajuste vertical: preferir abajo (+4 px); si no cabe, abrir arriba (-4 px)
            y_below = combo_bottom_left.y()
            space_below = avail.bottom() - y_below + 1
            space_above = (combo_top_left.y() - POPUP_GAP_PX) - avail.top()

            if popup_h <= space_below:
                y = y_below
            elif popup_h <= space_above:
                y = combo_top_left.y() - popup_h - POPUP_GAP_PX
            else:
                # No cabe completo ni arriba ni abajo: usar el lado con mayor altura disponible
                if space_below >= space_above:
                    popup_h = max(MIN_ROW_HEIGHT_PX + 2 * CARD_PADDING_PX + 2, space_below)
                    y = y_below
                else:
                    popup_h = max(MIN_ROW_HEIGHT_PX + 2 * CARD_PADDING_PX + 2, space_above)
                    y = max(avail.top(), combo_top_left.y() - popup_h - POPUP_GAP_PX)
                if not needs_scroll:
                    popup_w = min(avail.width(), popup_w + SCROLLBAR_EXTRA_WIDTH_PX)

        self.resize(int(popup_w), int(popup_h))
        self.move(int(x), int(y))

    # ── Selección y navegación por teclado ───────────────────────────────────

    def _is_row_selectable(self, row: int) -> bool:
        combo = self.combo()
        if combo is None or row < 0 or row >= combo.count():
            return False
        model = combo.model()
        if model is None:
            return True
        idx = model.index(row, combo.modelColumn(), combo.rootModelIndex())
        if not idx.isValid():
            return False
        flags = model.flags(idx)
        return bool(flags & Qt.ItemFlag.ItemIsEnabled) and bool(flags & Qt.ItemFlag.ItemIsSelectable)

    def _move_current_row(self, delta: int) -> None:
        combo = self.combo()
        if combo is None or combo.count() <= 0:
            return
        model = combo.model()
        if model is None:
            return
        curr_idx = self.list_view.currentIndex()
        row = curr_idx.row() if curr_idx.isValid() else combo.currentIndex()
        step = 1 if delta > 0 else -1
        candidate = row + step
        while 0 <= candidate < combo.count():
            if self._is_row_selectable(candidate):
                idx = model.index(candidate, combo.modelColumn(), combo.rootModelIndex())
                self.list_view.setCurrentIndex(idx)
                self.list_view.scrollTo(idx, QAbstractItemView.ScrollHint.EnsureVisible)
                return
            candidate += step

    def _move_to_edge(self, to_end: bool) -> None:
        combo = self.combo()
        if combo is None or combo.count() <= 0:
            return
        model = combo.model()
        if model is None:
            return
        rows = range(combo.count() - 1, -1, -1) if to_end else range(combo.count())
        for r in rows:
            if self._is_row_selectable(r):
                idx = model.index(r, combo.modelColumn(), combo.rootModelIndex())
                self.list_view.setCurrentIndex(idx)
                self.list_view.scrollTo(idx, QAbstractItemView.ScrollHint.EnsureVisible)
                return

    def _commit_index(self, index: QModelIndex) -> None:
        combo = self.combo()
        if combo is None or not index.isValid():
            self.close_popup()
            return
        row = index.row()
        if not self._is_row_selectable(row):
            return
        # Cerrar primero para que los slots conectados (p. ej. cambio de tema) vean estado limpio
        self.close_popup(restore_focus=True)
        combo.setCurrentIndex(row)
        try:
            combo.activated.emit(row)
            combo.textActivated.emit(combo.itemText(row))
        except Exception:
            pass

    def _on_item_clicked(self, index: QModelIndex) -> None:
        self._commit_index(index)

    def _handle_key_press(self, event) -> bool:
        key = event.key()
        mods = event.modifiers()

        if key == Qt.Key.Key_Escape or key == Qt.Key.Key_F4 or (
            key == Qt.Key.Key_Up and bool(mods & Qt.KeyboardModifier.AltModifier)
        ):
            self.close_popup(restore_focus=True)
            event.accept()
            return True

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            curr = self.list_view.currentIndex()
            if curr.isValid():
                self._commit_index(curr)
            else:
                self.close_popup(restore_focus=True)
            event.accept()
            return True

        if key == Qt.Key.Key_Down:
            self._move_current_row(1)
            event.accept()
            return True

        if key == Qt.Key.Key_Up:
            self._move_current_row(-1)
            event.accept()
            return True

        if key == Qt.Key.Key_Home:
            self._move_to_edge(to_end=False)
            event.accept()
            return True

        if key == Qt.Key.Key_End:
            self._move_to_edge(to_end=True)
            event.accept()
            return True

        if key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.close_popup()
            return False

        return False

    # ── Eventos Qt ───────────────────────────────────────────────────────────

    def eventFilter(self, obj, event) -> bool:
        if obj is self.list_view and event is not None and event.type() == QEvent.Type.KeyPress:
            if self._handle_key_press(event):
                return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event) -> None:
        if not self._handle_key_press(event):
            super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:
        pos = event.position().toPoint()
        if not self.rect().contains(pos):
            combo = self.combo()
            if combo is not None:
                global_pt = event.globalPosition().toPoint()
                if combo.rect().contains(combo.mapFromGlobal(global_pt)):
                    self._last_combo_toggle_close_ts = time.monotonic()
            self.close_popup()
            event.accept()
            return
        super().mousePressEvent(event)

    def hideEvent(self, event) -> None:
        global _ACTIVE_POPUP_REF
        if _ACTIVE_POPUP_REF is not None and _ACTIVE_POPUP_REF() is self:
            _ACTIVE_POPUP_REF = None
        super().hideEvent(event)
        self.popup_closed.emit()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        painter.setPen(QPen(self._border_color, 1.0))
        painter.setBrush(self._bg_color)
        painter.drawRoundedRect(rect, self._radius, self._radius)
        painter.end()


# ──────────────────────────────────────────────────────────────────────────────
# Helpers globales de integración para cualquier QComboBox no editable
# ──────────────────────────────────────────────────────────────────────────────

def get_combobox_popup(combo: QComboBox, create: bool = False) -> Optional[OnyxComboPopup]:
    """Obtiene (o crea bajo demanda) el OnyxComboPopup asociado a `combo`."""
    if not _is_qt_valid(combo) or not isinstance(combo, QComboBox):
        return None
    popup = _POPUPS_BY_COMBO.get(combo)
    if popup is not None and _is_qt_valid(popup):
        return popup
    if not create:
        return None
    popup = OnyxComboPopup(combo)
    _POPUPS_BY_COMBO[combo] = popup
    return popup


def get_active_combobox_popup() -> Optional[OnyxComboPopup]:
    """Retorna el OnyxComboPopup visible actualmente, o None."""
    global _ACTIVE_POPUP_REF
    if _ACTIVE_POPUP_REF is None:
        return None
    popup = _ACTIVE_POPUP_REF()
    if popup is None or not _is_qt_valid(popup) or not popup.isVisible():
        _ACTIVE_POPUP_REF = None
        return None
    return popup


def is_combobox_popup_visible(combo: QComboBox) -> bool:
    """Indica si `combo` tiene su OnyxComboPopup abierto."""
    popup = get_combobox_popup(combo, create=False)
    return bool(popup is not None and popup.isVisible())


def open_combobox_popup(combo: QComboBox) -> Optional[OnyxComboPopup]:
    """Abre el OnyxComboPopup para `combo` si está habilitado, no es editable y tiene ítems."""
    if not _is_qt_valid(combo) or not isinstance(combo, QComboBox):
        return None
    if not combo.isEnabled() or combo.isEditable() or combo.count() <= 0:
        return None
    popup = get_combobox_popup(combo, create=True)
    if popup is not None:
        popup.open_for_combo()
    return popup


def close_combobox_popup(combo: Optional[QComboBox] = None) -> None:
    """Cierra el OnyxComboPopup asociado a `combo`, o el popup activo si `combo` es None."""
    if combo is None:
        active = get_active_combobox_popup()
        if active is not None:
            active.close_popup()
        return
    popup = get_combobox_popup(combo, create=False)
    if popup is not None and popup.isVisible():
        popup.close_popup()


def handle_combobox_popup_event(combo: QComboBox, event: QEvent) -> bool:
    """
    Intercepta interacciones de apertura en QComboBox no editables para abrir
    OnyxComboPopup en lugar del QComboBoxPrivateContainer nativo de Qt.
    """
    if event is None or not _is_qt_valid(combo) or not isinstance(combo, QComboBox):
        return False

    et = event.type()

    if et in (QEvent.Type.Hide, QEvent.Type.EnabledChange):
        if not combo.isVisible() or not combo.isEnabled():
            close_combobox_popup(combo)
        return False

    if not combo.isEnabled() or combo.isEditable():
        return False

    if et == QEvent.Type.MouseButtonPress:
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        if combo.count() <= 0:
            return True

        existing = get_combobox_popup(combo, create=False)
        if existing is not None:
            if existing.isVisible():
                existing.close_popup(restore_focus=True)
                return True
            # Evitar rebote inmediato si Qt reenvió el clic que cerró el popup sobre el propio combo
            if (time.monotonic() - existing._last_combo_toggle_close_ts) < 0.15:
                existing._last_combo_toggle_close_ts = 0.0
                return True

        combo.setFocus(Qt.FocusReason.MouseFocusReason)
        open_combobox_popup(combo)
        event.accept()
        return True

    if et == QEvent.Type.MouseButtonDblClick:
        if event.button() == Qt.MouseButton.LeftButton:
            event.accept()
            return True
        return False

    if et == QEvent.Type.KeyPress:
        key = event.key()
        mods = event.modifiers()
        plain_mods = mods in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier)
        alt_only = mods == Qt.KeyboardModifier.AltModifier

        is_open_key = (
            (key in (Qt.Key.Key_Space, Qt.Key.Key_F4) and plain_mods)
            or (key in (Qt.Key.Key_Down, Qt.Key.Key_Up) and (plain_mods or alt_only))
        )
        if not is_open_key:
            return False

        if combo.count() <= 0:
            return True

        existing = get_combobox_popup(combo, create=False)
        if existing is not None and existing.isVisible():
            existing.close_popup(restore_focus=True)
            event.accept()
            return True

        open_combobox_popup(combo)
        event.accept()
        return True

    return False
