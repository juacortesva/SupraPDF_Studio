from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Editor y Visor interactivo de PDFs para SupraPDF Studio (v1.0.2 Verdant).
Color de herramienta: Turquesa (#06B6D4).
Arquitectura basada en QGraphicsView + QGraphicsScene:
  - Navegación: Miniaturas laterales asíncronas + botones Anterior / Siguiente / Zoom In / Zoom Out / Reset
  - Barra de Herramientas de Dibujo en Lienzo:
      * SELECT (Seleccionar / Mover elementos en el lienzo)
      * PENCIL (Dibujo libre continuo con QPainterPath / QGraphicsPathItem)
      * TEXT   (Cuadro de texto flotante y editable QGraphicsTextItem)
      * SHAPE  (Rectángulo QGraphicsRectItem, Círculo QGraphicsEllipseItem, Línea QGraphicsLineItem)
  - Controles de estilo: Selector de color (QColorDialog + botones rápidos) y grosor de trazo (QSpinBox / QSlider)
  - Herramientas de documento: Marca de Agua, Firma / Estampado y Numeración de páginas
  - Exportación asíncrona con PDFWorker -> export_edited_pdf -> ProgressPanel (HistoryRepository + PipelineManager)
"""

import os
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QComboBox, QFileDialog, QMessageBox, QFrame,
    QStackedWidget, QTabWidget, QScrollArea,
    QLineEdit, QSlider, QSpinBox, QRadioButton,
    QButtonGroup, QSplitter, QToolButton, QMenu,
    QColorDialog, QCheckBox, QGraphicsView,
    QGraphicsScene, QGraphicsPixmapItem, QGraphicsPathItem,
    QGraphicsTextItem, QGraphicsRectItem, QGraphicsEllipseItem,
    QGraphicsLineItem, QGraphicsItem, QSizePolicy,
    QStyledItemDelegate, QStyle
)
from PySide6.QtCore import Qt, Signal, QThread, QTimer, QSize, QPointF, QRectF, QRect
from PySide6.QtGui import (
    QPixmap, QImage, QIcon, QColor, QPainter, QPen, QBrush,
    QFont, QPainterPath, QGuiApplication
)
import qtawesome as qta

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.editor import (
    render_page_to_qpixmap, export_edited_pdf,
    apply_watermark_text, apply_watermark_image,
    stamp_signature, add_page_numbers,
    save_reordered_document, generate_live_preview
)
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, get_default_open_dir, remember_last_open_dir
from ui.canvas_items import (
    ArrowItem, StarItem, LineItem, EllipseItem, SignatureItem,
    ROLE_ITEM_TYPE as CANVAS_ROLE_TYPE, ROLE_OPACITY
)
from ui.dialogs.signature_dialog import SignatureDialog
from ui.dialogs.header_footer_dialog import HeaderFooterDialog
from utils.tooltip import show_message
from utils.theme import (
    get_icon, TOOL_COLORS, get_accent_button_style,
    get_resolved_theme, get_theme_tokens, theme_manager,
    configure_floating_menu
)
from core.i18n import tr, i18n
import pymupdf as fitz

ACCENT = TOOL_COLORS["editor"]  # #22C55E Verde Verdant
ROLE_THUMB_RAW = Qt.ItemDataRole.UserRole + 2


class ThumbnailItemDelegate(QStyledItemDelegate):
    """Dibuja miniaturas centradas simétricamente con marco de selección ajustado a su proporción real."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_dark = get_resolved_theme() == "dark"

    def set_dark(self, is_dark: bool):
        self._is_dark = is_dark

    @staticmethod
    def compute_thumb_rect(item_rect: QRect, raw_pix: Optional[QPixmap]) -> QRect:
        """Calcula el rectángulo centrado simétricamente según la proporción real de la página."""
        avail = item_rect.adjusted(6, 5, -6, -5)
        aw = max(24, avail.width())
        ah = max(24, avail.height())
        if isinstance(raw_pix, QPixmap) and not raw_pix.isNull() and raw_pix.width() > 0 and raw_pix.height() > 0:
            scaled_sz = raw_pix.size().scaled(aw, ah, Qt.AspectRatioMode.KeepAspectRatio)
            w, h = max(16, scaled_sz.width()), max(16, scaled_sz.height())
        else:
            # Proporción vertical A4 por defecto antes de cargar
            ar = 1.35
            w = aw
            h = int(round(w * ar))
            if h > ah:
                h = ah
                w = max(16, int(round(h / ar)))
        tx = item_rect.x() + (item_rect.width() - w) // 2
        ty = item_rect.y() + (item_rect.height() - h) // 2
        return QRect(tx, ty, w, h)

    def sizeHint(self, option, index) -> QSize:
        widget = option.widget
        vw = widget.viewport().width() if widget is not None and hasattr(widget, "viewport") else 130
        if vw < 40:
            vw = 130
        max_w = max(44, vw - 16)
        raw_pix = index.data(ROLE_THUMB_RAW)
        if isinstance(raw_pix, QPixmap) and not raw_pix.isNull() and raw_pix.width() > 0 and raw_pix.height() > 0:
            ar = max(0.45, min(1.65, raw_pix.height() / raw_pix.width()))
        else:
            ar = 1.35
        h = max(36, int(round(max_w * ar)))
        return QSize(max(60, vw), h + 14)

    def paint(self, painter: QPainter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        raw_pix = index.data(ROLE_THUMB_RAW)
        thumb_rect = self.compute_thumb_rect(option.rect, raw_pix)

        if isinstance(raw_pix, QPixmap) and not raw_pix.isNull():
            scaled = raw_pix.scaled(
                thumb_rect.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(thumb_rect, scaled)
        else:
            ph_bg = QColor("#27272A") if self._is_dark else QColor("#E2E8F0")
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(ph_bg))
            painter.drawRoundedRect(thumb_rect, 4, 4)

        # Borde ceñido a la proporción real de la miniatura
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if is_selected:
            painter.setPen(QPen(QColor(ACCENT), 2.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(thumb_rect).adjusted(-1.5, -1.5, 1.5, 1.5), 5.0, 5.0)
        elif is_hovered:
            hov_col = QColor(ACCENT)
            hov_col.setAlpha(155)
            painter.setPen(QPen(hov_col, 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(thumb_rect).adjusted(-1.0, -1.0, 1.0, 1.0), 4.5, 4.5)
        else:
            bdr_col = QColor("#3F3F46") if self._is_dark else QColor("#CBD5E1")
            painter.setPen(QPen(bdr_col, 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(thumb_rect), 4.0, 4.0)

        # Badge numérico compacto en la esquina inferior derecha
        label = str(index.row() + 1)
        font = QFont("Segoe UI", 8, QFont.Weight.Bold)
        painter.setFont(font)
        fm = painter.fontMetrics()
        badge_w = max(20, fm.horizontalAdvance(label) + 10)
        badge_h = 18
        bx = max(thumb_rect.left() + 2, thumb_rect.right() - badge_w - 4)
        by = max(thumb_rect.top() + 2, thumb_rect.bottom() - badge_h - 4)
        badge_rect = QRectF(bx, by, badge_w, badge_h)

        painter.setPen(QPen(QColor(ACCENT), 1.0))
        painter.setBrush(QBrush(QColor(18, 18, 21, 225)))
        painter.drawRoundedRect(badge_rect, 5.0, 5.0)
        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, label)

        painter.restore()


class VerticalCollapseStrip(QPushButton):
    """Listón vertical compacto tipo PowerPoint para re-expandir el panel de miniaturas."""

    def __init__(self, label_text: str, parent=None):
        super().__init__(parent)
        self._label_text = label_text
        self._is_dark = get_resolved_theme() == "dark"
        self._hovered = False
        self.setFixedWidth(34)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(label_text)

    def set_label_text(self, text: str):
        self._label_text = text
        self.setToolTip(text)
        self.update()

    def update_theme(self, mode: str):
        self._is_dark = mode != "light"
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        bg = QColor("#18181B") if self._is_dark else QColor("#F1F5F9")
        if self._hovered:
            bg = QColor("#202024") if self._is_dark else QColor("#E2E8F0")
        bdr = QColor(ACCENT) if self._hovered else (QColor("#27272A") if self._is_dark else QColor("#CBD5E1"))
        txt = QColor("#F8FAFC") if self._is_dark else QColor("#0F172A")

        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(bdr, 1.0))
        painter.setBrush(QBrush(bg))
        painter.drawRoundedRect(r, 8.0, 8.0)

        # Flecha superior ›
        chev_font = QFont("Segoe UI", 12, QFont.Weight.Bold)
        painter.setFont(chev_font)
        painter.setPen(QColor(ACCENT))
        painter.drawText(QRectF(0, 8, self.width(), 22), Qt.AlignmentFlag.AlignCenter, "›")

        # Texto rotado verticalmente
        painter.save()
        painter.translate(self.width() / 2.0, (self.height() + 26) / 2.0)
        painter.rotate(-90)
        lbl_font = QFont("Segoe UI", 8.5, QFont.Weight.DemiBold)
        painter.setFont(lbl_font)
        painter.setPen(txt)
        painter.drawText(QRectF(-90, -12, 180, 24), Qt.AlignmentFlag.AlignCenter, self._label_text)
        painter.restore()
        painter.end()


def _compose_thumbnail_badge_pixmap(
    base_pix: Optional[QPixmap],
    page_num: int,
    target_w: int = 104,
    target_h: int = 136,
    is_dark: bool = True,
) -> QPixmap:
    """Compone una miniatura centrada con un badge numérico compacto en la esquina inferior derecha."""
    canvas = QPixmap(target_w, target_h)
    canvas.fill(Qt.GlobalColor.transparent)

    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    if base_pix is not None and not base_pix.isNull():
        scaled = base_pix.scaled(
            target_w,
            target_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        px = (target_w - scaled.width()) // 2
        py = (target_h - scaled.height()) // 2
        painter.drawPixmap(px, py, scaled)
        thumb_rect = QRect(px, py, scaled.width(), scaled.height())
    else:
        ph_bg = QColor("#27272A") if is_dark else QColor("#E2E8F0")
        ph_bdr = QColor("#3F3F46") if is_dark else QColor("#CBD5E1")
        thumb_rect = QRect(6, 4, target_w - 12, target_h - 8)
        painter.setPen(QPen(ph_bdr, 1))
        painter.setBrush(QBrush(ph_bg))
        painter.drawRoundedRect(thumb_rect, 4, 4)

    # Badge numérico en esquina inferior derecha con alto contraste
    label = str(page_num)
    font = QFont("Segoe UI", 8, QFont.Weight.Bold)
    painter.setFont(font)
    fm = painter.fontMetrics()
    text_w = fm.horizontalAdvance(label)
    badge_w = max(20, text_w + 10)
    badge_h = 18
    bx = max(2, thumb_rect.right() - badge_w - 4)
    by = max(2, thumb_rect.bottom() - badge_h - 4)
    badge_rect = QRectF(bx, by, badge_w, badge_h)

    painter.setPen(QPen(QColor(ACCENT), 1))
    painter.setBrush(QBrush(QColor(18, 18, 21, 225)))
    painter.drawRoundedRect(badge_rect, 5, 5)
    painter.setPen(QColor("#FFFFFF"))
    painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, label)
    painter.end()
    return canvas


def _onyx_scrollbar_qss(mode: str) -> str:
    """Retorna QSS limpio y compacto para barras de desplazamiento con paleta Onyx."""
    is_light = mode == "light"
    track = "transparent"
    handle = "#CBD5E1" if is_light else "#3F3F46"
    handle_hov = ACCENT
    return f"""
        QScrollBar:vertical {{
            background: {track};
            width: 7px;
            margin: 2px 1px 2px 1px;
            border-radius: 3px;
        }}
        QScrollBar::handle:vertical {{
            background: {handle};
            min-height: 24px;
            border-radius: 3px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {handle_hov};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background: {track};
            height: 7px;
            margin: 1px 2px 1px 2px;
            border-radius: 3px;
        }}
        QScrollBar::handle:horizontal {{
            background: {handle};
            min-width: 24px;
            border-radius: 3px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background: {handle_hov};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
            background: none;
            width: 0px;
        }}
    """

ROLE_ITEM_TYPE = Qt.ItemDataRole.UserRole + 1


# ──────────────────────────────────────────────────────────────────────────────
# WORKER MULTIHILO PARA CARGA ASÍNCRONA DE MINIATURAS
# ──────────────────────────────────────────────────────────────────────────────

class ThumbnailLoaderThread(QThread):
    """Carga miniaturas de páginas en segundo plano sin congelar la interfaz."""
    thumbnail_ready = Signal(int, QImage)
    finished_loading = Signal()

    def __init__(self, filepath: str, page_indices: list[int], target_width: int = 140):
        super().__init__()
        self.filepath = filepath
        self.page_indices = page_indices
        self.target_width = target_width
        self._is_cancelled = False

    def run(self):
        try:
            doc = fitz.open(self.filepath)
            for idx in self.page_indices:
                if self.isInterruptionRequested() or self._is_cancelled:
                    break
                if idx < 0 or idx >= doc.page_count:
                    continue

                page = doc[idx]
                scale = self.target_width / max(1.0, page.rect.width)
                mat = fitz.Matrix(scale, scale)
                pix = page.get_pixmap(matrix=mat, alpha=False)

                img_format = QImage.Format.Format_RGB888
                qimg = QImage(
                    pix.samples, pix.width, pix.height, pix.stride, img_format
                ).copy()

                self.thumbnail_ready.emit(idx, qimg)
            doc.close()
        except Exception:
            pass
        finally:
            self.finished_loading.emit()

    def cancel(self):
        self._is_cancelled = True
        self.requestInterruption()


# ──────────────────────────────────────────────────────────────────────────────
# ESCENA Y VISTA INTERACTIVA (QGraphicsScene + QGraphicsView)
# ──────────────────────────────────────────────────────────────────────────────

class PDFGraphicsScene(QGraphicsScene):
    """
    Escena gráfica interactiva que aloja la página PDF renderizada como fondo
    y los objetos vectoriales añadidos por el usuario:
      - SELECT: Seleccionar y mover elementos existentes
      - PENCIL: Trazo libre continuo con QPainterPath (QGraphicsPathItem)
      - TEXT:   Cuadro de texto flotante y editable (QGraphicsTextItem)
      - SHAPE:  Rectángulo (QGraphicsRectItem), Círculo (QGraphicsEllipseItem), Línea (QGraphicsLineItem)
    """

    scene_modified = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tool_mode: str = "SELECT"     # 'SELECT', 'PENCIL', 'TEXT', 'SHAPE', 'RECT', 'CIRCLE', 'LINE'
        self.shape_kind: str = "rect"      # 'rect', 'circle', 'line'
        self.stroke_color: QColor = QColor("#06B6D4")
        self.stroke_width: int = 3
        self.fill_enabled: bool = False
        self.font_size: int = 16
        self.default_text: str = "Texto de nota"
        self.opacity: float = 1.0

        self._bg_item: Optional[QGraphicsPixmapItem] = None
        self._drawing: bool = False
        self._start_pt: QPointF = QPointF()
        self._current_path: Optional[QPainterPath] = None
        self._active_item: Optional[QGraphicsItem] = None

    # ── Gestión del fondo PDF ──

    def set_background_pixmap(self, pixmap: QPixmap):
        """Actualiza el QPixmap de la página PDF de fondo manteniendo los elementos dibujados."""
        if self._bg_item is None:
            self._bg_item = QGraphicsPixmapItem(pixmap)
            self._bg_item.setZValue(-1000)
            self._bg_item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
            self._bg_item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
            self.addItem(self._bg_item)
        else:
            self._bg_item.setPixmap(pixmap)

        self.setSceneRect(QRectF(0, 0, pixmap.width(), pixmap.height()))

    def canvas_dimensions(self) -> tuple[float, float]:
        """Retorna (ancho, alto) del lienzo de la página actual."""
        if self._bg_item and not self._bg_item.pixmap().isNull():
            return float(self._bg_item.pixmap().width()), float(self._bg_item.pixmap().height())
        r = self.sceneRect()
        return max(1.0, float(r.width())), max(1.0, float(r.height()))

    def user_items(self) -> list[QGraphicsItem]:
        """Retorna los elementos creados por el usuario en orden de creación (Z ascendente)."""
        items = [it for it in self.items(Qt.SortOrder.AscendingOrder) if it is not self._bg_item]
        return [it for it in items if it.data(ROLE_ITEM_TYPE) is not None]

    def clear_user_items(self):
        """Elimina todos los elementos dibujados por el usuario conservando el fondo."""
        for it in list(self.user_items()):
            self.removeItem(it)
        self.scene_modified.emit()

    def undo_last_item(self):
        """Elimina el último elemento añadido a la escena."""
        items = self.user_items()
        if items:
            self.removeItem(items[-1])
            self.scene_modified.emit()

    def delete_selected_items(self):
        """Elimina los elementos actualmente seleccionados en la escena."""
        removed = False
        for it in list(self.selectedItems()):
            if it is not self._bg_item:
                self.removeItem(it)
                removed = True
        if removed:
            self.scene_modified.emit()

    # ── Helpers de creación programática y de ratón ──

    def _make_pen(self, color: Optional[QColor] = None, width: Optional[float] = None) -> QPen:
        c = color if color is not None else self.stroke_color
        w = float(width if width is not None else self.stroke_width)
        return QPen(c, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)

    def _make_brush(self, color: Optional[QColor] = None, fill: Optional[bool] = None) -> QBrush:
        use_fill = self.fill_enabled if fill is None else fill
        if not use_fill:
            return QBrush(Qt.BrushStyle.NoBrush)
        c = QColor(color if color is not None else self.stroke_color)
        c.setAlpha(65)
        return QBrush(c)

    def _apply_interactive_flags(self, item: QGraphicsItem):
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)

    def add_pencil_stroke(
        self,
        points: list[tuple[float, float]],
        color: Optional[QColor] = None,
        width: Optional[float] = None
    ) -> Optional[QGraphicsPathItem]:
        """Añade un trazo libre (QGraphicsPathItem) a partir de una lista de puntos en escena."""
        if not points:
            return None
        path = QPainterPath(QPointF(points[0][0], points[0][1]))
        for pt in points[1:]:
            path.lineTo(QPointF(pt[0], pt[1]))
        if len(points) == 1:
            path.lineTo(QPointF(points[0][0] + 0.5, points[0][1] + 0.5))

        item = QGraphicsPathItem(path)
        item.setPen(self._make_pen(color, width))
        item.setData(ROLE_ITEM_TYPE, "pencil")
        self._apply_interactive_flags(item)
        self.addItem(item)
        self.scene_modified.emit()
        return item

    def add_text_box(
        self,
        text: str,
        x: float,
        y: float,
        color: Optional[QColor] = None,
        font_size: Optional[int] = None,
        focus: bool = False
    ) -> QGraphicsTextItem:
        """Inserta un cuadro de texto flotante y editable (QGraphicsTextItem) en la escena."""
        c = color if color is not None else self.stroke_color
        fs = int(font_size if font_size is not None else self.font_size)

        item = QGraphicsTextItem(text)
        font = QFont("Segoe UI", fs)
        item.setFont(font)
        item.setDefaultTextColor(c)
        item.setPos(QPointF(x, y))
        item.setData(ROLE_ITEM_TYPE, "text")
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        item.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.addItem(item)

        if focus:
            item.setFocus()
        self.scene_modified.emit()
        return item

    def add_signature_item(self, pixmap: QPixmap, x: float = 60.0, y: float = 60.0) -> SignatureItem:
        item = SignatureItem(pixmap)
        item.setPos(QPointF(x, y))
        item.setOpacity(self.opacity)
        self._apply_interactive_flags(item)
        self.addItem(item)
        self.scene_modified.emit()
        return item

    def add_shape_item(
        self,
        shape_type: str,
        start: tuple[float, float],
        end: tuple[float, float],
        stroke_color: Optional[QColor] = None,
        fill_color: Optional[QColor] = None,
        width: Optional[float] = None
    ) -> QGraphicsItem:
        """Inserta un rectángulo, círculo o línea en la escena."""
        x0, y0 = start
        x1, y1 = end
        pen = self._make_pen(stroke_color, width)

        if fill_color is not None:
            fc = QColor(fill_color)
            fc.setAlpha(65)
            brush = QBrush(fc)
        else:
            brush = self._make_brush(stroke_color, fill=False)

        st = shape_type.lower()
        if st == "line":
            item = LineItem(x0, y0, x1, y1)
            item.setPen(pen)
        elif st == "arrow":
            item = ArrowItem(QPointF(x0, y0), QPointF(x1, y1))
            item.setPen(pen)
        elif st in ("circle", "ellipse"):
            rect = QRectF(QPointF(x0, y0), QPointF(x1, y1)).normalized()
            item = EllipseItem(rect)
            item.setPen(pen)
            item.setBrush(brush)
        elif st in ("star", "polygon"):
            rect = QRectF(QPointF(x0, y0), QPointF(x1, y1)).normalized()
            item = StarItem(rect)
            item.setPen(pen)
            item.setBrush(brush)
        else:
            rect = QRectF(QPointF(x0, y0), QPointF(x1, y1)).normalized()
            item = QGraphicsRectItem(rect)
            item.setPen(pen)
            item.setBrush(brush)
            item.setData(ROLE_ITEM_TYPE, "rect")

        item.setOpacity(self.opacity)

        self._apply_interactive_flags(item)
        self.addItem(item)
        self.scene_modified.emit()
        return item

    # ── Eventos de ratón sobre la escena ──

    def _effective_shape_mode(self) -> Optional[str]:
        mode = self.tool_mode.upper()
        if mode == "SHAPE":
            return self.shape_kind.lower()
        if mode in ("RECT", "CIRCLE", "LINE", "ARROW", "STAR"):
            return mode.lower()
        return None

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        mode = self.tool_mode.upper()
        pt = event.scenePos()

        if mode in ("SELECT", "VIEW"):
            super().mousePressEvent(event)
            return

        if mode == "TEXT":
            # Si se hace clic sobre un QGraphicsTextItem ya existente, permitir editarlo
            existing = self.itemAt(pt, self.views()[0].transform() if self.views() else QPainter().transform())
            if isinstance(existing, QGraphicsTextItem):
                super().mousePressEvent(event)
                return
            txt = self.default_text.strip() or "Texto"
            self.add_text_box(txt, pt.x(), pt.y(), focus=True)
            event.accept()
            return

        if mode in ("PENCIL", "PEN"):
            self._drawing = True
            self._start_pt = pt
            self._current_path = QPainterPath(pt)
            path_item = QGraphicsPathItem(self._current_path)
            path_item.setPen(self._make_pen())
            path_item.setData(ROLE_ITEM_TYPE, "pencil")
            self.addItem(path_item)
            self._active_item = path_item
            event.accept()
            return

        shape_kind = self._effective_shape_mode()
        if shape_kind:
            self._drawing = True
            self._start_pt = pt
            pen = self._make_pen()
            brush = self._make_brush()

            if shape_kind == "line":
                item = LineItem(pt.x(), pt.y(), pt.x(), pt.y())
                item.setPen(pen)
            elif shape_kind == "arrow":
                item = ArrowItem(pt, pt)
                item.setPen(pen)
            elif shape_kind == "circle":
                item = EllipseItem(QRectF(pt, pt))
                item.setPen(pen)
                item.setBrush(brush)
            elif shape_kind == "star":
                item = StarItem(QRectF(pt, pt))
                item.setPen(pen)
                item.setBrush(brush)
            else:
                item = QGraphicsRectItem(QRectF(pt, pt))
                item.setPen(pen)
                item.setBrush(brush)
                item.setData(ROLE_ITEM_TYPE, "rect")
            item.setOpacity(self.opacity)

            self.addItem(item)
            self._active_item = item
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not self._drawing or self._active_item is None:
            super().mouseMoveEvent(event)
            return

        pt = event.scenePos()
        mode = self.tool_mode.upper()

        if mode in ("PENCIL", "PEN") and isinstance(self._active_item, QGraphicsPathItem) and self._current_path is not None:
            self._current_path.lineTo(pt)
            self._active_item.setPath(self._current_path)
            event.accept()
            return

        if isinstance(self._active_item, ArrowItem):
            self._active_item.set_points(self._start_pt, pt)
            event.accept()
            return

        if isinstance(self._active_item, StarItem):
            rect = QRectF(self._start_pt, pt).normalized()
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                side = max(rect.width(), rect.height())
                rect = QRectF(self._start_pt.x(), self._start_pt.y(), side, side)
            self._active_item.set_rect(rect)
            event.accept()
            return

        if isinstance(self._active_item, QGraphicsLineItem):
            self._active_item.setLine(self._start_pt.x(), self._start_pt.y(), pt.x(), pt.y())
            event.accept()
            return

        if isinstance(self._active_item, (QGraphicsRectItem, QGraphicsEllipseItem)):
            rect = QRectF(self._start_pt, pt).normalized()
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                side = max(rect.width(), rect.height())
                rect = QRectF(self._start_pt.x(), self._start_pt.y(), side, side)
            self._active_item.setRect(rect)
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._drawing and event.button() == Qt.MouseButton.LeftButton:
            self._drawing = False
            if self._active_item is not None:
                self._apply_interactive_flags(self._active_item)
                self._active_item = None
                self._current_path = None
                self.scene_modified.emit()
            event.accept()
            return

        super().mouseReleaseEvent(event)

    # ── Serialización y Restauración para core/editor.py (export_edited_pdf) ──

    @staticmethod
    def _qcolor_to_rgb(c: QColor) -> tuple[float, float, float]:
        return (c.redF(), c.greenF(), c.blueF())

    def extract_annotations(self) -> list[dict]:
        """
        Extrae todos los elementos de la escena en diccionarios con coordenadas de escena
        y `canvas_size = (cw, ch)` listos para `export_edited_pdf`.
        """
        cw, ch = self.canvas_dimensions()
        canvas_size = (cw, ch)
        result: list[dict] = []

        for item in self.user_items():
            itype = item.data(ROLE_ITEM_TYPE)

            if itype == "pencil" and isinstance(item, QGraphicsPathItem):
                path = item.path()
                pts: list[tuple[float, float]] = []
                for i in range(path.elementCount()):
                    el = path.elementAt(i)
                    sp = item.mapToScene(QPointF(el.x, el.y))
                    pts.append((float(sp.x()), float(sp.y())))
                if pts:
                    pen = item.pen()
                    result.append({
                        "type": "pencil",
                        "points": pts,
                        "color": self._qcolor_to_rgb(pen.color()),
                        "width": float(pen.widthF()),
                        "canvas_size": canvas_size,
                    })

            elif itype == "text" and isinstance(item, QGraphicsTextItem):
                txt = item.toPlainText().strip()
                if not txt:
                    continue
                sp = item.scenePos()
                font = item.font()
                fs = font.pointSizeF() if font.pointSizeF() > 0 else float(font.pixelSize() or 14)
                result.append({
                    "type": "text",
                    "pos": (float(sp.x()), float(sp.y())),
                    "text": txt,
                    "fontsize": float(fs),
                    "color": self._qcolor_to_rgb(item.defaultTextColor()),
                    "canvas_size": canvas_size,
                })

            elif itype in ("rect", "circle") and isinstance(item, (QGraphicsRectItem, QGraphicsEllipseItem)):
                r = item.rect()
                tl = item.mapToScene(r.topLeft())
                br = item.mapToScene(r.bottomRight())
                pen = item.pen()
                brush = item.brush()
                fill_rgb = (
                    self._qcolor_to_rgb(brush.color())
                    if brush.style() != Qt.BrushStyle.NoBrush
                    else None
                )
                result.append({
                    "type": itype,
                    "start": (float(tl.x()), float(tl.y())),
                    "end": (float(br.x()), float(br.y())),
                    "stroke_color": self._qcolor_to_rgb(pen.color()),
                    "fill_color": fill_rgb,
                    "stroke_width": float(pen.widthF()),
                    "canvas_size": canvas_size,
                })

            elif itype == "line" and isinstance(item, QGraphicsLineItem):
                ln = item.line()
                p1 = item.mapToScene(ln.p1())
                p2 = item.mapToScene(ln.p2())
                pen = item.pen()
                result.append({
                    "type": "line",
                    "start": (float(p1.x()), float(p1.y())),
                    "end": (float(p2.x()), float(p2.y())),
                    "stroke_color": self._qcolor_to_rgb(pen.color()),
                    "stroke_width": float(pen.widthF()),
                    "opacity": float(item.opacity()),
                    "canvas_size": canvas_size,
                })

            elif itype == "arrow" and isinstance(item, ArrowItem):
                p1, p2 = item.points()
                sp1 = item.mapToScene(p1)
                sp2 = item.mapToScene(p2)
                pen = item.pen()
                result.append({
                    "type": "arrow",
                    "start": (float(sp1.x()), float(sp1.y())),
                    "end": (float(sp2.x()), float(sp2.y())),
                    "stroke_color": self._qcolor_to_rgb(pen.color()),
                    "stroke_width": float(pen.widthF()),
                    "opacity": float(item.opacity()),
                    "canvas_size": canvas_size,
                })

            elif itype == "star" and isinstance(item, StarItem):
                r = item.rect()
                tl = item.mapToScene(r.topLeft())
                br = item.mapToScene(r.bottomRight())
                pen = item.pen()
                brush = item.brush()
                fill_rgb = (
                    self._qcolor_to_rgb(brush.color())
                    if brush.style() != Qt.BrushStyle.NoBrush
                    else None
                )
                result.append({
                    "type": "star",
                    "start": (float(tl.x()), float(tl.y())),
                    "end": (float(br.x()), float(br.y())),
                    "stroke_color": self._qcolor_to_rgb(pen.color()),
                    "fill_color": fill_rgb,
                    "stroke_width": float(pen.widthF()),
                    "opacity": float(item.opacity()),
                    "canvas_size": canvas_size,
                })

            elif itype == "signature" and isinstance(item, QGraphicsPixmapItem):
                sp = item.scenePos()
                pix = item.pixmap()
                from PySide6.QtCore import QBuffer, QByteArray, QIODevice
                ba = QByteArray()
                buf = QBuffer(ba)
                buf.open(QIODevice.OpenModeFlag.WriteOnly)
                pix.save(buf, "PNG")
                buf.close()
                result.append({
                    "type": "signature",
                    "pos": (float(sp.x()), float(sp.y())),
                    "width": float(pix.width()),
                    "height": float(pix.height()),
                    "image_bytes": bytes(ba),
                    "opacity": float(item.opacity()),
                    "canvas_size": canvas_size,
                })

        return result

    def load_annotations(self, annotations: list[dict]):
        """Reconstruye los QGraphicsItem en la escena al cambiar de página."""
        for it in list(self.user_items()):
            self.removeItem(it)

        if not annotations:
            return

        cw, ch = self.canvas_dimensions()

        def _to_scene_pt(pt: tuple[float, float], ann_cs) -> tuple[float, float]:
            if ann_cs and ann_cs[0] > 0 and ann_cs[1] > 0:
                return (pt[0] / float(ann_cs[0])) * cw, (pt[1] / float(ann_cs[1])) * ch
            if 0.0 <= pt[0] <= 1.0 and 0.0 <= pt[1] <= 1.0:
                return pt[0] * cw, pt[1] * ch
            return float(pt[0]), float(pt[1])

        def _to_qcolor(rgb) -> QColor:
            if isinstance(rgb, str):
                return QColor(rgb)
            if isinstance(rgb, (tuple, list)) and len(rgb) >= 3:
                r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
                if r <= 1.0 and g <= 1.0 and b <= 1.0:
                    return QColor.fromRgbF(r, g, b)
                return QColor(int(r), int(g), int(b))
            return QColor(ACCENT)

        self.blockSignals(True)
        try:
            for ann in annotations:
                atype = str(ann.get("type", "")).lower()
                ann_cs = ann.get("canvas_size")

                if atype in ("pencil", "pen"):
                    pts = [_to_scene_pt(p, ann_cs) for p in ann.get("points", [])]
                    col = _to_qcolor(ann.get("color", ACCENT))
                    w = float(ann.get("width", 3.0))
                    self.add_pencil_stroke(pts, color=col, width=w)

                elif atype == "text":
                    pos = _to_scene_pt(ann.get("pos", (40.0, 40.0)), ann_cs)
                    col = _to_qcolor(ann.get("color", ACCENT))
                    fs = int(ann.get("fontsize", 16))
                    self.add_text_box(ann.get("text", ""), pos[0], pos[1], color=col, font_size=fs, focus=False)

                elif atype in ("rect", "circle", "ellipse", "line", "arrow", "star", "polygon"):
                    s = _to_scene_pt(ann.get("start", (0.0, 0.0)), ann_cs)
                    e = _to_scene_pt(ann.get("end", (0.0, 0.0)), ann_cs)
                    sc = _to_qcolor(ann.get("stroke_color", ann.get("color", ACCENT)))
                    fc_raw = ann.get("fill_color")
                    fc = _to_qcolor(fc_raw) if fc_raw else None
                    w = float(ann.get("stroke_width", ann.get("width", 3.0)))
                    op = float(ann.get("opacity", 1.0))
                    item = self.add_shape_item(atype, s, e, stroke_color=sc, fill_color=fc, width=w)
                    if item:
                        item.setOpacity(op)

                elif atype in ("signature", "image", "stamp"):
                    pos = _to_scene_pt(ann.get("pos", (50.0, 50.0)), ann_cs)
                    img_bytes = ann.get("image_bytes")
                    if img_bytes:
                        pix = QPixmap()
                        pix.loadFromData(img_bytes)
                        if not pix.isNull():
                            sig_item = self.add_signature_item(pix, pos[0], pos[1])
                            sig_item.setOpacity(float(ann.get("opacity", 1.0)))
        finally:
            self.blockSignals(False)


class PDFGraphicsView(QGraphicsView):
    """Vista interactiva con soporte de antialiasing, zoom suave y cursores dinámicos."""

    def __init__(self, scene: PDFGraphicsScene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
            | QPainter.RenderHint.TextAntialiasing
        )
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setMinimumHeight(280)
        self.update_theme(get_resolved_theme())

    def update_theme(self, mode: str):
        tokens = get_theme_tokens(mode)
        is_light = mode == "light"
        bg_col = "#F1F5F9" if is_light else tokens.bg_app
        bdr_col = "#CBD5E1" if is_light else tokens.border_subtle
        sb_qss = _onyx_scrollbar_qss(mode)
        self.setStyleSheet(f"""
            QGraphicsView {{
                background-color: {bg_col};
                border: 1px solid {bdr_col};
                border-radius: 10px;
            }}
            {sb_qss}
        """)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            sc = self.scene()
            if isinstance(sc, PDFGraphicsScene):
                focus_item = sc.focusItem()
                if not isinstance(focus_item, QGraphicsTextItem):
                    sc.delete_selected_items()
                    event.accept()
                    return
        super().keyPressEvent(event)


# ──────────────────────────────────────────────────────────────────────────────
# PANEL PRINCIPAL DEL EDITOR Y VISOR
# ──────────────────────────────────────────────────────────────────────────────

class ResponsiveStackedWidget(QStackedWidget):
    """
    QStackedWidget elástico que reporta el sizeHint y minimumSizeHint de la vista
    activa, evitando que vistas inactivas más anchas (ej. editor_view) fuercen
    el ancho del contenedor en la vista de bienvenida (empty_view).
    """

    def sizeHint(self) -> QSize:
        curr = self.currentWidget()
        return curr.sizeHint() if curr else super().sizeHint()

    def minimumSizeHint(self) -> QSize:
        curr = self.currentWidget()
        return curr.minimumSizeHint() if curr else super().minimumSizeHint()

    def setCurrentIndex(self, index: int):
        super().setCurrentIndex(index)
        self.updateGeometry()


class EditorPanel(BasePanel):
    """Panel interactivo de edición y visor de páginas PDF con QGraphicsView + QGraphicsScene."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._current_page_idx: int = 0
        self._page_order: list[int] = []
        self._rotations: dict[int, int] = {}
        self._annotations: dict[int, list[dict]] = {}
        self._raw_thumbs: dict[int, QPixmap] = {}
        self._last_thumbs_width: int = 160
        self._thumbs_collapsed: bool = False
        self._ribbon_entries: list[dict] = []
        self._thumb_thread: Optional[ThumbnailLoaderThread] = None
        self._worker: Optional[PDFWorker] = None
        self._zoom_factor: float = 1.0
        self._signature_image_path: Optional[str] = None

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._render_current_page_preview)

        self._mini_buttons: list[QToolButton] = []
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del editor visual al cambiar de idioma."""
        self.lbl_title.setText(tr("panels.editor.title", "Editor Visual Interactivo"))
        self.lbl_subtitle.setText(tr("panels.editor.subtitle", "Anota, dibuja, resalta y firma tus documentos PDF."))
        if hasattr(self, "btn_open_file"):
            self.btn_open_file.setText(tr("buttons.open_file", "Abrir PDF"))
        if hasattr(self, "btn_save_all"):
            self.btn_save_all.setText(tr("visual_editor.btn_export", "Guardar / Exportar PDF"))
        if hasattr(self, "btn_save_annotations"):
            self.btn_save_annotations.setText(tr("visual_editor.btn_export", "Guardar / Exportar PDF"))
        if hasattr(self, "lbl_pages_count"):
            self.lbl_pages_count.setText(tr("visual_editor.pages", "PÁGINAS"))

        # Botones y acciones de barra
        if hasattr(self, "btn_move_up"):
            self.btn_move_up.setToolTip(tr("visual_editor.move_up", "Mover arriba"))
        if hasattr(self, "btn_move_down"):
            self.btn_move_down.setToolTip(tr("visual_editor.move_down", "Mover abajo"))
        if hasattr(self, "btn_rotate_page"):
            self.btn_rotate_page.setToolTip(tr("visual_editor.rotate_page", "Rotar página 90°"))
        if hasattr(self, "btn_delete_page"):
            self.btn_delete_page.setToolTip(tr("visual_editor.delete_page", "Eliminar página"))
        if hasattr(self, "btn_prev_page"):
            self.btn_prev_page.setToolTip(tr("visual_editor.prev_page", "Página anterior"))
        if hasattr(self, "btn_next_page"):
            self.btn_next_page.setToolTip(tr("visual_editor.next_page", "Página siguiente"))

        # Herramientas de trazo
        tool_tips = {
            "SELECT": ("visual_editor.tool_select", "Modo Selección / Mover (SELECT)"),
            "PENCIL": ("visual_editor.tool_pencil", "Dibujo Libre con Lápiz (PENCIL)"),
            "TEXT": ("visual_editor.tool_text", "Insertar Cuadro de Texto Editable (TEXT)"),
            "RECT": ("visual_editor.tool_rect", "Insertar Rectángulo (SHAPE - Rect)"),
            "CIRCLE": ("visual_editor.tool_circle", "Insertar Círculo (SHAPE - Circle)"),
            "LINE": ("visual_editor.tool_line", "Insertar Línea (SHAPE - Line)"),
            "ARROW": ("visual_editor.tool_arrow", "Insertar Flecha Vectorial (ARROW)"),
            "STAR": ("visual_editor.tool_star", "Insertar Estrella Poligonal (STAR)"),
        }
        for mode_k, (tip_key, tip_def) in tool_tips.items():
            if hasattr(self, "_tool_buttons") and mode_k in self._tool_buttons:
                self._tool_buttons[mode_k].setToolTip(tr(tip_key, tip_def))

        if hasattr(self, "btn_toolbar_color"):
            self.btn_toolbar_color.setToolTip(tr("visual_editor.change_color", "Cambiar color de trazo/texto"))
        if hasattr(self, "btn_undo_ann"):
            self.btn_undo_ann.setToolTip(tr("visual_editor.undo", "Deshacer último elemento"))
        if hasattr(self, "btn_clear_ann"):
            self.btn_clear_ann.setToolTip(tr("visual_editor.clear", "Limpiar elementos de la página"))
        if hasattr(self, "btn_nav_signature"):
            self.btn_nav_signature.setToolTip(tr("visual_editor.signature", "Firmar Documento..."))
        if hasattr(self, "btn_nav_hf"):
            self.btn_nav_hf.setToolTip(tr("visual_editor.header_footer", "Encabezados y Numeración..."))
        if hasattr(self, "btn_copy_text"):
            self.btn_copy_text.setToolTip(tr("visual_editor.copy_text", "Copiar texto de la página actual al portapapeles"))
        if hasattr(self, "thumbs_collapsed_strip"):
            self.thumbs_collapsed_strip.set_label_text(tr("visual_editor.thumbnails_strip", "Miniaturas"))
        if hasattr(self, "btn_tools_overflow"):
            self.btn_tools_overflow.setToolTip(tr("visual_editor.more_tools", "Más herramientas"))
            self._update_responsive_ribbon()
        if hasattr(self, "btn_zoom_out"):
            self.btn_zoom_out.setToolTip(tr("visual_editor.zoom_out", "Alejar (Zoom Out)"))
        if hasattr(self, "btn_zoom_in"):
            self.btn_zoom_in.setToolTip(tr("visual_editor.zoom_in", "Acercar (Zoom In)"))
        if hasattr(self, "btn_zoom_fit"):
            self.btn_zoom_fit.setToolTip(tr("visual_editor.zoom_fit", "Restablecer zoom 100%"))

        # Mode hint
        if hasattr(self, "lbl_mode_hint"):
            cur_mode = getattr(self, "current_tool_mode", "SELECT")
            hint_keys = {
                "SELECT": ("visual_editor.mode_select", "Modo activo: Seleccionar / Mover elementos"),
                "PENCIL": ("visual_editor.mode_pencil", "Modo activo: Dibujo Libre con Lápiz"),
                "TEXT": ("visual_editor.mode_text", "Modo activo: Insertar Cuadro de Texto"),
                "RECT": ("visual_editor.mode_rect", "Modo activo: Insertar Rectángulo"),
                "CIRCLE": ("visual_editor.mode_circle", "Modo activo: Insertar Círculo"),
                "LINE": ("visual_editor.mode_line", "Modo activo: Insertar Línea"),
                "ARROW": ("visual_editor.mode_arrow", "Modo activo: Insertar Flecha"),
                "STAR": ("visual_editor.mode_star", "Modo activo: Insertar Estrella"),
            }
            if cur_mode in hint_keys:
                k, d = hint_keys[cur_mode]
                self.lbl_mode_hint.setText(tr(k, d))

        # Título de barra lateral de herramientas
        if hasattr(self, "tools_title"):
            self.tools_title.setText(tr("visual_editor.tools_title", "HERRAMIENTAS DE EDICIÓN"))

        # Pestañas laterales de herramientas
        if hasattr(self, "tool_tabs") and self.tool_tabs.count() >= 4:
            self.tool_tabs.setTabText(0, tr("visual_editor.tab_canvas", "Lienzo"))
            self.tool_tabs.setTabText(1, tr("visual_editor.tab_watermark", "Marca Agua"))
            self.tool_tabs.setTabText(2, tr("visual_editor.tab_signature", "Firma"))
            self.tool_tabs.setTabText(3, tr("visual_editor.tab_numbering", "Numeración"))

        # Controles Tab Lienzo
        if hasattr(self, "lbl_tool_draw"):
            self.lbl_tool_draw.setText(tr("visual_editor.lbl_draw_tool", "Herramienta de dibujo:"))
        if hasattr(self, "_canvas_mode_btns"):
            btn_labels = {
                "SELECT": tr("visual_editor.tool_btn_select", "Mover"),
                "PENCIL": tr("visual_editor.tool_btn_pencil", "Lápiz"),
                "TEXT": tr("visual_editor.tool_btn_text", "Texto"),
                "SHAPE": tr("visual_editor.tool_btn_shape", "Forma"),
            }
            for k, btn in self._canvas_mode_btns.items():
                if k in btn_labels:
                    btn.setText(btn_labels[k])
        if hasattr(self, "lbl_shape_type"):
            self.lbl_shape_type.setText(tr("visual_editor.lbl_shape_kind", "Tipo de forma geométrica (SHAPE):"))
        if hasattr(self, "combo_shape_kind"):
            shape_labels = [
                tr("visual_editor.shape_rect", "Rectángulo"),
                tr("visual_editor.shape_circle", "Círculo / Elipse"),
                tr("visual_editor.shape_line", "Línea Recta"),
                tr("visual_editor.shape_arrow", "Flecha Vectorial"),
                tr("visual_editor.shape_star", "Estrella Poligonal"),
            ]
            for idx, label in enumerate(shape_labels):
                if idx < self.combo_shape_kind.count():
                    self.combo_shape_kind.setItemText(idx, label)
        if hasattr(self, "lbl_stroke_color"):
            self.lbl_stroke_color.setText(tr("visual_editor.lbl_stroke_color", "Color de trazo y texto:"))
        if hasattr(self, "btn_pick_color"):
            self.btn_pick_color.setText(tr("visual_editor.btn_more_colors", "Más..."))
        if hasattr(self, "lbl_stroke_width"):
            self.lbl_stroke_width.setText(tr("visual_editor.lbl_stroke_width", "Grosor de línea (px):"))
        if hasattr(self, "lbl_text_init"):
            self.lbl_text_init.setText(tr("visual_editor.lbl_init_text", "Texto inicial y tamaño de fuente (pt):"))
        if hasattr(self, "chk_ann_fill"):
            self.chk_ann_fill.setText(tr("visual_editor.chk_fill_shapes", "Rellenar formas geométricas"))
        if hasattr(self, "lbl_stroke_opac"):
            self.lbl_stroke_opac.setText(tr("visual_editor.lbl_stroke_opacity", "Opacidad del trazo / relleno:"))
        if hasattr(self, "btn_tab_sig"):
            self.btn_tab_sig.setText(tr("visual_editor.btn_insert_signature", "Insertar Firma..."))
        if hasattr(self, "btn_tab_hf"):
            self.btn_tab_hf.setText(tr("visual_editor.btn_headers", "Encabezados..."))

        # Controles Tab Marca de Agua
        if hasattr(self, "radio_wm_text"):
            self.radio_wm_text.setText(tr("visual_editor.wm_custom_text", "Texto personalizado"))
        if hasattr(self, "radio_wm_img"):
            self.radio_wm_img.setText(tr("visual_editor.wm_image_png", "Imagen (.PNG)"))
        if hasattr(self, "wm_img_btn"):
            self.wm_img_btn.setText(tr("visual_editor.wm_btn_select_img", "Seleccionar Imagen PNG..."))
        if hasattr(self, "lbl_wm_rot"):
            self.lbl_wm_rot.setText(tr("visual_editor.wm_rotation", "Ángulo de rotación:"))
        if hasattr(self, "lbl_wm_opac"):
            self.lbl_wm_opac.setText(tr("visual_editor.wm_opacity", "Opacidad / Transparencia:"))
        if hasattr(self, "lbl_wm_scope"):
            self.lbl_wm_scope.setText(tr("visual_editor.wm_scope", "Aplicar en:"))
        if hasattr(self, "combo_wm_scope") and self.combo_wm_scope.count() >= 2:
            self.combo_wm_scope.setItemText(0, tr("visual_editor.scope_all", "Todas las páginas"))
            self.combo_wm_scope.setItemText(1, tr("visual_editor.scope_current", "Solo página actual"))
        if hasattr(self, "btn_apply_watermark"):
            self.btn_apply_watermark.setText(tr("visual_editor.btn_apply_wm", "Aplicar Marca de Agua"))

        # Controles Tab Firma
        if hasattr(self, "lbl_sig_img"):
            self.lbl_sig_img.setText(tr("visual_editor.sig_img_label", "Imagen de la firma (.png transparente):"))
        if hasattr(self, "btn_select_sig"):
            self.btn_select_sig.setText(tr("visual_editor.btn_load_sig", "Cargar Firma..."))
        if hasattr(self, "lbl_sig_text"):
            self.lbl_sig_text.setText(tr("visual_editor.sig_text_label", "Texto aclaratorio / pie:"))
        if hasattr(self, "sig_text_input"):
            self.sig_text_input.setPlaceholderText(tr("visual_editor.sig_placeholder", "Ej. Firmado digitalmente"))
        if hasattr(self, "lbl_sig_pos"):
            self.lbl_sig_pos.setText(tr("visual_editor.sig_pos_label", "Posición en la página:"))
        if hasattr(self, "lbl_sig_scope"):
            self.lbl_sig_scope.setText(tr("visual_editor.sig_scope_label", "Destino:"))
        if hasattr(self, "combo_sig_scope") and self.combo_sig_scope.count() >= 2:
            self.combo_sig_scope.setItemText(0, tr("visual_editor.scope_current", "Página actual"))
            self.combo_sig_scope.setItemText(1, tr("visual_editor.scope_all", "Todas las páginas"))
        if hasattr(self, "btn_apply_signature"):
            self.btn_apply_signature.setText(tr("visual_editor.btn_apply_sig", "Estampar Firma"))

        # Controles Tab Numeración
        if hasattr(self, "lbl_num_fmt"):
            self.lbl_num_fmt.setText(tr("visual_editor.num_fmt_label", "Formato de numeración:"))
        if hasattr(self, "lbl_num_pos"):
            self.lbl_num_pos.setText(tr("visual_editor.num_pos_label", "Ubicación:"))
        if hasattr(self, "lbl_num_start"):
            self.lbl_num_start.setText(tr("visual_editor.num_start_label", "Iniciar en número:"))
        if hasattr(self, "btn_apply_numbers"):
            self.btn_apply_numbers.setText(tr("visual_editor.btn_apply_num", "Insertar Numeración"))

        if hasattr(self, "btn_open_file"):
            self.btn_open_file.setToolTip(tr("visual_editor.tooltip_open_pdf", "Cargar un documento PDF para ver y editar sus páginas"))
        if hasattr(self, "btn_save_all"):
            self.btn_save_all.setToolTip(tr("visual_editor.tooltip_save_pdf", "Consolidar y exportar el PDF con trazos, textos, formas y orden de páginas"))
        if hasattr(self, "btn_refresh_preview"):
            self.btn_refresh_preview.setText(tr("visual_editor.btn_refresh_preview", "Actualizar Vista"))
        if hasattr(self, "wm_text_input"):
            self.wm_text_input.setPlaceholderText(tr("visual_editor.wm_placeholder", "Ej. CONFIDENCIAL"))
        if hasattr(self, "combo_sig_pos") and self.combo_sig_pos.count() >= 5:
            self.combo_sig_pos.setItemText(0, tr("visual_editor.pos_bottom_right", "Inferior Derecha"))
            self.combo_sig_pos.setItemText(1, tr("visual_editor.pos_bottom_left", "Inferior Izquierda"))
            self.combo_sig_pos.setItemText(2, tr("visual_editor.pos_bottom_center", "Inferior Centro"))
            self.combo_sig_pos.setItemText(3, tr("visual_editor.pos_top_right", "Superior Derecha"))
            self.combo_sig_pos.setItemText(4, tr("visual_editor.pos_center", "Centro"))
        if hasattr(self, "combo_num_fmt") and self.combo_num_fmt.count() >= 6:
            self.combo_num_fmt.setItemText(0, tr("visual_editor.fmt_no_preview", "Sin vista previa de numeración"))
            self.combo_num_fmt.setItemText(1, tr("visual_editor.fmt_page_of_total", "Página {page} de {total}"))
            self.combo_num_fmt.setItemText(2, tr("visual_editor.fmt_pag_of_total", "Pág. {page}/{total}"))
            self.combo_num_fmt.setItemText(3, tr("visual_editor.fmt_simple_slash", "{page} / {total}"))
            self.combo_num_fmt.setItemText(4, tr("visual_editor.fmt_hyphens", "- {page} -"))
            self.combo_num_fmt.setItemText(5, tr("visual_editor.fmt_number_only", "{page}"))
        if hasattr(self, "combo_num_pos") and self.combo_num_pos.count() >= 5:
            self.combo_num_pos.setItemText(0, tr("visual_editor.pos_bottom_center", "Pie de página (Centro)"))
            self.combo_num_pos.setItemText(1, tr("visual_editor.pos_bottom_right", "Pie de página (Derecha)"))
            self.combo_num_pos.setItemText(2, tr("visual_editor.pos_bottom_left", "Pie de página (Izquierda)"))
            self.combo_num_pos.setItemText(3, tr("visual_editor.pos_top_center", "Encabezado (Centro)"))
            self.combo_num_pos.setItemText(4, tr("visual_editor.pos_top_right", "Encabezado (Derecha)"))

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del editor visual según el tema Onyx."""
        tokens = get_theme_tokens(mode)
        is_light = mode == "light"
        sb_qss = _onyx_scrollbar_qss(mode)

        self.lbl_subtitle.setStyleSheet(
            f"font-size: 9.5pt; color: {tokens.text_secondary}; background: transparent; border: none;"
        )
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {tokens.border_subtle}; max-height: 1px; border: none;")
        if hasattr(self, "lbl_current_page"):
            self.lbl_current_page.setStyleSheet(
                f"font-weight: 600; font-size: 9pt; color: {tokens.text_primary}; background: transparent; border: none;"
            )
        if hasattr(self, "lbl_zoom"):
            self.lbl_zoom.setStyleSheet(
                f"color: {tokens.text_secondary}; font-size: 9pt; background: transparent; border: none;"
            )
        if hasattr(self, "lbl_mode_hint"):
            self.lbl_mode_hint.setStyleSheet(
                f"color: {tokens.text_secondary}; font-size: 8.5pt; background: transparent; border: none;"
            )
        if hasattr(self, "btn_refresh_preview"):
            ref_bg = "#F1F5F9" if is_light else "#202023"
            ref_hov = "#E2E8F0" if is_light else "#27272A"
            self.btn_refresh_preview.setStyleSheet(f"""
                QPushButton {{
                    background-color: {ref_bg};
                    border: 1px solid {ACCENT};
                    border-radius: 6px;
                    color: {tokens.text_primary};
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    font-weight: 500;
                    padding: 5px 14px;
                    min-height: 32px;
                }}
                QPushButton:hover {{
                    background-color: {ref_hov};
                }}
            """)
        if hasattr(self, "editor_splitter"):
            hdl_col = "#CBD5E1" if is_light else "#27272A"
            self.editor_splitter.setStyleSheet(f"""
                QSplitter::handle {{
                    background-color: {hdl_col};
                    width: 2px;
                    margin: 4px 2px;
                }}
                QSplitter::handle:hover {{
                    background-color: {ACCENT};
                }}
            """)
        if hasattr(self, "_outer_scroll"):
            self._outer_scroll.setStyleSheet(
                f"QScrollArea {{ background: transparent; border: none; }} {sb_qss}"
            )
        if hasattr(self, "_tab_scrolls"):
            for tsc in self._tab_scrolls:
                tsc.setStyleSheet(
                    f"QScrollArea {{ background: transparent; border: none; }} {sb_qss}"
                )
        if hasattr(self, "tool_tabs"):
            pane_bg = tokens.bg_card
            pane_bdr = "#CBD5E1" if is_light else tokens.border_subtle
            tab_bg = "#F1F5F9" if is_light else "#18181B"
            tab_hov = "#E2E8F0" if is_light else "#27272A"
            tab_sel_bg = tokens.bg_card if is_light else "#1E1E22"
            tab_txt = tokens.text_secondary
            scr_bg = "#F1F5F9" if is_light else "#202023"
            scr_bdr = "#CBD5E1" if is_light else "#27272A"
            self.tool_tabs.setStyleSheet(f"""
                QTabWidget::pane {{
                    background-color: {pane_bg};
                    border: 1px solid {pane_bdr};
                    border-radius: 8px;
                    top: -1px;
                }}
                QTabBar {{
                    background: transparent;
                }}
                QTabBar::tab {{
                    background-color: {tab_bg};
                    color: {tab_txt};
                    border: 1px solid {pane_bdr};
                    border-bottom: none;
                    border-top-left-radius: 6px;
                    border-top-right-radius: 6px;
                    padding: 5px 6px;
                    margin-right: 1px;
                    font-size: 8pt;
                    font-weight: 500;
                }}
                QTabBar::tab:hover {{
                    background-color: {tab_hov};
                    color: {tokens.text_primary};
                }}
                QTabBar::tab:selected {{
                    background-color: {tab_sel_bg};
                    color: {ACCENT};
                    border-color: {pane_bdr};
                    border-bottom: 2px solid {ACCENT};
                    font-weight: 600;
                }}
                QTabBar::scroller {{
                    width: 22px;
                }}
                QTabBar QToolButton {{
                    background-color: {scr_bg};
                    border: 1px solid {scr_bdr};
                    border-radius: 4px;
                    color: {tokens.text_secondary};
                    margin: 1px;
                }}
                QTabBar QToolButton:hover {{
                    background-color: {tab_hov};
                    border-color: {ACCENT};
                    color: {tokens.text_primary};
                }}
            """)
        if hasattr(self, "thumb_list"):
            tl_bg = tokens.bg_card if is_light else "#18181B"
            tl_bdr = "#CBD5E1" if is_light else tokens.border_subtle
            self.thumb_list.setStyleSheet(f"""
                QListWidget {{
                    background-color: {tl_bg};
                    border: 1px solid {tl_bdr};
                    border-radius: 10px;
                    padding: 4px;
                }}
                QListWidget::item {{
                    background: transparent;
                    border: none;
                    padding: 0px;
                    margin: 0px;
                }}
                QListWidget::item:selected {{
                    background: transparent;
                    border: none;
                }}
                {sb_qss}
            """)
        if hasattr(self, "thumb_delegate"):
            self.thumb_delegate.set_dark(not is_light)
        if hasattr(self, "thumbs_collapsed_strip"):
            self.thumbs_collapsed_strip.update_theme(mode)
        if hasattr(self, "canvas_view"):
            self.canvas_view.update_theme(mode)
        if hasattr(self, "_mini_buttons"):
            for b in self._mini_buttons:
                _apply_mini_btn_style(b)
        mode_icon_col = "#334155" if is_light else "#94A3B8"
        if hasattr(self, "btn_zoom_out"):
            self.btn_zoom_out.setIcon(qta.icon("fa5s.search-minus", color=mode_icon_col))
        if hasattr(self, "btn_zoom_in"):
            self.btn_zoom_in.setIcon(qta.icon("fa5s.search-plus", color=mode_icon_col))
        if hasattr(self, "btn_zoom_fit"):
            self.btn_zoom_fit.setIcon(qta.icon("fa5s.compress", color=mode_icon_col))
        if hasattr(self, "btn_undo_ann"):
            undo_col = "#334155" if is_light else "#94A3B8"
            self.btn_undo_ann.setIcon(qta.icon("fa5s.undo", color=undo_col))
        if hasattr(self, "btn_tools_overflow"):
            self.btn_tools_overflow.setIcon(qta.icon("fa5s.ellipsis-h", color=mode_icon_col))
            self._update_responsive_ribbon()
        if hasattr(self, "thumb_list") and self.thumb_list.count() > 0:
            self._refresh_thumbnail_badges()

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._outer_scroll = scroll

        container = QWidget()
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(16, 14, 16, 14)
        main_layout.setSpacing(8)

        # ── Encabezado Elástico y Responsivo ──
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title_line = QHBoxLayout()
        title_line.setSpacing(8)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.edit", color=ACCENT).pixmap(24, 24))
        self.lbl_title = QLabel(tr("panels.editor.title", "Editor y Visor PDF"))
        self.lbl_title.setStyleSheet(
            f"font-size: 18pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        self.lbl_title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        title_line.addWidget(icon_title)
        title_line.addWidget(self.lbl_title)
        title_line.addStretch()

        self.lbl_subtitle = QLabel(
            tr("panels.editor.subtitle", "Visualiza, reordena, dibuja en el lienzo interactivo y aplica marcas de agua, firmas o numeración.")
        )
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setMinimumWidth(0)
        self.lbl_subtitle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.lbl_subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;"
        )
        title_box.addLayout(title_line)
        title_box.addWidget(self.lbl_subtitle)
        header_row.addLayout(title_box, 1)

        # Botones de cabecera con contenedor elástico y alineación segura
        header_btn_box = QHBoxLayout()
        header_btn_box.setSpacing(8)
        header_btn_box.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.btn_open_file = QPushButton(tr("buttons.open_file", "Abrir PDF"))
        self.btn_open_file.setIcon(get_icon("fa5s.folder-open", color=ACCENT))
        self.btn_open_file.setMinimumHeight(34)
        self.btn_open_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_file.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.btn_open_file.setToolTip(tr("visual_editor.tooltip_open_pdf", "Cargar un documento PDF para ver y editar sus páginas"))
        self.btn_open_file.clicked.connect(self._choose_file)

        self.btn_save_all = QPushButton(tr("visual_editor.btn_export", "Guardar / Exportar PDF"))
        self.btn_save_all.setIcon(get_icon("fa5s.save", color="#FFFFFF"))
        self.btn_save_all.setMinimumHeight(34)
        self.btn_save_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_all.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.btn_save_all.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_save_all.setToolTip(tr("visual_editor.tooltip_save_pdf", "Consolidar y exportar el PDF con trazos, textos, formas y orden de páginas"))
        self.btn_save_all.setEnabled(False)
        self.btn_save_all.clicked.connect(self._save_modified_pdf)

        header_btn_box.addWidget(self.btn_open_file)
        header_btn_box.addWidget(self.btn_save_all)
        header_row.addLayout(header_btn_box, 0)
        main_layout.addLayout(header_row)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        main_layout.addWidget(self.sep)

        # ── Contenedor central (Stack: Vista vacía / Vista de trabajo) ──
        self.view_stack = ResponsiveStackedWidget()

        # Vista 0: DropZone vacía
        self.empty_view = QWidget()
        empty_layout = QVBoxLayout(self.empty_view)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_zone = DropZone(self, single_file=True, accent_color=ACCENT)
        self.drop_zone.setMinimumHeight(220)
        self.drop_zone.setMaximumWidth(640)
        self.drop_zone.files_dropped.connect(self._load_file)
        empty_layout.addWidget(self.drop_zone)
        self.view_stack.addWidget(self.empty_view)

        # Vista 1: Editor interactivo
        self.editor_view = QWidget()
        self._setup_editor_view()
        self.view_stack.addWidget(self.editor_view)

        main_layout.addWidget(self.view_stack, 1)

        # Barra de nombre inteligente de salida
        self.output_name_bar = SmartOutputNameWidget(
            default_stem="Documento_Editado",
            extension=".pdf",
            accent_color=ACCENT,
            parent=self,
        )
        self.output_name_bar.enter_pressed.connect(self._save_modified_pdf)
        main_layout.addWidget(self.output_name_bar)

        # Barra de progreso común para operaciones (conectada a HistoryRepository + PipelineManager)
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="editor")
        self.progress_panel.cancelled.connect(self._cancel_worker)
        main_layout.addWidget(self.progress_panel)

        self.view_stack.setCurrentIndex(0)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    # ──────────────────────────────────────────────────────────────────────────
    # CONSTRUCCIÓN DE LA VISTA DE EDICIÓN (3 COLUMNAS)
    # ──────────────────────────────────────────────────────────────────────────

    def _setup_editor_view(self):
        layout = QHBoxLayout(self.editor_view)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.editor_splitter = splitter
        self._tab_scrolls: list[QScrollArea] = []

        # ══════════════════════════════════════════════════════════════════════
        # COLUMNA 1: MINIATURAS TIPO POWERPOINT (escalado dinámico + colapsable)
        # ══════════════════════════════════════════════════════════════════════
        left_widget = QWidget()
        left_widget.setMinimumWidth(34)
        left_widget.setMaximumWidth(320)
        self.left_pane = left_widget
        left_outer = QVBoxLayout(left_widget)
        left_outer.setContentsMargins(0, 0, 2, 0)
        left_outer.setSpacing(0)

        self.thumbs_expanded_widget = QWidget()
        self.thumbs_expanded_widget.setMinimumWidth(0)
        self.thumbs_expanded_widget.setStyleSheet("background: transparent; border: none;")
        left_layout = QVBoxLayout(self.thumbs_expanded_widget)
        left_layout.setContentsMargins(0, 0, 2, 0)
        left_layout.setSpacing(6)

        self.lbl_pages_count = QLabel(tr("visual_editor.pages", "PÁGINAS"))
        self.lbl_pages_count.setStyleSheet(
            f"color: {ACCENT}; font-size: 8.5pt; font-weight: 700; background: transparent; border: none;"
        )
        left_layout.addWidget(self.lbl_pages_count)

        page_btns_row = QHBoxLayout()
        page_btns_row.setContentsMargins(0, 0, 0, 0)
        page_btns_row.setSpacing(3)

        self.btn_move_up = _mini_btn("fa5s.arrow-up", "Mover arriba", self._move_page_up, ACCENT, size=26)
        self.btn_move_down = _mini_btn("fa5s.arrow-down", "Mover abajo", self._move_page_down, ACCENT, size=26)
        self.btn_rotate_page = _mini_btn("fa5s.redo", "Rotar página 90°", self._rotate_current_page, ACCENT, size=26)
        self.btn_delete_page = _mini_btn("fa5s.trash-alt", "Eliminar página", self._delete_current_page, "#EF4444", size=26)

        for b in (self.btn_move_up, self.btn_move_down, self.btn_rotate_page, self.btn_delete_page):
            page_btns_row.addWidget(b)
        page_btns_row.addStretch()
        left_layout.addLayout(page_btns_row)

        self.thumb_list = QListWidget()
        self.thumb_list.setMinimumWidth(0)
        self.thumb_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.thumb_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.thumb_list.setUniformItemSizes(False)
        self.thumb_list.setMouseTracking(True)
        self.thumb_list.setSpacing(2)
        self.thumb_delegate = ThumbnailItemDelegate(self.thumb_list)
        self.thumb_list.setItemDelegate(self.thumb_delegate)
        self.thumb_list.currentRowChanged.connect(self._on_page_selected)
        self.thumb_list.model().rowsMoved.connect(self._on_rows_moved)
        left_layout.addWidget(self.thumb_list)

        self.thumbs_collapsed_strip = VerticalCollapseStrip(
            tr("visual_editor.thumbnails_strip", "Miniaturas"),
            parent=left_widget,
        )
        self.thumbs_collapsed_strip.clicked.connect(self._expand_thumbnails_pane)
        self.thumbs_collapsed_strip.hide()

        left_outer.addWidget(self.thumbs_expanded_widget, 1)
        left_outer.addWidget(self.thumbs_collapsed_strip, 1)

        splitter.addWidget(left_widget)

        # ══════════════════════════════════════════════════════════════════════
        # COLUMNA 2: VISOR CENTRAL HD INTERACTIVO (QGraphicsView + QGraphicsScene)
        # ══════════════════════════════════════════════════════════════════════
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(4, 0, 4, 0)
        center_layout.setSpacing(6)

        # Barra superior del visor: Cinta responsiva dinámica + botón de desbordamiento (⋯)
        self._nav_container = QWidget()
        self._nav_container.setMinimumWidth(0)
        self._nav_container.setFixedHeight(32)
        self._nav_container.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._nav_container.setStyleSheet("background: transparent; border: none;")
        nav_bar = QHBoxLayout(self._nav_container)
        nav_bar.setContentsMargins(0, 0, 0, 0)
        nav_bar.setSpacing(4)

        self.canvas_tool_group = QButtonGroup(self)
        self.canvas_tool_group.setExclusive(True)
        canvas_tools = [
            ("SELECT", "fa5s.mouse-pointer", "visual_editor.tool_select", "Modo Selección / Mover (SELECT)"),
            ("PENCIL", "fa5s.pen",           "visual_editor.tool_pencil", "Dibujo Libre con Lápiz (PENCIL)"),
            ("TEXT",   "fa5s.font",          "visual_editor.tool_text",   "Insertar Cuadro de Texto Editable (TEXT)"),
            ("RECT",   "fa5s.vector-square", "visual_editor.tool_rect",   "Insertar Rectángulo (SHAPE - Rect)"),
            ("CIRCLE", "fa5s.circle",        "visual_editor.tool_circle", "Insertar Círculo (SHAPE - Circle)"),
            ("LINE",   "fa5s.slash",         "visual_editor.tool_line",   "Insertar Línea (SHAPE - Line)"),
            ("ARROW",  "fa5s.arrow-right",   "visual_editor.tool_arrow",  "Insertar Flecha Vectorial (ARROW)"),
            ("STAR",   "fa5s.star",          "visual_editor.tool_star",   "Insertar Estrella Poligonal (STAR)"),
        ]
        self._tool_buttons: dict[str, QToolButton] = {}
        self._ribbon_entries = []
        for idx, (mode_key, icon_name, i18n_key, fallback_tip) in enumerate(canvas_tools):
            cb = lambda _checked=False, m=mode_key: self._set_canvas_tool(m)
            tbtn = _mini_btn(icon_name, tr(i18n_key, fallback_tip), cb, ACCENT, checkable=True, size=28)
            if idx == 0:
                tbtn.setChecked(True)
            self.canvas_tool_group.addButton(tbtn, idx)
            self._tool_buttons[mode_key] = tbtn
            nav_bar.addWidget(tbtn)
            self._ribbon_entries.append({
                "key": mode_key,
                "widget": tbtn,
                "icon": icon_name,
                "color": ACCENT,
                "i18n_key": i18n_key,
                "fallback": fallback_tip,
                "callback": cb,
            })

        # Acciones rápidas en la misma cinta responsiva (14 herramientas en total)
        self.btn_toolbar_color = _mini_btn("fa5s.palette", tr("visual_editor.change_color", "Cambiar color de trazo/texto"), self._pick_annotation_color, ACCENT, size=28)
        self.btn_undo_ann = _mini_btn("fa5s.undo", tr("visual_editor.undo", "Deshacer último elemento"), self._undo_annotation, "#94A3B8", size=28)
        self.btn_clear_ann = _mini_btn("fa5s.eraser", tr("visual_editor.clear", "Limpiar elementos de la página"), self._clear_page_annotations, "#EF4444", size=28)
        self.btn_nav_signature = _mini_btn("fa5s.signature", tr("visual_editor.signature", "Firmar Documento..."), self._open_signature_dialog, ACCENT, size=28)
        self.btn_nav_hf = _mini_btn("fa5s.heading", tr("visual_editor.header_footer", "Encabezados y Numeración..."), self._open_header_footer_dialog, ACCENT, size=28)
        self.btn_copy_text = _mini_btn("fa5s.copy", tr("visual_editor.copy_text", "Copiar texto de la página actual al portapapeles"), self._copy_page_text, ACCENT, size=28)

        extra_entries = [
            ("COLOR",         self.btn_toolbar_color, "fa5s.palette",   ACCENT,    "visual_editor.change_color",  "Cambiar color de trazo/texto", self._pick_annotation_color),
            ("UNDO",          self.btn_undo_ann,      "fa5s.undo",      "#94A3B8", "visual_editor.undo",          "Deshacer último elemento", self._undo_annotation),
            ("CLEAR",         self.btn_clear_ann,     "fa5s.eraser",    "#EF4444", "visual_editor.clear",         "Limpiar elementos de la página", self._clear_page_annotations),
            ("SIGNATURE",     self.btn_nav_signature, "fa5s.signature", ACCENT,    "visual_editor.signature",     "Firmar Documento...", self._open_signature_dialog),
            ("HEADER_FOOTER", self.btn_nav_hf,        "fa5s.heading",   ACCENT,    "visual_editor.header_footer", "Encabezados y Numeración...", self._open_header_footer_dialog),
            ("COPY_TEXT",     self.btn_copy_text,     "fa5s.copy",      ACCENT,    "visual_editor.copy_text",     "Copiar texto de la página actual al portapapeles", self._copy_page_text),
        ]
        for key, btn_w, icon_name, col, i18n_key, fallback_tip, cb in extra_entries:
            nav_bar.addWidget(btn_w)
            self._ribbon_entries.append({
                "key": key,
                "widget": btn_w,
                "icon": icon_name,
                "color": col,
                "i18n_key": i18n_key,
                "fallback": fallback_tip,
                "callback": cb,
            })

        self.btn_tools_overflow = QToolButton()
        self.btn_tools_overflow.setIcon(qta.icon("fa5s.ellipsis-h", color="#94A3B8"))
        self.btn_tools_overflow.setToolTip(tr("visual_editor.more_tools", "Más herramientas"))
        self.btn_tools_overflow.setFixedSize(28, 28)
        self.btn_tools_overflow.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_tools_overflow.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        _apply_mini_btn_style(self.btn_tools_overflow)
        self.tools_overflow_menu = QMenu(self.btn_tools_overflow)
        self.btn_tools_overflow.setMenu(self.tools_overflow_menu)
        self.btn_tools_overflow.hide()

        nav_bar.addWidget(self.btn_tools_overflow)
        nav_bar.addStretch()
        center_layout.addWidget(self._nav_container)

        self.lbl_mode_hint = QLabel(tr("visual_editor.mode_select", "Modo activo: Seleccionar / Mover elementos"))
        self.lbl_mode_hint.setStyleSheet("color: #9CA3AF; font-size: 8pt; background: transparent; border: none;")
        self.lbl_mode_hint.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.lbl_mode_hint.setMinimumWidth(0)
        center_layout.addWidget(self.lbl_mode_hint)

        # Escena y Vista Gráfica (QGraphicsScene + QGraphicsView)
        self.canvas_scene = PDFGraphicsScene(self)
        self.canvas_view = PDFGraphicsView(self.canvas_scene, self)
        self.viewer_label = self.canvas_scene  # Alias de compatibilidad
        center_layout.addWidget(self.canvas_view, 1)

        # Barra inferior del visor: Paginación compacta (izquierda) + Zoom y Actualizar (derecha)
        preview_bar = QHBoxLayout()
        preview_bar.setContentsMargins(0, 0, 0, 0)
        preview_bar.setSpacing(4)

        self.btn_prev_page = _mini_btn("fa5s.chevron-left", tr("visual_editor.prev_page", "Página anterior"), self._prev_page, ACCENT, size=28)
        self.lbl_current_page = QLabel("1 / 1")
        self.lbl_current_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_current_page.setMinimumWidth(38)
        self.lbl_current_page.setStyleSheet(
            "font-weight: 600; font-size: 8.5pt; color: #FFFFFF; background: transparent; border: none;"
        )
        self.btn_next_page = _mini_btn("fa5s.chevron-right", tr("visual_editor.next_page", "Página siguiente"), self._next_page, ACCENT, size=28)

        preview_bar.addWidget(self.btn_prev_page)
        preview_bar.addWidget(self.lbl_current_page)
        preview_bar.addWidget(self.btn_next_page)
        preview_bar.addStretch()

        # Controles de Zoom
        self.btn_zoom_out = _mini_btn("fa5s.search-minus", tr("visual_editor.zoom_out", "Alejar (Zoom Out)"), self._zoom_out, "#ABABAB", size=28)
        self.lbl_zoom = QLabel("100%")
        self.lbl_zoom.setStyleSheet("color: #ABABAB; font-size: 8.5pt; background: transparent; border: none;")
        self.lbl_zoom.setFixedWidth(36)
        self.lbl_zoom.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.btn_zoom_in = _mini_btn("fa5s.search-plus", tr("visual_editor.zoom_in", "Acercar (Zoom In)"), self._zoom_in, "#ABABAB", size=28)
        self.btn_zoom_fit = _mini_btn("fa5s.compress", tr("visual_editor.zoom_fit", "Restablecer zoom 100%"), self._zoom_reset, "#ABABAB", size=28)

        preview_bar.addWidget(self.btn_zoom_out)
        preview_bar.addWidget(self.lbl_zoom)
        preview_bar.addWidget(self.btn_zoom_in)
        preview_bar.addWidget(self.btn_zoom_fit)
        preview_bar.addSpacing(4)

        self.btn_refresh_preview = QPushButton(tr("visual_editor.btn_refresh_preview", "Actualizar Vista"))
        self.btn_refresh_preview.setIcon(get_icon("fa5s.sync-alt", color=ACCENT))
        self.btn_refresh_preview.setMinimumHeight(28)
        self.btn_refresh_preview.setStyleSheet(f"""
            QPushButton {{
                background-color: #202023;
                border: 1px solid {ACCENT};
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 12px;
                font-weight: 500;
                padding: 4px 10px;
                min-height: 28px;
            }}
            QPushButton:hover {{
                background-color: #27272A;
            }}
        """)
        self.btn_refresh_preview.clicked.connect(self._render_current_page_preview)
        preview_bar.addWidget(self.btn_refresh_preview)
        center_layout.addLayout(preview_bar)
        center_widget.setMinimumWidth(360)
        self.center_pane = center_widget

        splitter.addWidget(center_widget)

        # ══════════════════════════════════════════════════════════════════════
        # COLUMNA 3: HERRAMIENTAS DE EDICIÓN (Derecha)
        # ══════════════════════════════════════════════════════════════════════
        tools_widget = QWidget()
        tools_widget.setMinimumWidth(360)
        tools_widget.setMaximumWidth(460)
        self.tools_pane = tools_widget
        tools_layout = QVBoxLayout(tools_widget)
        tools_layout.setContentsMargins(8, 0, 4, 0)
        tools_layout.setSpacing(8)

        self.tools_title = QLabel(tr("visual_editor.tools_title", "HERRAMIENTAS DE EDICIÓN"))
        self.tools_title.setStyleSheet(
            f"color: {ACCENT}; font-size: 8.5pt; font-weight: 700; background: transparent; border: none;"
        )
        tools_layout.addWidget(self.tools_title)

        self.tool_tabs = QTabWidget()
        self.tool_tabs.setIconSize(QSize(12, 12))
        self.tool_tabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.tool_tabs.setUsesScrollButtons(True)

        # ── TAB 1: LIENZO / DIBUJO INTERACTIVO ──
        tab_ann = QWidget()
        tab_ann_layout = QVBoxLayout(tab_ann)
        tab_ann_layout.setContentsMargins(12, 12, 14, 12)
        tab_ann_layout.setSpacing(10)

        self.lbl_tool_draw = _label(tr("visual_editor.lbl_draw_tool", "Herramienta de dibujo:"))
        tab_ann_layout.addWidget(self.lbl_tool_draw)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        self._canvas_mode_btns = {}
        for m_label, m_key, m_icon in (
            (tr("visual_editor.tool_btn_select", "Mover"), "SELECT", "fa5s.mouse-pointer"),
            (tr("visual_editor.tool_btn_pencil", "Lápiz"), "PENCIL", "fa5s.pen"),
            (tr("visual_editor.tool_btn_text", "Texto"), "TEXT", "fa5s.font"),
            (tr("visual_editor.tool_btn_shape", "Forma"), "SHAPE", "fa5s.shapes"),
        ):
            mbtn = QPushButton(m_label)
            mbtn.setIcon(get_icon(m_icon, color=ACCENT))
            mbtn.setFixedHeight(28)
            mbtn.setStyleSheet("font-size: 8pt; padding: 2px 6px; border-radius: 6px;")
            mbtn.clicked.connect(lambda _, mk=m_key: self._set_canvas_tool(mk))
            mode_row.addWidget(mbtn)
            self._canvas_mode_btns[m_key] = mbtn
        tab_ann_layout.addLayout(mode_row)

        self.lbl_shape_type = _label(tr("visual_editor.lbl_shape_kind", "Tipo de forma geométrica (SHAPE):"))
        tab_ann_layout.addWidget(self.lbl_shape_type)
        self.combo_shape_kind = QComboBox()
        self.combo_shape_kind.addItem(tr("visual_editor.shape_rect", "Rectángulo"), "rect")
        self.combo_shape_kind.addItem(tr("visual_editor.shape_circle", "Círculo / Elipse"), "circle")
        self.combo_shape_kind.addItem(tr("visual_editor.shape_line", "Línea Recta"), "line")
        self.combo_shape_kind.addItem(tr("visual_editor.shape_arrow", "Flecha Vectorial"), "arrow")
        self.combo_shape_kind.addItem(tr("visual_editor.shape_star", "Estrella Poligonal"), "star")
        self.combo_shape_kind.currentIndexChanged.connect(self._on_shape_kind_changed)
        tab_ann_layout.addWidget(self.combo_shape_kind)

        self.lbl_stroke_color = _label(tr("visual_editor.lbl_stroke_color", "Color de trazo y texto:"))
        tab_ann_layout.addWidget(self.lbl_stroke_color)
        swatches_row = QHBoxLayout()
        swatches_row.setSpacing(6)
        quick_colors = ["#06B6D4", "#EF4444", "#22C55E", "#F59E0B", "#3B82F6", "#FFFFFF"]
        for hex_col in quick_colors:
            cbtn = QPushButton()
            cbtn.setFixedSize(24, 24)
            cbtn.setCursor(Qt.CursorShape.PointingHandCursor)
            cbtn.setToolTip(f"Color {hex_col}")
            cbtn.setStyleSheet(
                f"background-color: {hex_col}; border: 1.5px solid #3D3D3F; border-radius: 12px;"
            )
            cbtn.clicked.connect(lambda _, hc=hex_col: self._apply_quick_color(hc))
            swatches_row.addWidget(cbtn)

        self.btn_pick_color = QPushButton(tr("visual_editor.btn_more_colors", "Más..."))
        self.btn_pick_color.setIcon(get_icon("fa5s.palette", color=ACCENT))
        self.btn_pick_color.setFixedHeight(26)
        self.btn_pick_color.setStyleSheet("font-size: 8pt; padding: 2px 8px;")
        self.btn_pick_color.clicked.connect(self._pick_annotation_color)
        swatches_row.addWidget(self.btn_pick_color)
        tab_ann_layout.addLayout(swatches_row)

        self.lbl_stroke_width = _label(tr("visual_editor.lbl_stroke_width", "Grosor de línea (px):"))
        tab_ann_layout.addWidget(self.lbl_stroke_width)
        width_row = QHBoxLayout()
        self.slider_ann_width = QSlider(Qt.Orientation.Horizontal)
        self.slider_ann_width.setRange(1, 20)
        self.slider_ann_width.setValue(3)
        self.spin_ann_width = QSpinBox()
        self.spin_ann_width.setRange(1, 20)
        self.spin_ann_width.setValue(3)
        self.spin_ann_width.setMinimumWidth(68)
        self.slider_ann_width.valueChanged.connect(self._on_stroke_width_slider_changed)
        self.spin_ann_width.valueChanged.connect(self._on_stroke_width_changed)
        width_row.addWidget(self.slider_ann_width, 1)
        width_row.addWidget(self.spin_ann_width)
        tab_ann_layout.addLayout(width_row)

        self.lbl_text_init = _label(tr("visual_editor.lbl_init_text", "Texto inicial y tamaño de fuente (pt):"))
        tab_ann_layout.addWidget(self.lbl_text_init)
        txt_row = QHBoxLayout()
        self.ann_text_input = QLineEdit(tr("visual_editor.default_note", "Nota importante"))
        self.ann_text_input.textChanged.connect(lambda t: setattr(self.canvas_scene, "default_text", t))
        self.spin_ann_fontsize = QSpinBox()
        self.spin_ann_fontsize.setRange(8, 72)
        self.spin_ann_fontsize.setValue(16)
        self.spin_ann_fontsize.setMinimumWidth(68)
        self.spin_ann_fontsize.valueChanged.connect(self._on_font_size_changed)
        txt_row.addWidget(self.ann_text_input, 1)
        txt_row.addWidget(self.spin_ann_fontsize)
        tab_ann_layout.addLayout(txt_row)

        self.chk_ann_fill = QCheckBox(tr("visual_editor.chk_fill_shapes", "Rellenar formas geométricas"))
        self.chk_ann_fill.toggled.connect(lambda c: setattr(self.canvas_scene, "fill_enabled", c))
        tab_ann_layout.addWidget(self.chk_ann_fill)

        self.lbl_stroke_opac = _label(tr("visual_editor.lbl_stroke_opacity", "Opacidad del trazo / relleno:"))
        tab_ann_layout.addWidget(self.lbl_stroke_opac)
        opac_row = QHBoxLayout()
        self.slider_ann_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_ann_opacity.setRange(10, 100)
        self.slider_ann_opacity.setValue(100)
        self.lbl_ann_opacity = QLabel("100%")
        self.lbl_ann_opacity.setFixedWidth(36)
        self.slider_ann_opacity.valueChanged.connect(self._on_opacity_changed)
        opac_row.addWidget(self.slider_ann_opacity, 1)
        opac_row.addWidget(self.lbl_ann_opacity)
        tab_ann_layout.addLayout(opac_row)

        h_tab_acts = QHBoxLayout()
        self.btn_tab_sig = QPushButton(tr("visual_editor.btn_insert_signature", "Insertar Firma..."))
        self.btn_tab_sig.setIcon(get_icon("fa5s.signature", color=ACCENT))
        self.btn_tab_sig.clicked.connect(self._open_signature_dialog)
        self.btn_tab_hf = QPushButton(tr("visual_editor.btn_headers", "Encabezados..."))
        self.btn_tab_hf.setIcon(get_icon("fa5s.heading", color=ACCENT))
        self.btn_tab_hf.clicked.connect(self._open_header_footer_dialog)
        h_tab_acts.addWidget(self.btn_tab_sig)
        h_tab_acts.addWidget(self.btn_tab_hf)
        tab_ann_layout.addLayout(h_tab_acts)

        tab_ann_layout.addStretch()
        self.btn_save_annotations = QPushButton(tr("visual_editor.btn_export", "Guardar / Exportar PDF"))
        self.btn_save_annotations.setIcon(get_icon("fa5s.save", color="#FFFFFF"))
        self.btn_save_annotations.setMinimumHeight(34)
        self.btn_save_annotations.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_save_annotations.clicked.connect(self._save_modified_pdf)
        tab_ann_layout.addWidget(self.btn_save_annotations)

        scroll_ann = _wrap_tab_scroll(tab_ann)
        self._tab_scrolls.append(scroll_ann)
        self.tool_tabs.addTab(scroll_ann, tr("visual_editor.tab_canvas", "Lienzo"))

        # ── TAB 2: MARCA DE AGUA ──
        tab_wm = QWidget()
        tab_wm_layout = QVBoxLayout(tab_wm)
        tab_wm_layout.setContentsMargins(12, 12, 14, 12)
        tab_wm_layout.setSpacing(10)

        self.radio_wm_text = QRadioButton(tr("visual_editor.wm_custom_text", "Texto personalizado"))
        self.radio_wm_text.setChecked(True)
        self.radio_wm_img = QRadioButton(tr("visual_editor.wm_image_png", "Imagen (.PNG)"))
        tab_wm_layout.addWidget(self.radio_wm_text)

        self.wm_text_input = QLineEdit()
        self.wm_text_input.setPlaceholderText(tr("visual_editor.wm_placeholder", "Ej. CONFIDENCIAL"))
        self.wm_text_input.setText("")
        self.wm_text_input.textChanged.connect(self._on_tool_input_changed)
        tab_wm_layout.addWidget(self.wm_text_input)

        presets_row = QHBoxLayout()
        for preset in ("CONFIDENCIAL", "BORRADOR", "COPIA"):
            pbtn = QPushButton(preset)
            pbtn.setFixedHeight(24)
            pbtn.setStyleSheet("font-size: 7.5pt; padding: 2px 6px; border-radius: 4px;")
            pbtn.clicked.connect(lambda _, txt=preset: self.wm_text_input.setText(txt))
            presets_row.addWidget(pbtn)
        tab_wm_layout.addLayout(presets_row)

        tab_wm_layout.addWidget(self.radio_wm_img)

        self.wm_img_btn = QPushButton(tr("visual_editor.wm_btn_select_img", "Seleccionar Imagen PNG..."))
        self.wm_img_btn.setIcon(get_icon("fa5s.image", color=ACCENT))
        self.wm_img_btn.setFixedHeight(30)
        self.wm_img_btn.clicked.connect(self._select_wm_image)
        tab_wm_layout.addWidget(self.wm_img_btn)

        self.lbl_wm_img_name = QLabel(tr("visual_editor.wm_no_img", "Ninguna imagen seleccionada"))
        self.lbl_wm_img_name.setStyleSheet(f"color: {ACCENT}; font-size: 8pt; background: transparent; border: none;")
        tab_wm_layout.addWidget(self.lbl_wm_img_name)

        self.lbl_wm_rot = _label(tr("visual_editor.wm_rotation", "Ángulo de rotación:"))
        tab_wm_layout.addWidget(self.lbl_wm_rot)
        rot_row = QHBoxLayout()
        self.slider_wm_angle = QSlider(Qt.Orientation.Horizontal)
        self.slider_wm_angle.setRange(-90, 90)
        self.slider_wm_angle.setValue(45)
        self.lbl_wm_angle_val = QLabel("45°")
        self.slider_wm_angle.valueChanged.connect(
            lambda v: (self.lbl_wm_angle_val.setText(f"{v}°"), self._on_tool_input_changed())
        )
        rot_row.addWidget(self.slider_wm_angle)
        rot_row.addWidget(self.lbl_wm_angle_val)
        tab_wm_layout.addLayout(rot_row)

        self.lbl_wm_opac = _label(tr("visual_editor.wm_opacity", "Opacidad / Transparencia:"))
        tab_wm_layout.addWidget(self.lbl_wm_opac)
        op_row = QHBoxLayout()
        self.slider_wm_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_wm_opacity.setRange(10, 90)
        self.slider_wm_opacity.setValue(30)
        self.lbl_wm_op_val = QLabel("30%")
        self.slider_wm_opacity.valueChanged.connect(
            lambda v: (self.lbl_wm_op_val.setText(f"{v}%"), self._on_tool_input_changed())
        )
        op_row.addWidget(self.slider_wm_opacity)
        op_row.addWidget(self.lbl_wm_op_val)
        tab_wm_layout.addLayout(op_row)

        self.lbl_wm_scope = _label(tr("visual_editor.wm_scope", "Aplicar en:"))
        tab_wm_layout.addWidget(self.lbl_wm_scope)
        self.combo_wm_scope = QComboBox()
        self.combo_wm_scope.addItems([tr("visual_editor.scope_all", "Todas las páginas"), tr("visual_editor.scope_current", "Solo página actual")])
        tab_wm_layout.addWidget(self.combo_wm_scope)

        self.btn_apply_watermark = QPushButton(tr("visual_editor.btn_apply_wm", "Aplicar Marca de Agua"))
        self.btn_apply_watermark.setIcon(get_icon("fa5s.tint", color="#FFFFFF"))
        self.btn_apply_watermark.setMinimumHeight(34)
        self.btn_apply_watermark.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_apply_watermark.clicked.connect(self._apply_watermark_action)
        tab_wm_layout.addStretch()
        tab_wm_layout.addWidget(self.btn_apply_watermark)

        scroll_wm = _wrap_tab_scroll(tab_wm)
        self._tab_scrolls.append(scroll_wm)
        self.tool_tabs.addTab(scroll_wm, tr("visual_editor.tab_watermark", "Marca Agua"))

        # ── TAB 3: FIRMA / ESTAMPAR ──
        tab_sig = QWidget()
        tab_sig_layout = QVBoxLayout(tab_sig)
        tab_sig_layout.setContentsMargins(12, 12, 14, 12)
        tab_sig_layout.setSpacing(10)

        self.lbl_sig_img = _label(tr("visual_editor.sig_img_label", "Imagen de la firma (.png transparente):"))
        tab_sig_layout.addWidget(self.lbl_sig_img)
        self.btn_select_sig = QPushButton(tr("visual_editor.btn_load_sig", "Cargar Firma..."))
        self.btn_select_sig.setIcon(get_icon("fa5s.file-signature", color=ACCENT))
        self.btn_select_sig.setMinimumHeight(32)
        self.btn_select_sig.clicked.connect(self._select_sig_image)
        tab_sig_layout.addWidget(self.btn_select_sig)

        self.lbl_sig_file = QLabel(tr("visual_editor.sig_no_file", "Ninguna firma cargada"))
        self.lbl_sig_file.setStyleSheet(f"color: {ACCENT}; font-size: 8pt; background: transparent; border: none;")
        tab_sig_layout.addWidget(self.lbl_sig_file)

        self.lbl_sig_text = _label(tr("visual_editor.sig_text_label", "Texto aclaratorio / pie:"))
        tab_sig_layout.addWidget(self.lbl_sig_text)
        self.sig_text_input = QLineEdit()
        self.sig_text_input.setPlaceholderText(tr("visual_editor.sig_placeholder", "Ej. Firmado digitalmente"))
        self.sig_text_input.textChanged.connect(self._on_tool_input_changed)
        tab_sig_layout.addWidget(self.sig_text_input)

        self.lbl_sig_pos = _label(tr("visual_editor.sig_pos_label", "Posición en la página:"))
        tab_sig_layout.addWidget(self.lbl_sig_pos)
        self.combo_sig_pos = QComboBox()
        self.combo_sig_pos.addItem(tr("visual_editor.pos_bottom_right", "Inferior Derecha"), "bottom-right")
        self.combo_sig_pos.addItem(tr("visual_editor.pos_bottom_left", "Inferior Izquierda"), "bottom-left")
        self.combo_sig_pos.addItem(tr("visual_editor.pos_bottom_center", "Inferior Centro"), "bottom-center")
        self.combo_sig_pos.addItem(tr("visual_editor.pos_top_right", "Superior Derecha"), "top-right")
        self.combo_sig_pos.addItem(tr("visual_editor.pos_center", "Centro"), "center")
        self.combo_sig_pos.currentIndexChanged.connect(self._on_tool_input_changed)
        tab_sig_layout.addWidget(self.combo_sig_pos)

        self.lbl_sig_scope = _label(tr("visual_editor.sig_scope_label", "Destino:"))
        tab_sig_layout.addWidget(self.lbl_sig_scope)
        self.combo_sig_scope = QComboBox()
        self.combo_sig_scope.addItems([tr("visual_editor.scope_current", "Página actual"), tr("visual_editor.scope_all", "Todas las páginas")])
        tab_sig_layout.addWidget(self.combo_sig_scope)

        self.btn_apply_signature = QPushButton(tr("visual_editor.btn_apply_sig", "Estampar Firma"))
        self.btn_apply_signature.setIcon(get_icon("fa5s.signature", color="#FFFFFF"))
        self.btn_apply_signature.setMinimumHeight(34)
        self.btn_apply_signature.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_apply_signature.clicked.connect(self._apply_signature_action)
        tab_sig_layout.addStretch()
        tab_sig_layout.addWidget(self.btn_apply_signature)

        scroll_sig = _wrap_tab_scroll(tab_sig)
        self._tab_scrolls.append(scroll_sig)
        self.tool_tabs.addTab(scroll_sig, tr("visual_editor.tab_signature", "Firma"))

        # ── TAB 4: NUMERACIÓN ──
        tab_num = QWidget()
        tab_num_layout = QVBoxLayout(tab_num)
        tab_num_layout.setContentsMargins(12, 12, 14, 12)
        tab_num_layout.setSpacing(10)

        self.lbl_num_fmt = _label(tr("visual_editor.num_fmt_label", "Formato de numeración:"))
        tab_num_layout.addWidget(self.lbl_num_fmt)
        self.combo_num_fmt = QComboBox()
        self.combo_num_fmt.addItem(tr("visual_editor.fmt_no_preview", "Sin vista previa de numeración"), "")
        self.combo_num_fmt.addItem(tr("visual_editor.fmt_page_of_total", "Página {page} de {total}"), "Página {page} de {total}")
        self.combo_num_fmt.addItem(tr("visual_editor.fmt_pag_of_total", "Pág. {page}/{total}"), "Pág. {page}/{total}")
        self.combo_num_fmt.addItem(tr("visual_editor.fmt_simple_slash", "{page} / {total}"), "{page} / {total}")
        self.combo_num_fmt.addItem(tr("visual_editor.fmt_hyphens", "- {page} -"), "- {page} -")
        self.combo_num_fmt.addItem(tr("visual_editor.fmt_number_only", "{page}"), "{page}")
        self.combo_num_fmt.currentIndexChanged.connect(self._on_tool_input_changed)
        tab_num_layout.addWidget(self.combo_num_fmt)

        self.lbl_num_pos = _label(tr("visual_editor.num_pos_label", "Ubicación:"))
        tab_num_layout.addWidget(self.lbl_num_pos)
        self.combo_num_pos = QComboBox()
        self.combo_num_pos.addItem(tr("visual_editor.pos_bottom_center", "Pie de página (Centro)"), "bottom-center")
        self.combo_num_pos.addItem(tr("visual_editor.pos_bottom_right", "Pie de página (Derecha)"), "bottom-right")
        self.combo_num_pos.addItem(tr("visual_editor.pos_bottom_left", "Pie de página (Izquierda)"), "bottom-left")
        self.combo_num_pos.addItem(tr("visual_editor.pos_top_center", "Encabezado (Centro)"), "top-center")
        self.combo_num_pos.addItem(tr("visual_editor.pos_top_right", "Encabezado (Derecha)"), "top-right")
        self.combo_num_pos.currentIndexChanged.connect(self._on_tool_input_changed)
        tab_num_layout.addWidget(self.combo_num_pos)

        self.lbl_num_start = _label(tr("visual_editor.num_start_label", "Iniciar en número:"))
        tab_num_layout.addWidget(self.lbl_num_start)
        self.spin_num_start = QSpinBox()
        self.spin_num_start.setRange(1, 9999)
        self.spin_num_start.setValue(1)
        self.spin_num_start.setMinimumWidth(84)
        self.spin_num_start.valueChanged.connect(self._on_tool_input_changed)
        tab_num_layout.addWidget(self.spin_num_start)

        self.btn_apply_numbers = QPushButton(tr("visual_editor.btn_apply_num", "Insertar Numeración"))
        self.btn_apply_numbers.setIcon(get_icon("fa5s.list-ol", color="#FFFFFF"))
        self.btn_apply_numbers.setMinimumHeight(34)
        self.btn_apply_numbers.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_apply_numbers.clicked.connect(self._apply_numbering_action)
        tab_num_layout.addStretch()
        tab_num_layout.addWidget(self.btn_apply_numbers)

        scroll_num = _wrap_tab_scroll(tab_num)
        self._tab_scrolls.append(scroll_num)
        self.tool_tabs.addTab(scroll_num, tr("visual_editor.tab_numbering", "Numeración"))

        tools_layout.addWidget(self.tool_tabs)
        splitter.addWidget(tools_widget)

        splitter.setSizes([155, 505, 365])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        splitter.setCollapsible(2, False)
        splitter.splitterMoved.connect(self._on_splitter_moved)
        layout.addWidget(splitter)

        self._mini_buttons = [
            self.btn_move_up, self.btn_move_down, self.btn_rotate_page, self.btn_delete_page,
            self.btn_prev_page, self.btn_next_page, self.btn_toolbar_color, self.btn_undo_ann,
            self.btn_clear_ann, self.btn_nav_signature, self.btn_nav_hf, self.btn_copy_text,
            self.btn_tools_overflow, self.btn_zoom_out, self.btn_zoom_in, self.btn_zoom_fit
        ] + list(self._tool_buttons.values())
        self._update_responsive_ribbon()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "editor_splitter"):
            self._sync_thumbnails_layout()
            self._update_responsive_ribbon()

    def _on_splitter_moved(self, _pos: int = 0, _index: int = 0):
        if hasattr(self, "left_pane"):
            self._sync_thumbnails_collapse_state(self.left_pane.width())
            self._sync_thumbnails_layout()
        self._update_responsive_ribbon()

    def _sync_thumbnails_collapse_state(self, width: int):
        """Alterna automáticamente entre el panel de miniaturas y el listón vertical tipo PowerPoint."""
        if not hasattr(self, "thumbs_expanded_widget") or not hasattr(self, "thumbs_collapsed_strip"):
            return
        collapse_threshold = 95
        if width < collapse_threshold:
            if not self._thumbs_collapsed:
                self._thumbs_collapsed = True
                self.thumbs_expanded_widget.hide()
                self.thumbs_collapsed_strip.show()
                sizes = self.editor_splitter.sizes()
                if len(sizes) == 3 and sizes[0] != 34:
                    delta = sizes[0] - 34
                    self.editor_splitter.blockSignals(True)
                    self.editor_splitter.setSizes([34, max(360, sizes[1] + delta), sizes[2]])
                    self.editor_splitter.blockSignals(False)
        else:
            if self._thumbs_collapsed:
                self._thumbs_collapsed = False
                self.thumbs_collapsed_strip.hide()
                self.thumbs_expanded_widget.show()
            if width >= 110:
                self._last_thumbs_width = width

    def _expand_thumbnails_pane(self):
        """Re-expande el panel de miniaturas desde el listón colapsado a su ancho previo."""
        if not hasattr(self, "editor_splitter"):
            return
        target_w = max(145, min(300, self._last_thumbs_width or 160))
        self._thumbs_collapsed = False
        self.thumbs_collapsed_strip.hide()
        self.thumbs_expanded_widget.show()
        sizes = self.editor_splitter.sizes()
        if len(sizes) == 3:
            delta = target_w - sizes[0]
            self.editor_splitter.blockSignals(True)
            self.editor_splitter.setSizes([target_w, max(360, sizes[1] - delta), sizes[2]])
            self.editor_splitter.blockSignals(False)
        self._sync_thumbnails_layout()
        self._update_responsive_ribbon()

    def _sync_thumbnails_layout(self):
        """Re-escala dinámicamente las miniaturas al cambiar el ancho del panel izquierdo."""
        if hasattr(self, "thumb_list") and not self._thumbs_collapsed:
            self.thumb_list.doItemsLayout()
            self.thumb_list.viewport().update()

    def _update_responsive_ribbon(self, available_width: Optional[int] = None):
        """Calcula dinámicamente cuántos botones de la cinta caben y mueve solo los desbordados a ⋯."""
        if not hasattr(self, "_ribbon_entries") or not self._ribbon_entries or not hasattr(self, "tools_overflow_menu"):
            return
        if available_width is None:
            avail_w = (self.center_pane.width() - 8) if hasattr(self, "center_pane") else 0
            if avail_w <= 0:
                avail_w = 352
        else:
            avail_w = max(0, int(available_width))

        total = len(self._ribbon_entries)
        btn_w = 28
        spacing = 4
        step = btn_w + spacing
        full_width = total * btn_w + max(0, total - 1) * spacing

        menu = self.tools_overflow_menu
        menu.clear()

        if avail_w >= full_width:
            for entry in self._ribbon_entries:
                entry["widget"].setVisible(True)
            self.btn_tools_overflow.setVisible(False)
            return

        # Reservar espacio para el botón de desbordamiento (⋯)
        usable = max(0, avail_w - (btn_w + spacing))
        n_vis = max(1, min(total - 1, (usable + spacing) // step))

        for idx, entry in enumerate(self._ribbon_entries):
            entry["widget"].setVisible(idx < n_vis)

        configure_floating_menu(menu)
        is_light = get_resolved_theme() == "light"
        for entry in self._ribbon_entries[n_vis:]:
            col = "#334155" if (is_light and entry["color"] == "#94A3B8") else entry["color"]
            act = menu.addAction(
                get_icon(entry["icon"], color=col),
                tr(entry["i18n_key"], entry["fallback"]),
            )
            act.setData(entry["key"])
            act.triggered.connect(entry["callback"])
        self.btn_tools_overflow.setVisible(True)

    # ──────────────────────────────────────────────────────────────────────────
    # GESTIÓN DE HERRAMIENTAS DE DIBUJO EN QGRAPHICSSCENE
    # ──────────────────────────────────────────────────────────────────────────

    def _set_canvas_tool(self, mode: str):
        mode_up = mode.upper()
        if mode_up == "VIEW":
            mode_up = "SELECT"

        if mode_up in ("RECT", "CIRCLE", "LINE", "ARROW", "STAR"):
            self.canvas_scene.tool_mode = "SHAPE"
            self.canvas_scene.shape_kind = mode_up.lower()
            idx = self.combo_shape_kind.findData(mode_up.lower())
            if idx >= 0:
                self.combo_shape_kind.blockSignals(True)
                self.combo_shape_kind.setCurrentIndex(idx)
                self.combo_shape_kind.blockSignals(False)
            btn_key = mode_up
        elif mode_up == "SHAPE":
            self.canvas_scene.tool_mode = "SHAPE"
            btn_key = self.canvas_scene.shape_kind.upper()
        else:
            self.canvas_scene.tool_mode = mode_up
            btn_key = mode_up

        if btn_key in self._tool_buttons:
            self._tool_buttons[btn_key].setChecked(True)

        hints = {
            "SELECT": "Modo activo: Seleccionar / Mover elementos (haz clic o arrastra)",
            "PENCIL": "Modo activo: Lápiz libre (mantén presionado y arrastra sobre la página)",
            "TEXT":   "Modo activo: Cuadro de Texto (haz clic donde quieras escribir)",
            "SHAPE":  f"Modo activo: Forma geométrica ({self.canvas_scene.shape_kind.upper()})",
        }
        self.lbl_mode_hint.setText(hints.get(self.canvas_scene.tool_mode, ""))

        if self.canvas_scene.tool_mode == "SELECT":
            self.canvas_view.setCursor(Qt.CursorShape.ArrowCursor)
        elif self.canvas_scene.tool_mode == "TEXT":
            self.canvas_view.setCursor(Qt.CursorShape.IBeamCursor)
        else:
            self.canvas_view.setCursor(Qt.CursorShape.CrossCursor)

    def _on_shape_kind_changed(self):
        kind = self.combo_shape_kind.currentData()
        if kind:
            self.canvas_scene.shape_kind = kind
            self._set_canvas_tool(kind.upper())

    def _on_opacity_changed(self, val: int):
        op = max(0.1, min(1.0, val / 100.0))
        self.canvas_scene.opacity = op
        if hasattr(self, "lbl_ann_opacity"):
            self.lbl_ann_opacity.setText(f"{val}%")
        for item in self.canvas_scene.selectedItems():
            item.setOpacity(op)

    def _open_signature_dialog(self):
        dlg = SignatureDialog(self)
        if dlg.exec():
            pix = dlg.get_signature_pixmap()
            if pix and not pix.isNull():
                cw, ch = self.canvas_scene.canvas_dimensions()
                x = max(20.0, (cw - pix.width()) / 2.0)
                y = max(20.0, ch * 0.7)
                self.canvas_scene.add_signature_item(pix, x, y)

    def _open_header_footer_dialog(self):
        if not self._current_file:
            QMessageBox.information(self, tr("dialogs.warning", "Aviso"), tr("visual_editor.msg_load_pdf_first", "Primero debe cargar un archivo PDF en el editor."))
            return
        dlg = HeaderFooterDialog(self._current_file, self)
        if dlg.exec() and dlg.output_pdf and os.path.exists(dlg.output_pdf):
            self._load_file([dlg.output_pdf])

    def _copy_page_text(self):
        if not self._current_file or not os.path.exists(self._current_file):
            show_message(self.btn_copy_text, "No hay ningún documento abierto")
            return
        if not self._page_order or not (0 <= self._current_page_idx < len(self._page_order)):
            show_message(self.btn_copy_text, "Página no disponible")
            return
        orig_idx = self._page_order[self._current_page_idx]
        try:
            doc = fitz.open(self._current_file)
            text = doc[orig_idx].get_text() if 0 <= orig_idx < len(doc) else ""
            doc.close()
            if text and text.strip():
                QGuiApplication.clipboard().setText(text)
                show_message(self.btn_copy_text, f"Texto copiado ({len(text)} caracteres)")
            else:
                show_message(self.btn_copy_text, "La página no contiene texto seleccionable (¿documento escaneado?)")
        except Exception as e:
            show_message(self.btn_copy_text, f"Error al extraer texto: {e}")

    def _apply_quick_color(self, hex_color: str):
        col = QColor(hex_color)
        if col.isValid():
            self._update_selected_color(col)

    def _pick_annotation_color(self):
        col = QColorDialog.getColor(self.canvas_scene.stroke_color, self, "Seleccionar color")
        if col.isValid():
            self._update_selected_color(col)

    def _update_selected_color(self, col: QColor):
        self.canvas_scene.stroke_color = col
        self.btn_toolbar_color.setIcon(qta.icon("fa5s.palette", color=col.name()))
        for item in self.canvas_scene.selectedItems():
            if isinstance(item, QGraphicsTextItem):
                item.setDefaultTextColor(col)
            elif hasattr(item, "pen") and hasattr(item, "setPen"):
                p = item.pen()
                p.setColor(col)
                item.setPen(p)

    def _apply_stroke_width(self, value: int):
        self.canvas_scene.stroke_width = value
        for item in self.canvas_scene.selectedItems():
            if hasattr(item, "pen") and hasattr(item, "setPen"):
                p = item.pen()
                p.setWidthF(float(value))
                item.setPen(p)

    def _on_stroke_width_slider_changed(self, value: int):
        if self.spin_ann_width.value() != value:
            self.spin_ann_width.blockSignals(True)
            try:
                self.spin_ann_width.setValue(value)
            finally:
                self.spin_ann_width.blockSignals(False)
        self._apply_stroke_width(value)

    def _on_stroke_width_changed(self, value: int):
        if self.slider_ann_width.value() != value:
            self.slider_ann_width.blockSignals(True)
            try:
                self.slider_ann_width.setValue(value)
            finally:
                self.slider_ann_width.blockSignals(False)
        self._apply_stroke_width(value)

    def _on_font_size_changed(self, value: int):
        self.canvas_scene.font_size = value
        for item in self.canvas_scene.selectedItems():
            if isinstance(item, QGraphicsTextItem):
                f = item.font()
                f.setPointSize(value)
                item.setFont(f)

    def _sync_current_page_annotations(self):
        """Sincroniza los elementos actuales del QGraphicsScene en el diccionario por página."""
        if not self._current_file or not self._page_order:
            return
        extracted = self.canvas_scene.extract_annotations()
        if extracted:
            self._annotations[self._current_page_idx] = extracted
        elif self._current_page_idx in self._annotations:
            self._annotations.pop(self._current_page_idx, None)

    def _undo_annotation(self):
        self.canvas_scene.undo_last_item()
        self._sync_current_page_annotations()

    def _clear_page_annotations(self):
        self.canvas_scene.clear_user_items()
        self._annotations.pop(self._current_page_idx, None)

    # ──────────────────────────────────────────────────────────────────────────
    # CARGA DE ARCHIVO Y MINIATURAS MULTIHILO
    # ──────────────────────────────────────────────────────────────────────────

    def _choose_file(self):
        initial_dir = get_default_open_dir()
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Abrir documento PDF", initial_dir, "Archivos PDF (*.pdf)"
        )
        if filepath:
            remember_last_open_dir(filepath)
            self._load_file([filepath])

    def _load_file(self, filepaths: list):
        if not filepaths:
            return
        fp = filepaths[0]
        valid, error = validate_pdf_file(fp)
        if not valid:
            QMessageBox.warning(self, "Archivo no válido", error)
            return

        if error == "ENCRYPTED":
            QMessageBox.warning(
                self, "Documento Protegido",
                f"El archivo '{Path(fp).name}' tiene contraseña de protección.\n\n"
                "Para poder editarlo o visualizarlo, descífralo primero en la pestaña 'Seguridad'."
            )
            return

        self._current_file = fp
        self._current_page_idx = 0
        self._rotations.clear()
        self._annotations.clear()
        self.canvas_scene.clear_user_items()

        try:
            doc = fitz.open(fp)
            total_pages = doc.page_count
            doc.close()
        except Exception as e:
            QMessageBox.warning(self, "Error al abrir", f"No se pudo leer el PDF: {e}")
            return

        self._page_order = list(range(total_pages))
        self.lbl_pages_count.setText(f"PÁGINAS ({total_pages})")
        self.btn_save_all.setEnabled(True)
        self.progress_panel.reset()
        self.output_name_bar.set_suggested_name(f"{Path(fp).stem}_Editado", ".pdf")

        self.view_stack.setCurrentIndex(1)
        self._start_async_thumbnail_loading()
        self._render_current_page_preview(reload_scene_items=True)
        QTimer.singleShot(0, self._update_responsive_ribbon)

    def _start_async_thumbnail_loading(self):
        if self._thumb_thread and self._thumb_thread.isRunning():
            self._thumb_thread.cancel()
            self._thumb_thread.wait(1000)

        self._raw_thumbs.clear()
        self.thumb_list.clear()
        is_dark = get_resolved_theme() == "dark"

        for i, orig_idx in enumerate(self._page_order):
            item = QListWidgetItem("")
            item.setData(Qt.ItemDataRole.UserRole, orig_idx)
            item.setData(ROLE_THUMB_RAW, None)
            item.setToolTip(f"{tr('visual_editor.pages', 'Página')} {i + 1}")
            item.setIcon(QIcon(_compose_thumbnail_badge_pixmap(None, i + 1, is_dark=is_dark)))
            self.thumb_list.addItem(item)

        if self.thumb_list.count() > 0:
            self.thumb_list.blockSignals(True)
            self.thumb_list.setCurrentRow(0)
            self.thumb_list.blockSignals(False)

        self._thumb_thread = ThumbnailLoaderThread(self._current_file, self._page_order, target_width=240)
        self._thumb_thread.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._thumb_thread.start()
        self._sync_thumbnails_layout()

    def _refresh_thumbnail_badges(self):
        """Actualiza el badge numérico (1, 2, ...) y la geometría de miniaturas tras reordenar o cambiar tema."""
        is_dark = get_resolved_theme() == "dark"
        for row in range(self.thumb_list.count()):
            item = self.thumb_list.item(row)
            if item is None:
                continue
            orig_idx = item.data(Qt.ItemDataRole.UserRole)
            raw_pix = self._raw_thumbs.get(orig_idx)
            item.setText("")
            item.setData(ROLE_THUMB_RAW, raw_pix)
            item.setToolTip(f"{tr('visual_editor.pages', 'Página')} {row + 1}")
            item.setIcon(QIcon(_compose_thumbnail_badge_pixmap(raw_pix, row + 1, is_dark=is_dark)))
        self._sync_thumbnails_layout()

    def _on_thumbnail_ready(self, page_index: int, image: QImage):
        raw_pix = QPixmap.fromImage(image)
        self._raw_thumbs[page_index] = raw_pix
        is_dark = get_resolved_theme() == "dark"
        for row in range(self.thumb_list.count()):
            item = self.thumb_list.item(row)
            if item.data(Qt.ItemDataRole.UserRole) == page_index:
                item.setData(ROLE_THUMB_RAW, raw_pix)
                item.setIcon(QIcon(_compose_thumbnail_badge_pixmap(raw_pix, row + 1, is_dark=is_dark)))
                break
        self._sync_thumbnails_layout()

    # ──────────────────────────────────────────────────────────────────────────
    # RENDERIZADO DEL VISOR CENTRAL HD (150 DPI)
    # ──────────────────────────────────────────────────────────────────────────

    def _render_current_page_preview(self, reload_scene_items: bool = False):
        if not self._current_file or not self._page_order:
            return

        total = len(self._page_order)
        if self._current_page_idx >= total:
            self._current_page_idx = max(0, total - 1)

        orig_idx = self._page_order[self._current_page_idx]
        rot_offset = self._rotations.get(self._current_page_idx, 0)

        self.lbl_current_page.setText(f"{self._current_page_idx + 1} / {total}")
        self.btn_prev_page.setEnabled(self._current_page_idx > 0)
        self.btn_next_page.setEnabled(self._current_page_idx < total - 1)

        wm_text = None
        wm_angle = 45
        wm_opacity = 0.3
        if self.radio_wm_text.isChecked() and self.wm_text_input.text().strip():
            wm_text = self.wm_text_input.text().strip()
            wm_angle = self.slider_wm_angle.value()
            wm_opacity = self.slider_wm_opacity.value() / 100.0

        sig_img = self._signature_image_path
        sig_pos = self.combo_sig_pos.currentData()

        num_fmt = self.combo_num_fmt.currentData()
        num_pos = self.combo_num_pos.currentData()

        try:
            has_overlay_effects = bool(wm_text or (sig_img and os.path.exists(sig_img)) or num_fmt)
            if not has_overlay_effects:
                pix, _, _ = render_page_to_qpixmap(
                    self._current_file, orig_idx, dpi=150, rotation_offset=rot_offset
                )
            else:
                png_data = generate_live_preview(
                    input_path=self._current_file,
                    page_index=orig_idx,
                    watermark_text=wm_text,
                    watermark_opacity=wm_opacity,
                    watermark_angle=wm_angle,
                    stamp_img_path=sig_img,
                    stamp_position=sig_pos,
                    numbering_format=num_fmt if num_fmt else None,
                    numbering_position=num_pos,
                    rotation_offset=rot_offset,
                    annotations=None,
                    dpi=150
                )
                pix = QPixmap()
                pix.loadFromData(png_data)

            self.canvas_scene.set_background_pixmap(pix)

            if reload_scene_items:
                page_anns = self._annotations.get(self._current_page_idx, [])
                self.canvas_scene.load_annotations(page_anns)

            self._apply_view_zoom()
        except Exception:
            pass

    def _apply_view_zoom(self):
        self.canvas_view.resetTransform()
        if self._zoom_factor != 1.0:
            self.canvas_view.scale(self._zoom_factor, self._zoom_factor)
        self.lbl_zoom.setText(f"{int(round(self._zoom_factor * 100))}%")

    def _on_tool_input_changed(self):
        if hasattr(self, "_preview_timer"):
            self._preview_timer.start(120)
        else:
            self._render_current_page_preview(reload_scene_items=False)

    def _on_page_selected(self, row: int):
        if row >= 0 and row != self._current_page_idx:
            self._sync_current_page_annotations()
            self._current_page_idx = row
            self._render_current_page_preview(reload_scene_items=True)

    def _on_rows_moved(self, parent, start, end, destination, row):
        self._sync_current_page_annotations()
        new_order = []
        for i in range(self.thumb_list.count()):
            new_order.append(self.thumb_list.item(i).data(Qt.ItemDataRole.UserRole))
        self._page_order = new_order
        self._current_page_idx = self.thumb_list.currentRow()
        self._refresh_thumbnail_badges()
        self._render_current_page_preview(reload_scene_items=True)

    # ──────────────────────────────────────────────────────────────────────────
    # NAVEGACIÓN Y ZOOM
    # ──────────────────────────────────────────────────────────────────────────

    def _prev_page(self):
        if self._current_page_idx > 0:
            self.thumb_list.setCurrentRow(self._current_page_idx - 1)

    def _next_page(self):
        if self._current_page_idx < len(self._page_order) - 1:
            self.thumb_list.setCurrentRow(self._current_page_idx + 1)

    def _zoom_in(self):
        if self._zoom_factor < 3.0:
            self._zoom_factor = round(self._zoom_factor + 0.2, 2)
            self._apply_view_zoom()

    def _zoom_out(self):
        if self._zoom_factor > 0.4:
            self._zoom_factor = round(self._zoom_factor - 0.2, 2)
            self._apply_view_zoom()

    def _zoom_reset(self):
        self._zoom_factor = 1.0
        self._apply_view_zoom()

    # ──────────────────────────────────────────────────────────────────────────
    # ACCIONES RÁPIDAS DE PÁGINAS
    # ──────────────────────────────────────────────────────────────────────────

    def _move_page_up(self):
        row = self.thumb_list.currentRow()
        if row > 0:
            self._sync_current_page_annotations()
            item = self.thumb_list.takeItem(row)
            self.thumb_list.insertItem(row - 1, item)
            self._page_order.insert(row - 1, self._page_order.pop(row))
            self._annotations[row], self._annotations[row - 1] = (
                self._annotations.get(row - 1, []),
                self._annotations.get(row, []),
            )
            self.thumb_list.setCurrentRow(row - 1)
            self._refresh_thumbnail_badges()
            self._render_current_page_preview(reload_scene_items=True)

    def _move_page_down(self):
        row = self.thumb_list.currentRow()
        if row < self.thumb_list.count() - 1:
            self._sync_current_page_annotations()
            item = self.thumb_list.takeItem(row)
            self.thumb_list.insertItem(row + 1, item)
            self._page_order.insert(row + 1, self._page_order.pop(row))
            self._annotations[row], self._annotations[row + 1] = (
                self._annotations.get(row + 1, []),
                self._annotations.get(row, []),
            )
            self.thumb_list.setCurrentRow(row + 1)
            self._refresh_thumbnail_badges()
            self._render_current_page_preview(reload_scene_items=True)

    def _rotate_current_page(self):
        curr = self._rotations.get(self._current_page_idx, 0)
        self._rotations[self._current_page_idx] = (curr + 90) % 360
        self._render_current_page_preview(reload_scene_items=False)

    def _delete_current_page(self):
        if len(self._page_order) <= 1:
            QMessageBox.warning(self, tr("dialogs.action_not_allowed", "Acción no permitida"), tr("visual_editor.msg_cant_delete_single", "No puedes eliminar la única página del documento."))
            return

        row = self.thumb_list.currentRow()
        if row >= 0:
            self.thumb_list.takeItem(row)
            self._page_order.pop(row)
            self._annotations.pop(row, None)
            self._current_page_idx = min(row, len(self._page_order) - 1)
            self.thumb_list.setCurrentRow(self._current_page_idx)
            self.lbl_pages_count.setText(f"PÁGINAS ({len(self._page_order)})")
            self._refresh_thumbnail_badges()
            self._render_current_page_preview(reload_scene_items=True)

    # ──────────────────────────────────────────────────────────────────────────
    # OPERACIONES DE GUARDADO Y EXPORTACIÓN (PASO 3: PIPELINE + HISTORIAL)
    # ──────────────────────────────────────────────────────────────────────────

    def _select_wm_image(self):
        initial_dir = get_default_open_dir()
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar imagen para marca de agua", initial_dir, "Imágenes (*.png *.jpg *.jpeg *.webp)"
        )
        if path:
            remember_last_open_dir(path)
            self._signature_image_path = path
            self.lbl_wm_img_name.setText(Path(path).name)
            self._render_current_page_preview(reload_scene_items=False)

    def _select_sig_image(self):
        initial_dir = get_default_open_dir()
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar firma en imagen", initial_dir, "Imágenes (*.png *.jpg *.jpeg)"
        )
        if path:
            remember_last_open_dir(path)
            self._signature_image_path = path
            self.lbl_sig_file.setText(Path(path).name)
            self._render_current_page_preview(reload_scene_items=False)

    def _apply_watermark_action(self):
        if not self._current_file:
            return
        fallback_stem = f"{Path(self._current_file).stem}_MarcaAgua"
        out_path = self.output_name_bar.resolve_output_path(
            reference_file=self._current_file,
            fallback_stem=fallback_stem,
        )

        scope = self.combo_wm_scope.currentIndex()
        pages = [self._page_order[self._current_page_idx]] if scope == 1 else None

        self.progress_panel.start(
            "Aplicando marca de agua...",
            output_path=out_path,
            input_path=self._current_file,
            tool_id="editor"
        )

        if self.radio_wm_text.isChecked():
            text = self.wm_text_input.text().strip() or "CONFIDENCIAL"
            angle = self.slider_wm_angle.value()
            opacity = self.slider_wm_opacity.value() / 100.0
            self._worker = PDFWorker(
                apply_watermark_text, self._current_file, out_path,
                text, opacity=opacity, angle=angle, pages=pages
            )
        else:
            if not self._signature_image_path or not os.path.exists(self._signature_image_path):
                QMessageBox.warning(self, tr("dialogs.no_image", "Sin imagen"), tr("visual_editor.msg_select_png_first", "Selecciona una imagen PNG para la marca de agua."))
                self.progress_panel.reset()
                return
            opacity = self.slider_wm_opacity.value() / 100.0
            self._worker = PDFWorker(
                apply_watermark_image, self._current_file, out_path,
                self._signature_image_path, opacity=opacity, pages=pages
            )

        self._start_worker()

    def _apply_signature_action(self):
        if not self._current_file:
            return
        fallback_stem = f"{Path(self._current_file).stem}_Firmado"
        out_path = self.output_name_bar.resolve_output_path(
            reference_file=self._current_file,
            fallback_stem=fallback_stem,
        )

        pos = self.combo_sig_pos.currentData()
        target_p = self._page_order[self._current_page_idx]

        self.progress_panel.start(
            "Estampando firma en documento...",
            output_path=out_path,
            input_path=self._current_file,
            tool_id="editor"
        )
        self._worker = PDFWorker(
            stamp_signature,
            self._current_file, out_path,
            sig_image_path=self._signature_image_path,
            sig_text=self.sig_text_input.text(),
            target_page=target_p,
            position=pos
        )
        self._start_worker()

    def _apply_numbering_action(self):
        if not self._current_file:
            return
        fallback_stem = f"{Path(self._current_file).stem}_Numerado"
        out_path = self.output_name_bar.resolve_output_path(
            reference_file=self._current_file,
            fallback_stem=fallback_stem,
        )

        fmt = self.combo_num_fmt.currentData() or "Página {page} de {total}"
        pos = self.combo_num_pos.currentData()
        start = self.spin_num_start.value()

        self.progress_panel.start(
            "Insertando números de página...",
            output_path=out_path,
            input_path=self._current_file,
            tool_id="editor"
        )
        self._worker = PDFWorker(
            add_page_numbers,
            self._current_file, out_path,
            format_str=fmt,
            position=pos,
            start_num=start
        )
        self._start_worker()

    def _save_modified_pdf(self, output_path: Optional[str] = None):
        """
        Consolida y exporta el PDF con el orden de páginas, rotaciones y todos los
        elementos añadidos en el QGraphicsScene invocando `export_edited_pdf` mediante PDFWorker.
        """
        if not self._current_file:
            return

        self._sync_current_page_annotations()

        out_path = output_path if isinstance(output_path, str) and output_path else None
        if not out_path:
            out_path = self.output_name_bar.resolve_output_path(
                reference_file=self._current_file,
                fallback_stem=f"{Path(self._current_file).stem}_Editado",
            )
        if not out_path:
            return

        self.progress_panel.start(
            "Consolidando anotaciones y exportando PDF...",
            output_path=out_path,
            input_path=self._current_file,
            tool_id="editor"
        )
        self._worker = PDFWorker(
            export_edited_pdf,
            self._current_file,
            out_path,
            annotations_by_page=dict(self._annotations),
            page_order=list(self._page_order),
            rotations=dict(self._rotations)
        )
        self._start_worker()

    def _start_worker(self):
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()

    def _on_worker_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)

    def _cancel_worker(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
            self.progress_panel.reset()


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS DE UI
# ──────────────────────────────────────────────────────────────────────────────

def _apply_mini_btn_style(btn: QToolButton):
    mode = get_resolved_theme()
    if mode == "light":
        btn.setStyleSheet(f"""
            QToolButton {{
                background-color: #F1F5F9;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
            }}
            QToolButton:hover {{
                border-color: {ACCENT};
                background-color: #E2E8F0;
            }}
            QToolButton:checked {{
                background-color: #DCFCE7;
                border: 1.5px solid {ACCENT};
            }}
            QToolButton::menu-indicator {{
                image: none;
                width: 0px;
            }}
        """)
    else:
        btn.setStyleSheet(f"""
            QToolButton {{
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
            }}
            QToolButton:hover {{
                border-color: {ACCENT};
                background-color: #27272A;
            }}
            QToolButton:checked {{
                background-color: #143D2A;
                border: 1.5px solid {ACCENT};
            }}
            QToolButton::menu-indicator {{
                image: none;
                width: 0px;
            }}
        """)


def _mini_btn(icon_name: str, tooltip: str, slot, color: str = "#FFFFFF", checkable: bool = False, size: int = 30) -> QToolButton:
    btn = QToolButton()
    btn.setIcon(qta.icon(icon_name, color=color))
    btn.setToolTip(tooltip)
    btn.setFixedSize(size, size)
    btn.setCheckable(checkable)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    _apply_mini_btn_style(btn)
    btn.clicked.connect(slot)
    return btn


def _wrap_tab_scroll(content: QWidget) -> QScrollArea:
    """Envuelve el contenido interno de una pestaña de herramientas en un QScrollArea limpio."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
    scroll.setWidget(content)
    return scroll


def _label(text: str) -> QLabel:
    lbl = QLabel(text)
    mode = get_resolved_theme()
    col = "#64748B" if mode == "light" else "#ABABAB"
    lbl.setStyleSheet(
        f"color: {col}; font-size: 8.5pt; font-weight: 600; background: transparent; border: none;"
    )
    return lbl


# Alias oficial para compatibilidad
VisualEditorPanel = EditorPanel
