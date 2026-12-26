"""
Diálogo y Pad de Firmas Avanzado para SupraPDF Studio (v1.1.0 Onyx).
Implementa Requisito F05 y DEC-010:
- Lienzo de trazo a mano alzada con interpolación suave por curvas de Bézier cuadráticas.
- Selección de color de tinta (negro, azul clásico, azul marino) y grosor.
- Importación de firmas existentes con extracción de tinta y transparencia de fondo blanco.
- Almacenamiento seguro local en %APPDATA%/SupraPDF_Studio/signatures/ y lista de rúbricas guardadas.
- Aviso explícito de rúbrica gráfica vs certificado criptográfico X.509.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QToolButton, QComboBox, QCheckBox,
    QSpinBox, QFileDialog, QMessageBox, QFrame
)
from PySide6.QtCore import Qt, Signal, QPointF, QRectF, QSize
from PySide6.QtGui import (
    QImage, QPixmap, QColor, QPainter, QPen, QPainterPath,
    QIcon, QFont
)
import qtawesome as qta

from utils.helpers import get_default_open_dir, remember_last_open_dir
from utils.theme import get_resolved_theme, TOOL_COLORS
from core.i18n import tr


def get_signatures_dir() -> Path:
    """Retorna y crea el directorio de firmas frecuentes del usuario."""
    app_data = os.getenv("APPDATA") or str(Path.home())
    sig_dir = Path(app_data) / "SupraPDF_Studio" / "signatures"
    sig_dir.mkdir(parents=True, exist_ok=True)
    return sig_dir


def remove_white_background(qimage: QImage, threshold: int = 220) -> QImage:
    """
    Convierte píxeles claros/blancos en 100% transparentes mediante umbralización de luminosidad
    para aislar la tinta manuscrita de la firma.
    """
    img = qimage.convertToFormat(QImage.Format.Format_ARGB32)
    w, h = img.width(), img.height()
    if w == 0 or h == 0:
        return img

    # Modificación vectorizada con NumPy ultra-rápida (2-3 ms)
    arr = np.frombuffer(img.constBits(), np.uint8).copy().reshape((h, w, 4))
    # Canal 0: B, Canal 1: G, Canal 2: R, Canal 3: Alpha
    luminance = 0.299 * arr[:, :, 2] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 0]
    arr[luminance > threshold, 3] = 0

    return QImage(arr.data, w, h, w * 4, QImage.Format.Format_ARGB32).copy()


class SignaturePadCanvas(QWidget):
    """Lienzo para captura de firma manuscrita con suavizado por curvas de Bézier."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(480, 200)
        self.setFixedHeight(220)
        self.setCursor(Qt.CursorShape.CrossCursor)

        self._pen_color = QColor("#1E40AF")  # Azul clásico por defecto
        self._pen_width = 3
        self._paths: List[Tuple[QPainterPath, QColor, int]] = []
        self._current_path: Optional[QPainterPath] = None
        self._current_points: List[QPointF] = []
        self._imported_image: Optional[QImage] = None

        self.setStyleSheet("background-color: #FFFFFF; border: 1.5px dashed #94A3B8; border-radius: 8px;")

    def set_ink_color(self, color: QColor):
        self._pen_color = color

    def set_pen_width(self, width: int):
        self._pen_width = width

    def is_empty(self) -> bool:
        return not self._paths and (self._imported_image is None or self._imported_image.isNull())

    def clear(self):
        self._paths.clear()
        self._current_path = None
        self._current_points.clear()
        self._imported_image = None
        self.update()

    def set_imported_image(self, img: QImage):
        self._paths.clear()
        self._imported_image = img
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pt = event.position()
            self._current_points = [pt]
            self._current_path = QPainterPath(pt)
            self._imported_image = None  # Al dibujar se prioriza el trazo manual
            self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self._current_path is not None:
            pt = event.position()
            self._current_points.append(pt)

            # Suavizado cuadrático: curva hacia el punto medio entre el anterior y el actual
            if len(self._current_points) >= 3:
                p0 = self._current_points[-2]
                mid_pt = QPointF((p0.x() + pt.x()) / 2.0, (p0.y() + pt.y()) / 2.0)
                self._current_path.quadTo(p0, mid_pt)
            else:
                self._current_path.lineTo(pt)

            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._current_path is not None:
            pt = event.position()
            self._current_path.lineTo(pt)
            self._paths.append((self._current_path, self._pen_color, self._pen_width))
            self._current_path = None
            self._current_points.clear()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # Fondo blanco para el área de dibujo
        painter.fillRect(self.rect(), Qt.GlobalColor.white)

        # Línea guía de base para la firma (estilo documento legal)
        painter.setPen(QPen(QColor("#E2E8F0"), 1, Qt.PenStyle.DashLine))
        y_baseline = int(self.height() * 0.75)
        painter.drawLine(30, y_baseline, self.width() - 30, y_baseline)

        # Si hay imagen importada, renderizarla centrada
        if self._imported_image and not self._imported_image.isNull():
            scaled = self._imported_image.scaled(
                self.size() - QSize(40, 40),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawImage(x, y, scaled)

        # Renderizar trazos guardados
        for path, col, w in self._paths:
            pen = QPen(col, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawPath(path)

        # Renderizar trazo en curso
        if self._current_path:
            pen = QPen(self._pen_color, self._pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawPath(self._current_path)

    def render_signature_image(self, auto_crop: bool = True) -> QImage:
        """Renderiza la firma sobre un QImage con fondo 100% transparente y recorte ajustado."""
        if self._imported_image and not self._imported_image.isNull():
            return self._imported_image

        # Dibujar en buffer ARGB32 transparente
        img = QImage(self.width(), self.height(), QImage.Format.Format_ARGB32)
        img.fill(Qt.GlobalColor.transparent)

        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for path, col, w in self._paths:
            pen = QPen(col, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawPath(path)
        painter.end()

        if not auto_crop or not self._paths:
            return img

        # Recorte automático según el bounding box de los trazos con margen de 10px
        total_rect = self._paths[0][0].boundingRect()
        for path, _, _ in self._paths[1:]:
            total_rect = total_rect.united(path.boundingRect())

        margin = 12
        crop_rect = QRectF(
            max(0, total_rect.left() - margin),
            max(0, total_rect.top() - margin),
            min(self.width(), total_rect.width() + (margin * 2)),
            min(self.height(), total_rect.height() + (margin * 2))
        )
        return img.copy(crop_rect.toRect())


class SignatureDialog(QDialog):
    """Diálogo modal interactivo para firma manuscrita y rúbrica visual."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dialogs.signature.title", "Firma Manuscrita y Rúbrica Visual"))
        self.setFixedSize(540, 480)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._result_image: Optional[QImage] = None
        self._setup_ui()
        self._load_saved_signatures()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Encabezado
        h_head = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon("fa5s.signature", color="#06B6D4").pixmap(26, 26))
        h_head.addWidget(icon_lbl)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        lbl_t = QLabel(tr("dialogs.signature.header", "Lienzo de Firma Digital"))
        lbl_t.setStyleSheet("font-size: 12pt; font-weight: 800; color: #FFFFFF;")
        lbl_sub = QLabel(tr("dialogs.signature.subtitle", "Traza tu rúbrica con trazos suavizados o importa una imagen existente."))
        lbl_sub.setStyleSheet("font-size: 8.5pt; color: #94A3B8;")
        v_head.addWidget(lbl_t)
        v_head.addWidget(lbl_sub)
        h_head.addLayout(v_head)
        h_head.addStretch()
        layout.addLayout(h_head)

        # Canvas
        self.canvas = SignaturePadCanvas(self)
        layout.addWidget(self.canvas)

        # Barra de herramientas del lienzo
        h_tools = QHBoxLayout()
        h_tools.setSpacing(10)

        # Selector de color de tinta
        lbl_ink = QLabel(tr("dialogs.signature.ink_color", "Tinta:"))
        lbl_ink.setStyleSheet("color: #E2E8F0; font-size: 9pt; font-weight: 600;")
        h_tools.addWidget(lbl_ink)

        self.btn_ink_blue = QPushButton(tr("dialogs.signature.color_blue", "Azul"))
        self.btn_ink_blue.setCheckable(True)
        self.btn_ink_blue.setChecked(True)
        self.btn_ink_blue.setStyleSheet("background-color: #1E40AF; color: #FFFFFF; font-weight: 700; border-radius: 4px; padding: 4px 10px;")
        self.btn_ink_blue.clicked.connect(lambda: self._set_color("#1E40AF"))
        h_tools.addWidget(self.btn_ink_blue)

        self.btn_ink_black = QPushButton(tr("dialogs.signature.color_black", "Negro"))
        self.btn_ink_black.setCheckable(True)
        self.btn_ink_black.setStyleSheet("background-color: #000000; color: #FFFFFF; font-weight: 700; border-radius: 4px; padding: 4px 10px; border: 1px solid #3F3F46;")
        self.btn_ink_black.clicked.connect(lambda: self._set_color("#000000"))
        h_tools.addWidget(self.btn_ink_black)

        self.btn_ink_navy = QPushButton(tr("dialogs.signature.color_navy", "Marino"))
        self.btn_ink_navy.setCheckable(True)
        self.btn_ink_navy.setStyleSheet("background-color: #0F172A; color: #FFFFFF; font-weight: 700; border-radius: 4px; padding: 4px 10px; border: 1px solid #3F3F46;")
        self.btn_ink_navy.clicked.connect(lambda: self._set_color("#0F172A"))
        h_tools.addWidget(self.btn_ink_navy)

        h_tools.addSpacing(10)

        # Grosor
        lbl_w = QLabel(tr("dialogs.signature.width", "Grosor:"))
        lbl_w.setStyleSheet("color: #E2E8F0; font-size: 9pt;")
        h_tools.addWidget(lbl_w)

        self.spin_width = QSpinBox()
        self.spin_width.setRange(1, 8)
        self.spin_width.setValue(3)
        self.spin_width.setFixedWidth(50)
        self.spin_width.valueChanged.connect(self.canvas.set_pen_width)
        h_tools.addWidget(self.spin_width)

        h_tools.addStretch()

        self.btn_clear = QPushButton(tr("dialogs.signature.btn_clear", "Limpiar"))
        self.btn_clear.setIcon(qta.icon("fa5s.eraser", color="#94A3B8"))
        self.btn_clear.clicked.connect(self.canvas.clear)
        h_tools.addWidget(self.btn_clear)

        self.btn_import = QPushButton(tr("dialogs.signature.btn_import", "Importar Imagen..."))
        self.btn_import.setIcon(qta.icon("fa5s.file-image", color="#06B6D4"))
        self.btn_import.clicked.connect(self._import_image)
        h_tools.addWidget(self.btn_import)

        layout.addLayout(h_tools)

        # Sección de firmas guardadas
        h_saved = QHBoxLayout()
        h_saved.setSpacing(10)
        lbl_saved = QLabel(tr("dialogs.signature.saved", "Guardadas:"))
        lbl_saved.setStyleSheet("color: #94A3B8; font-size: 9pt;")
        h_saved.addWidget(lbl_saved)

        self.combo_saved = QComboBox()
        self.combo_saved.addItem(tr("dialogs.signature.select_saved", "-- Seleccionar firma guardada --"))
        self.combo_saved.currentIndexChanged.connect(self._on_saved_selected)
        h_saved.addWidget(self.combo_saved, 1)

        self.chk_save = QCheckBox(tr("dialogs.signature.chk_save", "Guardar firma para uso frecuente"))
        self.chk_save.setStyleSheet("color: #E2E8F0; font-size: 8.5pt;")
        h_saved.addWidget(self.chk_save)
        layout.addLayout(h_saved)

        # Aviso legal de rúbrica visual
        disclaimer_box = QFrame()
        disclaimer_box.setStyleSheet("background-color: #1E1E22; border-left: 3px solid #06B6D4; border-radius: 4px; padding: 6px 10px;")
        h_disc = QHBoxLayout(disclaimer_box)
        h_disc.setContentsMargins(4, 4, 4, 4)
        h_disc.setSpacing(8)

        disc_icon = QLabel()
        disc_icon.setPixmap(qta.icon("fa5s.info-circle", color="#06B6D4").pixmap(16, 16))
        h_disc.addWidget(disc_icon)

        lbl_disc = QLabel(
            tr("dialogs.signature.disclaimer",
               "Nota: Esta firma es una rúbrica gráfica visual de acuerdo con el modelo de privacidad offline, no un certificado criptográfico X.509.")
        )
        lbl_disc.setWordWrap(True)
        lbl_disc.setStyleSheet("font-size: 8pt; color: #94A3B8; background: transparent; border: none;")
        h_disc.addWidget(lbl_disc, 1)
        layout.addWidget(disclaimer_box)

        layout.addStretch()

        # Botones de diálogo
        h_btns = QHBoxLayout()
        h_btns.addStretch()

        self.btn_cancel = QPushButton(tr("dialogs.cancel", "Cancelar"))
        self.btn_cancel.clicked.connect(self.reject)
        h_btns.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton(tr("dialogs.signature.btn_apply", "Aplicar Firma"))
        self.btn_apply.setIcon(qta.icon("fa5s.check", color="#FFFFFF"))
        self.btn_apply.setStyleSheet("""
            QPushButton {
                background-color: #06B6D4;
                color: #FFFFFF;
                font-weight: 700;
                padding: 6px 18px;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background-color: #0891B2;
            }
        """)
        self.btn_apply.clicked.connect(self._on_apply)
        h_btns.addWidget(self.btn_apply)

        layout.addLayout(h_btns)

    def _set_color(self, hex_color: str):
        self.btn_ink_blue.setChecked(hex_color == "#1E40AF")
        self.btn_ink_black.setChecked(hex_color == "#000000")
        self.btn_ink_navy.setChecked(hex_color == "#0F172A")
        self.canvas.set_ink_color(QColor(hex_color))

    def _import_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("dialogs.signature.import_title", "Importar Imagen de Firma"),
            get_default_open_dir(),
            "Imágenes (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            remember_last_open_dir(path)
            raw_img = QImage(path)
            if not raw_img.isNull():
                clean_img = remove_white_background(raw_img)
                self.canvas.set_imported_image(clean_img)

    def _load_saved_signatures(self):
        sig_dir = get_signatures_dir()
        files = sorted(list(sig_dir.glob("*.png")))
        self.combo_saved.clear()
        self.combo_saved.addItem(tr("dialogs.signature.select_saved", "-- Seleccionar firma guardada --"))
        for f in files:
            self.combo_saved.addItem(f.stem, str(f))

    def _on_saved_selected(self, index: int):
        if index <= 0:
            return
        path = self.combo_saved.itemData(index)
        if path and os.path.exists(path):
            img = QImage(path)
            if not img.isNull():
                self.canvas.set_imported_image(img)

    def _on_apply(self):
        if self.canvas.is_empty():
            QMessageBox.warning(self, "Aviso", tr("dialogs.signature.empty_warning", "Por favor dibuje su firma o importe una imagen antes de aplicar."))
            return

        self._result_image = self.canvas.render_signature_image(auto_crop=True)

        if self.chk_save.isChecked() and self._result_image:
            sig_dir = get_signatures_dir()
            count = len(list(sig_dir.glob("firma_*.png"))) + 1
            save_path = sig_dir / f"firma_{count}.png"
            self._result_image.save(str(save_path), "PNG")

        self.accept()

    def get_signature_image(self) -> Optional[QImage]:
        return self._result_image

    def get_signature_pixmap(self) -> Optional[QPixmap]:
        if self._result_image:
            return QPixmap.fromImage(self._result_image)
        return None
