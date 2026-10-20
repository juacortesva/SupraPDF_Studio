"""
Panel de Organización de PDFs: Rotar páginas y eliminar páginas.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QFileDialog, QMessageBox,
    QFrame, QGroupBox, QTabWidget, QButtonGroup, QPushButton
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.organizer import rotate_pages, delete_pages
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, parse_page_ranges, format_file_size
from utils.theme import get_icon
import pymupdf as fitz


class RotationButton(QPushButton):
    """Botón de rotación con ícono vectorial."""

    def __init__(self, icon_name: str, label: str, degrees: int, parent=None):
        super().__init__(parent)
        self.degrees = degrees
        self.setIcon(get_icon(icon_name, color="#FFFFFF"))
        self.setText(label)
        self.setFixedSize(120, 60)
        self.setCheckable(True)
        self.setStyleSheet("""
            QPushButton {
                background-color: #2C2C2E;
                border: 1px solid #3D3D3F;
                border-radius: 10px;
                color: #ABABAB;
                font-size: 9pt;
                padding: 6px;
            }
            QPushButton:hover {
                border-color: #6E6AE8;
                color: #FFFFFF;
            }
            QPushButton:checked {
                background-color: #2A2860;
                border-color: #6E6AE8;
                color: #FFFFFF;
            }
        """)


class OrganizePanel(QWidget):
    """Panel para organizar páginas: rotar y eliminar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._page_count = 0
        self._worker = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        # === Encabezado ===
        header_row = QHBoxLayout()
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.th-large", color="#6E6AE8").pixmap(24, 24))
        title = QLabel("Organizar PDF")
        title.setStyleSheet(
            "font-size: 20pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(title)
        header_row.addStretch()

        subtitle = QLabel("Rota páginas en cualquier dirección o elimina páginas no deseadas.")
        subtitle.setStyleSheet(
            "font-size: 10pt; color: #ABABAB; background: transparent; border: none;"
        )
        layout.addLayout(header_row)
        layout.addWidget(subtitle)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #3D3D3F; max-height: 1px;")
        layout.addWidget(sep)

        # === Zona de Drop ===
        self.drop_zone = DropZone(self, single_file=True)
        self.drop_zone.setFixedHeight(130)
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        # Info del archivo
        self.file_info_label = QLabel("Ningún archivo seleccionado")
        self.file_info_label.setStyleSheet(
            "color: #6E6AE8; font-size: 9pt; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Tabs ===
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        # -- Tab ROTAR --
        rotate_widget = QWidget()
        rotate_layout = QVBoxLayout(rotate_widget)
        rotate_layout.setContentsMargins(16, 20, 16, 16)
        rotate_layout.setSpacing(16)

        # Botones de rotación
        rot_label = QLabel("Selecciona la rotación:")
        rot_label.setStyleSheet("background: transparent; border: none; color: #ABABAB; font-size: 9pt;")

        rot_buttons_row = QHBoxLayout()
        rot_buttons_row.setSpacing(10)

        self.rot_btn_group = QButtonGroup(self)
        rotations = [
            ("fa5s.undo", "90° Izquierda", -90),
            ("fa5s.redo", "90° Derecha", 90),
            ("fa5s.sync-alt", "180°", 180),
        ]

        for i, (icon_name, label, deg) in enumerate(rotations):
            btn = RotationButton(icon_name, label, deg)
            self.rot_btn_group.addButton(btn, i)
            rot_buttons_row.addWidget(btn)

        rot_buttons_row.addStretch()
        self.rot_btn_group.buttons()[1].setChecked(True)  # 90° der por defecto

        # Páginas a rotar
        pages_rot_label = QLabel("Páginas a rotar (dejar vacío = todas):")
        pages_rot_label.setStyleSheet(
            "background: transparent; border: none; color: #ABABAB; font-size: 9pt;"
        )

        self.rot_pages_input = QLineEdit()
        self.rot_pages_input.setPlaceholderText("Ej: 1, 3-5, 7  —  o vacío para rotar todas")
        self.rot_pages_input.setFixedWidth(380)

        self.btn_rotate = QPushButton("Rotar Páginas")
        self.btn_rotate.setIcon(get_icon("fa5s.redo", color="#FFFFFF"))
        self.btn_rotate.setObjectName("btn_primary")
        self.btn_rotate.setMinimumHeight(44)
        self.btn_rotate.clicked.connect(self._start_rotate)

        rotate_layout.addWidget(rot_label)
        rotate_layout.addLayout(rot_buttons_row)
        rotate_layout.addWidget(pages_rot_label)
        rotate_layout.addWidget(self.rot_pages_input)
        rotate_layout.addStretch()
        rotate_layout.addWidget(self.btn_rotate)

        # -- Tab ELIMINAR --
        delete_widget = QWidget()
        delete_layout = QVBoxLayout(delete_widget)
        delete_layout.setContentsMargins(16, 20, 16, 16)
        delete_layout.setSpacing(14)

        delete_info = QLabel(
            "Las páginas eliminadas no se pueden recuperar del archivo original. "
            "Se guardará una nueva copia del documento."
        )
        delete_info.setWordWrap(True)
        delete_info.setStyleSheet(
            "background: #2D1C1C; border: 1px solid #FF453A; border-radius: 8px; "
            "padding: 12px; color: #FF9F9F; font-size: 9pt;"
        )

        del_pages_label = QLabel("Páginas a eliminar:")
        del_pages_label.setStyleSheet(
            "background: transparent; border: none; color: #ABABAB; font-size: 9pt;"
        )

        self.del_pages_input = QLineEdit()
        self.del_pages_input.setPlaceholderText("Ej: 2, 4-6, 8  (números de página del documento)")
        self.del_pages_input.setFixedWidth(380)

        self.page_count_label = QLabel("Selecciona un archivo para ver el número de páginas.")
        self.page_count_label.setStyleSheet(
            "background: transparent; border: none; color: #555558; font-size: 9pt;"
        )

        self.btn_delete = QPushButton("Eliminar Páginas")
        self.btn_delete.setIcon(get_icon("fa5s.trash-alt", color="#FFFFFF"))
        self.btn_delete.setObjectName("btn_danger")
        self.btn_delete.setMinimumHeight(44)
        self.btn_delete.clicked.connect(self._start_delete)

        delete_layout.addWidget(delete_info)
        delete_layout.addSpacing(8)
        delete_layout.addWidget(del_pages_label)
        delete_layout.addWidget(self.del_pages_input)
        delete_layout.addWidget(self.page_count_label)
        delete_layout.addStretch()
        delete_layout.addWidget(self.btn_delete)

        self.tabs.addTab(rotate_widget, get_icon("fa5s.redo", color="#ABABAB"), "Rotar")
        self.tabs.addTab(delete_widget, get_icon("fa5s.trash-alt", color="#ABABAB"), "Eliminar Páginas")
        layout.addWidget(self.tabs)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

    def _load_file(self, filepaths: list):
        if not filepaths:
            return
        fp = filepaths[0]
        valid, error = validate_pdf_file(fp)
        if not valid:
            QMessageBox.warning(self, "Archivo inválido", error)
            return

        if error == "ENCRYPTED":
            QMessageBox.warning(
                self, "Documento Protegido",
                f"El archivo '{os.path.basename(fp)}' está protegido con contraseña.\n\n"
                "Para poder rotar o eliminar páginas, descífralo primero en la pestaña 'Seguridad'."
            )
            return

        self._current_file = fp
        try:
            doc = fitz.open(fp)
            self._page_count = doc.page_count
            doc.close()
        except Exception:
            self._page_count = 0

        size = os.path.getsize(fp)
        self.file_info_label.setText(
            f"{os.path.basename(fp)}  •  {self._page_count} páginas  •  {format_file_size(size)}"
        )
        self.page_count_label.setText(
            f"El documento tiene {self._page_count} página(s)."
        )
        self.drop_zone.set_status_text(os.path.basename(fp))

    def _start_rotate(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        # Obtener rotación seleccionada
        checked_btn = self.rot_btn_group.checkedButton()
        if not checked_btn:
            QMessageBox.warning(self, "Sin rotación", "Selecciona un ángulo de rotación.")
            return
        rotation = checked_btn.degrees

        # Páginas a rotar
        pages_text = self.rot_pages_input.text().strip()
        if pages_text:
            page_indices = parse_page_ranges(pages_text, self._page_count)
            if not page_indices:
                QMessageBox.warning(self, "Rango inválido", "El rango de páginas es inválido.")
                return
        else:
            page_indices = None  # Todas

        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, f"rotado_{os.path.basename(self._current_file)}")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF rotado",
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not output_path:
            return

        self.progress_panel.start("Rotando páginas...")
        self.btn_rotate.setEnabled(False)

        self._worker = PDFWorker(
            rotate_pages, self._current_file, output_path, rotation, page_indices
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _start_delete(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        pages_text = self.del_pages_input.text().strip()
        if not pages_text:
            QMessageBox.warning(self, "Sin páginas", "Indica las páginas a eliminar.")
            return

        page_indices = parse_page_ranges(pages_text, self._page_count)
        if not page_indices:
            QMessageBox.warning(self, "Rango inválido", "El rango de páginas es inválido o está vacío.")
            return

        # Confirmación
        reply = QMessageBox.question(
            self, "Confirmar eliminación",
            f"¿Estás seguro de que quieres eliminar {len(page_indices)} página(s)?\n"
            f"Se creará un nuevo archivo sin esas páginas.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, f"sin_paginas_{os.path.basename(self._current_file)}")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF resultante",
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not output_path:
            return

        self.progress_panel.start("Eliminando páginas...")
        self.btn_delete.setEnabled(False)

        self._worker = PDFWorker(
            delete_pages, self._current_file, output_path, page_indices
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_rotate.setEnabled(True)
        self.btn_delete.setEnabled(True)
        if success:
            QTimer.singleShot(5000, self.progress_panel.reset)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
            self.progress_panel.reset()
            self.btn_rotate.setEnabled(True)
            self.btn_delete.setEnabled(True)
