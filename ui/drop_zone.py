"""
Widget de zona Drag & Drop con animación visual.
Acepta archivos PDF arrastrados desde el explorador de archivos.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QFileDialog
)
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, Property, QPoint
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QLinearGradient, QDragEnterEvent, QDropEvent


class DropZone(QWidget):
    """Zona interactiva de arrastrar y soltar archivos PDF."""

    files_dropped = Signal(list)  # Lista de rutas de archivos

    def __init__(self, parent=None, single_file=False):
        super().__init__(parent)
        self.single_file = single_file
        self._hover = False
        self._drag_active = False
        self._opacity = 0.6

        self.setAcceptDrops(True)
        self.setMinimumHeight(160)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        # Icono emoji PDF
        self.icon_label = QLabel("📄")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont("Segoe UI Emoji", 36)
        self.icon_label.setFont(font)
        self.icon_label.setStyleSheet("background: transparent; border: none;")

        # Texto principal
        self.main_label = QLabel(
            "Arrastra aquí tus archivos PDF" if not self.single_file
            else "Arrastra aquí un archivo PDF"
        )
        self.main_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 13pt; font-weight: 600;"
        )

        # Texto secundario
        self.sub_label = QLabel("o haz clic para seleccionar")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #666668; font-size: 10pt;"
        )

        layout.addStretch()
        layout.addWidget(self.icon_label)
        layout.addWidget(self.main_label)
        layout.addWidget(self.sub_label)
        layout.addStretch()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(2, 2, -2, -2)

        # Fondo con gradiente sutil al hacer hover
        if self._drag_active:
            grad = QLinearGradient(0, 0, 0, rect.height())
            grad.setColorAt(0, QColor(110, 106, 232, 40))
            grad.setColorAt(1, QColor(74, 144, 217, 25))
            painter.fillRect(rect, grad)
        elif self._hover:
            painter.fillRect(rect, QColor(110, 106, 232, 20))
        else:
            painter.fillRect(rect, QColor(44, 44, 46, 180))

        # Borde punteado
        pen = QPen()
        pen.setWidth(2)
        pen.setStyle(Qt.PenStyle.DashLine)
        if self._drag_active:
            pen.setColor(QColor("#6E6AE8"))
        elif self._hover:
            pen.setColor(QColor("#8480F0"))
        else:
            pen.setColor(QColor("#555558"))

        painter.setPen(pen)
        painter.drawRoundedRect(rect, 14, 14)

    def enterEvent(self, event):
        self._hover = True
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #FFFFFF; font-size: 13pt; font-weight: 600;"
        )
        self.update()

    def leaveEvent(self, event):
        self._hover = False
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 13pt; font-weight: 600;"
        )
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._open_file_dialog()

    def _open_file_dialog(self):
        """Abre diálogo de selección de archivos."""
        if self.single_file:
            filepath, _ = QFileDialog.getOpenFileName(
                self, "Seleccionar PDF", "",
                "Archivos PDF (*.pdf)"
            )
            if filepath:
                self.files_dropped.emit([filepath])
        else:
            filepaths, _ = QFileDialog.getOpenFileNames(
                self, "Seleccionar PDFs", "",
                "Archivos PDF (*.pdf)"
            )
            if filepaths:
                self.files_dropped.emit(filepaths)

    # ===== Drag & Drop =====
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            pdf_files = [u.toLocalFile() for u in urls if u.toLocalFile().lower().endswith('.pdf')]
            if pdf_files:
                event.acceptProposedAction()
                self._drag_active = True
                self.icon_label.setText("📥")
                self.main_label.setText("¡Suelta aquí!")
                self.update()
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self._drag_active = False
        self.icon_label.setText("📄")
        self.main_label.setText(
            "Arrastra aquí tus archivos PDF" if not self.single_file
            else "Arrastra aquí un archivo PDF"
        )
        self.update()

    def dropEvent(self, event: QDropEvent):
        self._drag_active = False
        self.icon_label.setText("📄")
        self.main_label.setText(
            "Arrastra aquí tus archivos PDF" if not self.single_file
            else "Arrastra aquí un archivo PDF"
        )
        self.update()

        urls = event.mimeData().urls()
        pdf_files = [u.toLocalFile() for u in urls if u.toLocalFile().lower().endswith('.pdf')]
        if pdf_files:
            if self.single_file:
                self.files_dropped.emit([pdf_files[0]])
            else:
                self.files_dropped.emit(pdf_files)
        event.acceptProposedAction()

    def set_status_text(self, text: str, success: bool = True):
        """Actualiza el texto de estado del drop zone."""
        icon = "✅" if success else "❌"
        self.icon_label.setText(icon)
        self.main_label.setText(text)
        self.sub_label.setText("Arrastra más archivos o haz clic para seleccionar")
