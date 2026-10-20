"""
Panel de División de PDFs (Split).
Soporta división por rango, extracción de páginas individuales y personalizada.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QRadioButton, QButtonGroup, QLineEdit,
    QSpinBox, QFileDialog, QMessageBox, QFrame, QGroupBox
)
from PySide6.QtCore import Qt, QTimer

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.splitter import split_by_ranges, split_every_page, extract_pages
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, parse_page_ranges
from utils.theme import get_icon
import pymupdf as fitz


class SplitPanel(QWidget):
    """Panel para dividir PDFs."""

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
        icon_title.setPixmap(get_icon("fa5s.cut", color="#6E6AE8").pixmap(24, 24))
        title = QLabel("Dividir PDF")
        title.setStyleSheet(
            "font-size: 20pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(title)
        header_row.addStretch()

        subtitle = QLabel("Divide un PDF por rangos de páginas, extrae páginas individuales o por intervalos.")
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
        self.drop_zone.setFixedHeight(140)
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        # Info del archivo
        self.file_info_label = QLabel("Ningún archivo seleccionado")
        self.file_info_label.setStyleSheet(
            "color: #6E6AE8; font-size: 9pt; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Modo de división ===
        mode_group = QGroupBox("Modo de división")
        mode_layout = QVBoxLayout(mode_group)
        mode_layout.setSpacing(12)

        self.btn_group = QButtonGroup(self)

        # Opción 1: Por páginas específicas
        self.radio_pages = QRadioButton("Extraer páginas específicas  (ej: 1, 3, 5-8, 10)")
        self.radio_pages.setChecked(True)
        self.btn_group.addButton(self.radio_pages, 0)

        self.pages_input = QLineEdit()
        self.pages_input.setPlaceholderText("Ej: 1, 3, 5-8, 10-15")
        self.pages_input.setFixedWidth(320)

        row_pages = QHBoxLayout()
        row_pages.addSpacing(24)
        row_pages.addWidget(self.pages_input)
        row_pages.addStretch()

        # Opción 2: Dividir en partes iguales
        self.radio_equal = QRadioButton("Dividir en partes iguales de N páginas:")
        self.btn_group.addButton(self.radio_equal, 1)

        self.pages_per_part = QSpinBox()
        self.pages_per_part.setMinimum(1)
        self.pages_per_part.setMaximum(9999)
        self.pages_per_part.setValue(10)
        self.pages_per_part.setFixedWidth(100)
        self.pages_per_part.setSuffix(" pág.")

        row_equal = QHBoxLayout()
        row_equal.addSpacing(24)
        row_equal.addWidget(self.pages_per_part)
        row_equal.addStretch()

        # Opción 3: Una página por archivo
        self.radio_all = QRadioButton("Extraer cada página como archivo individual")
        self.btn_group.addButton(self.radio_all, 2)

        mode_layout.addWidget(self.radio_pages)
        mode_layout.addLayout(row_pages)
        mode_layout.addWidget(self.radio_equal)
        mode_layout.addLayout(row_equal)
        mode_layout.addWidget(self.radio_all)

        layout.addWidget(mode_group)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        # === Botón de acción ===
        action_row = QHBoxLayout()
        action_row.addStretch()

        self.btn_split = QPushButton("Dividir PDF")
        self.btn_split.setIcon(get_icon("fa5s.cut", color="#FFFFFF"))
        self.btn_split.setObjectName("btn_primary")
        self.btn_split.setFixedWidth(180)
        self.btn_split.setMinimumHeight(44)
        self.btn_split.clicked.connect(self._start_split)

        action_row.addWidget(self.btn_split)
        layout.addLayout(action_row)
        layout.addStretch()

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
                "Para poder dividirlo, descífralo primero en la pestaña 'Seguridad'."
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
        from utils.helpers import format_file_size
        self.file_info_label.setText(
            f"{os.path.basename(fp)}  •  {self._page_count} páginas  •  {format_file_size(size)}"
        )
        self.drop_zone.set_status_text(os.path.basename(fp))

    def _start_split(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        mode = self.btn_group.checkedId()
        default_dir = os.path.dirname(self._current_file)

        # Seleccionar directorio de salida para modos que crean múltiples archivos
        if mode in (1, 2):
            output_dir = QFileDialog.getExistingDirectory(
                self, "Seleccionar carpeta de salida", default_dir
            )
            if not output_dir:
                return
        else:
            # Modo 0: guardar un solo PDF
            default_out = os.path.join(default_dir, f"extraidas_{os.path.basename(self._current_file)}")
            output_path, _ = QFileDialog.getSaveFileName(
                self, "Guardar páginas extraídas",
                default_out,
                "Archivos PDF (*.pdf)"
            )
            if not output_path:
                return

        self.progress_panel.start("Dividiendo PDF...")
        self.btn_split.setEnabled(False)

        if mode == 0:
            # Páginas específicas
            page_text = self.pages_input.text()
            indices = parse_page_ranges(page_text, self._page_count)
            if not indices:
                QMessageBox.warning(self, "Rango inválido",
                    "El rango de páginas es inválido o está vacío.")
                self.progress_panel.reset()
                self.btn_split.setEnabled(True)
                return
            self._worker = PDFWorker(extract_pages, self._current_file, indices, output_path)

        elif mode == 1:
            # Partes iguales
            n = self.pages_per_part.value()
            ranges = []
            for start in range(0, self._page_count, n):
                end = min(start + n - 1, self._page_count - 1)
                ranges.append((start, end))
            self._worker = PDFWorker(split_by_ranges, self._current_file, ranges, output_dir)

        else:
            # Una por una
            self._worker = PDFWorker(split_every_page, self._current_file, output_dir)

        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_split.setEnabled(True)
        if success:
            QTimer.singleShot(5000, self.progress_panel.reset)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
            self.progress_panel.reset()
            self.btn_split.setEnabled(True)
