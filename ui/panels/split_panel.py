from __future__ import annotations
from ui.panels.base_panel import BasePanel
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
from utils.theme import (
    get_icon, TOOL_COLORS, get_accent_button_style,
    get_resolved_theme, get_theme_tokens, theme_manager
)
from core.i18n import tr, i18n
import pymupdf as fitz

ACCENT = TOOL_COLORS["split"]  # #22C55E Verde Verdant


class SplitPanel(BasePanel):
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
        if hasattr(self, "lbl_mode_title"):
            self.lbl_mode_title.setText(tr("panels.split.mode_group", "Modo de división"))
        if hasattr(self, "radio_pages"):
            self.radio_pages.setText(tr("panels.split.mode_specific", "Extraer páginas específicas  (ej: 1, 3, 5-8, 10)"))
        if hasattr(self, "pages_input"):
            self.pages_input.setPlaceholderText(tr("panels.split.pages_placeholder", "Ej: 1, 3, 5-8, 10-15"))
        if hasattr(self, "radio_equal"):
            self.radio_equal.setText(tr("panels.split.mode_equal", "Dividir en partes iguales de N páginas:"))
        if hasattr(self, "pages_per_part"):
            self.pages_per_part.setSuffix(tr("panels.split.pages_suffix", " pág."))
        if hasattr(self, "radio_all"):
            self.radio_all.setText(tr("panels.split.mode_individual", "Extraer cada página como archivo individual"))
        if hasattr(self, "output_name_bar") and hasattr(self.output_name_bar, "lbl_label"):
            self.output_name_bar.lbl_label.setText(tr("panels.split.output_label", "Nombre de salida:"))
        if self._current_file:
            self._update_file_info_label()
        elif hasattr(self, "file_info_label"):
            self.file_info_label.setText(tr("panels.split.no_file", "Ningún archivo seleccionado"))

    def _update_file_info_label(self):
        if not self._current_file or not os.path.exists(self._current_file):
            self.file_info_label.setText(tr("panels.split.no_file", "Ningún archivo seleccionado"))
            return
        size = os.path.getsize(self._current_file)
        self.file_info_label.setText(
            tr("panels.split.file_info_format", "{name}  •  {n} páginas  •  {size}").format(
                name=os.path.basename(self._current_file),
                n=self._page_count,
                size=format_file_size(size),
            )
        )

    def update_theme(self, mode: str):
        """Actualiza los estilos visuales del panel ante cambios de tema."""
        tokens = get_theme_tokens(mode)
        is_light = mode == "light"
        sub_col = tokens.text_secondary
        sep_col = tokens.border_subtle
        self.lbl_subtitle.setStyleSheet(
            f"font-size: 9.5pt; color: {sub_col}; background: transparent; border: none;"
        )
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        if hasattr(self, "mode_group"):
            bg_grp = tokens.bg_card if is_light else "#1E1E22"
            bdr_grp = "#CBD5E1" if is_light else tokens.border_subtle
            txt_grp = tokens.text_primary
            radio_bdr = "#CBD5E1" if is_light else "#3F3F46"
            self.mode_group.setStyleSheet(f"""
                QFrame#split_mode_card {{
                    background-color: {bg_grp};
                    border: 1px solid {bdr_grp};
                    border-radius: 12px;
                }}
                QRadioButton {{
                    background-color: transparent;
                    border: none;
                    color: {txt_grp};
                    spacing: 8px;
                }}
                QRadioButton::indicator {{
                    width: 18px;
                    height: 18px;
                    border-radius: 9px;
                    border: 2px solid {radio_bdr};
                    background-color: {tokens.bg_input};
                }}
                QRadioButton::indicator:hover {{
                    border-color: {ACCENT};
                }}
                QRadioButton::indicator:checked {{
                    background-color: {ACCENT};
                    border-color: {ACCENT};
                }}
            """)
        if hasattr(self, "lbl_mode_title"):
            self.lbl_mode_title.setStyleSheet(
                f"color: {ACCENT}; font-size: 9.5pt; font-weight: 700; "
                "text-transform: uppercase; letter-spacing: 0.4px; "
                "background: transparent; border: none;"
            )
        if hasattr(self, "pages_input"):
            inp_bg = tokens.bg_input
            inp_bdr = "#CBD5E1" if is_light else tokens.border_subtle
            inp_txt = tokens.text_primary
            self.pages_input.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {inp_bg};
                    border: 1px solid {inp_bdr};
                    border-radius: 6px;
                    color: {inp_txt};
                    padding: 4px 8px;
                }}
                QLineEdit:focus {{
                    border: 1.5px solid {ACCENT};
                }}
            """)
        # pages_per_part hereda las flechas PNG globales y tokens QSpinBox desde utils/theme.py
        if hasattr(self, "pages_per_part"):
            self.pages_per_part.setStyleSheet("")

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
        self.file_info_label = QLabel(tr("panels.split.no_file", "Ningún archivo seleccionado"))
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Modo de división ===
        self.mode_group = QFrame()
        self.mode_group.setObjectName("split_mode_card")
        mode_layout = QVBoxLayout(self.mode_group)
        mode_layout.setContentsMargins(16, 14, 16, 14)
        mode_layout.setSpacing(10)

        self.lbl_mode_title = QLabel(tr("panels.split.mode_group", "Modo de división"))
        mode_layout.addWidget(self.lbl_mode_title)

        self.btn_group = QButtonGroup(self)

        # Opción 1: Por páginas específicas
        self.radio_pages = QRadioButton(tr("panels.split.mode_specific", "Extraer páginas específicas  (ej: 1, 3, 5-8, 10)"))
        self.radio_pages.setChecked(True)
        self.btn_group.addButton(self.radio_pages, 0)

        self.pages_input = QLineEdit()
        self.pages_input.setPlaceholderText(tr("panels.split.pages_placeholder", "Ej: 1, 3, 5-8, 10-15"))
        self.pages_input.setMaximumWidth(360)
        self.pages_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        row_pages = QHBoxLayout()
        row_pages.addSpacing(24)
        row_pages.addWidget(self.pages_input)
        row_pages.addStretch()

        # Opción 2: Dividir en partes iguales
        self.radio_equal = QRadioButton(tr("panels.split.mode_equal", "Dividir en partes iguales de N páginas:"))
        self.btn_group.addButton(self.radio_equal, 1)

        self.pages_per_part = QSpinBox()
        self.pages_per_part.setMinimum(1)
        self.pages_per_part.setMaximum(9999)
        self.pages_per_part.setValue(10)
        self.pages_per_part.setFixedWidth(120)
        self.pages_per_part.setSuffix(tr("panels.split.pages_suffix", " pág."))

        row_equal = QHBoxLayout()
        row_equal.addSpacing(24)
        row_equal.addWidget(self.pages_per_part)
        row_equal.addStretch()

        # Opción 3: Una página por archivo
        self.radio_all = QRadioButton(tr("panels.split.mode_individual", "Extraer cada página como archivo individual"))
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
            label_text=tr("panels.split.output_label", "Nombre de salida:"),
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
            QMessageBox.warning(self, tr("panels.split.invalid_file_title", "Archivo inválido"), error)
            return

        if error == "ENCRYPTED":
            QMessageBox.warning(
                self,
                tr("panels.split.encrypted_title", "Documento Protegido"),
                tr(
                    "panels.split.encrypted_msg",
                    "El archivo '{name}' está protegido con contraseña.\n\n"
                    "Para poder dividirlo, descífralo primero en la pestaña 'Seguridad'.",
                ).format(name=os.path.basename(fp)),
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

        self._update_file_info_label()
        self.drop_zone.set_status_text(os.path.basename(fp))
        self._on_mode_changed(self.btn_group.checkedId(), True)

    def _start_split(self):
        if not self._current_file:
            QMessageBox.warning(self, tr("panels.compress.msg_no_file_title", "Sin archivo"), tr("panels.split.msg_no_file", "Selecciona un archivo PDF primero."))
            return

        mode = self.btn_group.checkedId()
        if mode in (1, 2):
            target_out = self.output_name_bar.resolve_output_path(self._current_file, is_dir=True)
        else:
            target_out = self.output_name_bar.resolve_output_path(self._current_file, is_dir=False)

        self.progress_panel.start(tr("panels.split.progress_splitting", "Dividiendo PDF..."), output_path=target_out, input_path=self._current_file, tool_id="split")
        self.btn_split.setEnabled(False)

        if mode == 0:
            page_text = self.pages_input.text().strip() or "1"
            indices = parse_page_ranges(page_text, self._page_count)
            if not indices:
                QMessageBox.warning(
                    self,
                    tr("panels.split.invalid_range_title", "Rango inválido"),
                    tr("panels.split.invalid_range_msg", "El rango de páginas es inválido o está vacío."),
                )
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
