"""
Widget de zona Drag & Drop con animación visual e iconos vectoriales qtawesome (v1.2.0-dev).
100% responsiva y adaptable a cualquier tipo de archivo soportado y color de acento por herramienta.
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
from utils.theme import COLORS, get_resolved_theme, theme_manager
from utils.helpers import get_default_open_dir, remember_last_open_dir
from core.i18n import tr, i18n


class DropZone(QWidget):
    """Zona interactiva de arrastrar y soltar archivos, con iconos vectoriales y diseño responsivo."""

    files_dropped = Signal(list)  # Lista de rutas de archivos
    file_selected = Signal(str)   # Ruta individual del primer archivo seleccionado

    def __init__(
        self,
        parent=None,
        single_file=False,
        allowed_extensions=None,
        dialog_filter="Archivos PDF (*.pdf);;Todos los archivos (*.*)",
        dialog_title="Seleccionar archivo",
        accent_color: str = None
    ):
        super().__init__(parent)
        self.single_file = single_file
        self.allowed_extensions = allowed_extensions or [".pdf"]
        self.dialog_filter = dialog_filter
        self.dialog_title = dialog_title
        self.accent_color = accent_color or COLORS["accent_primary"]

        self._hover = False
        self._drag_active = False
        self._status_active = False
        self._status_icon = "fa5s.cloud-upload-alt"
        self._status_color = self.accent_color
        self._status_text = ""

        self.setAcceptDrops(True)
        self.setMinimumHeight(130)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        # Icono vectorial
        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.icon_label.setStyleSheet("background: transparent; border: none;")
        self._update_icon("fa5s.cloud-upload-alt", self.accent_color)

        # Texto principal
        self.main_label = QLabel(
            tr("drop_zone.drag_single", "Arrastra aquí un archivo") if self.single_file
            else tr("drop_zone.drag_files", "Arrastra aquí tus archivos")
        )
        self.lbl_prompt = self.main_label
        self.main_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_label.setWordWrap(True)
        self.main_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.main_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 11.5pt; font-weight: 600;"
        )

        # Texto secundario
        ext_hint = ", ".join(self.allowed_extensions[:6]).upper()
        if len(self.allowed_extensions) > 6:
            ext_hint += "..."
        self.sub_label = QLabel(tr("drop_zone.support_hint", f"Soporta {ext_hint}  •  o haz clic para explorar", exts=ext_hint))
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setWordWrap(True)
        self.sub_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.sub_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #77777A; font-size: 9pt;"
        )

        layout.addStretch(1)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.main_label)
        layout.addWidget(self.sub_label)
        layout.addStretch(1)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos de la zona de arrastrar y soltar."""
        if not self._status_active:
            self.main_label.setText(
                tr("drop_zone.drag_single", "Arrastra aquí un archivo") if self.single_file
                else tr("drop_zone.drag_files", "Arrastra aquí tus archivos")
            )
        ext_hint = ", ".join(self.allowed_extensions[:6]).upper()
        if len(self.allowed_extensions) > 6:
            ext_hint += "..."
        if self._status_active:
            self.sub_label.setText(tr("drop_zone.change_hint", "Arrastra otro archivo o haz clic para cambiar"))
        else:
            self.sub_label.setText(
                tr("drop_zone.support_hint", f"Soporta {ext_hint}  •  o haz clic para explorar", exts=ext_hint)
            )

    def _update_icon(self, icon_name: str, color: str = None, size: int = 38):
        try:
            c = color or self.accent_color
            pix = qta.icon(icon_name, color=c).pixmap(size, size)
            self.icon_label.setPixmap(pix)
        except Exception:
            pass

    def update_theme(self, mode: str = None):
        """Actualiza la apariencia y colores de texto según el tema activo."""
        is_dark = get_resolved_theme() == "dark"
        main_col = "#ABABAB" if is_dark else "#0F172A"
        sub_col = "#77777A" if is_dark else "#4B5563"
        self.main_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"color: {main_col}; font-size: 11.5pt; font-weight: 600;"
        )
        self.sub_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"color: {sub_col}; font-size: 9pt;"
        )
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(2, 2, -2, -2)
        base_col = QColor(self.accent_color)
        is_dark = get_resolved_theme() == "dark"

        # Fondo con gradiente sutil al interactuar
        if self._drag_active:
            grad = QLinearGradient(0, 0, 0, rect.height())
            c1 = QColor(base_col)
            c1.setAlpha(45 if is_dark else 35)
            c2 = QColor(base_col)
            c2.setAlpha(20 if is_dark else 15)
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            painter.fillRect(rect, grad)
        elif self._hover:
            c_hover = QColor(base_col)
            c_hover.setAlpha(22 if is_dark else 18)
            painter.fillRect(rect, c_hover)
        else:
            bg_col = QColor(36, 36, 38, 200) if is_dark else QColor(248, 250, 252, 240)
            painter.fillRect(rect, bg_col)

        # Borde punteado
        pen = QPen()
        pen.setWidth(2)
        pen.setStyle(Qt.PenStyle.DashLine)
        if self._drag_active or self._hover:
            pen.setColor(base_col)
        else:
            border_col = QColor("#4A4A4D") if is_dark else QColor("#94A3B8")
            pen.setColor(border_col)

        painter.setPen(pen)
        painter.drawRoundedRect(rect, 12, 12)

    def enterEvent(self, event):
        self._hover = True
        is_dark = get_resolved_theme() == "dark"
        hover_col = "#FFFFFF" if is_dark else "#0F172A"
        self.main_label.setStyleSheet(
            f"background: transparent; border: none; "
            f"color: {hover_col}; font-size: 11.5pt; font-weight: 600;"
        )
        if self._status_active:
            self._update_icon(self._status_icon, self._status_color, size=34)
        else:
            self._update_icon("fa5s.cloud-upload-alt", self.accent_color)
        self.update()

    def leaveEvent(self, event):
        self._hover = False
        self.update_theme()
        if self._status_active:
            self._update_icon(self._status_icon, self._status_color, size=34)
        else:
            self._update_icon("fa5s.cloud-upload-alt", self.accent_color)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._open_file_dialog()

    def _open_file_dialog(self):
        """Abre diálogo de selección de archivos."""
        initial_dir = get_default_open_dir()
        if self.single_file:
            filepath, _ = QFileDialog.getOpenFileName(
                self, self.dialog_title, initial_dir, self.dialog_filter
            )
            if filepath:
                remember_last_open_dir(filepath)
                self.file_selected.emit(filepath)
                self.files_dropped.emit([filepath])
        else:
            filepaths, _ = QFileDialog.getOpenFileNames(
                self, self.dialog_title, initial_dir, self.dialog_filter
            )
            if filepaths:
                remember_last_open_dir(filepaths[0])
                self.file_selected.emit(filepaths[0])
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
                self._update_icon("fa5s.inbox", self.accent_color)
                self.main_label.setText(tr("drop_zone.drop_to_load", "Soltar para cargar archivos"))
                self.update()
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self._drag_active = False
        if self._status_active:
            self._update_icon(self._status_icon, self._status_color, size=34)
            self.main_label.setText(self._status_text)
        else:
            self._update_icon("fa5s.cloud-upload-alt", self.accent_color)
            self.main_label.setText(
                tr("drop_zone.drag_single", "Arrastra aquí un archivo") if self.single_file
                else tr("drop_zone.drag_files", "Arrastra aquí tus archivos")
            )
        self.update()

    def dropEvent(self, event: QDropEvent):
        self._drag_active = False
        if self._status_active:
            self._update_icon(self._status_icon, self._status_color, size=34)
            self.main_label.setText(self._status_text)
        else:
            self._update_icon("fa5s.cloud-upload-alt", self.accent_color)
            self.main_label.setText(
                tr("drop_zone.drag_single", "Arrastra aquí un archivo") if self.single_file
                else tr("drop_zone.drag_files", "Arrastra aquí tus archivos")
            )
        self.update()

        urls = event.mimeData().urls()
        valid_files = [
            u.toLocalFile() for u in urls
            if os.path.isfile(u.toLocalFile()) and self._is_valid_file(u.toLocalFile())
        ]
        if valid_files:
            self.file_selected.emit(valid_files[0])
            if self.single_file:
                self.files_dropped.emit([valid_files[0]])
            else:
                self.files_dropped.emit(valid_files)
            event.acceptProposedAction()

    def set_status_text(self, text: str, success: bool = True):
        """Actualiza el texto y el icono de estado de la DropZone."""
        icon_name = "fa5s.check-circle" if success else "fa5s.times-circle"
        icon_color = "#22C55E" if success else "#EF4444"
        self._status_active = True
        self._status_icon = icon_name
        self._status_color = icon_color
        self._status_text = text
        self._update_icon(icon_name, icon_color, size=34)
        self.main_label.setText(text)
        self.sub_label.setText(tr("drop_zone.change_hint", "Arrastra otro archivo o haz clic para cambiar"))
