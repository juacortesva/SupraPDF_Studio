"""
Tooltip propio de SupraPDF Studio (v1.1.0 Onyx).

Problema que resuelve
---------------------
``QToolTip`` nativo se crea como *hijo del widget* que lo origina. Cualquier ``setStyleSheet`` local
sin selector (p. ej. ``"background: #000; color: #94A3B8"``) se hereda en el tooltip y anula tanto la regla
global ``QToolTip { ... }`` como la ``QPalette``. Además, en Windows la ventana nativa del tooltip es
rectangular, por lo que ``border-radius`` deja esquinas cuadradas opacas.

Solución
--------
Un ``QObject`` instalado como *event filter* de la aplicación intercepta ``QEvent.ToolTip`` y muestra
``SupraToolTip``: ventana de nivel superior (sin padre → no hereda estilos), con fondo translúcido y
rectángulo redondeado pintado manualmente con los colores del tema (``utils.theme.get_tooltip_colors``).
"""

from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, QSize, Qt, QTimer, QObject
from PySide6.QtGui import (
    QAbstractTextDocumentLayout, QColor, QFont, QGuiApplication, QPainter, QPalette, QPen, QTextDocument,
)
from PySide6.QtWidgets import QAbstractItemView, QApplication, QToolTip, QWidget

_PAD_X = 10
_PAD_Y = 6
_RADIUS = 6.0
_MAX_TEXT_WIDTH = 380
_CURSOR_OFFSET = QPoint(2, 20)
_RICH_TEXT_RE = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>|&[a-zA-Z#0-9]+;")


class SupraToolTip(QWidget):
    """Tooltip de nivel superior, translúcido, con esquinas redondeadas reales y colores del tema."""

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setObjectName("supra_tooltip")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        # Estilo local mínimo: evita que el QSS global `QWidget { background-color }` pinte el fondo.
        self.setStyleSheet("background: transparent; border: none;")

        self._doc = QTextDocument(self)
        self._doc.setDocumentMargin(0)
        self._bg = QColor("#111827")
        self._fg = QColor("#F8FAFC")
        self._border = QColor("#374151")
        self._text = ""

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    # ── API ────────────────────────────────────────────────────────────────
    def text(self) -> str:
        return self._text

    def colors(self) -> tuple[str, str, str]:
        return self._bg.name().upper(), self._fg.name().upper(), self._border.name().upper()

    def show_text(self, text: str, global_pos: QPoint, msecs: int = 0):
        """Muestra `text` junto a `global_pos`. `msecs=0` → duración automática según longitud."""
        from utils.theme import get_tooltip_colors  # import diferido: evita ciclos

        bg, fg, border = get_tooltip_colors()
        self._bg, self._fg, self._border = QColor(bg), QColor(fg), QColor(border)
        self._text = text

        font = QToolTip.font()
        if font.family() == "" or font.pointSizeF() <= 0:
            font = QFont("Segoe UI", 9)
        self._doc.setDefaultFont(font)
        if _RICH_TEXT_RE.search(text):
            self._doc.setHtml(text)
        else:
            self._doc.setPlainText(text)

        self._doc.setTextWidth(-1)
        if self._doc.idealWidth() > _MAX_TEXT_WIDTH:
            self._doc.setTextWidth(_MAX_TEXT_WIDTH)
        else:
            self._doc.setTextWidth(self._doc.idealWidth() + 1)

        doc_size = self._doc.size()
        self.resize(
            int(doc_size.width()) + 2 * _PAD_X + 2,
            int(doc_size.height()) + 2 * _PAD_Y + 2,
        )
        self.move(self._clamped_position(global_pos + _CURSOR_OFFSET))
        self.show()
        self.raise_()
        self.update()

        duration = msecs if msecs > 0 else 10000 + 40 * len(text)
        self._hide_timer.start(duration)

    def _clamped_position(self, pos: QPoint) -> QPoint:
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        if screen is None:
            return pos
        area = screen.availableGeometry()
        x = min(max(pos.x(), area.left()), area.right() - self.width())
        y = pos.y()
        if y + self.height() > area.bottom():
            y = pos.y() - self.height() - 28  # sobre el cursor
        return QPoint(x, max(y, area.top()))

    # ── pintado ────────────────────────────────────────────────────────────
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(self._border, 1))
        p.setBrush(self._bg)
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0), _RADIUS, _RADIUS)

        p.translate(_PAD_X + 1, _PAD_Y + 1)
        ctx = QAbstractTextDocumentLayout.PaintContext()
        ctx.palette.setColor(QPalette.ColorRole.Text, self._fg)
        self._doc.documentLayout().draw(p, ctx)
        p.end()


class TooltipManager(QObject):
    """Event filter global que sustituye el tooltip nativo por `SupraToolTip`."""

    _HIDE_EVENTS = (
        QEvent.Type.Leave,
        QEvent.Type.MouseButtonPress,
        QEvent.Type.MouseButtonDblClick,
        QEvent.Type.KeyPress,
        QEvent.Type.Wheel,
        QEvent.Type.WindowDeactivate,
    )

    def __init__(self, app: QApplication):
        super().__init__(app)
        self.tip = SupraToolTip()
        self._owner: Optional[QWidget] = None
        app.installEventFilter(self)
        app.aboutToQuit.connect(self.tip.close)

    def hide(self):
        self._owner = None
        if self.tip.isVisible():
            self.tip.hide()

    def eventFilter(self, obj, event):
        et = event.type()

        if et == QEvent.Type.ToolTip and isinstance(obj, QWidget):
            if obj.window() is self.tip:
                return False
            # Replica la propagación nativa: si el widget no tiene tooltip, se consulta al padre.
            owner = obj
            while owner is not None and not owner.toolTip():
                owner = owner.parentWidget()
            if owner is None:
                parent = obj.parentWidget()
                if isinstance(parent, QAbstractItemView) and obj is parent.viewport():
                    idx = parent.indexAt(event.pos())
                    if idx.isValid():
                        tip_text = idx.data(Qt.ItemDataRole.ToolTipRole)
                        if isinstance(tip_text, str) and tip_text:
                            self._owner = obj
                            self.tip.show_text(tip_text, event.globalPos())
                            return True
                    self.hide()
                return False  # QTabBar, QMenu u otras vistas sin tooltip mantienen comportamiento nativo
            self._owner = owner
            self.tip.show_text(owner.toolTip(), event.globalPos())
            return True

        if et in self._HIDE_EVENTS:
            if self.tip.isVisible():
                self.hide()
        elif et == QEvent.Type.Hide and obj is self._owner:
            self.hide()
        return False


_manager: Optional[TooltipManager] = None


def install_tooltip_manager(app: Optional[QApplication] = None) -> Optional[TooltipManager]:
    """Instala (una sola vez por QApplication) el tooltip propio. Idempotente."""
    global _manager
    app = app or QApplication.instance()
    if app is None:
        return None
    try:
        import shiboken6
        if _manager is not None and shiboken6.isValid(_manager) and _manager.parent() is app:
            return _manager
    except Exception:
        pass
    _manager = TooltipManager(app)
    return _manager


def get_tooltip_manager() -> Optional[TooltipManager]:
    return _manager


def show_message(widget: QWidget, text: str, msecs: int = 2500):
    """Notificación efímera tipo toast anclada a `widget` (usa el tooltip propio, estilo del tema)."""
    manager = install_tooltip_manager()
    if manager is None or widget is None:
        return
    anchor = widget.mapToGlobal(QPoint(widget.width() // 2, widget.height()))
    manager._owner = widget
    manager.tip.show_text(text, anchor, msecs)
