"""
Panel de Traducción Documental Offline para SupraPDF Studio (v1.1.0 Onyx).
Consume el motor estructurado core/translation/doc_translator.py.
Preserva el formato de página, fuentes y distribución visual del PDF sin marcas parásitas.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFrame, QScrollArea, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.translation.doc_translator import translate_pdf_document
from core.worker import PDFWorker
from core.settings_manager import settings_manager
from utils.helpers import format_file_size, get_default_open_dir, remember_last_open_dir
from utils.theme import (
    TOOL_COLORS, get_resolved_theme, theme_manager,
    get_theme_tokens, get_accent_button_style, get_icon
)
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("translator", "#22C55E")

LANGUAGES = [
    ("auto", "Detección automática"),
    ("es", "Español (es)"),
    ("en", "Inglés (en)"),
    ("fr", "Francés (fr)"),
    ("de", "Alemán (de)"),
    ("it", "Italiano (it)"),
    ("pt", "Portugués (pt)"),
    ("ru", "Ruso (ru)"),
    ("zh", "Chino (zh)"),
]

TARGET_LANGUAGES = [
    ("es", "Español (es)"),
    ("en", "Inglés (en)"),
    ("fr", "Francés (fr)"),
    ("de", "Alemán (de)"),
    ("it", "Italiano (it)"),
    ("pt", "Portugués (pt)"),
    ("ru", "Ruso (ru)"),
    ("zh", "Chino (zh)"),
]


class TranslatorPanel(BasePanel):
    """Panel de usuario para traducción documental de PDFs 100% offline."""

    action_requested = Signal(str, str)  # (tool_name, file_path)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._last_output_pdf: Optional[str] = None
        self._worker: Optional[PDFWorker] = None

        self._setup_ui()
        self.update_theme(get_resolved_theme())
        i18n.language_changed.connect(self.retranslate_ui)

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Scroll principal responsive
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.container = QWidget()
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(24, 20, 24, 24)
        self.main_layout.setSpacing(16)

        # 1. Cabecera
        header_box = QVBoxLayout()
        header_box.setSpacing(4)
        self.lbl_title = QLabel(tr("translator.title", "Traductor Documental"))
        self.lbl_title.setStyleSheet("font-size: 16pt; font-weight: 700; color: #F4F4F5;")

        self.lbl_subtitle = QLabel(
            tr("translator.subtitle", "Traducción estructurada 100% offline conservando la maqueta, fuentes y dimensiones originales.")
        )
        self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #A1A1AA;")
        self.lbl_subtitle.setWordWrap(True)

        header_box.addWidget(self.lbl_title)
        header_box.addWidget(self.lbl_subtitle)
        self.main_layout.addLayout(header_box)

        # 2. DropZone para selección de documento
        self.drop_zone = DropZone(parent=self, single_file=True, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._on_files_selected)
        self.main_layout.addWidget(self.drop_zone)

        # 2b. Tarjeta activa de archivo cargado (oculta el banner inicial al seleccionar archivo)
        self.file_card = QFrame()
        self.file_card.setObjectName("cardFileLoaded")
        self.file_card.setVisible(False)
        file_card_layout = QHBoxLayout(self.file_card)
        file_card_layout.setContentsMargins(16, 12, 16, 12)
        file_card_layout.setSpacing(12)

        self.lbl_file_icon = QLabel()
        self.lbl_file_icon.setFixedSize(28, 28)
        self.lbl_file_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_file_icon.setPixmap(get_icon("fa5s.check-circle", color=ACCENT).pixmap(22, 22))
        file_card_layout.addWidget(self.lbl_file_icon)

        self.lbl_file_info = QLabel(tr("translator.no_file", "Ningún archivo seleccionado"))
        self.lbl_file_info.setStyleSheet(f"color: {ACCENT}; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        file_card_layout.addWidget(self.lbl_file_info, 1)

        self.btn_change_file = QPushButton(tr("buttons.change_file", "Cambiar archivo"))
        self.btn_change_file.setIcon(get_icon("fa5s.folder-open", color=ACCENT))
        self.btn_change_file.setMinimumHeight(32)
        self.btn_change_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_change_file.clicked.connect(self.drop_zone._open_file_dialog)
        file_card_layout.addWidget(self.btn_change_file)

        self.main_layout.addWidget(self.file_card)

        # 3. Tarjeta de configuración de idiomas
        self.card_options = QFrame()
        self.card_options.setObjectName("cardOptions")
        card_layout = QVBoxLayout(self.card_options)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(14)

        lbl_opts_title = QLabel(tr("translator.options_title", "Configuración de Idiomas"))
        lbl_opts_title.setStyleSheet("font-size: 10.5pt; font-weight: 600; color: #E4E4E7;")
        card_layout.addWidget(lbl_opts_title)

        # Selector de idiomas horizontal
        lang_row = QHBoxLayout()
        lang_row.setSpacing(12)

        # Origen
        src_box = QVBoxLayout()
        src_box.setSpacing(4)
        self.lbl_src_lang = QLabel(tr("translator.source_language", "Idioma de origen:"))
        self.lbl_src_lang.setStyleSheet("font-size: 9pt; color: #A1A1AA;")
        self.combo_src = QComboBox()
        for code, label in LANGUAGES:
            self.combo_src.addItem(label, code)
        self.combo_src.setFixedHeight(34)
        src_box.addWidget(self.lbl_src_lang)
        src_box.addWidget(self.combo_src)
        lang_row.addLayout(src_box, 1)

        # Botón invertir
        self.btn_swap = QPushButton()
        self.btn_swap.setIcon(get_icon("fa5s.exchange-alt", color="#A1A1AA"))
        self.btn_swap.setFixedSize(36, 34)
        self.btn_swap.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_swap.setToolTip("Intercambiar idiomas")
        self.btn_swap.clicked.connect(self._swap_languages)
        swap_box = QVBoxLayout()
        swap_box.setSpacing(4)
        swap_box.addWidget(QLabel(" "))  # Espaciador para alinear con combos
        swap_box.addWidget(self.btn_swap)
        lang_row.addLayout(swap_box)

        # Destino
        tgt_box = QVBoxLayout()
        tgt_box.setSpacing(4)
        self.lbl_tgt_lang = QLabel(tr("translator.target_language", "Idioma de destino:"))
        self.lbl_tgt_lang.setStyleSheet("font-size: 9pt; color: #A1A1AA;")
        self.combo_tgt = QComboBox()
        for code, label in TARGET_LANGUAGES:
            self.combo_tgt.addItem(label, code)
        self.combo_tgt.setFixedHeight(34)
        # Seleccionar español por defecto si origen es inglés, o inglés si origen es español
        self.combo_tgt.setCurrentIndex(0)
        tgt_box.addWidget(self.lbl_tgt_lang)
        tgt_box.addWidget(self.combo_tgt)
        lang_row.addLayout(tgt_box, 1)

        card_layout.addLayout(lang_row)
        self.main_layout.addWidget(self.card_options)

        # 4. Barra de Nombre Inteligente de Salida
        self.output_name_bar = SmartOutputNameWidget(parent=self)
        self.output_name_bar.set_suggested_name("Documento_Traducido", ".pdf")
        self.main_layout.addWidget(self.output_name_bar)

        # 5. Botón de Acción Principal
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.btn_translate = QPushButton(tr("translator.btn_translate", "Traducir Documento"))
        self.btn_translate.setIcon(get_icon("fa5s.language", color="#FFFFFF"))
        self.btn_translate.setMinimumHeight(40)
        self.btn_translate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_translate.setEnabled(False)
        self.btn_translate.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_translate.clicked.connect(self._start_translation)
        btn_row.addWidget(self.btn_translate)

        self.main_layout.addLayout(btn_row)

        # 6. Panel de Progreso
        self.progress_panel = ProgressPanel(parent=self)
        self.progress_panel.setVisible(False)
        self.main_layout.addWidget(self.progress_panel)

        # 7. Tarjeta de Resultado Exitoso
        self.card_result = QFrame()
        self.card_result.setObjectName("cardResult")
        self.card_result.setVisible(False)
        res_layout = QVBoxLayout(self.card_result)
        res_layout.setContentsMargins(16, 14, 16, 14)
        res_layout.setSpacing(10)

        self.lbl_result_msg = QLabel(tr("translator.success_msg", "¡Traducción completada con éxito!"))
        self.lbl_result_msg.setStyleSheet("font-size: 10.5pt; font-weight: 600; color: #22C55E;")
        res_layout.addWidget(self.lbl_result_msg)

        res_actions = QHBoxLayout()
        res_actions.setSpacing(10)

        self.btn_open_viewer = QPushButton(tr("buttons.open_viewer", "Abrir en Visor"))
        self.btn_open_viewer.setIcon(get_icon("fa5s.book-open", color="#FFFFFF"))
        self.btn_open_viewer.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_open_viewer.setMinimumHeight(34)
        self.btn_open_viewer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_viewer.clicked.connect(self._on_open_viewer)
        res_actions.addWidget(self.btn_open_viewer)

        self.btn_show_folder = QPushButton(tr("buttons.show_in_folder", "Mostrar en Carpeta"))
        self.btn_show_folder.setIcon(get_icon("fa5s.folder-open", color="#E4E4E7"))
        self.btn_show_folder.setMinimumHeight(34)
        self.btn_show_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_show_folder.clicked.connect(self._on_show_in_folder)
        res_actions.addWidget(self.btn_show_folder)
        res_actions.addStretch()

        res_layout.addLayout(res_actions)
        self.main_layout.addWidget(self.card_result)

        self.main_layout.addStretch()
        self.scroll.setWidget(self.container)
        root_layout.addWidget(self.scroll)

    def _on_file_selected(self, file_path: str):
        if not file_path or not os.path.exists(file_path):
            return
        if not file_path.lower().endswith(".pdf"):
            return

        self._current_file = file_path
        path_obj = Path(file_path)
        stem = path_obj.stem
        size_str = format_file_size(os.path.getsize(file_path))
        info_text = f"Archivo cargado: {path_obj.name} ({size_str})"

        self.drop_zone.set_status_text(info_text, True)
        self.drop_zone.setVisible(False)
        self.lbl_file_info.setText(info_text)
        self.file_card.setVisible(True)

        self.output_name_bar.set_suggested_name(f"{stem}_Traducido", ".pdf")
        self.btn_translate.setEnabled(True)
        self.card_result.setVisible(False)

    def _on_files_selected(self, files: list[str]):
        if files:
            self._on_file_selected(files[0])

    def _load_file(self, files: list | str):
        if isinstance(files, (list, tuple)) and files:
            self._on_file_selected(files[0])
        elif isinstance(files, str):
            self._on_file_selected(files)

    def _swap_languages(self):
        src_code = self.combo_src.currentData()
        tgt_code = self.combo_tgt.currentData()
        if src_code == "auto":
            return

        # Swap
        for i in range(self.combo_src.count()):
            if self.combo_src.itemData(i) == tgt_code:
                self.combo_src.setCurrentIndex(i)
                break
        for i in range(self.combo_tgt.count()):
            if self.combo_tgt.itemData(i) == src_code:
                self.combo_tgt.setCurrentIndex(i)
                break

    def _start_translation(self):
        if not self._current_file or not os.path.exists(self._current_file):
            return

        out_path = self.output_name_bar.resolve_output_path(self._current_file, category="pdf")

        src_lang = self.combo_src.currentData()
        tgt_lang = self.combo_tgt.currentData()

        self.btn_translate.setEnabled(False)
        self.card_result.setVisible(False)
        start_msg = tr("translator.starting", "Iniciando traducción offline...")
        self.progress_panel.start(
            start_msg,
            output_path=out_path,
            input_path=self._current_file,
            tool_id="translator",
        )
        self.progress_panel.update_progress(0, start_msg)

        try:
            self._worker = PDFWorker(
                translate_pdf_document,
                input_pdf=self._current_file,
                output_pdf=out_path,
                source_lang=src_lang,
                target_lang=tgt_lang,
            )
            self._worker.progress.connect(self._on_progress)
            self._worker.status.connect(self._on_status)
            self._worker.finished.connect(lambda res: self._on_finished(out_path))
            self._worker.error.connect(self._on_error)
            self._worker.start()
        except Exception as exc:
            self._on_error(str(exc))

    def update_progress(self, pct: int, message: str = None):
        """Actualiza el progreso y mensaje de estado en el ProgressPanel."""
        self.progress_panel.update_progress(pct, message)

    def _on_progress(self, pct: int, message: str = None):
        self.progress_panel.update_progress(pct, message)

    def _on_status(self, text: str):
        self.progress_panel.update_status(text)

    def _on_finished(self, out_path: str):
        self._last_output_pdf = out_path
        self.progress_panel.setVisible(False)
        self.btn_translate.setEnabled(True)
        self.card_result.setVisible(True)

    def _on_error(self, err_msg: str):
        self.progress_panel.setVisible(False)
        self.btn_translate.setEnabled(True)
        self.lbl_result_msg.setText(f"Error: {err_msg}")
        self.lbl_result_msg.setStyleSheet("font-size: 10.5pt; font-weight: 600; color: #EF4444;")
        self.card_result.setVisible(True)

    def _on_open_viewer(self):
        if self._last_output_pdf and os.path.exists(self._last_output_pdf):
            self.action_requested.emit("viewer", self._last_output_pdf)

    def _on_show_in_folder(self):
        if self._last_output_pdf and os.path.exists(self._last_output_pdf):
            if os.name == "nt":
                os.system(f'explorer /select,"{os.path.abspath(self._last_output_pdf)}"')
            else:
                os.system(f'xdg-open "{os.path.dirname(os.path.abspath(self._last_output_pdf))}"')

    def update_theme(self, mode: str):
        tokens = get_theme_tokens(mode)
        is_dark = mode == "dark"

        self.container.setStyleSheet(f"background-color: {tokens.bg_app};")
        self.scroll.setStyleSheet(f"background-color: {tokens.bg_app};")

        self.lbl_title.setStyleSheet(f"font-size: 16pt; font-weight: 700; color: {tokens.text_primary};")
        self.lbl_subtitle.setStyleSheet(f"font-size: 9.5pt; color: {tokens.text_secondary};")

        card_qss = f"""
            QFrame#cardOptions, QFrame#cardResult, QFrame#cardFileLoaded {{
                background-color: {tokens.bg_card};
                border: 1px solid {tokens.border_subtle};
                border-radius: 8px;
            }}
        """
        self.card_options.setStyleSheet(card_qss)
        self.card_result.setStyleSheet(card_qss)
        self.file_card.setStyleSheet(card_qss)

        combo_qss = f"""
            QComboBox {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_subtle};
                border-radius: 6px;
                color: {tokens.text_primary};
                padding: 4px 10px;
                font-size: 9pt;
            }}
            QComboBox:focus {{
                border: 1px solid {tokens.accent};
            }}
            QComboBox QAbstractItemView {{
                background-color: {tokens.bg_card};
                border: 1px solid {tokens.border_subtle};
                color: {tokens.text_primary};
                selection-background-color: {tokens.accent};
                selection-color: #FFFFFF;
            }}
        """
        self.combo_src.setStyleSheet(combo_qss)
        self.combo_tgt.setStyleSheet(combo_qss)

        swap_qss = f"""
            QPushButton {{
                background-color: {tokens.bg_card};
                border: 1px solid {tokens.border_subtle};
                border-radius: 6px;
            }}
            QPushButton:hover {{
                border: 1px solid {tokens.accent};
            }}
        """
        self.btn_swap.setStyleSheet(swap_qss)

        sec_btn_qss = f"""
            QPushButton {{
                background-color: {tokens.bg_card};
                border: 1px solid {tokens.border_subtle};
                border-radius: 6px;
                color: {tokens.text_primary};
                font-size: 9pt;
                font-weight: 600;
                padding: 4px 14px;
            }}
            QPushButton:hover {{
                border-color: {tokens.accent};
                color: {tokens.accent};
            }}
        """
        self.btn_show_folder.setStyleSheet(sec_btn_qss)
        self.btn_change_file.setStyleSheet(sec_btn_qss)

    def retranslate_ui(self):
        self.lbl_title.setText(tr("translator.title", "Traductor Documental"))
        self.lbl_subtitle.setText(
            tr("translator.subtitle", "Traducción estructurada 100% offline conservando la maqueta, fuentes y dimensiones originales.")
        )
        self.lbl_src_lang.setText(tr("translator.source_language", "Idioma de origen:"))
        self.lbl_tgt_lang.setText(tr("translator.target_language", "Idioma de destino:"))
        self.btn_translate.setText(tr("translator.btn_translate", "Traducir Documento"))
        self.lbl_result_msg.setText(tr("translator.success_msg", "¡Traducción completada con éxito!"))
        self.btn_open_viewer.setText(tr("buttons.open_viewer", "Abrir en Visor"))
        self.btn_show_folder.setText(tr("buttons.show_in_folder", "Mostrar en Carpeta"))
