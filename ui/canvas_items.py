"""
Elementos gráficos vectoriales para el lienzo interactivo de SupraPDF Studio (v1.1.0 Onyx).
Implementa Requisito F06 y DEC-010:
- ArrowItem: Línea con punta de flecha calculada trigonométricamente.
- StarItem: Estrella poligonal de 5 puntas para anotaciones destacadas.
- LineItem: Línea con soporte para trazo continuo o discontinuo (DashLine).
- EllipseItem: Círculo y elipse con constreñimiento de proporción.
- SignatureItem: Imagen de firma con canal alfa transparente.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

from PySide6.QtWidgets import (
    QGraphicsItem, QGraphicsLineItem, QGraphicsEllipseItem,
    QGraphicsRectItem, QGraphicsPathItem, QGraphicsPixmapItem
)
from PySide6.QtCore import Qt, QPointF, QRectF, QLineF
from PySide6.QtGui import (
    QPen, QBrush, QColor, QPainterPath, QPixmap, QImage
)

ROLE_ITEM_TYPE = Qt.ItemDataRole.UserRole + 1
ROLE_OPACITY = Qt.ItemDataRole.UserRole + 2


class ArrowItem(QGraphicsPathItem):
    """Elemento vectorial de flecha con punta calculada trigonométricamente."""

    def __init__(self, p1: QPointF, p2: QPointF, parent: Optional[QGraphicsItem] = None):
        super().__init__(parent)
        self._p1 = p1
        self._p2 = p2
        self.setData(ROLE_ITEM_TYPE, "arrow")
        self._update_path()

    def set_points(self, p1: QPointF, p2: QPointF):
        self._p1 = p1
        self._p2 = p2
        self._update_path()

    def points(self) -> Tuple[QPointF, QPointF]:
        return self._p1, self._p2

    def _update_path(self):
        path = QPainterPath(self._p1)
        path.lineTo(self._p2)

        dx = self._p2.x() - self._p1.x()
        dy = self._p2.y() - self._p1.y()
        length = math.hypot(dx, dy)

        if length > 2.0:
            angle = math.atan2(dy, dx)
            pen_w = self.pen().widthF() if self.pen() else 2.0
            head_len = min(length * 0.35, max(12.0, pen_w * 4.0))

            w1 = QPointF(
                self._p2.x() - head_len * math.cos(angle - math.pi / 6.0),
                self._p2.y() - head_len * math.sin(angle - math.pi / 6.0)
            )
            w2 = QPointF(
                self._p2.x() - head_len * math.cos(angle + math.pi / 6.0),
                self._p2.y() - head_len * math.sin(angle + math.pi / 6.0)
            )

            # Trazo de punta de flecha
            path.moveTo(w1)
            path.lineTo(self._p2)
            path.lineTo(w2)

        self.setPath(path)


class StarItem(QGraphicsPathItem):
    """Elemento vectorial de estrella de 5 puntas para llamadas de atención y sellos."""

    def __init__(self, rect: QRectF, parent: Optional[QGraphicsItem] = None):
        super().__init__(parent)
        self._rect = rect
        self.setData(ROLE_ITEM_TYPE, "star")
        self._update_path()

    def set_rect(self, rect: QRectF):
        self._rect = rect
        self._update_path()

    def rect(self) -> QRectF:
        return self._rect

    def _update_path(self):
        norm_rect = self._rect.normalized()
        cx = norm_rect.center().x()
        cy = norm_rect.center().y()
        r_outer = min(norm_rect.width(), norm_rect.height()) / 2.0
        r_inner = r_outer * 0.42

        path = QPainterPath()
        if r_outer <= 1.0:
            self.setPath(path)
            return

        for i in range(10):
            angle = (i * math.pi / 5.0) - (math.pi / 2.0)
            r = r_outer if (i % 2 == 0) else r_inner
            pt = QPointF(cx + r * math.cos(angle), cy + r * math.sin(angle))
            if i == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)

        path.closeSubpath()
        self.setPath(path)


class LineItem(QGraphicsLineItem):
    """Línea recta vectorial con soporte para trazo continuo o discontinuo."""

    def __init__(self, x1: float, y1: float, x2: float, y2: float, dashed: bool = False, parent: Optional[QGraphicsItem] = None):
        super().__init__(x1, y1, x2, y2, parent)
        self.dashed = dashed
        self.setData(ROLE_ITEM_TYPE, "line")


class EllipseItem(QGraphicsEllipseItem):
    """Elipse o círculo vectorial."""

    def __init__(self, rect: QRectF, parent: Optional[QGraphicsItem] = None):
        super().__init__(rect, parent)
        self.setData(ROLE_ITEM_TYPE, "circle")


class SignatureItem(QGraphicsPixmapItem):
    """Item de imagen para firma manuscrita con transparencia y escalado proporcional."""

    def __init__(self, pixmap: QPixmap, parent: Optional[QGraphicsItem] = None):
        super().__init__(pixmap, parent)
        self.setData(ROLE_ITEM_TYPE, "signature")
        self.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
