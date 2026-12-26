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

    def set_texts(self, title: str, subtitle: str):
        self.title_text = title
        self.subtitle_text = subtitle
        self.title_lbl.setText(title)
        self.sub_lbl.setText(subtitle)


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

    def retranslate_ui(self):
        key_map = {
            "docx": ("panels.convert.target_docx_title", "panels.convert.target_docx_desc", "Microsoft Word (.docx)", "Preserva párrafos, tablas, encabezados e imágenes con pdf2docx"),
            "xlsx": ("panels.convert.target_xlsx_title", "panels.convert.target_xlsx_desc", "Microsoft Excel (.xlsx)", "Detecta y extrae tablas y datos estructurados hacia celdas de Excel"),
            "pptx": ("panels.convert.target_pptx_title", "panels.convert.target_pptx_desc", "Microsoft PowerPoint (.pptx)", "Transforma cada página en una diapositiva en alta resolución"),
            "md": ("convert.target_md_title", "convert.target_md_desc", "Markdown (.md)", "Extrae el contenido estructurado en texto Markdown limpio y editable"),
            "images_png": ("panels.convert.target_png_title", "panels.convert.target_png_desc", "Imágenes PNG en Alta Resolución", "Exporta cada página como imagen nítida sin pérdida de calidad"),
            "images_jpg": ("panels.convert.target_jpg_title", "panels.convert.target_jpg_desc", "Imágenes JPG Compactas", "Exporta imágenes comprimidas óptimas para compartir o enviar"),
        }
        if self.key in key_map:
            t_k, d_k, t_def, d_def = key_map[self.key]
            self.name_lbl.setText(tr(t_k, t_def))
            self.desc_lbl.setText(tr(d_k, d_def))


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
        self.drop_zone.main_label.setText(tr("panels.convert.drop_any_title", "Arrastra aquí cualquier archivo para convertir a PDF"))
        self.drop_zone.sub_label.setText(tr("panels.convert.drop_any_sub", "Detección automática: Markdown (.md), Word, Excel, PowerPoint, PDF e Imágenes"))
        self.drop_zone.files_dropped.connect(self._add_files)
        layout.addWidget(self.drop_zone)

        # Lista de archivos a convertir
        list_header = QHBoxLayout()
        self.list_title = QLabel(tr("panels.convert.queue_title", "Archivos en cola para conversión:"))
        self.list_title.setStyleSheet("color: #94A3B8; font-size: 9pt; font-weight: 600;")
        list_header.addWidget(self.list_title)
        list_header.addStretch()

        self.btn_clear = QPushButton(tr("panels.convert.btn_clear_list", "Limpiar lista"))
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

        # Opciones inline compactas para Imagen → PDF (Márgenes y Tamaño de página)
        self.img_options_bar = QFrame()
        self.img_options_bar.setObjectName("img_options_bar")
        opts_layout = QHBoxLayout(self.img_options_bar)
        opts_layout.setContentsMargins(12, 8, 12, 8)
        opts_layout.setSpacing(12)

        self.lbl_margin = QLabel(tr("panels.convert.lbl_inline_margin", "Márgenes (Img → PDF):"))
        self.combo_margin = QComboBox()
        self._populate_margin_combo(initial_val=settings_manager.image_to_pdf_margin)
        self.combo_margin.currentIndexChanged.connect(self._on_margin_changed)

        self.lbl_page_size = QLabel(tr("panels.convert.lbl_inline_page_size", "Tamaño de página:"))
        self.combo_page_size = QComboBox()
        self._populate_page_size_combo(initial_val=settings_manager.default_page_size)
        self.combo_page_size.currentIndexChanged.connect(self._on_page_size_changed)

        opts_layout.addWidget(self.lbl_margin)
        opts_layout.addWidget(self.combo_margin, 1)
        opts_layout.addSpacing(8)
        opts_layout.addWidget(self.lbl_page_size)
        opts_layout.addWidget(self.combo_page_size, 1)
        layout.addWidget(self.img_options_bar)

        # Nombramiento inteligente de archivo de salida
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Convertido.pdf",
            default_ext=".pdf",
            label_text=tr("panels.convert.output_label_pdf", "Nombre del PDF generado:"),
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
        self.count_lbl = QLabel(tr("panels.convert.files_selected", "0 archivos seleccionados").format(n=0))
        self.count_lbl.setStyleSheet("color: #94A3B8; font-size: 9pt;")
        footer.addWidget(self.count_lbl)
        footer.addStretch()

        self.btn_convert = QPushButton(tr("panels.convert.btn_convert_to_pdf", "Convertir a PDF"))
        self.btn_convert.setIcon(qta.icon("fa5s.file-pdf", color="#FFFFFF"))
        self.btn_convert.setMinimumWidth(200)
        self.btn_convert.setMinimumHeight(42)
        self.btn_convert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_convert.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_convert.clicked.connect(self._start_convert)
        footer.addWidget(self.btn_convert)

        layout.addLayout(footer)

    def _populate_margin_combo(self, initial_val: str | None = None):
        curr = initial_val if initial_val is not None else (
            self.combo_margin.currentData() if self.combo_margin.count() > 0 else settings_manager.image_to_pdf_margin
        )
        self.combo_margin.blockSignals(True)
        self.combo_margin.clear()
        self.combo_margin.addItem(tr("settings.margin_none", "Sin Margen (0 mm — Sangrado completo)"), "none")
        self.combo_margin.addItem(tr("settings.margin_small", "Estándar (10 mm — Marco equilibrado)"), "small")
        self.combo_margin.addItem(tr("settings.margin_large", "Amplio (20 mm — Estilo editorial)"), "large")
        idx = self.combo_margin.findData(curr)
        self.combo_margin.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_margin.blockSignals(False)

    def _populate_page_size_combo(self, initial_val: str | None = None):
        curr = initial_val if initial_val is not None else (
            self.combo_page_size.currentData() if self.combo_page_size.count() > 0 else settings_manager.default_page_size
        )
        self.combo_page_size.blockSignals(True)
        self.combo_page_size.clear()
        self.combo_page_size.addItem(tr("settings.page_size_a4", "A4 Estándar (210 × 297 mm)"), "A4")
        self.combo_page_size.addItem(tr("settings.page_size_letter", "Carta / Letter (216 × 279 mm)"), "Letter")
        self.combo_page_size.addItem(tr("settings.page_size_fit", "Ajustar a la Imagen (Fit_Image)"), "Fit_Image")
        idx = self.combo_page_size.findData(curr)
        self.combo_page_size.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_page_size.blockSignals(False)

    def _on_margin_changed(self, _index: int):
        val = self.combo_margin.currentData()
        if val in settings_manager.VALID_MARGINS:
            settings_manager.set("image_to_pdf_margin", val, save_now=True)

    def _on_page_size_changed(self, _index: int):
        val = self.combo_page_size.currentData()
        if val in settings_manager.VALID_PAGE_SIZES:
            settings_manager.set("default_page_size", val, save_now=True)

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
            if hasattr(self, "img_options_bar"):
                bar_bg = "#F8FAFC" if mode == "light" else "#202023"
                bar_bdr = "#CBD5E1" if mode == "light" else "#27272A"
                lbl_col = "#475569" if mode == "light" else "#94A3B8"
                cmb_bg = "#FFFFFF" if mode == "light" else "#18181B"
                cmb_bdr = "#CBD5E1" if mode == "light" else "#27272A"
                cmb_txt = "#0F172A" if mode == "light" else "#FFFFFF"
                sel_bg = "#DCFCE7" if mode == "light" else "#27272A"
                sel_txt = "#15803D" if mode == "light" else "#FFFFFF"
                self.img_options_bar.setStyleSheet(f"""
                    QFrame#img_options_bar {{
                        background-color: {bar_bg};
                        border: 1px solid {bar_bdr};
                        border-radius: 8px;
                    }}
                """)
                lbl_style = f"color: {lbl_col}; font-size: 8.5pt; font-weight: 600; background: transparent; border: none;"
                self.lbl_margin.setStyleSheet(lbl_style)
                self.lbl_page_size.setStyleSheet(lbl_style)
                cmb_style = f"""
                    QComboBox {{
                        background-color: {cmb_bg};
                        border: 1px solid {cmb_bdr};
                        border-radius: 6px;
                        color: {cmb_txt};
                        font-size: 8.5pt;
                        padding: 4px 28px 4px 10px;
                        min-height: 24px;
                    }}
                    QComboBox:hover, QComboBox:focus {{ border-color: #22C55E; }}
                    QComboBox QAbstractItemView {{
                        background-color: {cmb_bg};
                        border: 1px solid {cmb_bdr};
                        color: {cmb_txt};
                        selection-background-color: {sel_bg};
                        selection-color: {sel_txt};
                    }}
                """
                self.combo_margin.setStyleSheet(cmb_style)
                self.combo_page_size.setStyleSheet(cmb_style)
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
            if hasattr(self, "img_options_bar"):
                bar_bg = "#202023" if mode != "light" else "#F8FAFC"
                bar_bdr = "#27272A" if mode != "light" else "#CBD5E1"
                lbl_col = "#94A3B8" if mode != "light" else "#475569"
                cmb_bg = "#18181B" if mode != "light" else "#FFFFFF"
                cmb_bdr = "#27272A" if mode != "light" else "#CBD5E1"
                cmb_txt = "#FFFFFF" if mode != "light" else "#0F172A"
                sel_bg = "#27272A" if mode != "light" else "#DCFCE7"
                sel_txt = "#FFFFFF" if mode != "light" else "#15803D"
                self.img_options_bar.setStyleSheet(f"""
                    QFrame#img_options_bar {{
                        background-color: {bar_bg};
                        border: 1px solid {bar_bdr};
                        border-radius: 8px;
                    }}
                """)
                lbl_style = f"color: {lbl_col}; font-size: 8.5pt; font-weight: 600; background: transparent; border: none;"
                self.lbl_margin.setStyleSheet(lbl_style)
                self.lbl_page_size.setStyleSheet(lbl_style)
                cmb_style = f"""
                    QComboBox {{
                        background-color: {cmb_bg};
                        border: 1px solid {cmb_bdr};
                        border-radius: 6px;
                        color: {cmb_txt};
                        font-size: 8.5pt;
                        padding: 4px 28px 4px 10px;
                        min-height: 24px;
                    }}
                    QComboBox:hover, QComboBox:focus {{ border-color: #22C55E; }}
                    QComboBox QAbstractItemView {{
                        background-color: {cmb_bg};
                        border: 1px solid {cmb_bdr};
                        color: {cmb_txt};
                        selection-background-color: {sel_bg};
                        selection-color: {sel_txt};
                    }}
                """
                self.combo_margin.setStyleSheet(cmb_style)
                self.combo_page_size.setStyleSheet(cmb_style)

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

    def retranslate_ui(self):
        self.drop_zone.main_label.setText(tr("panels.convert.drop_any_title", "Arrastra aquí cualquier archivo para convertir a PDF"))
        self.drop_zone.sub_label.setText(tr("panels.convert.drop_any_sub", "Detección automática: Markdown (.md), Word, Excel, PowerPoint, PDF e Imágenes"))
        if hasattr(self, "list_title"):
            self.list_title.setText(tr("panels.convert.queue_title", "Archivos en cola para conversión:"))
        if hasattr(self, "btn_clear"):
            self.btn_clear.setText(tr("panels.convert.btn_clear_list", "Limpiar lista"))
        if hasattr(self, "lbl_margin"):
            self.lbl_margin.setText(tr("panels.convert.lbl_inline_margin", "Márgenes (Img → PDF):"))
            self._populate_margin_combo()
        if hasattr(self, "lbl_page_size"):
            self.lbl_page_size.setText(tr("panels.convert.lbl_inline_page_size", "Tamaño de página:"))
            self._populate_page_size_combo()
        if hasattr(self, "output_name_bar") and hasattr(self.output_name_bar, "lbl_label"):
            self.output_name_bar.lbl_label.setText(tr("panels.convert.output_label_pdf", "Nombre del PDF generado:"))
        if hasattr(self, "btn_convert"):
            self.btn_convert.setText(tr("panels.convert.btn_convert_to_pdf", "Convertir a PDF"))
        self._update_count()

    def _update_count(self):
        n = self.file_list.count()
        self.count_lbl.setText(tr("panels.convert.files_selected", "{n} archivos seleccionados").format(n=n))

    def _clear_list(self):
        self.file_list.clear()
        self.progress_panel.reset()
        self.output_name_bar.set_suggested_name("Documento_Convertido.pdf", ".pdf", force=True)
        self._update_count()

    def _start_convert(self):
        if self.file_list.count() == 0:
            QMessageBox.warning(self, tr("panels.security.msg_no_file_title", "Sin archivos"), tr("panels.convert.msg_no_files", "Añade al menos un archivo para convertir."))
            return

        files = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(self.file_list.count())]

        output_path = self.output_name_bar.resolve_output_path(files[0])
        margin_pref = self.combo_margin.currentData() or settings_manager.image_to_pdf_margin
        page_size_pref = self.combo_page_size.currentData() or settings_manager.default_page_size

        self.progress_panel.start(tr("panels.convert.progress_converting", "Convirtiendo archivos a PDF..."), output_path=output_path, input_path=files[0], tool_id="convert")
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
        self.drop_zone.main_label.setText(tr("panels.convert.drop_pdf_title", "Arrastra aquí un archivo PDF para exportar"))
        self.drop_zone.sub_label.setText(tr("panels.convert.drop_pdf_sub", "Exportación bi-direccional hacia Word, Excel, PPTX, Markdown (.md) o Imágenes"))
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        self.file_info_lbl = QLabel(tr("panels.convert.no_pdf_selected", "Ningún archivo PDF seleccionado"))
        self.file_info_lbl.setStyleSheet(f"color: {ACCENT}; font-size: 9pt; font-weight: 600;")
        layout.addWidget(self.file_info_lbl)

        self.target_title = QLabel(tr("panels.convert.select_target_format", "Selecciona el formato de exportación deseado:"))
        self.target_title.setStyleSheet("color: #94A3B8; font-size: 9.5pt; font-weight: 600;")
        layout.addWidget(self.target_title)

        targets = [
            ("docx", "fa5s.file-word", tr("panels.convert.target_docx_title", "Microsoft Word (.docx)"), tr("panels.convert.target_docx_desc", "Preserva párrafos, tablas, encabezados e imágenes con pdf2docx"), "#3B82F6"),
            ("xlsx", "fa5s.file-excel", tr("panels.convert.target_xlsx_title", "Microsoft Excel (.xlsx)"), tr("panels.convert.target_xlsx_desc", "Detecta y extrae tablas y datos estructurados hacia celdas de Excel"), "#22C55E"),
            ("pptx", "fa5s.file-powerpoint", tr("panels.convert.target_pptx_title", "Microsoft PowerPoint (.pptx)"), tr("panels.convert.target_pptx_desc", "Transforma cada página en una diapositiva en alta resolución"), "#EA580C"),
            ("md", "fa5b.markdown", tr("convert.target_md_title", "Markdown (.md)"), tr("convert.target_md_desc", "Extrae el contenido estructurado en texto Markdown limpio y editable"), "#22C55E"),
            ("images_png", "fa5s.file-image", tr("panels.convert.target_png_title", "Imágenes PNG en Alta Resolución"), tr("panels.convert.target_png_desc", "Exporta cada página como imagen nítida sin pérdida de calidad"), "#22C55E"),
            ("images_jpg", "fa5s.file-image", tr("panels.convert.target_jpg_title", "Imágenes JPG Compactas"), tr("panels.convert.target_jpg_desc", "Exporta imágenes comprimidas óptimas para compartir o enviar"), "#10B981"),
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
            label_text=tr("panels.convert.output_label_export", "Archivo de salida:"),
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

        self.btn_export = QPushButton(tr("panels.convert.btn_export_document", "Exportar Documento"))
        self.btn_export.setIcon(qta.icon("fa5s.download", color="#FFFFFF"))
        self.btn_export.setMinimumWidth(210)
        self.btn_export.setMinimumHeight(42)
        self.btn_export.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_export.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_export.clicked.connect(self._start_export)
        footer.addWidget(self.btn_export)

        layout.addLayout(footer)

    def _populate_margin_combo(self, initial_val: str | None = None):
        curr = initial_val if initial_val is not None else (
            self.combo_margin.currentData() if self.combo_margin.count() > 0 else settings_manager.image_to_pdf_margin
        )
        self.combo_margin.blockSignals(True)
        self.combo_margin.clear()
        self.combo_margin.addItem(tr("settings.margin_none", "Sin Margen (0 mm — Sangrado completo)"), "none")
        self.combo_margin.addItem(tr("settings.margin_small", "Estándar (10 mm — Marco equilibrado)"), "small")
        self.combo_margin.addItem(tr("settings.margin_large", "Amplio (20 mm — Estilo editorial)"), "large")
        idx = self.combo_margin.findData(curr)
        self.combo_margin.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_margin.blockSignals(False)

    def _populate_page_size_combo(self, initial_val: str | None = None):
        curr = initial_val if initial_val is not None else (
            self.combo_page_size.currentData() if self.combo_page_size.count() > 0 else settings_manager.default_page_size
        )
        self.combo_page_size.blockSignals(True)
        self.combo_page_size.clear()
        self.combo_page_size.addItem(tr("settings.page_size_a4", "A4 Estándar (210 × 297 mm)"), "A4")
        self.combo_page_size.addItem(tr("settings.page_size_letter", "Carta / Letter (216 × 279 mm)"), "Letter")
        self.combo_page_size.addItem(tr("settings.page_size_fit", "Ajustar a la Imagen (Fit_Image)"), "Fit_Image")
        idx = self.combo_page_size.findData(curr)
        self.combo_page_size.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_page_size.blockSignals(False)

    def _on_margin_changed(self, _index: int):
        val = self.combo_margin.currentData()
        if val in settings_manager.VALID_MARGINS:
            settings_manager.set("image_to_pdf_margin", val, save_now=True)

    def _on_page_size_changed(self, _index: int):
        val = self.combo_page_size.currentData()
        if val in settings_manager.VALID_PAGE_SIZES:
            settings_manager.set("default_page_size", val, save_now=True)

    def update_theme(self, mode: str):
        if mode == "light":
            if hasattr(self, "target_title"):
                self.target_title.setStyleSheet("color: #475569; font-size: 9.5pt; font-weight: 600;")
        else:
            if hasattr(self, "target_title"):
                self.target_title.setStyleSheet("color: #94A3B8; font-size: 9.5pt; font-weight: 600;")
        for c in self._cards:
            c.update_theme(mode)

    def retranslate_ui(self):
        self.drop_zone.main_label.setText(tr("panels.convert.drop_pdf_title", "Arrastra aquí un archivo PDF para exportar"))
        self.drop_zone.sub_label.setText(tr("panels.convert.drop_pdf_sub", "Exportación bi-direccional hacia Word, Excel, PPTX, Markdown (.md) o Imágenes"))
        if not self._current_file and hasattr(self, "file_info_lbl"):
            self.file_info_lbl.setText(tr("panels.convert.no_pdf_selected", "Ningún archivo PDF seleccionado"))
        if hasattr(self, "target_title"):
            self.target_title.setText(tr("panels.convert.select_target_format", "Selecciona el formato de exportación deseado:"))
        for card in self._cards:
            card.retranslate_ui()
        if hasattr(self, "output_name_bar") and hasattr(self.output_name_bar, "lbl_label"):
            self.output_name_bar.lbl_label.setText(tr("panels.convert.output_label_export", "Archivo de salida:"))
        if hasattr(self, "btn_export"):
            self.btn_export.setText(tr("panels.convert.btn_export_document", "Exportar Documento"))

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
            QMessageBox.warning(self, tr("panels.compress.msg_no_file_title", "Sin archivo"), tr("panels.convert.msg_no_file_pdf", "Selecciona un archivo PDF primero."))
            return

        sel_idx = self.btn_group.checkedId()
        card = self._cards[sel_idx]
        fmt_key = card.key

        is_dir = fmt_key.startswith("images")
        out_target = self.output_name_bar.resolve_output_path(self._current_file, is_dir=is_dir)

        self.progress_panel.start(
            tr("panels.convert.progress_exporting", "Exportando documento..."),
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
        if hasattr(self, "btn_flow_to_pdf"):
            self.btn_flow_to_pdf.set_texts(
                tr("panels.convert.flow_to_pdf_title", "Cualquier Archivo a PDF"),
                tr("panels.convert.flow_to_pdf_desc", "Auto-detección: Markdown (.md), Word, Excel, PowerPoint e Imágenes consolidados")
            )
        if hasattr(self, "btn_flow_from_pdf"):
            self.btn_flow_from_pdf.set_texts(
                tr("panels.convert.flow_from_pdf_title", "PDF a Cualquier Formato"),
                tr("panels.convert.flow_from_pdf_desc", "Exportación bi-direccional hacia Word, Excel, PPTX, Markdown (.md) o Imágenes")
            )
        if hasattr(self, "view_to_pdf"):
            self.view_to_pdf.retranslate_ui()
        if hasattr(self, "view_from_pdf"):
            self.view_from_pdf.retranslate_ui()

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
        if hasattr(self, "view_to_pdf"):
            self.view_to_pdf.update_theme(mode)
        if hasattr(self, "view_from_pdf"):
            self.view_from_pdf.update_theme(mode)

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
            tr("panels.convert.flow_to_pdf_title", "Cualquier Archivo a PDF"),
            tr("panels.convert.flow_to_pdf_desc", "Auto-detección: Markdown (.md), Word, Excel, PowerPoint e Imágenes consolidados")
        )
        self.btn_flow_from_pdf = FlowSelectorButton(
            "fa5s.file-export",
            tr("panels.convert.flow_from_pdf_title", "PDF a Cualquier Formato"),
            tr("panels.convert.flow_from_pdf_desc", "Exportación bi-direccional hacia Word, Excel, PPTX, Markdown (.md) o Imágenes")
        )

        self.flow_group = QButtonGroup(self)
        self.flow_group.addButton(self.btn_flow_to_pdf, 0)
        self.flow_group.addButton(self.btn_flow_from_pdf, 1)

        self.btn_flow_to_pdf.clicked.connect(lambda: self._switch_flow(0))
        self.btn_flow_from_pdf.clicked.connect(lambda: self._switch_flow(1))

        flow_row.addWidget(self.btn_flow_to_pdf, 1)
        flow_row.addWidget(self.btn_flow_from_pdf, 1)
        outer.addLayout(flow_row)

        # Vistas de los flujos (2 pestañas limpias)
        self.stack = QStackedWidget()
        self.view_to_pdf = AnyToPdfView()
        self.view_from_pdf = PdfToAnyView()

        self.stack.addWidget(self.view_to_pdf)
        self.stack.addWidget(self.view_from_pdf)

        outer.addWidget(self.stack, 1)

        self.btn_flow_to_pdf.setChecked(True)
        self._switch_flow(0)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _switch_flow(self, idx: int):
        self.stack.setCurrentIndex(idx)
        self.btn_flow_to_pdf.setChecked(idx == 0)
        self.btn_flow_from_pdf.setChecked(idx == 1)
