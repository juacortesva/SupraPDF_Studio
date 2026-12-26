"""
Panel de Extracción de Imágenes Embebidas para SupraPDF Studio (v1.1.0 Onyx).
Permite recuperar figuras, gráficos y fotografías embebidas en un documento PDF
con calidad original sin rasterización y con opción de empaquetado ZIP.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
import qtawesome as qta

from core.i18n import i18n, tr
from core.image_extractor import extract_images_from_pdf
from core.pipeline_manager import pipeline_manager
from core.settings_manager import settings_manager
from core.worker import PDFWorker
from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from utils.helpers import format_file_size, get_default_open_dir, remember_last_open_dir
from utils.theme import TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager

ACCENT = TOOL_COLORS.get("image_extractor", "#22C55E")


def _run_extraction(pdf_path: str, out_dir: str, compress_zip: bool, progress_callback=None, status_callback=None):
    """Ejecuta la extracción de imágenes en segundo plano asegurando emisión de progreso."""
    def on_prog(pct, msg=""):
        if progress_callback:
            try:
                progress_callback(int(pct), str(msg))
            except TypeError:
                progress_callback(int(pct))

    return extract_images_from_pdf(
        input_path=pdf_path,
        output_dir=out_dir,
        create_zip=compress_zip,
        progress_callback=on_prog,
        status_callback=status_callback,
    )


class ImageExtractorPanel(BasePanel):
    """Panel de usuario para extraer imágenes embebidas de documentos PDF."""

    action_requested = Signal(str, str)  # (target_tool, file_path)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._output_dir: Optional[str] = None
        self._extracted_images: List[str] = []
        self._zip_path: Optional[str] = None
        self._worker: Optional[PDFWorker] = None

        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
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
        self.lbl_icon.setPixmap(qta.icon("fa5s.images", color=ACCENT).pixmap(26, 26))
        header_row.addWidget(self.lbl_icon)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.lbl_title = QLabel(tr("image_extractor.title", "Extraer Imágenes"))
        self.lbl_subtitle = QLabel(
            tr(
                "image_extractor.subtitle",
                "Recupera todas las fotos, figuras y gráficos incrustados en su calidad original sin rasterizar el documento.",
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
            allowed_extensions=[".pdf"],
            dialog_filter="Archivos PDF (*.pdf)",
            dialog_title=tr("image_extractor.drop_title", "Seleccionar PDF para extraer imágenes"),
            accent_color=ACCENT,
        )
        self.drop_zone.setMinimumHeight(130)
        self.drop_zone.files_dropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_zone)

        # 3. Tarjeta de archivo cargado
        self.file_card = QFrame()
        self.file_card.setObjectName("fileCard")
        file_card_layout = QHBoxLayout(self.file_card)
        file_card_layout.setContentsMargins(14, 10, 14, 10)

        self.lbl_file_info = QLabel(tr("image_extractor.no_file", "Ningún documento PDF seleccionado"))
        file_card_layout.addWidget(self.lbl_file_info, 1)

        self.btn_change_file = QPushButton(tr("buttons.change_file", "Cambiar archivo"))
        self.btn_change_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_change_file.clicked.connect(self._choose_new_file)
        file_card_layout.addWidget(self.btn_change_file)

        self.file_card.setVisible(False)
        self.main_layout.addWidget(self.file_card)

        # 4. Tarjeta de Opciones de Salida
        self.card_options = QFrame()
        self.card_options.setObjectName("cardOptions")
        card_layout = QVBoxLayout(self.card_options)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(12)

        self.lbl_dest = QLabel(tr("image_extractor.lbl_output_dir", "Carpeta de destino:"))
        card_layout.addWidget(self.lbl_dest)

        dest_row = QHBoxLayout()
        dest_row.setSpacing(8)

        default_out = settings_manager.get_output_dir_for_category("image")
        self.txt_output_dir = QLineEdit(default_out)
        self.txt_output_dir.setReadOnly(True)
        dest_row.addWidget(self.txt_output_dir, 1)

        self.btn_browse_dir = QPushButton(tr("image_extractor.btn_browse", "Examinar..."))
        self.btn_browse_dir.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_browse_dir.clicked.connect(self._browse_output_dir)
        dest_row.addWidget(self.btn_browse_dir)

        card_layout.addLayout(dest_row)

        self.chk_zip = QCheckBox(tr("image_extractor.chk_zip", "Comprimir imágenes en un archivo .zip al finalizar"))
        self.chk_zip.setChecked(False)
        card_layout.addWidget(self.chk_zip)

        self.main_layout.addWidget(self.card_options)

        # 5. Botón de Acción Principal
        self.btn_extract = QPushButton(tr("image_extractor.btn_extract", "Extraer Imágenes"))
        self.btn_extract.setIcon(qta.icon("fa5s.file-export", color="#FFFFFF"))
        self.btn_extract.setMinimumHeight(42)
        self.btn_extract.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_extract.setEnabled(False)
        self.btn_extract.clicked.connect(self._start_extraction)
        self.main_layout.addWidget(self.btn_extract)

        # 6. Panel de Progreso
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="image_extractor")
        self.main_layout.addWidget(self.progress_panel)

        # 7. ÚNICO Contenedor de Resultados Final
        self.card_result = QFrame()
        self.card_result.setObjectName("cardResult")
        result_layout = QVBoxLayout(self.card_result)
        result_layout.setContentsMargins(18, 16, 18, 16)
        result_layout.setSpacing(12)

        self.lbl_result_msg = QLabel(tr("image_extractor.done_msg", "Imágenes extraídas exitosamente."))
        self.lbl_result_msg.setWordWrap(True)
        result_layout.addWidget(self.lbl_result_msg)

        res_btn_row = QHBoxLayout()
        res_btn_row.setSpacing(10)

        # Botón Primario (Acento): "Abrir Carpeta"
        self.btn_open_folder = QPushButton(tr("image_extractor.btn_open_folder", "Abrir Carpeta"))
        self.btn_open_folder.setIcon(qta.icon("fa5s.folder-open", color="#FFFFFF"))
        self.btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_folder.setMinimumHeight(36)
        self.btn_open_folder.clicked.connect(self._open_destination_folder)
        res_btn_row.addWidget(self.btn_open_folder)

        # Botón Secundario: "Abrir ZIP" (visible solo si se creó zip)
        self.btn_open_zip = QPushButton(tr("image_extractor.btn_open_zip", "Abrir ZIP"))
        self.btn_open_zip.setIcon(qta.icon("fa5s.file-archive", color="#FFFFFF"))
        self.btn_open_zip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_zip.setMinimumHeight(36)
        self.btn_open_zip.clicked.connect(self._open_zip_file)
        self.btn_open_zip.setVisible(False)
        res_btn_row.addWidget(self.btn_open_zip)

        res_btn_row.addStretch()
        result_layout.addLayout(res_btn_row)

        self.card_result.setVisible(False)
        self.main_layout.addWidget(self.card_result)

        self.main_layout.addStretch()
        self.scroll.setWidget(self.container)
        outer_layout.addWidget(self.scroll)

    def _on_files_dropped(self, files: List[str]):
        if not files:
            return
        self._load_file(files)

    def _load_file(self, file_paths: List[str]):
        if not file_paths:
            return
        path = file_paths[0]
        if not os.path.exists(path) or not path.lower().endswith(".pdf"):
            return

        self._current_file = path
        size_str = format_file_size(os.path.getsize(path))
        self.lbl_file_info.setText(f"{os.path.basename(path)}  ({size_str})")

        self.drop_zone.setVisible(False)
        self.file_card.setVisible(True)
        self.btn_extract.setEnabled(True)
        self.card_result.setVisible(False)
        self.btn_open_zip.setVisible(False)

    def _add_files(self, file_paths: List[str]):
        self._load_file(file_paths)

    def _choose_new_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            tr("image_extractor.drop_title", "Seleccionar PDF para extraer imágenes"),
            get_default_open_dir(),
            "Archivos PDF (*.pdf)",
        )
        if file_path:
            remember_last_open_dir(file_path)
            self._load_file([file_path])

    def _browse_output_dir(self):
        current_dir = self.txt_output_dir.text()
        chosen = QFileDialog.getExistingDirectory(
            self,
            tr("image_extractor.lbl_output_dir", "Carpeta de destino:"),
            current_dir if os.path.exists(current_dir) else "",
        )
        if chosen:
            self.txt_output_dir.setText(chosen)

    def _start_extraction(self):
        if not self._current_file:
            return

        out_dir = self.txt_output_dir.text().strip()
        if not out_dir:
            out_dir = settings_manager.get_output_dir_for_category("image")
            self.txt_output_dir.setText(out_dir)

        self._output_dir = out_dir
        create_zip = self.chk_zip.isChecked()

        self.btn_extract.setEnabled(False)
        self.card_result.setVisible(False)
        self.btn_open_zip.setVisible(False)
        start_msg = tr("image_extractor.extracting", "Extrayendo imágenes incrustadas...")
        self.progress_panel.start(start_msg)

        self._worker = PDFWorker(
            _run_extraction,
            self._current_file,
            out_dir,
            create_zip,
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.error.connect(self._on_worker_error)
        self._worker.start()

    def _on_worker_finished(self, *args):
        self.btn_extract.setEnabled(True)
        if len(args) == 2 and isinstance(args[0], bool):
            success, output_images = args
        elif len(args) >= 1:
            output_images = args[0]
            success = True
        else:
            output_images = []
            success = True

        if isinstance(output_images, list):
            self._extracted_images = output_images
        else:
            self._extracted_images = []

        count = len(self._extracted_images)
        stem = Path(self._current_file).stem if self._current_file else ""
        potential_zip = os.path.join(self._output_dir, f"{stem}_imagenes.zip") if self._output_dir and stem else ""
        has_zip = bool(self.chk_zip.isChecked() and potential_zip and os.path.isfile(potential_zip))
        self._zip_path = potential_zip if has_zip else None

        if count > 0:
            zip_note = f" ({tr('image_extractor.zip_included', 'incluyendo archivo .zip')})" if has_zip else ""
            msg = f"{count} {tr('image_extractor.done_msg', 'imagen(es) extraída(s) exitosamente')}{zip_note}."
            self.lbl_result_msg.setText(msg)
            self.lbl_result_msg.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #22C55E; background: transparent; border: none;")
            self.btn_open_folder.setVisible(True)
            self.btn_open_zip.setVisible(has_zip)
            self.card_result.setVisible(True)
            self.progress_panel.finish(True, msg, output_path=None)
            self.progress_panel.actions_widget.setVisible(False)
        else:
            msg = tr("image_extractor.no_images", "No se encontraron imágenes incrustadas en este documento.")
            self.lbl_result_msg.setText(msg)
            self.lbl_result_msg.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #F59E0B; background: transparent; border: none;")
            self.btn_open_folder.setVisible(False)
            self.btn_open_zip.setVisible(False)
            self.card_result.setVisible(True)
            self.progress_panel.finish(True, msg, output_path=None)
            self.progress_panel.actions_widget.setVisible(False)

    def _on_worker_error(self, err_msg: str):
        self.btn_extract.setEnabled(True)
        self.card_result.setVisible(False)
        self.progress_panel.finish(False, f"Error: {err_msg}", output_path=None)
        self.progress_panel.actions_widget.setVisible(False)

    def _open_destination_folder(self):
        target = self._output_dir or self.txt_output_dir.text()
        if target and os.path.exists(target):
            if sys.platform == "win32":
                try:
                    os.startfile(target)
                    return
                except Exception:
                    pass
            QDesktopServices.openUrl(QUrl.fromLocalFile(target))

    def _open_zip_file(self):
        if self._zip_path and os.path.exists(self._zip_path):
            if sys.platform == "win32":
                try:
                    subprocess.Popen(f'explorer /select,"{os.path.normpath(self._zip_path)}"')
                    return
                except Exception:
                    pass
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._zip_path))

    def update_theme(self, mode: str):
        bg_card = "#18181B" if mode == "dark" else "#FFFFFF"
        bdr_card = "#27272A" if mode == "dark" else "#E2E8F0"
        txt_col = "#F4F4F5" if mode == "dark" else "#0F172A"
        sub_col = "#A1A1AA" if mode == "dark" else "#64748B"

        self.setStyleSheet(f"background-color: {'#09090B' if mode == 'dark' else '#F8FAFC'};")

        self.lbl_title.setStyleSheet(f"font-size: 14pt; font-weight: 700; color: {txt_col}; background: transparent; border: none;")
        self.lbl_subtitle.setStyleSheet(f"font-size: 9pt; color: {sub_col}; background: transparent; border: none;")

        card_qss = f"""
            QFrame#cardOptions, QFrame#cardResult, QFrame#fileCard {{
                background-color: {bg_card};
                border: 1px solid {bdr_card};
                border-radius: 10px;
            }}
        """
        self.card_options.setStyleSheet(card_qss)
        self.card_result.setStyleSheet(card_qss)
        self.file_card.setStyleSheet(card_qss)

        self.lbl_file_info.setStyleSheet(f"font-size: 9.5pt; font-weight: 500; color: {txt_col}; background: transparent; border: none;")
        self.lbl_dest.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {txt_col}; background: transparent; border: none;")

        self.btn_extract.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_open_folder.setStyleSheet(get_accent_button_style(ACCENT))

        btn_sec_qss = f"""
            QPushButton {{
                background-color: {'#27272A' if mode == 'dark' else '#F1F5F9'};
                border: 1px solid {'#3F3F46' if mode == 'dark' else '#CBD5E1'};
                border-radius: 6px;
                padding: 6px 14px;
                color: {txt_col};
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {'#3F3F46' if mode == 'dark' else '#E2E8F0'};
                border-color: {ACCENT};
            }}
        """
        self.btn_change_file.setStyleSheet(btn_sec_qss)
        self.btn_browse_dir.setStyleSheet(btn_sec_qss)
        self.btn_open_zip.setStyleSheet(btn_sec_qss)

        chk_txt = "#E4E4E7" if mode == "dark" else "#1E293B"
        self.chk_zip.setStyleSheet(f"QCheckBox {{ font-size: 9pt; color: {chk_txt}; background: transparent; border: none; }}")

        self.txt_output_dir.setStyleSheet(f"""
            QLineEdit {{
                background-color: {'#121215' if mode == 'dark' else '#FFFFFF'};
                border: 1px solid {bdr_card};
                border-radius: 6px;
                padding: 6px 10px;
                color: {txt_col};
            }}
        """)

        if hasattr(self, "progress_panel"):
            self.progress_panel.update_theme(mode)

    def retranslate_ui(self, lang_code: str = None):
        self.lbl_title.setText(tr("image_extractor.title", "Extraer Imágenes"))
        self.lbl_subtitle.setText(
            tr(
                "image_extractor.subtitle",
                "Recupera todas las fotos, figuras y gráficos incrustados en su calidad original sin rasterizar el documento.",
            )
        )
        self.drop_zone.lbl_prompt.setText(tr("image_extractor.drop_title", "Seleccionar PDF para extraer imágenes"))
        if not self._current_file:
            self.lbl_file_info.setText(tr("image_extractor.no_file", "Ningún documento PDF seleccionado"))
        self.lbl_dest.setText(tr("image_extractor.lbl_output_dir", "Carpeta de destino:"))
        self.btn_browse_dir.setText(tr("image_extractor.btn_browse", "Examinar..."))
        self.chk_zip.setText(tr("image_extractor.chk_zip", "Comprimir imágenes en un archivo .zip al finalizar"))
        self.btn_extract.setText(tr("image_extractor.btn_extract", "Extraer Imágenes"))
        self.btn_change_file.setText(tr("buttons.change_file", "Cambiar archivo"))
        self.btn_open_folder.setText(tr("image_extractor.btn_open_folder", "Abrir Carpeta"))
        self.btn_open_zip.setText(tr("image_extractor.btn_open_zip", "Abrir ZIP"))
