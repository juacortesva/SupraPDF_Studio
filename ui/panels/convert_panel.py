from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Conversiones Avanzado para SupraPDF Studio (v1.0.2 Verdant).
Color de herramienta: Verde Verdant (#22C55E).
Incluye nombramiento inteligente con extensión dinámica (.docx, .xlsx, .pptx, .pdf) y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QMessageBox, QFrame, QStackedWidget,
    QRadioButton, QButtonGroup, QScrollArea, QSizePolicy,
    QComboBox
)
from PySide6.QtCore import Qt
import qtawesome as qta

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.converter import (
    convert_any_to_pdf, convert_pdf_to_format,
    IMAGE_EXTENSIONS, OFFICE_FORMATS, MARKDOWN_EXTENSIONS
)
from core.settings_manager import settings_manager
from core.worker import PDFWorker
from core.i18n import tr, i18n
from core.ocr.ocr_engine import ocr_engine
from core.ocr.ocr_tasks import run_ocr_job, get_language_options
from utils.helpers import format_file_size, validate_pdf_file
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager

ACCENT = TOOL_COLORS["convert"]  # #22C55E Verde Verdant


class FlowSelectorButton(QPushButton):
    """Botón selector de flujo de conversión con icono vectorial y diseño adaptativo."""

    def __init__(self, icon_name: str, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.title_text = title
        self.subtitle_text = subtitle
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(64)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._setup_ui()
        self._apply_style(False)

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(26, 26)
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        self.title_lbl = QLabel(self.title_text)
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.title_lbl.setStyleSheet(
            "background: transparent; border: none; font-size: 10.5pt; font-weight: 600;"
        )

        self.sub_lbl = QLabel(self.subtitle_text)
        self.sub_lbl.setWordWrap(True)
        self.sub_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.sub_lbl.setStyleSheet(
            "background: transparent; border: none; font-size: 8.5pt; color: #94A3B8;"
        )

        text_layout.addWidget(self.title_lbl)
        text_layout.addWidget(self.sub_lbl)

        layout.addWidget(self.icon_lbl)
        layout.addLayout(text_layout, 1)

    def _apply_style(self, active: bool):
        mode = get_resolved_theme()
        if active:
            bg_col = "#E8F5E9" if mode == "light" else "#133A2E"
            txt_col = "#15803D" if mode == "light" else "#FFFFFF"
            sub_col = "#334155" if mode == "light" else "#94A3B8"
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_col};
                    border: 2px solid {ACCENT};
                    border-radius: 10px;
                }}
            """)
            self.title_lbl.setStyleSheet(
                f"background: transparent; border: none; font-size: 10.5pt; font-weight: 700; color: {txt_col};"
            )
            self.sub_lbl.setStyleSheet(
                f"background: transparent; border: none; font-size: 8.5pt; color: {sub_col};"
            )
            self.icon_lbl.setPixmap(qta.icon(self.icon_name, color=ACCENT).pixmap(24, 24))
        else:
            bg_col = "#FFFFFF" if mode == "light" else "#242628"
            bdr_col = "#CBD5E1" if mode == "light" else "#27272A"
            hov_bg = "#F1F5F9" if mode == "light" else "#2D3136"
            txt_col = "#0F172A" if mode == "light" else "#94A3B8"
            sub_col = "#64748B" if mode == "light" else "#94A3B8"
            icon_col = "#64748B" if mode == "light" else "#94A3B8"
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_col};
                    border: 1px solid {bdr_col};
                    border-radius: 10px;
                }}
                QPushButton:hover {{
                    background-color: {hov_bg};
                    border-color: #22C55E;
                }}
            """)
            self.title_lbl.setStyleSheet(
                f"background: transparent; border: none; font-size: 10.5pt; font-weight: 600; color: {txt_col};"
            )
            self.sub_lbl.setStyleSheet(
                f"background: transparent; border: none; font-size: 8.5pt; color: {sub_col};"
            )
            self.icon_lbl.setPixmap(qta.icon(self.icon_name, color=icon_col).pixmap(24, 24))

    def update_theme(self, mode: str):
        self._apply_style(self.isChecked())

    def setChecked(self, checked: bool):
        super().setChecked(checked)
        self._apply_style(checked)


class TargetFormatCard(QWidget):
    """Tarjeta de selección de formato de salida con layout adaptativo."""

    def __init__(self, key: str, icon_name: str, name: str, desc: str, icon_color: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.icon_name = icon_name
        self.icon_color = icon_color
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(64)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        self.radio = QRadioButton()
        self.radio.setStyleSheet(f"""
            QRadioButton::indicator {{ width: 18px; height: 18px; }}
            QRadioButton::indicator:checked {{
                background-color: {ACCENT};
                border-color: {ACCENT};
            }}
        """)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(24, 24)
        self.icon_lbl.setPixmap(qta.icon(icon_name, color=icon_color).pixmap(22, 22))
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        self.name_lbl = QLabel(name)
        self.name_lbl.setWordWrap(True)
        self.name_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.name_lbl.setStyleSheet("font-size: 10pt; font-weight: 600; color: #FFFFFF; background: transparent;")

        self.desc_lbl = QLabel(desc)
        self.desc_lbl.setWordWrap(True)
        self.desc_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.desc_lbl.setStyleSheet("font-size: 8.5pt; color: #94A3B8; background: transparent;")

        text_col.addWidget(self.name_lbl)
        text_col.addWidget(self.desc_lbl)

        layout.addWidget(self.radio)
        layout.addWidget(self.icon_lbl)
        layout.addLayout(text_col, 1)

        self._apply_style(False)

    def _apply_style(self, checked: bool):
        mode = get_resolved_theme()
        if checked:
            bg_col = "#E8F5E9" if mode == "light" else "#133A2E"
            name_col = "#0F172A" if mode == "light" else "#FFFFFF"
            desc_col = "#334155" if mode == "light" else "#CBD5E1"
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_col};
                    border: 1px solid {ACCENT};
                    border-radius: 8px;
                }}
            """)
        else:
            bg_col = "#FFFFFF" if mode == "light" else "#242628"
            bdr_col = "#CBD5E1" if mode == "light" else "#27272A"
            hov_bg = "#F8FAFC" if mode == "light" else "#2D3136"
            name_col = "#0F172A" if mode == "light" else "#FFFFFF"
            desc_col = "#64748B" if mode == "light" else "#94A3B8"
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_col};
                    border: 1px solid {bdr_col};
                    border-radius: 8px;
                }}
                QWidget:hover {{
                    background-color: {hov_bg};
                    border-color: #22C55E;
                }}
            """)
        if hasattr(self, "name_lbl"):
            self.name_lbl.setStyleSheet(f"font-size: 10pt; font-weight: 600; color: {name_col}; background: transparent;")
        if hasattr(self, "desc_lbl"):
            self.desc_lbl.setStyleSheet(f"font-size: 8.5pt; color: {desc_col}; background: transparent;")

    def update_theme(self, mode: str):
        self._apply_style(self.radio.isChecked())

    def mousePressEvent(self, event):
        self.radio.setChecked(True)


# ──────────────────────────────────────────────────────────────────────────────
# FLUJO 1: CUALQUIER ARCHIVO A PDF (DETECCIÓN AUTOMÁTICA)
# ──────────────────────────────────────────────────────────────────────────────

class AnyToPdfView(QWidget):
    """Convierte Word, Excel, PPTX, PDF e imágenes a un PDF consolidado."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(12)

        filter_str = (
            "Todos los formatos soportados (*.pdf *.md *.markdown *.docx *.doc *.xlsx *.xls *.pptx *.ppt *.png *.jpg *.jpeg *.webp *.bmp *.tiff);;"
            "Documentos Markdown (*.md *.markdown);;"
            "Documentos Word (*.docx *.doc);;"
            "Hojas de cálculo Excel (*.xlsx *.xls);;"
            "Presentaciones PowerPoint (*.pptx *.ppt);;"
            "Imágenes (*.png *.jpg *.jpeg *.webp *.bmp *.tiff);;"
            "Archivos PDF (*.pdf);;"
            "Todos los archivos (*.*)"
        )
        self.drop_zone = DropZone(
            self,
            single_file=False,
            allowed_extensions=[".pdf", ".md", ".markdown", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"],
            dialog_filter=filter_str,
            dialog_title="Seleccionar archivos para convertir o consolidar en PDF",
            accent_color=ACCENT
        )
        self.drop_zone.main_label.setText("Arrastra aquí cualquier archivo para convertir a PDF")
        self.drop_zone.sub_label.setText("Detección automática: Markdown (.md), Word, Excel, PowerPoint, PDF e Imágenes")
        self.drop_zone.files_dropped.connect(self._add_files)
        layout.addWidget(self.drop_zone)

        # Lista de archivos a convertir
        list_header = QHBoxLayout()
        self.list_title = QLabel("Archivos en cola para conversión:")
        self.list_title.setStyleSheet("color: #94A3B8; font-size: 9pt; font-weight: 600;")
        list_header.addWidget(self.list_title)
        list_header.addStretch()

        self.btn_clear = QPushButton("Limpiar lista")
        self.btn_clear.setIcon(qta.icon("fa5s.trash-alt", color="#94A3B8"))
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 6px 14px;
                min-height: 28px;
            }
            QPushButton:hover {
                background-color: #27272A;
                border-color: #EF4444;
                color: #EF4444;
            }
        """)
        self.btn_clear.clicked.connect(self._clear_list)
        list_header.addWidget(self.btn_clear)
        layout.addLayout(list_header)

        self.file_list = QListWidget()
        self.file_list.setMinimumHeight(120)
        self.file_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.file_list.setStyleSheet(f"""
            QListWidget {{
                background-color: #242628;
                border: 1px solid #27272A;
                border-radius: 8px;
                padding: 6px;
            }}
            QListWidget::item {{
                background-color: #1C1C1E;
                color: #FFFFFF;
                border-radius: 6px;
                padding: 8px 12px;
                margin-bottom: 3px;
            }}
            QListWidget::item:selected {{
                background-color: #133A2E;
                border: 1px solid {ACCENT};
            }}
        """)
        layout.addWidget(self.file_list)

        # Nombramiento inteligente de archivo de salida
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Convertido.pdf",
            default_ext=".pdf",
            label_text="Nombre del PDF generado:",
            parent=self,
            category="pdf"
        )
        self.output_name_bar.enter_pressed.connect(self._start_convert)
        layout.addWidget(self.output_name_bar)

        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="convert")
        self.progress_panel.cancelled.connect(self._cancel_worker)
        layout.addWidget(self.progress_panel)

        # Footer con botón de acción
        footer = QHBoxLayout()
        self.count_lbl = QLabel("0 archivos seleccionados")
        self.count_lbl.setStyleSheet("color: #94A3B8; font-size: 9pt;")
        footer.addWidget(self.count_lbl)
        footer.addStretch()

        self.btn_convert = QPushButton("Convertir a PDF")
        self.btn_convert.setIcon(qta.icon("fa5s.file-pdf", color="#FFFFFF"))
        self.btn_convert.setMinimumWidth(200)
        self.btn_convert.setMinimumHeight(42)
        self.btn_convert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_convert.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_convert.clicked.connect(self._start_convert)
        footer.addWidget(self.btn_convert)

        layout.addLayout(footer)

    def update_theme(self, mode: str):
        if mode == "light":
            if hasattr(self, "list_title"):
                self.list_title.setStyleSheet("color: #475569; font-size: 9pt; font-weight: 600;")
            if hasattr(self, "count_lbl"):
                self.count_lbl.setStyleSheet("color: #64748B; font-size: 9pt;")
            if hasattr(self, "btn_clear"):
                self.btn_clear.setStyleSheet("""
                    QPushButton {
                        background-color: #F1F5F9;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        color: #0F172A;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 500;
                        padding: 6px 14px;
                        min-height: 28px;
                    }
                    QPushButton:hover {
                        background-color: #FEE2E2;
                        border-color: #EF4444;
                        color: #EF4444;
                    }
                """)
            if hasattr(self, "file_list"):
                self.file_list.setStyleSheet(f"""
                    QListWidget {{
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 8px;
                        padding: 6px;
                    }}
                    QListWidget::item {{
                        background-color: #F8FAFC;
                        color: #0F172A;
                        border-radius: 6px;
                        padding: 8px 12px;
                        margin-bottom: 3px;
                    }}
                    QListWidget::item:selected {{
                        background-color: #E8F5E9;
                        color: #15803D;
                        border: 1px solid {ACCENT};
                    }}
                """)
        else:
            if hasattr(self, "list_title"):
                self.list_title.setStyleSheet("color: #94A3B8; font-size: 9pt; font-weight: 600;")
            if hasattr(self, "count_lbl"):
                self.count_lbl.setStyleSheet("color: #94A3B8; font-size: 9pt;")
            if hasattr(self, "btn_clear"):
                self.btn_clear.setStyleSheet("""
                    QPushButton {
                        background-color: #202023;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 500;
                        padding: 6px 14px;
                        min-height: 28px;
                    }
                    QPushButton:hover {
                        background-color: #27272A;
                        border-color: #EF4444;
                        color: #EF4444;
                    }
                """)
            if hasattr(self, "file_list"):
                self.file_list.setStyleSheet(f"""
                    QListWidget {{
                        background-color: #242628;
                        border: 1px solid #27272A;
                        border-radius: 8px;
                        padding: 6px;
                    }}
                    QListWidget::item {{
                        background-color: #1C1C1E;
                        color: #FFFFFF;
                        border-radius: 6px;
                        padding: 8px 12px;
                        margin-bottom: 3px;
                    }}
                    QListWidget::item:selected {{
                        background-color: #133A2E;
                        border: 1px solid {ACCENT};
                    }}
                """)

    def _add_files(self, paths: list):
        self.progress_panel.reset()
        self.btn_convert.setEnabled(True)

        for p in paths:
            ext = Path(p).suffix.lower()
            icon_name = "fa5s.file"
            icon_color = "#22C55E"

            if ext in IMAGE_EXTENSIONS:
                icon_name = "fa5s.file-image"
                icon_color = "#10B981"
            elif ext in OFFICE_FORMATS["word"]:
                icon_name = "fa5s.file-word"
                icon_color = "#3B82F6"
            elif ext in OFFICE_FORMATS["excel"]:
                icon_name = "fa5s.file-excel"
                icon_color = "#22C55E"
            elif ext in OFFICE_FORMATS["pptx"]:
                icon_name = "fa5s.file-powerpoint"
                icon_color = "#EA580C"
            elif ext in MARKDOWN_EXTENSIONS:
                icon_name = "fa5b.markdown"
                icon_color = "#22C55E"
            elif ext == ".pdf":
                icon_name = "fa5s.file-pdf"
                icon_color = "#22C55E"

            sz = format_file_size(os.path.getsize(p))
            item = QListWidgetItem(f"{Path(p).name}  —  {sz}")
            item.setIcon(qta.icon(icon_name, color=icon_color))
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.file_list.addItem(item)

        if self.file_list.count() == 1:
            first_fp = self.file_list.item(0).data(Qt.ItemDataRole.UserRole)
            self.output_name_bar.set_suggested_name(f"{Path(first_fp).stem}_Convertido.pdf", ".pdf")
        elif self.file_list.count() > 1:
            self.output_name_bar.set_suggested_name("Documento_Consolidado.pdf", ".pdf")

        self._update_count()

    def _update_count(self):
        n = self.file_list.count()
        self.count_lbl.setText(f"{n} archivo(s) seleccionado(s)")

    def _clear_list(self):
        self.file_list.clear()
        self.progress_panel.reset()
        self.output_name_bar.set_suggested_name("Documento_Convertido.pdf", ".pdf", force=True)
        self._update_count()

    def _start_convert(self):
        if self.file_list.count() == 0:
            QMessageBox.warning(self, "Sin archivos", "Añade al menos un archivo para convertir.")
            return

        files = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(self.file_list.count())]

        output_path = self.output_name_bar.resolve_output_path(files[0])
        margin_pref = settings_manager.image_to_pdf_margin
        page_size_pref = settings_manager.default_page_size

        self.progress_panel.start("Convirtiendo a PDF...", output_path=output_path, input_path=files[0], tool_id="convert")
        self.btn_convert.setEnabled(False)

        self._worker = PDFWorker(
            convert_any_to_pdf,
            files,
            output_path,
            margin_mode=margin_pref,
            page_size_mode=page_size_pref,
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, ok: bool, msg: str):
        self.progress_panel.finish(ok, msg)
        self.btn_convert.setEnabled(True)

    def _cancel_worker(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(1500)
        self.progress_panel.reset()
        self.btn_convert.setEnabled(True)


# ──────────────────────────────────────────────────────────────────────────────
# FLUJO 2: PDF A CUALQUIER FORMATO (EXPORTACIÓN BI-DIRECCIONAL)
# ──────────────────────────────────────────────────────────────────────────────

class PdfToAnyView(QWidget):
    """Exporta un archivo PDF a Word, Excel, PowerPoint o Imágenes con extensión inteligente."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._worker = None
        self._cards: list[TargetFormatCard] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(12)

        self.drop_zone = DropZone(
            self,
            single_file=True,
            allowed_extensions=[".pdf"],
            dialog_filter="Archivos PDF (*.pdf);;Todos los archivos (*.*)",
            dialog_title="Seleccionar archivo PDF para exportar",
            accent_color=ACCENT
        )
        self.drop_zone.main_label.setText("Arrastra aquí un archivo PDF para exportar")
        self.drop_zone.sub_label.setText("Exportación bi-direccional hacia Word, Excel, PPTX, Markdown (.md) o Imágenes")
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        self.file_info_lbl = QLabel("Ningún archivo PDF seleccionado")
        self.file_info_lbl.setStyleSheet(f"color: {ACCENT}; font-size: 9pt; font-weight: 600;")
        layout.addWidget(self.file_info_lbl)

        self.target_title = QLabel("Selecciona el formato de exportación deseado:")
        self.target_title.setStyleSheet("color: #94A3B8; font-size: 9.5pt; font-weight: 600;")
        layout.addWidget(self.target_title)

        targets = [
            ("docx", "fa5s.file-word", "Microsoft Word (.docx)", "Preserva párrafos, tablas, encabezados e imágenes con pdf2docx", "#3B82F6"),
            ("xlsx", "fa5s.file-excel", "Microsoft Excel (.xlsx)", "Detecta y extrae tablas y datos estructurados hacia celdas de Excel", "#22C55E"),
            ("pptx", "fa5s.file-powerpoint", "Microsoft PowerPoint (.pptx)", "Transforma cada página en una diapositiva en alta resolución", "#EA580C"),
            ("md", "fa5b.markdown", tr("convert.target_md_title", "Markdown (.md)"), tr("convert.target_md_desc", "Extrae el contenido estructurado en texto Markdown limpio y editable"), "#22C55E"),
            ("images_png", "fa5s.file-image", "Imágenes PNG en Alta Resolución", "Exporta cada página como imagen nítida sin pérdida de calidad", "#22C55E"),
            ("images_jpg", "fa5s.file-image", "Imágenes JPG Compactas", "Exporta imágenes comprimidas óptimas para compartir o enviar", "#10B981"),
        ]

        self.btn_group = QButtonGroup(self)
        cards_layout = QVBoxLayout()
        cards_layout.setSpacing(6)

        for i, (key, icon_name, name, desc, color) in enumerate(targets):
            card = TargetFormatCard(key, icon_name, name, desc, color, self)
            self.btn_group.addButton(card.radio, i)
            card.radio.toggled.connect(lambda checked, c=card: self._on_card_toggled(c, checked))
            self._cards.append(card)
            cards_layout.addWidget(card)

        layout.addLayout(cards_layout)

        # Nombramiento inteligente de archivo de salida (sincronizado con el formato seleccionado)
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Editable.docx",
            default_ext=".docx",
            label_text="Archivo de salida:",
            parent=self,
            category="conversion"
        )
        self.output_name_bar.enter_pressed.connect(self._start_export)
        layout.addWidget(self.output_name_bar)

        self._cards[0].radio.setChecked(True)

        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="convert")
        self.progress_panel.cancelled.connect(self._cancel_worker)
        layout.addWidget(self.progress_panel)

        footer = QHBoxLayout()
        footer.addStretch()

        self.btn_export = QPushButton("Exportar Documento")
        self.btn_export.setIcon(qta.icon("fa5s.download", color="#FFFFFF"))
        self.btn_export.setMinimumWidth(210)
        self.btn_export.setMinimumHeight(42)
        self.btn_export.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_export.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_export.clicked.connect(self._start_export)
        footer.addWidget(self.btn_export)

        layout.addLayout(footer)

    def update_theme(self, mode: str):
        if mode == "light":
            if hasattr(self, "target_title"):
                self.target_title.setStyleSheet("color: #475569; font-size: 9.5pt; font-weight: 600;")
        else:
            if hasattr(self, "target_title"):
                self.target_title.setStyleSheet("color: #94A3B8; font-size: 9.5pt; font-weight: 600;")
        for c in self._cards:
            c.update_theme(mode)

    def select_format(self, fmt_key: str):
        """Selecciona programáticamente una tarjeta de formato."""
        for c in self._cards:
            if c.key == fmt_key:
                c.radio.setChecked(True)
                break

    def _on_card_toggled(self, card: TargetFormatCard, checked: bool):
        for c in self._cards:
            c._apply_style(c.radio.isChecked())
        if checked and hasattr(self, "output_name_bar"):
            self._sync_output_suggestion(card.key)

    def _sync_output_suggestion(self, fmt_key: str):
        stem = Path(self._current_file).stem if self._current_file else None
        if fmt_key.startswith("images"):
            self.output_name_bar.set_category("image")
        else:
            self.output_name_bar.set_category("conversion")

        if fmt_key == "docx":
            sug = f"{stem}_Editable.docx" if stem else "Documento_Editable.docx"
            self.output_name_bar.set_suggested_name(sug, ".docx")
        elif fmt_key == "xlsx":
            sug = f"{stem}_Tablas.xlsx" if stem else "Tablas_Exportadas.xlsx"
            self.output_name_bar.set_suggested_name(sug, ".xlsx")
        elif fmt_key == "pptx":
            sug = f"{stem}_Presentacion.pptx" if stem else "Presentacion_Exportada.pptx"
            self.output_name_bar.set_suggested_name(sug, ".pptx")
        elif fmt_key == "md":
            sug = f"{stem}_Markdown.md" if stem else "Documento_Markdown.md"
            self.output_name_bar.set_suggested_name(sug, ".md")
        elif fmt_key == "images_png":
            sug = f"{stem}_Imagenes_PNG" if stem else "Imagenes_PNG_Exportadas"
            self.output_name_bar.set_suggested_name(sug, "")
        elif fmt_key == "images_jpg":
            sug = f"{stem}_Imagenes_JPG" if stem else "Imagenes_JPG_Exportadas"
            self.output_name_bar.set_suggested_name(sug, "")

    def _load_file(self, paths: list):
        if not paths:
            return
        fp = paths[0]
        ok, err = validate_pdf_file(fp)
        if not ok:
            QMessageBox.warning(self, "Archivo no válido", err)
            return
        if err == "ENCRYPTED":
            QMessageBox.warning(
                self, "Documento Protegido",
                "El PDF está protegido con contraseña. Desbloquéalo primero en 'Seguridad' antes de exportarlo."
            )
            return

        self.progress_panel.reset()
        self.btn_export.setEnabled(True)
        self._current_file = fp
        sz = format_file_size(os.path.getsize(fp))
        self.file_info_lbl.setText(f"Archivo cargado: {Path(fp).name} ({sz})")
        self.drop_zone.set_status_text(Path(fp).name)

        sel_idx = self.btn_group.checkedId()
        if 0 <= sel_idx < len(self._cards):
            self._sync_output_suggestion(self._cards[sel_idx].key)

    def _start_export(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        sel_idx = self.btn_group.checkedId()
        card = self._cards[sel_idx]
        fmt_key = card.key

        is_dir = fmt_key.startswith("images")
        out_target = self.output_name_bar.resolve_output_path(self._current_file, is_dir=is_dir)

        self.progress_panel.start(
            f"Exportando a {card.name_lbl.text()}...",
            output_path=out_target,
            input_path=self._current_file,
            tool_id="convert"
        )
        self.btn_export.setEnabled(False)

        self._worker = PDFWorker(convert_pdf_to_format, self._current_file, out_target, fmt_key)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, ok: bool, msg: str):
        self.progress_panel.finish(ok, msg)
        self.btn_export.setEnabled(True)

    def _cancel_worker(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(1500)
        self.progress_panel.reset()
        self.btn_export.setEnabled(True)




# ──────────────────────────────────────────────────────────────────────────────
# FLUJO 3: OCR (PDF ESCANEADO A BUSCABLE CON TESSERACT)
# ──────────────────────────────────────────────────────────────────────────────

class OcrConvertView(QWidget):
    """Convierte documentos escaneados o imágenes a un PDF con texto buscable mediante Tesseract OCR."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(12)

        filter_str = (
            "Archivos soportados (*.pdf *.png *.jpg *.jpeg *.tiff *.bmp *.webp);;"
            "Archivos PDF (*.pdf);;"
            "Imágenes (*.png *.jpg *.jpeg *.tiff *.bmp *.webp);;"
            "Todos los archivos (*.*)"
        )
        self.drop_zone = DropZone(
            self,
            single_file=False,
            allowed_extensions=[".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".webp"],
            dialog_filter=filter_str,
            dialog_title="Seleccionar documentos escaneados o imágenes para OCR",
            accent_color=ACCENT
        )
        self.drop_zone.main_label.setText("Arrastra aquí PDFs escaneados o imágenes para OCR")
        self.drop_zone.sub_label.setText("Genera un PDF con capa de texto transparente seleccionable y buscable")
        self.drop_zone.files_dropped.connect(self._add_files)
        layout.addWidget(self.drop_zone)

        # Barra de opciones OCR: Selector de idiomas y disponibilidad
        opts_card = QWidget()
        opts_layout = QHBoxLayout(opts_card)
        opts_layout.setContentsMargins(12, 10, 12, 10)
        opts_layout.setSpacing(12)

        self.lbl_lang = QLabel("Idioma del documento:")
        self.lbl_lang.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600;")
        opts_layout.addWidget(self.lbl_lang)

        self.combo_lang = QComboBox()
        self.combo_lang.setMinimumHeight(32)
        self.combo_lang.setStyleSheet("""
            QComboBox {
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                padding: 4px 10px;
                min-width: 180px;
            }
            QComboBox::drop-down { border: none; }
        """)
        for code, label in get_language_options():
            self.combo_lang.addItem(label, code)
        opts_layout.addWidget(self.combo_lang)

        self.lbl_ocr_status = QLabel()
        if ocr_engine.is_available():
            self.lbl_ocr_status.setText("Motor Tesseract listo.")
            self.lbl_ocr_status.setStyleSheet("color: #22C55E; font-size: 8.5pt;")
        else:
            self.lbl_ocr_status.setText("Tesseract no detectado en el sistema.")
            self.lbl_ocr_status.setStyleSheet("color: #EF4444; font-size: 8.5pt;")
        opts_layout.addWidget(self.lbl_ocr_status)

        opts_layout.addStretch()
        self.opts_card = opts_card
        self._apply_opts_card_style(get_resolved_theme())
        layout.addWidget(opts_card)

        # Lista de archivos a procesar
        list_header = QHBoxLayout()
        self.list_title = QLabel("Archivos a procesar:")
        self.list_title.setStyleSheet("color: #94A3B8; font-size: 9pt; font-weight: 600;")
        list_header.addWidget(self.list_title)
        list_header.addStretch()

        self.btn_clear = QPushButton("Limpiar lista")
        self.btn_clear.setIcon(qta.icon("fa5s.trash-alt", color="#94A3B8"))
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 6px 14px;
                min-height: 28px;
            }
            QPushButton:hover {
                background-color: #27272A;
                border-color: #EF4444;
                color: #EF4444;
            }
        """)
        self.btn_clear.clicked.connect(self._clear_list)
        list_header.addWidget(self.btn_clear)
        layout.addLayout(list_header)

        self.file_list = QListWidget()
        self.file_list.setMinimumHeight(110)
        self.file_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.file_list.setStyleSheet(f"""
            QListWidget {{
                background-color: #242628;
                border: 1px solid #27272A;
                border-radius: 8px;
                padding: 6px;
            }}
            QListWidget::item {{
                background-color: #1C1C1E;
                color: #FFFFFF;
                border-radius: 6px;
                padding: 8px 12px;
                margin-bottom: 3px;
            }}
            QListWidget::item:selected {{
                background-color: #133A2E;
                border: 1px solid {ACCENT};
            }}
        """)
        layout.addWidget(self.file_list)

        # Nombramiento inteligente
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_OCR.pdf",
            default_ext=".pdf",
            label_text="Nombre del PDF con OCR:",
            parent=self,
            category="pdf"
        )
        self.output_name_bar.enter_pressed.connect(self._start_ocr)
        layout.addWidget(self.output_name_bar)

        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="convert")
        self.progress_panel.cancelled.connect(self._cancel_worker)
        layout.addWidget(self.progress_panel)

        # Footer con botón de acción
        footer = QHBoxLayout()
        self.count_lbl = QLabel("0 archivo(s) seleccionado(s)")
        self.count_lbl.setStyleSheet("color: #94A3B8; font-size: 9pt;")
        footer.addWidget(self.count_lbl)
        footer.addStretch()

        self.btn_ocr = QPushButton("Aplicar Reconocimiento OCR")
        self.btn_ocr.setIcon(qta.icon("fa5s.magic", color="#FFFFFF"))
        self.btn_ocr.setMinimumWidth(220)
        self.btn_ocr.setMinimumHeight(42)
        self.btn_ocr.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ocr.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_ocr.clicked.connect(self._start_ocr)
        footer.addWidget(self.btn_ocr)

        layout.addLayout(footer)

    def _apply_opts_card_style(self, mode: str):
        if not hasattr(self, "opts_card"):
            return
        if mode == "light":
            self.opts_card.setStyleSheet("background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px;")
            if hasattr(self, "lbl_lang"):
                self.lbl_lang.setStyleSheet("color: #0F172A; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
            if hasattr(self, "combo_lang"):
                self.combo_lang.setStyleSheet("""
                    QComboBox {
                        background-color: #F8FAFC;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        color: #0F172A;
                        padding: 4px 10px;
                        min-width: 180px;
                    }
                    QComboBox::drop-down { border: none; }
                """)
        else:
            self.opts_card.setStyleSheet("background-color: #242628; border: 1px solid #27272A; border-radius: 8px;")
            if hasattr(self, "lbl_lang"):
                self.lbl_lang.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
            if hasattr(self, "combo_lang"):
                self.combo_lang.setStyleSheet("""
                    QComboBox {
                        background-color: #202023;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                        color: #FFFFFF;
                        padding: 4px 10px;
                        min-width: 180px;
                    }
                    QComboBox::drop-down { border: none; }
                """)

    def update_theme(self, mode: str):
        self._apply_opts_card_style(mode)
        if mode == "light":
            if hasattr(self, "list_title"):
                self.list_title.setStyleSheet("color: #475569; font-size: 9pt; font-weight: 600;")
            if hasattr(self, "count_lbl"):
                self.count_lbl.setStyleSheet("color: #64748B; font-size: 9pt;")
            if hasattr(self, "btn_clear"):
                self.btn_clear.setStyleSheet("""
                    QPushButton {
                        background-color: #F1F5F9;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        color: #0F172A;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 500;
                        padding: 6px 14px;
                        min-height: 28px;
                    }
                    QPushButton:hover {
                        background-color: #FEE2E2;
                        border-color: #EF4444;
                        color: #EF4444;
                    }
                """)
            if hasattr(self, "file_list"):
                self.file_list.setStyleSheet(f"""
                    QListWidget {{
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 8px;
                        padding: 6px;
                    }}
                    QListWidget::item {{
                        background-color: #F8FAFC;
                        color: #0F172A;
                        border-radius: 6px;
                        padding: 8px 12px;
                        margin-bottom: 3px;
                    }}
                    QListWidget::item:selected {{
                        background-color: #E8F5E9;
                        color: #15803D;
                        border: 1px solid {ACCENT};
                    }}
                """)
        else:
            if hasattr(self, "list_title"):
                self.list_title.setStyleSheet("color: #94A3B8; font-size: 9pt; font-weight: 600;")
            if hasattr(self, "count_lbl"):
                self.count_lbl.setStyleSheet("color: #94A3B8; font-size: 9pt;")
            if hasattr(self, "btn_clear"):
                self.btn_clear.setStyleSheet("""
                    QPushButton {
                        background-color: #202023;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 500;
                        padding: 6px 14px;
                        min-height: 28px;
                    }
                    QPushButton:hover {
                        background-color: #27272A;
                        border-color: #EF4444;
                        color: #EF4444;
                    }
                """)
            if hasattr(self, "file_list"):
                self.file_list.setStyleSheet(f"""
                    QListWidget {{
                        background-color: #242628;
                        border: 1px solid #27272A;
                        border-radius: 8px;
                        padding: 6px;
                    }}
                    QListWidget::item {{
                        background-color: #1C1C1E;
                        color: #FFFFFF;
                        border-radius: 6px;
                        padding: 8px 12px;
                        margin-bottom: 3px;
                    }}
                    QListWidget::item:selected {{
                        background-color: #133A2E;
                        border: 1px solid {ACCENT};
                    }}
                """)

    def _add_files(self, paths: list[str]):
        IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".webp"}
        for p in paths:
            ext = Path(p).suffix.lower()
            if ext not in IMAGE_EXTS and ext != ".pdf":
                continue
            icon_name = "fa5s.file-pdf" if ext == ".pdf" else "fa5s.file-image"
            icon_color = "#22C55E"
            sz = format_file_size(os.path.getsize(p))
            item = QListWidgetItem(f"{Path(p).name}  —  {sz}")
            item.setIcon(qta.icon(icon_name, color=icon_color))
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.file_list.addItem(item)

        if self.file_list.count() == 1:
            first_fp = self.file_list.item(0).data(Qt.ItemDataRole.UserRole)
            self.output_name_bar.set_suggested_name(f"{Path(first_fp).stem}_OCR.pdf", ".pdf")
        elif self.file_list.count() > 1:
            self.output_name_bar.set_suggested_name("Documentos_OCR.pdf", ".pdf")

        self._update_count()

    def _update_count(self):
        n = self.file_list.count()
        self.count_lbl.setText(f"{n} archivo(s) seleccionado(s)")

    def _clear_list(self):
        self.file_list.clear()
        self.progress_panel.reset()
        self.output_name_bar.set_suggested_name("Documento_OCR.pdf", ".pdf", force=True)
        self._update_count()

    def _start_ocr(self):
        if self.file_list.count() == 0:
            QMessageBox.warning(self, "Sin archivos", "Añade al menos un archivo o PDF para aplicar OCR.")
            return

        if not ocr_engine.is_available():
            QMessageBox.warning(
                self,
                "Tesseract OCR no disponible",
                "No se ha detectado el ejecutable de Tesseract en el sistema.\n\n"
                "Instale Tesseract OCR en Windows (por ejemplo en C:\\Program Files\\Tesseract-OCR) "
                "para habilitar el reconocimiento óptico de caracteres."
            )
            return

        files = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(self.file_list.count())]

        output_path = self.output_name_bar.resolve_output_path(files[0])
        lang = self.combo_lang.currentData() or "spa+eng"

        self.progress_panel.start("Iniciando reconocimiento óptico OCR...", output_path=output_path, input_path=files[0], tool_id="convert")
        self.btn_ocr.setEnabled(False)

        self._worker = PDFWorker(
            run_ocr_job,
            files,
            output_path,
            lang=lang,
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, ok: bool, msg: str):
        self.progress_panel.finish(ok, msg)
        self.btn_ocr.setEnabled(True)

    def _cancel_worker(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(1500)
        self.progress_panel.reset()
        self.btn_ocr.setEnabled(True)


# ══════════════════════════════════════════════════════════════════════════════
# PANEL PRINCIPAL DE CONVERSIONES (CONTENEDOR DE TRES FLUJOS)
# ══════════════════════════════════════════════════════════════════════════════

class ConvertPanel(BasePanel):
    """Panel principal de Conversiones: Flujo 1 (A PDF) y Flujo 2 (Desde PDF)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de conversión al cambiar de idioma."""
        self.lbl_title.setText(tr("panels.convert.title", "Conversiones Bidireccionales"))
        self.lbl_subtitle.setText(tr("panels.convert.subtitle", "Convierte automáticamente cualquier archivo a PDF o exporta PDFs hacia Word, Excel, PowerPoint, Markdown (.md) e Imágenes."))

    def update_theme(self, mode: str):
        """Actualiza los componentes del panel de conversiones según el tema activo."""
        if mode == "light":
            self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #64748B;")
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #E2E8F0; max-height: 1px; border: none;")
        else:
            self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #94A3B8;")
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        if hasattr(self, "btn_flow_to_pdf"):
            self.btn_flow_to_pdf.update_theme(mode)
        if hasattr(self, "btn_flow_from_pdf"):
            self.btn_flow_from_pdf.update_theme(mode)
        if hasattr(self, "btn_flow_ocr"):
            self.btn_flow_ocr.update_theme(mode)
        if hasattr(self, "view_to_pdf"):
            self.view_to_pdf.update_theme(mode)
        if hasattr(self, "view_from_pdf"):
            self.view_from_pdf.update_theme(mode)
        if hasattr(self, "view_ocr"):
            self.view_ocr.update_theme(mode)

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        container = QWidget()
        outer = QVBoxLayout(container)
        outer.setContentsMargins(28, 22, 28, 22)
        outer.setSpacing(12)

        # Encabezado
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.exchange-alt", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.convert.title", "Conversiones de Documentos"))
        self.lbl_title.setStyleSheet(f"font-size: 19pt; font-weight: 700; color: {ACCENT};")
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.lbl_subtitle = QLabel(
            tr("panels.convert.subtitle", "Convierte automáticamente cualquier archivo a PDF o exporta PDFs hacia Word, Excel, PowerPoint, Markdown (.md) e Imágenes.")
        )
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #94A3B8;")

        outer.addLayout(header_row)
        outer.addWidget(self.lbl_subtitle)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        outer.addWidget(self.sep)

        # Selectores de Flujo superiores
        flow_row = QHBoxLayout()
        flow_row.setSpacing(12)

        self.btn_flow_to_pdf = FlowSelectorButton(
            "fa5s.file-import",
            "Cualquier Archivo a PDF",
            "Auto-detección: Markdown (.md), Word, Excel, PowerPoint e Imágenes consolidados"
        )
        self.btn_flow_from_pdf = FlowSelectorButton(
            "fa5s.file-export",
            "PDF a Cualquier Formato",
            "Exportación bi-direccional hacia Word, Excel, PPTX, Markdown (.md) o Imágenes"
        )
        self.btn_flow_ocr = FlowSelectorButton(
            "fa5s.magic",
            "OCR: Escaneado a Buscable",
            "Reconocimiento óptico: incrusta capa de texto transparente con Tesseract OCR"
        )

        self.flow_group = QButtonGroup(self)
        self.flow_group.addButton(self.btn_flow_to_pdf, 0)
        self.flow_group.addButton(self.btn_flow_from_pdf, 1)
        self.flow_group.addButton(self.btn_flow_ocr, 2)

        self.btn_flow_to_pdf.clicked.connect(lambda: self._switch_flow(0))
        self.btn_flow_from_pdf.clicked.connect(lambda: self._switch_flow(1))
        self.btn_flow_ocr.clicked.connect(lambda: self._switch_flow(2))

        flow_row.addWidget(self.btn_flow_to_pdf, 1)
        flow_row.addWidget(self.btn_flow_from_pdf, 1)
        flow_row.addWidget(self.btn_flow_ocr, 1)
        outer.addLayout(flow_row)

        # Vistas de los flujos
        self.stack = QStackedWidget()
        self.view_to_pdf = AnyToPdfView()
        self.view_from_pdf = PdfToAnyView()
        self.view_ocr = OcrConvertView()

        self.stack.addWidget(self.view_to_pdf)
        self.stack.addWidget(self.view_from_pdf)
        self.stack.addWidget(self.view_ocr)

        outer.addWidget(self.stack, 1)

        self.btn_flow_to_pdf.setChecked(True)
        self._switch_flow(0)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _switch_flow(self, idx: int):
        self.stack.setCurrentIndex(idx)
        self.btn_flow_to_pdf.setChecked(idx == 0)
        self.btn_flow_from_pdf.setChecked(idx == 1)
        if hasattr(self, "btn_flow_ocr"):
            self.btn_flow_ocr.setChecked(idx == 2)
