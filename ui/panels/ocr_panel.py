"""
Panel dedicado de Reconocimiento Óptico de Caracteres (OCR) de Alta Precisión para SupraPDF Studio (v1.1.0 Onyx).
Soporta:
  - Selección de idioma (spa+eng, spa, eng y adicionales).
  - Modos de segmentación Tesseract: Documento estándar/denso (--psm 6) vs Texto disperso, fórmulas y fichas (--psm 11).
  - Preprocesamiento adaptativo de contraste y nitidez.
  - Compresión nativa intrínseca JPEG-75 y guardarraíl a 120 DPI (activado por defecto).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
import qtawesome as qta

from core.i18n import i18n, tr
from core.ocr.ocr_tasks import DEFAULT_LANG, get_language_options, run_ocr_job
from core.worker import PDFWorker
from ui.drop_zone import DropZone
from ui.output_name_widget import SmartOutputNameWidget
from ui.panels.base_panel import BasePanel
from ui.progress_panel import ProgressPanel
from utils.helpers import format_file_size
from utils.theme import TOOL_COLORS, get_resolved_theme, get_theme_tokens, theme_manager

ACCENT = TOOL_COLORS.get("ocr", "#22C55E")


class OCRPanel(BasePanel):
    """Panel dedicado de Reconocimiento OCR de Alta Precisión con compresión intrínseca."""

    action_requested = Signal(str, str)  # (target_tool, file_path)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._worker: Optional[PDFWorker] = None
        self._last_output_pdf: Optional[str] = None

        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        self.update_theme(get_resolved_theme())

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.container = QWidget()
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(28, 22, 28, 22)
        self.main_layout.setSpacing(16)

        # 1. Cabecera
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedSize(40, 40)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setPixmap(qta.icon("fa5s.eye", color=ACCENT).pixmap(26, 26))
        header_row.addWidget(self.lbl_icon)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.lbl_title = QLabel(tr("ocr.title", "Reconocimiento OCR de Alta Precisión"))
        self.lbl_subtitle = QLabel(
            tr(
                "ocr.subtitle",
                "Convierte PDFs escaneados, fichas y formularios en documentos buscables con preprocesamiento óptico y compresión inteligente.",
            )
        )
        self.lbl_subtitle.setWordWrap(True)
        title_col.addWidget(self.lbl_title)
        title_col.addWidget(self.lbl_subtitle)
        header_row.addLayout(title_col, 1)

        self.main_layout.addLayout(header_row)

        # 2. DropZone de entrada
        self.drop_zone = DropZone(
            single_file=True,
            allowed_extensions=[".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"],
            dialog_filter="Archivos PDF e Imágenes (*.pdf *.png *.jpg *.jpeg *.bmp *.tiff *.tif *.webp)",
            dialog_title=tr("ocr.drop_title", "Seleccionar PDF o imagen para OCR"),
            accent_color=ACCENT,
        )
        self.drop_zone.setMinimumHeight(130)
        self.drop_zone.files_dropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_zone)

        # 3. Tarjeta de Configuración OCR (Idioma, Modo PSM y Compresión Intrínseca)
        self.card_options = QFrame()
        self.card_options.setObjectName("cardOcrOptions")
        card_layout = QVBoxLayout(self.card_options)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(12)

        self.lbl_file_info = QLabel(tr("ocr.no_file", "Ningún documento seleccionado"))
        card_layout.addWidget(self.lbl_file_info)

        # Fila de selectores: Idioma + Modo de Segmentación (PSM)
        selectors_row = QHBoxLayout()
        selectors_row.setSpacing(14)

        # Selector de idioma
        lang_col = QVBoxLayout()
        lang_col.setSpacing(4)
        self.lbl_lang = QLabel(tr("ocr.lang_label", "Idioma del documento:"))
        self.combo_lang = QComboBox()
        self.combo_lang.setMinimumHeight(34)
        lang_opts = get_language_options()
        # Garantizar spa+eng, spa, eng
        seen_codes = set()
        for code, label in lang_opts:
            self.combo_lang.addItem(f"{label} ({code})", code)
            seen_codes.add(code)
        for fallback_code, fallback_lbl in [
            ("spa+eng", "Español + Inglés"),
            ("spa", "Español"),
            ("eng", "Inglés"),
        ]:
            if fallback_code not in seen_codes:
                self.combo_lang.addItem(f"{fallback_lbl} ({fallback_code})", fallback_code)
        lang_col.addWidget(self.lbl_lang)
        lang_col.addWidget(self.combo_lang)
        selectors_row.addLayout(lang_col, 1)

        # Selector de Modo PSM
        mode_col = QVBoxLayout()
        mode_col.setSpacing(4)
        self.lbl_mode = QLabel(tr("ocr.mode_label", "Modo de análisis y segmentación:"))
        self.combo_mode = QComboBox()
        self.combo_mode.setMinimumHeight(34)
        self.combo_mode.addItem(
            tr("ocr.mode_standard", "Documento estándar / denso (--psm 6)"),
            6,
        )
        self.combo_mode.addItem(
            tr("ocr.mode_sparse", "Texto disperso, fórmulas y fichas (--psm 11)"),
            11,
        )
        mode_col.addWidget(self.lbl_mode)
        mode_col.addWidget(self.combo_mode)
        selectors_row.addLayout(mode_col, 1)

        card_layout.addLayout(selectors_row)

        # Checkbox de compresión intrínseca (Activado por defecto)
        self.chk_optimize_size = QCheckBox(
            tr("ocr.optimize_size", "Optimizar tamaño con compresión nativa (JPEG-75 + Guardrail 120 DPI)")
        )
        self.chk_optimize_size.setChecked(True)
        self.chk_optimize_size.setCursor(Qt.CursorShape.PointingHandCursor)
        card_layout.addWidget(self.chk_optimize_size)

        self.main_layout.addWidget(self.card_options)

        # 4. Nombre de archivo de salida
        self.output_name_bar = SmartOutputNameWidget(parent=self)
        self.output_name_bar.set_suggested_name("Documento_OCR", ".pdf")
        self.main_layout.addWidget(self.output_name_bar)

        # 5. Botón de Acción Principal
        self.btn_run_ocr = QPushButton(tr("ocr.btn_run", "Ejecutar Reconocimiento OCR"))
        self.btn_run_ocr.setIcon(qta.icon("fa5s.magic", color="#FFFFFF"))
        self.btn_run_ocr.setMinimumHeight(42)
        self.btn_run_ocr.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run_ocr.setEnabled(False)
        self.btn_run_ocr.clicked.connect(self._start_ocr)
        self.main_layout.addWidget(self.btn_run_ocr)

        # 6. Panel de Progreso
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="ocr")
        self.progress_panel.setVisible(False)
        self.main_layout.addWidget(self.progress_panel)

        # 7. Tarjeta de Resultado Rápido
        self.card_result = QFrame()
        self.card_result.setObjectName("cardOcrResult")
        self.card_result.setVisible(False)
        res_layout = QHBoxLayout(self.card_result)
        res_layout.setContentsMargins(16, 12, 16, 12)
        res_layout.setSpacing(12)

        self.lbl_result_msg = QLabel(tr("ocr.done_msg", "PDF buscable generado y optimizado exitosamente."))
        res_layout.addWidget(self.lbl_result_msg, 1)

        self.btn_open_viewer = QPushButton(tr("ocr.open_viewer", "Abrir en Visor"))
        self.btn_open_viewer.setIcon(qta.icon("fa5s.book-open", color="#FFFFFF"))
        self.btn_open_viewer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_viewer.clicked.connect(self._on_open_viewer)
        res_layout.addWidget(self.btn_open_viewer)

        self.main_layout.addWidget(self.card_result)
        self.main_layout.addStretch(1)

        self.scroll.setWidget(self.container)
        outer_layout.addWidget(self.scroll)

    def _on_files_dropped(self, files: list):
        if files:
            self._on_file_selected(files[0])

    def _on_file_selected(self, file_path: str):
        if not file_path or not os.path.exists(file_path):
            return
        self._current_file = file_path
        stem = Path(file_path).stem
        size_str = format_file_size(os.path.getsize(file_path))
        info_text = f"Archivo cargado: {Path(file_path).name} ({size_str})"
        self.lbl_file_info.setText(info_text)
        self.drop_zone.set_status_text(info_text, True)
        self.output_name_bar.set_suggested_name(f"{stem}_OCR", ".pdf")
        self.btn_run_ocr.setEnabled(True)
        self.card_result.setVisible(False)

    def _load_file(self, files: list | str):
        if isinstance(files, (list, tuple)) and files:
            self._on_file_selected(files[0])
        elif isinstance(files, str):
            self._on_file_selected(files)

    def _start_ocr(self):
        if not self._current_file or not os.path.exists(self._current_file):
            return

        out_path = self.output_name_bar.resolve_output_path(self._current_file, category="pdf")
        lang = self.combo_lang.currentData() or DEFAULT_LANG
        psm = self.combo_mode.currentData() or 6
        optimize = self.chk_optimize_size.isChecked()

        self.btn_run_ocr.setEnabled(False)
        self.card_result.setVisible(False)
        start_msg = tr("ocr.starting", "Iniciando preprocesamiento óptico y OCR...")
        self.progress_panel.start(
            start_msg,
            output_path=out_path,
            input_path=self._current_file,
            tool_id="ocr",
        )
        self.progress_panel.update_progress(0, start_msg)

        try:
            self._worker = PDFWorker(
                run_ocr_job,
                inputs=self._current_file,
                output_pdf=out_path,
                lang=lang,
                psm=psm,
                optimize_size=optimize,
                preprocess=True,
            )
            self._worker.progress.connect(self._on_progress)
            self._worker.status.connect(self._on_status)
            self._worker.finished.connect(lambda res: self._on_finished(out_path))
            self._worker.error.connect(self._on_error)
            self._worker.start()
        except Exception as exc:
            self._on_error(str(exc))

    def update_progress(self, pct: int, message: str = None):
        self.progress_panel.update_progress(pct, message)

    def _on_progress(self, pct: int, message: str = None):
        self.progress_panel.update_progress(pct, message)

    def _on_status(self, text: str):
        self.progress_panel.update_status(text)

    def _on_finished(self, out_path: str):
        self._last_output_pdf = out_path
        size_str = format_file_size(os.path.getsize(out_path)) if os.path.exists(out_path) else ""
        self.progress_panel.finish(True, f"OCR completado ({size_str}): {os.path.basename(out_path)}", out_path)
        self.btn_run_ocr.setEnabled(True)
        self.lbl_result_msg.setText(f"PDF buscable listo ({size_str}): {os.path.basename(out_path)}")
        self.card_result.setVisible(True)

    def _on_error(self, err_msg: str):
        self.progress_panel.finish(False, f"Error: {err_msg}")
        self.btn_run_ocr.setEnabled(True)

    def _on_open_viewer(self):
        if self._last_output_pdf and os.path.exists(self._last_output_pdf):
            self.action_requested.emit("viewer", self._last_output_pdf)

    def update_theme(self, mode: str):
        tokens = get_theme_tokens(mode)
        self.container.setStyleSheet(f"background-color: {tokens.bg_app};")
        self.scroll.setStyleSheet(f"background-color: {tokens.bg_app};")

        self.lbl_title.setStyleSheet(f"font-size: 16pt; font-weight: 700; color: {tokens.text_primary};")
        self.lbl_subtitle.setStyleSheet(f"font-size: 9.5pt; color: {tokens.text_secondary};")

        card_qss = f"""
            QFrame#cardOcrOptions, QFrame#cardOcrResult {{
                background-color: {tokens.bg_card};
                border: 1px solid {tokens.border_subtle};
                border-radius: 8px;
            }}
        """
        self.card_options.setStyleSheet(card_qss)
        self.card_result.setStyleSheet(card_qss)

        for lbl in (self.lbl_file_info, self.lbl_lang, self.lbl_mode, self.lbl_result_msg):
            lbl.setStyleSheet(f"font-size: 9.5pt; font-weight: 600; color: {tokens.text_primary}; background: transparent; border: none;")

        self.chk_optimize_size.setStyleSheet(f"font-size: 9.5pt; color: {tokens.text_primary}; background: transparent;")

        combo_qss = f"""
            QComboBox {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_subtle};
                border-radius: 6px;
                color: {tokens.text_primary};
                padding: 4px 32px 4px 10px;
                font-size: 9pt;
            }}
            QComboBox:hover {{
                border-color: {ACCENT};
            }}
            QComboBox:focus, QComboBox:on {{
                border: 1.5px solid {ACCENT};
            }}
        """
        self.combo_lang.setStyleSheet(combo_qss)
        self.combo_mode.setStyleSheet(combo_qss)

        btn_primary_qss = f"""
            QPushButton {{
                background-color: {ACCENT};
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                font-size: 10pt;
                font-weight: 700;
                padding: 8px 18px;
            }}
            QPushButton:hover {{
                background-color: #16A34A;
            }}
            QPushButton:disabled {{
                background-color: {tokens.border_subtle};
                color: {tokens.text_muted};
            }}
        """
        self.btn_run_ocr.setStyleSheet(btn_primary_qss)
        self.btn_open_viewer.setStyleSheet(btn_primary_qss)

    def retranslate_ui(self, lang_code: str = None):
        self.lbl_title.setText(tr("ocr.title", "Reconocimiento OCR de Alta Precisión"))
        self.lbl_subtitle.setText(
            tr(
                "ocr.subtitle",
                "Convierte PDFs escaneados, fichas y formularios en documentos buscables con preprocesamiento óptico y compresión inteligente.",
            )
        )
        self.lbl_lang.setText(tr("ocr.lang_label", "Idioma del documento:"))
        self.lbl_mode.setText(tr("ocr.mode_label", "Modo de análisis y segmentación:"))
        self.chk_optimize_size.setText(
            tr("ocr.optimize_size", "Optimizar tamaño con compresión nativa (JPEG-75 + Guardrail 120 DPI)")
        )
        self.btn_run_ocr.setText(tr("ocr.btn_run", "Ejecutar Reconocimiento OCR"))
