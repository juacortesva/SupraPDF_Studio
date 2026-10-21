"""
Panel de División de PDFs (Split) — v0.5.0-dev.
Color de herramienta: Verde Verdant (#22C55E). Incluye nombramiento inteligente de salida y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QRadioButton, QButtonGroup, QLineEdit,
    QSpinBox, QMessageBox, QFrame, QGroupBox,
    QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.splitter import split_by_ranges, split_every_page, extract_pages
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, parse_page_ranges, format_file_size
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager
from core.i18n import tr, i18n
import pymupdf as fitz

ACCENT = TOOL_COLORS["split"]  # #22C55E Verde Verdant


class SplitPanel(QWidget):
    """Panel para dividir PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._page_count = 0
        self._worker = None
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de división al cambiar el idioma."""
        self.lbl_title.setText(tr("panels.split.title", "Dividir PDF"))
        self.lbl_subtitle.setText(tr("panels.split.subtitle", "Extrae páginas individuales o rangos específicos de un PDF."))
        self.btn_split.setText(tr("buttons.split_document", "Dividir Documento"))

    def update_theme(self, mode: str):
        """Actualiza los estilos visuales del panel ante cambios de tema."""
        if mode == "light":
            self.lbl_subtitle.setStyleSheet(
                "font-size: 9.5pt; color: #64748B; background: transparent; border: none;"
            )
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #E2E8F0; max-height: 1px; border: none;")
            if hasattr(self, "mode_group"):
                self.mode_group.setStyleSheet(f"""
                    QGroupBox {{
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 12px;
                        margin-top: 12px;
                        padding-top: 10px;
                        color: #0F172A;
                    }}
                    QGroupBox::title {{
                        color: {ACCENT};
                        subcontrol-origin: margin;
                        left: 14px;
                        top: -2px;
                        font-weight: 600;
                    }}
                    QRadioButton {{
                        color: #0F172A;
                    }}
                    QRadioButton::indicator:checked {{
                        background-color: {ACCENT};
                        border-color: {ACCENT};
                    }}
                """)
        else:
            self.lbl_subtitle.setStyleSheet(
                "font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;"
            )
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
            if hasattr(self, "mode_group"):
                self.mode_group.setStyleSheet(f"""
                    QGroupBox {{
                        background-color: #242628;
                        border: 1px solid #27272A;
                        border-radius: 12px;
                        margin-top: 12px;
                        padding-top: 10px;
                        color: #FFFFFF;
                    }}
                    QGroupBox::title {{
                        color: {ACCENT};
                        subcontrol-origin: margin;
                        left: 14px;
                        top: -2px;
                        font-weight: 600;
                    }}
                    QRadioButton {{
                        color: #F8FAFC;
                    }}
                    QRadioButton::indicator:checked {{
                        background-color: {ACCENT};
                        border-color: {ACCENT};
                    }}
                """)

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(14)

        # === Encabezado ===
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.cut", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.split.title", "Dividir PDF"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.lbl_subtitle = QLabel(tr("panels.split.subtitle", "Extrae páginas individuales o rangos específicos de un PDF."))
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;"
        )
        layout.addLayout(header_row)
        layout.addWidget(self.lbl_subtitle)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(self.sep)

        # === Zona de Drop ===
        self.drop_zone = DropZone(self, single_file=True, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        # Info del archivo
        self.file_info_label = QLabel("Ningún archivo seleccionado")
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Modo de división ===
        self.mode_group = QGroupBox("Modo de división")
        self.mode_group.setStyleSheet(f"""
            QGroupBox {{
                background-color: #242628;
                border: 1px solid #27272A;
                border-radius: 12px;
                margin-top: 12px;
                padding-top: 10px;
            }}
            QGroupBox::title {{
                color: {ACCENT};
                subcontrol-origin: margin;
                left: 14px;
                top: -2px;
            }}
            QRadioButton::indicator:checked {{
                background-color: {ACCENT};
                border-color: {ACCENT};
            }}
        """)
        mode_layout = QVBoxLayout(self.mode_group)
        mode_layout.setSpacing(12)

        self.btn_group = QButtonGroup(self)

        # Opción 1: Por páginas específicas
        self.radio_pages = QRadioButton("Extraer páginas específicas  (ej: 1, 3, 5-8, 10)")
        self.radio_pages.setChecked(True)
        self.btn_group.addButton(self.radio_pages, 0)

        self.pages_input = QLineEdit()
        self.pages_input.setPlaceholderText("Ej: 1, 3, 5-8, 10-15")
        self.pages_input.setMaximumWidth(360)
        self.pages_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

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
        self.pages_per_part.setFixedWidth(110)
        self.pages_per_part.setSuffix(" pág.")

        row_equal = QHBoxLayout()
        row_equal.addSpacing(24)
        row_equal.addWidget(self.pages_per_part)
        row_equal.addStretch()

        # Opción 3: Una página por archivo
        self.radio_all = QRadioButton("Extraer cada página como archivo individual")
        self.btn_group.addButton(self.radio_all, 2)

        self.btn_group.idToggled.connect(self._on_mode_changed)

        mode_layout.addWidget(self.radio_pages)
        mode_layout.addLayout(row_pages)
        mode_layout.addWidget(self.radio_equal)
        mode_layout.addLayout(row_equal)
        mode_layout.addWidget(self.radio_all)

        layout.addWidget(self.mode_group)

        # === Nombramiento inteligente de archivo de salida ===
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Paginas_Extraidas.pdf",
            default_ext=".pdf",
            label_text="Nombre de salida:",
            parent=self,
            category="pdf"
        )
        self.output_name_bar.enter_pressed.connect(self._start_split)
        layout.addWidget(self.output_name_bar)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="split")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        # === Botón de acción ===
        action_row = QHBoxLayout()
        action_row.addStretch()

        self.btn_split = QPushButton(tr("buttons.split_document", "Dividir Documento"))
        self.btn_split.setIcon(get_icon("fa5s.cut", color="#FFFFFF"))
        self.btn_split.setMinimumWidth(180)
        self.btn_split.setMinimumHeight(44)
        self.btn_split.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_split.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_split.clicked.connect(self._start_split)

        action_row.addWidget(self.btn_split)
        layout.addLayout(action_row)
        layout.addStretch()

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _on_mode_changed(self, mode_id: int, checked: bool):
        if not checked:
            return
        stem = Path(self._current_file).stem if self._current_file else "Documento"
        if mode_id == 0:
            self.output_name_bar.set_suggested_name(f"{stem}_Extraido.pdf", ".pdf")
        else:
            self.output_name_bar.set_suggested_name(f"{stem}_Dividido", "")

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

        self.progress_panel.reset()
        self.btn_split.setEnabled(True)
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
        self.drop_zone.set_status_text(os.path.basename(fp))
        self._on_mode_changed(self.btn_group.checkedId(), True)

    def _start_split(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        mode = self.btn_group.checkedId()
        if mode in (1, 2):
            target_out = self.output_name_bar.resolve_output_path(self._current_file, is_dir=True)
        else:
            target_out = self.output_name_bar.resolve_output_path(self._current_file, is_dir=False)

        self.progress_panel.start("Dividiendo PDF...", output_path=target_out, input_path=self._current_file, tool_id="split")
        self.btn_split.setEnabled(False)

        if mode == 0:
            page_text = self.pages_input.text().strip() or "1"
            indices = parse_page_ranges(page_text, self._page_count)
            if not indices:
                QMessageBox.warning(self, "Rango inválido",
                    "El rango de páginas es inválido o está vacío.")
                self.progress_panel.reset()
                self.btn_split.setEnabled(True)
                return
            self._worker = PDFWorker(extract_pages, self._current_file, indices, target_out)

        elif mode == 1:
            n = self.pages_per_part.value()
            ranges = []
            for start in range(0, self._page_count, n):
                end = min(start + n - 1, self._page_count - 1)
                ranges.append((start, end))
            self._worker = PDFWorker(split_by_ranges, self._current_file, ranges, target_out)

        else:
            self._worker = PDFWorker(split_every_page, self._current_file, target_out)

        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_split.setEnabled(True)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
        self.progress_panel.reset()
        self.btn_split.setEnabled(True)
