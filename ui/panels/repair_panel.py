"""
Panel de Reparación y Reconstrucción de Documentos PDF para SupraPDF Studio (v1.1.0 Onyx).
Reconstruye tablas xref dañadas, sanea árboles de páginas y recupera documentos corruptos
mediante modo de recuperación profunda (pikepdf) con fallback redundante (PyMuPDF).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
import qtawesome as qta

from core.i18n import i18n, tr
from core.pdf_repair import repair_pdf
from core.pipeline_manager import pipeline_manager
from core.settings_manager import settings_manager
from core.worker import PDFWorker
from ui.drop_zone import DropZone
from ui.output_name_widget import SmartOutputNameWidget
from ui.panels.base_panel import BasePanel
from ui.progress_panel import ProgressPanel
from utils.helpers import format_file_size, validate_pdf_file
from utils.theme import (
    TOOL_COLORS,
    get_accent_button_style,
    get_icon,
    get_resolved_theme,
    theme_manager,
)

ACCENT = TOOL_COLORS.get("repair", "#22C55E")


class RepairPanel(BasePanel):
    """Panel de usuario para la reparación y reconstrucción profunda de PDFs corruptos."""

    action_requested = Signal(str, str)  # (target_tool, file_path)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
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
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.container = QWidget()
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(28, 22, 28, 22)
        self.main_layout.setSpacing(14)

        # 1. Cabecera Estilizada
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        self.lbl_icon = QLabel()
        self.lbl_icon.setPixmap(get_icon("fa5s.wrench", color=ACCENT).pixmap(26, 26))
        self.lbl_icon.setStyleSheet("background: transparent; border: none;")
        header_row.addWidget(self.lbl_icon)

        self.lbl_title = QLabel(tr("repair_panel.title", "Reparación y Reconstrucción de PDF"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()
        self.main_layout.addLayout(header_row)

        self.lbl_subtitle = QLabel(
            tr(
                "repair_panel.desc",
                "Reconstruye tablas xref corruptas y sanea flujos de datos no legibles.",
            )
        )
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;"
        )
        self.main_layout.addWidget(self.lbl_subtitle)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        self.main_layout.addWidget(self.sep)

        # 2. Zona de Drop
        self.drop_zone = DropZone(self, single_file=True, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._load_file)
        self.main_layout.addWidget(self.drop_zone)

        # Info del archivo
        self.file_info_label = QLabel(tr("repair_panel.no_file", "Selecciona un archivo PDF para reparar."))
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        self.main_layout.addWidget(self.file_info_label)

        # 3. Tarjeta de Configuración y Opciones
        self.card_opts = QFrame()
        self.card_opts.setObjectName("cardRepairOpts")
        card_layout = QVBoxLayout(self.card_opts)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)

        card_title_row = QHBoxLayout()
        card_title_row.setSpacing(8)
        self.lbl_card_icon = QLabel()
        self.lbl_card_icon.setPixmap(get_icon("fa5s.shield-alt", color=ACCENT).pixmap(18, 18))
        self.lbl_card_icon.setStyleSheet("background: transparent; border: none;")
        self.lbl_card_title = QLabel(tr("repair_panel.card_title", "Modo de Reconstrucción Avanzada"))
        self.lbl_card_title.setStyleSheet(
            "font-size: 10pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;"
        )
        card_title_row.addWidget(self.lbl_card_icon)
        card_title_row.addWidget(self.lbl_card_title)
        card_title_row.addStretch()
        card_layout.addLayout(card_title_row)

        self.lbl_card_desc = QLabel(
            tr(
                "repair_panel.card_desc",
                "Aplica recuperación profunda sobre la tabla xref, sanea el árbol de páginas y desfragmenta objetos comprimidos.",
            )
        )
        self.lbl_card_desc.setWordWrap(True)
        self.lbl_card_desc.setStyleSheet(
            "font-size: 9pt; color: #94A3B8; background: transparent; border: none;"
        )
        card_layout.addWidget(self.lbl_card_desc)

        # Lista de capacidades
        self.lbl_feat1 = QLabel(
            tr("repair_panel.feat_xref", "• Reconstrucción automática de tablas XRef dañadas o truncadas.")
        )
        self.lbl_feat2 = QLabel(
            tr("repair_panel.feat_streams", "• Saneamiento y desfragmentación de flujos de páginas y objetos.")
        )
        self.lbl_feat3 = QLabel(
            tr("repair_panel.feat_fallback", "• Motor redundante de rescate secundario con PyMuPDF.")
        )
        for lbl_feat in (self.lbl_feat1, self.lbl_feat2, self.lbl_feat3):
            lbl_feat.setStyleSheet("font-size: 8.5pt; color: #71717A; background: transparent; border: none;")
            card_layout.addWidget(lbl_feat)

        self.main_layout.addWidget(self.card_opts)

        # 4. Nombramiento inteligente de archivo de salida
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="PDF_Reparado.pdf",
            default_ext=".pdf",
            label_text=tr("repair_panel.output_label", "Nombre del PDF reparado:"),
            parent=self,
        )
        self.main_layout.addWidget(self.output_name_bar)

        # 5. Botón de Acción Principal
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_repair = QPushButton(tr("repair_panel.btn_repair", "Reparar Documento"))
        self.btn_repair.setIcon(qta.icon("fa5s.wrench", color="#FFFFFF"))
        self.btn_repair.setFixedHeight(42)
        self.btn_repair.setMinimumWidth(240)
        self.btn_repair.setMaximumWidth(320)
        self.btn_repair.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_repair.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_repair.clicked.connect(self._start_repair)
        btn_row.addWidget(self.btn_repair)
        self.main_layout.addLayout(btn_row)

        # 6. Panel de Progreso Integrado
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="repair")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        self.main_layout.addWidget(self.progress_panel)

        self.main_layout.addStretch()

        self.scroll.setWidget(self.container)
        outer_layout.addWidget(self.scroll)

    def _load_file(self, files: List[str] | str):
        """Carga y valida el archivo PDF a reparar."""
        if isinstance(files, list):
            if not files:
                return
            fp = files[0]
        else:
            fp = files

        if not fp or not os.path.exists(fp):
            return

        self._current_file = fp
        base_name = os.path.basename(fp)
        size_str = format_file_size(os.path.getsize(fp))
        self.drop_zone.set_file(fp)
        self.file_info_label.setText(f"{base_name} ({size_str})")

        stem, _ = os.path.splitext(base_name)
        self.output_name_bar.set_suggested_name(f"{stem}_reparado", ".pdf")

    def _start_repair(self):
        """Inicia el proceso asíncrono de reparación y reconstrucción de PDF."""
        if not self._current_file or not os.path.exists(self._current_file):
            QMessageBox.warning(
                self,
                tr("repair_panel.title", "Reparación de PDF"),
                tr("repair_panel.no_file", "Selecciona un archivo PDF para reparar."),
            )
            return

        output_path = self.output_name_bar.resolve_output_path(self._current_file)
        self.progress_panel.start(
            tr("repair_panel.processing", "Reparando y reconstruyendo PDF..."),
            output_path=output_path,
            input_path=self._current_file,
            tool_id="repair",
        )
        self.btn_repair.setEnabled(False)

        self._worker = PDFWorker(repair_pdf, self._current_file, output_path)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str = ""):
        """Maneja la culminación del worker."""
        if success:
            final_msg = tr("repair_panel.success_msg", "Documento reparado con éxito.")
        else:
            final_msg = str(message) if message else "Error durante la reparación del documento."

        self.progress_panel.finish(success, final_msg)
        self.btn_repair.setEnabled(True)

    def _cancel_operation(self):
        """Cancela la operación en curso si el worker está activo."""
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
            self.btn_repair.setEnabled(True)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos reactivamente al conmutar idioma."""
        self.lbl_title.setText(tr("repair_panel.title", "Reparación y Reconstrucción de PDF"))
        self.lbl_subtitle.setText(
            tr(
                "repair_panel.desc",
                "Reconstruye tablas xref corruptas y sanea flujos de datos no legibles.",
            )
        )
        if hasattr(self, "lbl_card_title"):
            self.lbl_card_title.setText(tr("repair_panel.card_title", "Modo de Reconstrucción Avanzada"))
        if hasattr(self, "lbl_card_desc"):
            self.lbl_card_desc.setText(
                tr(
                    "repair_panel.card_desc",
                    "Aplica recuperación profunda sobre la tabla xref, sanea el árbol de páginas y desfragmenta objetos comprimidos.",
                )
            )
        if hasattr(self, "lbl_feat1"):
            self.lbl_feat1.setText(tr("repair_panel.feat_xref", "• Reconstrucción automática de tablas XRef dañadas o truncadas."))
        if hasattr(self, "lbl_feat2"):
            self.lbl_feat2.setText(tr("repair_panel.feat_streams", "• Saneamiento y desfragmentación de flujos de páginas y objetos."))
        if hasattr(self, "lbl_feat3"):
            self.lbl_feat3.setText(tr("repair_panel.feat_fallback", "• Motor redundante de rescate secundario con PyMuPDF."))
        if hasattr(self, "btn_repair"):
            self.btn_repair.setText(tr("repair_panel.btn_repair", "Reparar Documento"))
        if hasattr(self, "output_name_bar"):
            self.output_name_bar.lbl_label.setText(tr("repair_panel.output_label", "Nombre del PDF reparado:"))
        if not self._current_file:
            self.file_info_label.setText(tr("repair_panel.no_file", "Selecciona un archivo PDF para reparar."))

    def update_theme(self, mode: str):
        """Actualiza la paleta cromática según el tema activo."""
        is_light = mode == "light"
        sub_col = "#4B5563" if is_light else "#94A3B8"
        sep_col = "#CBD5E1" if is_light else "#27272A"
        card_bg = "#FFFFFF" if is_light else "#18181B"
        card_bdr = "#E5E7EB" if is_light else "#27272A"
        card_title_col = "#111827" if is_light else "#FFFFFF"
        feat_col = "#6B7280" if is_light else "#71717A"

        self.lbl_subtitle.setStyleSheet(
            f"font-size: 9.5pt; color: {sub_col}; background: transparent; border: none;"
        )
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")

        if hasattr(self, "card_opts"):
            self.card_opts.setStyleSheet(f"""
                QFrame#cardRepairOpts {{
                    background-color: {card_bg};
                    border: 1px solid {card_bdr};
                    border-radius: 8px;
                }}
            """)
        if hasattr(self, "lbl_card_title"):
            self.lbl_card_title.setStyleSheet(
                f"font-size: 10pt; font-weight: 700; color: {card_title_col}; background: transparent; border: none;"
            )
        if hasattr(self, "lbl_card_desc"):
            self.lbl_card_desc.setStyleSheet(
                f"font-size: 9pt; color: {sub_col}; background: transparent; border: none;"
            )
        for lbl_feat in (getattr(self, "lbl_feat1", None), getattr(self, "lbl_feat2", None), getattr(self, "lbl_feat3", None)):
            if lbl_feat is not None:
                lbl_feat.setStyleSheet(f"font-size: 8.5pt; color: {feat_col}; background: transparent; border: none;")
