"""
Widget de zona Drag & Drop con animación visual e iconos vectoriales qtawesome.
100% responsiva y adaptable a cualquier tipo de archivo soportado.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (
    QPainter, QColor, QPen, QLinearGradient, QDragEnterEvent, QDropEvent
)
import qtawesome as qta


class DropZone(QWidget):
    """Zona interactiva de arrastrar y soltar archivos, con iconos vectoriales y diseño responsivo."""

    files_dropped = Signal(list)  # Lista de rutas de archivos

    def __init__(
        self,
        parent=None,
        single_file=False,
        allowed_extensions=None,
        dialog_filter="Archivos PDF (*.pdf);;Todos los archivos (*.*)",
        dialog_title="Seleccionar archivo"
    ):
        super().__init__(parent)
        self.single_file = single_file
        self.allowed_extensions = allowed_extensions or [".pdf"]
        self.dialog_filter = dialog_filter
        self.dialog_title = dialog_title

        self._hover = False
        self._drag_active = False

        self.setAcceptDrops(True)
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(10)

        # Icono vectorial
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("background: transparent; border: none;")
        self._update_icon("fa5s.cloud-upload-alt", "#6E6AE8")

        # Texto principal
        self.main_label = QLabel(
            "Arrastra aquí tus archivos" if not self.single_file
            else "Arrastra aquí un archivo"
        )
        self.main_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_label.setWordWrap(True)
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 12pt; font-weight: 600;"
        )

        # Texto secundario
        ext_hint = ", ".join(self.allowed_extensions).upper()
        self.sub_label = QLabel(f"Soporta {ext_hint}  •  o haz clic para explorar")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setWordWrap(True)
        self.sub_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #77777A; font-size: 9.5pt;"
        )

        layout.addStretch(1)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.main_label)
        layout.addWidget(self.sub_label)
        layout.addStretch(1)

    def _update_icon(self, icon_name: str, color: str = "#6E6AE8", size: int = 42):
        try:
            pix = qta.icon(icon_name, color=color).pixmap(size, size)
            self.icon_label.setPixmap(pix)
        except Exception:
            pass

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(2, 2, -2, -2)

        # Fondo con gradiente sutil al interactuar
        if self._drag_active:
            grad = QLinearGradient(0, 0, 0, rect.height())
            grad.setColorAt(0, QColor(110, 106, 232, 45))
            grad.setColorAt(1, QColor(74, 144, 217, 30))
            painter.fillRect(rect, grad)
        elif self._hover:
            painter.fillRect(rect, QColor(110, 106, 232, 20))
        else:
            painter.fillRect(rect, QColor(36, 36, 38, 200))

        # Borde punteado
        pen = QPen()
        pen.setWidth(2)
        pen.setStyle(Qt.PenStyle.DashLine)
        if self._drag_active:
            pen.setColor(QColor("#6E6AE8"))
        elif self._hover:
            pen.setColor(QColor("#8480F0"))
        else:
            pen.setColor(QColor("#4A4A4D"))

        painter.setPen(pen)
        painter.drawRoundedRect(rect, 12, 12)

    def enterEvent(self, event):
        self._hover = True
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #FFFFFF; font-size: 12pt; font-weight: 600;"
        )
        self._update_icon("fa5s.cloud-upload-alt", "#8480F0")
        self.update()

    def leaveEvent(self, event):
        self._hover = False
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 12pt; font-weight: 600;"
        )
        self._update_icon("fa5s.cloud-upload-alt", "#6E6AE8")
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._open_file_dialog()

    def _open_file_dialog(self):
        """Abre diálogo de selección de archivos."""
        if self.single_file:
            filepath, _ = QFileDialog.getOpenFileName(
                self, self.dialog_title, "", self.dialog_filter
            )
            if filepath:
                self.files_dropped.emit([filepath])
        else:
            filepaths, _ = QFileDialog.getOpenFileNames(
                self, self.dialog_title, "", self.dialog_filter
            )
            if filepaths:
                self.files_dropped.emit(filepaths)

    # ===== Drag & Drop =====
    def _is_valid_file(self, filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        if not self.allowed_extensions:
            return True
        return ext in [e.lower() for e in self.allowed_extensions]

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            valid_files = [
                u.toLocalFile() for u in urls
                if os.path.isfile(u.toLocalFile()) and self._is_valid_file(u.toLocalFile())
            ]
            if valid_files:
                event.acceptProposedAction()
                self._drag_active = True
                self._update_icon("fa5s.inbox", "#8480F0")
                self.main_label.setText("Soltar para cargar archivos")
                self.update()
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self._drag_active = False
        self._update_icon("fa5s.cloud-upload-alt", "#6E6AE8")
        self.main_label.setText(
            "Arrastra aquí tus archivos" if not self.single_file
            else "Arrastra aquí un archivo"
        )
        self.update()

    def dropEvent(self, event: QDropEvent):
        self._drag_active = False
        self._update_icon("fa5s.cloud-upload-alt", "#6E6AE8")
        self.main_label.setText(
            "Arrastra aquí tus archivos" if not self.single_file
            else "Arrastra aquí un archivo"
        )
        self.update()

        urls = event.mimeData().urls()
        valid_files = [
            u.toLocalFile() for u in urls
            if os.path.isfile(u.toLocalFile()) and self._is_valid_file(u.toLocalFile())
        ]
        if valid_files:
            if self.single_file:
                self.files_dropped.emit([valid_files[0]])
            else:
                self.files_dropped.emit(valid_files)
            event.acceptProposedAction()

    def set_status_text(self, text: str, success: bool = True):
        """Actualiza el texto y el icono de estado de la DropZone."""
        icon_name = "fa5s.check-circle" if success else "fa5s.times-circle"
        icon_color = "#30D158" if success else "#FF453A"
        self._update_icon(icon_name, icon_color, size=36)
        self.main_label.setText(text)
        self.sub_label.setText("Arrastra más archivos o haz clic para cambiar")
