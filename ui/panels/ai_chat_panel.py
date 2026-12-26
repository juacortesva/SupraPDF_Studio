from __future__ import annotations
import sys
from ui.panels.base_panel import BasePanel
"""
Panel de Asistente IA Local Offline para SupraPDF Studio — v1.0.2 Verdant.
Color de herramienta: Verde Verdant (#22C55E).

Características:
  - Motor NLU local 100% offline (sin llamadas a API externa ni consumo de GPU)
  - Soporte multiformato de entrada (.png, .jpg, .pptx, .pdf, .docx, .xlsx) con consolidación automática a PDF
  - Nombramiento inteligente de archivo de salida (SmartOutputNameWidget) sincronizado con la intención detectada
  - Soporte de intenciones completas del sistema: N-up, rotación, marca de agua,
    compresión, conversión a PowerPoint/Word/Excel/imágenes, cifrado AES-256, unión, división,
    eliminación de páginas, extracción de imágenes y auditoría de plagio/copy-paste
  - Flujo continuo de N operaciones seguidas sin reiniciar
"""

import os
import json
import subprocess
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QScrollArea, QFrame,
    QFileDialog, QMessageBox, QMenu, QToolButton,
    QProgressBar, QSizePolicy, QGridLayout, QLayout, QSplitter
)
from PySide6.QtCore import Qt, QTimer, QSize, QUrl, Signal, QRect, QPoint
from core.database.chat_repository import ChatRepository
from ui.dialogs.ai_help_dialog import AIHelpDialog, should_show_ai_onboarding
from ui.chat_threads_widget import ChatThreadsWidget
from PySide6.QtGui import QDesktopServices
import qtawesome as qta
import pymupdf as fitz

from ui.output_name_widget import SmartOutputNameWidget
from core.nlu_engine import (
    LocalNLUEngine, NLUResult, execute_nlu_action,
    get_intent_output_suggestion, validate_pdf_invariant
)
from core.nlu_agent import SUPPORTED_MULTIFORMAT_EXTS
from core.worker import PDFWorker
from core.history_repository import HistoryRepository
from core.pipeline_manager import pipeline_manager
from utils.helpers import validate_pdf_file, get_default_open_dir, remember_last_open_dir
from utils.theme import (
    get_icon, TOOL_COLORS, get_accent_button_style,
    get_resolved_theme, theme_manager, configure_floating_menu
)
from utils.tool_catalog import build_continue_menu
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("ai_assistant", "#22C55E")  # Verde Verdant


# ──────────────────────────────────────────────────────────────────────────────
# WIDGETS DE BURBUJAS DE MENSAJE DE CHAT
# ──────────────────────────────────────────────────────────────────────────────

class UserMessageBubble(QFrame):
    """Burbuja de mensaje enviada por el usuario (alineada a la derecha)."""

    def __init__(self, text: str, attached_file: Optional[str] = None, file_count: int = 1, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.file_pill = None
        self._attached_file = attached_file
        self._file_count = file_count

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        header.addStretch()
        self.lbl_user = QLabel(tr("ai_assistant.bubble_you", "Tú"))
        self.lbl_user.setStyleSheet(f"color: {ACCENT}; font-size: 8pt; font-weight: 700; background: transparent; border: none;")
        self.icon_user = QLabel()
        self.icon_user.setPixmap(get_icon("fa5s.user", color=ACCENT).pixmap(14, 14))
        self.icon_user.setStyleSheet("background: transparent; border: none;")
        header.addWidget(self.lbl_user)
        header.addWidget(self.icon_user)
        layout.addLayout(header)

        self.msg_lbl = QLabel(text)
        self.msg_lbl.setWordWrap(True)
        self.msg_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.msg_lbl)

        if attached_file:
            self.file_pill = QFrame()
            pill_layout = QHBoxLayout(self.file_pill)
            pill_layout.setContentsMargins(8, 4, 8, 4)
            pill_layout.setSpacing(6)
            pill_icon = QLabel()
            pill_icon.setPixmap(get_icon("fa5s.layer-group" if file_count > 1 else "fa5s.file-alt", color=ACCENT).pixmap(14, 14))
            pill_icon.setStyleSheet("background: transparent; border: none;")
            self.pill_text = QLabel(self._format_pill_text())
            pill_layout.addWidget(pill_icon)
            pill_layout.addWidget(self.pill_text)
            pill_layout.addStretch()
            layout.addWidget(self.file_pill)

        self.update_theme(get_resolved_theme())

    def _format_pill_text(self) -> str:
        if not self._attached_file:
            return ""
        base = Path(self._attached_file).name
        if self._file_count > 1:
            more = tr("ai_assistant.more_files", "(+{count} más)").format(count=self._file_count - 1)
            return f"{base} {more}"
        return base

    def retranslate_ui(self, lang_code: str = None):
        self.lbl_user.setText(tr("ai_assistant.bubble_you", "Tú"))
        if self.file_pill and hasattr(self, "pill_text"):
            self.pill_text.setText(self._format_pill_text())

    def update_theme(self, mode: str):
        if mode == "light":
            self.setStyleSheet("""
                UserMessageBubble {
                    background-color: #DCFCE7;
                    border: 1px solid #86EFAC;
                    border-radius: 14px;
                }
            """)
            self.lbl_user.setStyleSheet("color: #15803D; font-size: 8pt; font-weight: 700; background: transparent; border: none;")
            self.icon_user.setPixmap(get_icon("fa5s.user", color="#15803D").pixmap(14, 14))
            self.msg_lbl.setStyleSheet("color: #064E3B; font-size: 9.5pt; background: transparent; border: none;")
            if self.file_pill:
                self.file_pill.setStyleSheet("""
                    background-color: #F0FDF4;
                    border: 1px solid #BBF7D0;
                    border-radius: 6px;
                """)
                self.pill_text.setStyleSheet("color: #166534; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
        else:
            self.setStyleSheet("""
                UserMessageBubble {
                    background-color: #143D2A;
                    border: 1px solid #22C55E;
                    border-radius: 14px;
                }
            """)
            self.lbl_user.setStyleSheet(f"color: {ACCENT}; font-size: 8pt; font-weight: 700; background: transparent; border: none;")
            self.icon_user.setPixmap(get_icon("fa5s.user", color=ACCENT).pixmap(14, 14))
            self.msg_lbl.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; background: transparent; border: none;")
            if self.file_pill:
                self.file_pill.setStyleSheet("""
                    background-color: #0F1F1A;
                    border: 1px solid #27272A;
                    border-radius: 6px;
                """)
                self.pill_text.setStyleSheet("color: #D1D5DB; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class AIMessageBubble(QFrame):
    """Burbuja de respuesta de la IA con soporte de tarjetas de reporte, progreso y botones."""

    def __init__(self, text: str, intent_badge: Optional[str] = None, parent=None, *, is_welcome: bool = False):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._is_welcome = is_welcome
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(14, 12, 14, 12)
        self.main_layout.setSpacing(8)

        # Header con icono de robot
        header = QHBoxLayout()
        header.setSpacing(8)
        self.icon_ai = QLabel()
        self.icon_ai.setPixmap(get_icon("fa5s.robot", color=ACCENT).pixmap(16, 16))
        self.icon_ai.setStyleSheet("background: transparent; border: none;")
        self.lbl_ai = QLabel(tr("ai_assistant.badge_offline", "Asistente IA • 100% Offline"))
        self.lbl_ai.setStyleSheet(f"color: {ACCENT}; font-size: 8.5pt; font-weight: 700; background: transparent; border: none;")
        header.addWidget(self.icon_ai)
        header.addWidget(self.lbl_ai)

        self.badge = None
        if intent_badge:
            self.badge = QLabel(f"  {intent_badge}  ")
            self.badge.setStyleSheet(f"""
                background-color: #122B24;
                border: 1px solid {ACCENT};
                border-radius: 8px;
                color: #FFFFFF;
                font-size: 7.5pt;
                font-weight: 600;
            """)
            header.addWidget(self.badge)

        header.addStretch()
        self.main_layout.addLayout(header)

        # Cuerpo del texto
        self.msg_lbl = QLabel(text)
        self.msg_lbl.setWordWrap(True)
        self.msg_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.main_layout.addWidget(self.msg_lbl)

        # Contenedor para tarjeta de reporte de auditoría (oculto por defecto)
        self.report_container = QWidget()
        self.report_container.setStyleSheet("background: transparent; border: none;")
        self.report_layout = QVBoxLayout(self.report_container)
        self.report_layout.setContentsMargins(0, 4, 0, 4)
        self.report_layout.setSpacing(8)
        self.report_container.hide()
        self.main_layout.addWidget(self.report_container)

        # Barra de progreso (opcional)
        self.prog_bar = QProgressBar()
        self.prog_bar.setRange(0, 100)
        self.prog_bar.setValue(0)
        self.prog_bar.setTextVisible(False)
        self.prog_bar.setFixedHeight(6)
        self.prog_bar.hide()
        self.main_layout.addWidget(self.prog_bar)

        # Contenedor para múltiples archivos generados (2 a 10 archivos)
        self.multi_files_container = QWidget()
        self.multi_files_container.setStyleSheet("background: transparent; border: none;")
        self.multi_files_layout = QVBoxLayout(self.multi_files_container)
        self.multi_files_layout.setContentsMargins(0, 4, 0, 4)
        self.multi_files_layout.setSpacing(6)
        self.multi_files_container.hide()
        self.main_layout.addWidget(self.multi_files_container)

        # Fila de acciones (oculta hasta que termine)
        self.actions_row = QHBoxLayout()
        self.actions_row.setSpacing(8)
        self.actions_widget = QWidget()
        self.actions_widget.setStyleSheet("background: transparent; border: none;")
        self.actions_widget.setLayout(self.actions_row)
        self.actions_widget.hide()
        self.main_layout.addWidget(self.actions_widget)

        self._current_output = None
        self._current_report = None

        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza textos traducibles de la burbuja (incluyendo la bienvenida inicial y acciones)."""
        self.lbl_ai.setText(tr("ai_assistant.badge_offline", "Asistente IA • 100% Offline"))
        if self._is_welcome:
            self.msg_lbl.setText(
                tr(
                    "ai_assistant.welcome_msg",
                    "¿En qué puedo ayudarte hoy?\n\n100% Privado y Offline • Analiza, redacta y consulta tus documentos.",
                )
            )
            if self.badge is not None:
                self.badge.setText(f"  {tr('ai_assistant.badge_ready', 'Listo')}  ")
        if self._current_output:
            self.attach_result_actions(self._current_output)
        if self._current_report:
            self.attach_inspector_report(self._current_report)

    def update_theme(self, mode: str):
        if mode == "light":
            self.setStyleSheet("""
                AIMessageBubble {
                    background-color: #FFFFFF;
                    border: 1px solid #CBD5E1;
                    border-radius: 14px;
                }
            """)
            self.lbl_ai.setStyleSheet("color: #15803D; font-size: 8.5pt; font-weight: 700; background: transparent; border: none;")
            self.icon_ai.setPixmap(get_icon("fa5s.robot", color="#16A34A").pixmap(16, 16))
            self.msg_lbl.setStyleSheet("color: #0F172A; font-size: 9.5pt; line-height: 1.4; background: transparent; border: none;")
            self.prog_bar.setStyleSheet(f"""
                QProgressBar {{
                    background-color: #E2E8F0;
                    border: none;
                    border-radius: 3px;
                }}
                QProgressBar::chunk {{
                    background-color: {ACCENT};
                    border-radius: 3px;
                }}
            """)
            if hasattr(self, "badge") and self.badge:
                self.badge.setStyleSheet("""
                    background-color: #DCFCE7;
                    border: 1px solid #16A34A;
                    border-radius: 8px;
                    color: #15803D;
                    font-size: 7.5pt;
                    font-weight: 600;
                """)
        else:
            self.setStyleSheet("""
                AIMessageBubble {
                    background-color: #16201D;
                    border: 1px solid #27272A;
                    border-radius: 14px;
                }
            """)
            self.lbl_ai.setStyleSheet(f"color: {ACCENT}; font-size: 8.5pt; font-weight: 700; background: transparent; border: none;")
            self.icon_ai.setPixmap(get_icon("fa5s.robot", color=ACCENT).pixmap(16, 16))
            self.msg_lbl.setStyleSheet("color: #F3F4F6; font-size: 9.5pt; line-height: 1.4; background: transparent; border: none;")
            self.prog_bar.setStyleSheet(f"""
                QProgressBar {{
                    background-color: #242A27;
                    border: none;
                    border-radius: 3px;
                }}
                QProgressBar::chunk {{
                    background-color: {ACCENT};
                    border-radius: 3px;
                }}
            """)
            if hasattr(self, "badge") and self.badge:
                self.badge.setStyleSheet(f"""
                    background-color: #122B24;
                    border: 1px solid {ACCENT};
                    border-radius: 8px;
                    color: #FFFFFF;
                    font-size: 7.5pt;
                    font-weight: 600;
                """)

        if hasattr(self, "_current_output") and self._current_output:
            self.attach_result_actions(self._current_output, theme_mode=mode)
        if hasattr(self, "_current_report") and self._current_report:
            self.attach_inspector_report(self._current_report, theme_mode=mode)

        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def show_progress(self, value: int):
        self.prog_bar.show()
        self.prog_bar.setValue(value)

    def set_status_text(self, text: str):
        self.msg_lbl.setText(text)

    def attach_inspector_report(self, report: dict, theme_mode: Optional[str] = None):
        """Construye y renderiza una tarjeta ejecutiva de reporte de integridad y copy-paste."""
        self.prog_bar.hide()
        self._current_report = report

        while self.report_layout.count() > 0:
            it = self.report_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        is_dark = (theme_mode if theme_mode is not None else get_resolved_theme()) == "dark"
        card_bg = "#111A16" if is_dark else "#F8FAFC"
        card_bdr = "#27272A" if is_dark else "#CBD5E1"
        card_title_col = "#FFFFFF" if is_dark else "#111827"
        badge_bg = "#162226" if is_dark else "#F1F5F9"
        sep_col = "#27272A" if is_dark else "#CBD5E1"
        summary_col = "#D1D5DB" if is_dark else "#4B5563"
        txt_meta_col = "#E5E7EB" if is_dark else "#111827"

        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {card_bg};
                border: 1px solid {card_bdr};
                border-radius: 10px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(10)

        # 1. Cabecera del reporte con Nivel de Riesgo
        header_row = QHBoxLayout()
        icon_shield = QLabel()
        icon_shield.setPixmap(get_icon("fa5s.shield-alt", color=ACCENT).pixmap(20, 20))
        icon_shield.setStyleSheet("background: transparent; border: none;")
        card_title = QLabel(tr("ai_chat_panel.card_integrity_title", "Informe de Integridad y Análisis de Copy-Paste"))
        card_title.setStyleSheet(f"color: {card_title_col}; font-size: 10pt; font-weight: 700; background: transparent; border: none;")
        header_row.addWidget(icon_shield)
        header_row.addWidget(card_title)
        header_row.addStretch()

        risk_lvl = report.get("risk_level", "Bajo")
        if risk_lvl == "Bajo":
            risk_color = "#22C55E"
            risk_icon = "fa5s.check-circle"
            risk_text = tr("ai_chat_panel.risk_low", "Riesgo Bajo • Documento Íntegro")
        elif risk_lvl == "Medio":
            risk_color = "#0EA5E9"
            risk_icon = "fa5s.exclamation-triangle"
            risk_text = tr("ai_chat_panel.risk_medium", "Riesgo Medio • Edición Mixta")
        else:
            risk_color = "#EF4444"
            risk_icon = "fa5s.exclamation-circle"
            risk_text = tr("ai_chat_panel.risk_high", "Riesgo Alto • Posible Copy-Paste")

        badge_risk = QFrame()
        badge_risk.setStyleSheet(f"""
            background-color: {badge_bg};
            border: 1.5px solid {risk_color};
            border-radius: 8px;
        """)
        br_layout = QHBoxLayout(badge_risk)
        br_layout.setContentsMargins(8, 3, 8, 3)
        br_layout.setSpacing(6)
        lbl_r_icon = QLabel()
        lbl_r_icon.setPixmap(get_icon(risk_icon, color=risk_color).pixmap(14, 14))
        lbl_r_icon.setStyleSheet("background: transparent; border: none;")
        lbl_r_txt = QLabel(risk_text)
        lbl_r_txt.setStyleSheet(f"color: {risk_color}; font-size: 8pt; font-weight: 700; background: transparent; border: none;")
        br_layout.addWidget(lbl_r_icon)
        br_layout.addWidget(lbl_r_txt)
        header_row.addWidget(badge_risk)
        card_layout.addLayout(header_row)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        card_layout.addWidget(sep)

        lbl_summary = QLabel(report.get("risk_desc", ""))
        lbl_summary.setWordWrap(True)
        lbl_summary.setStyleSheet(f"color: {summary_col}; font-size: 9pt; font-style: italic; background: transparent; border: none;")
        card_layout.addWidget(lbl_summary)

        meta = report.get("metadata", {})
        meta_grid = QGridLayout()
        meta_grid.setContentsMargins(0, 4, 0, 4)
        meta_grid.setSpacing(8)

        def _meta_row(row_idx, col_idx, icon_name, label_key, val):
            box = QHBoxLayout()
            box.setSpacing(6)
            ic = QLabel()
            ic.setPixmap(get_icon(icon_name, color=ACCENT).pixmap(14, 14))
            ic.setStyleSheet("background: transparent; border: none;")
            tx = QLabel(f"<b>{label_key}:</b> {val}")
            tx.setStyleSheet(f"color: {txt_meta_col}; font-size: 8.5pt; background: transparent; border: none;")
            box.addWidget(ic)
            box.addWidget(tx)
            box.addStretch()
            meta_grid.addLayout(box, row_idx, col_idx)

        _meta_row(0, 0, "fa5s.user", tr("ai_chat_panel.meta_author", "Autor"), meta.get("author", "N/A"))
        _meta_row(0, 1, "fa5s.laptop-code", tr("ai_chat_panel.meta_creator", "Creador"), meta.get("creator", "N/A"))
        _meta_row(1, 0, "fa5s.print", tr("ai_chat_panel.meta_producer", "Productor"), meta.get("producer", "N/A"))
        _meta_row(1, 1, "fa5s.calendar-alt", tr("ai_chat_panel.meta_modified", "Modificación"), meta.get("mod_date", "N/A"))
        card_layout.addLayout(meta_grid)

        fonts_info = report.get("fonts", {})
        total_f = fonts_info.get("total_fonts", 0)
        font_samples = ", ".join(fonts_info.get("font_list", [])[:4]) or tr("ai_chat_panel.fonts_none", "Ninguna detectada")
        row_fonts = QHBoxLayout()
        ic_font = QLabel()
        ic_font.setPixmap(get_icon("fa5s.font", color=ACCENT).pixmap(14, 14))
        ic_font.setStyleSheet("background: transparent; border: none;")
        lbl_fonts = QLabel(
            tr(
                "ai_chat_panel.fonts_detected",
                "<b>Tipografías detectadas:</b> {count} fuentes ({samples})",
            ).format(count=total_f, samples=font_samples)
        )
        lbl_fonts.setWordWrap(True)
        lbl_fonts.setStyleSheet(f"color: {txt_meta_col}; font-size: 8.5pt; background: transparent; border: none;")
        row_fonts.addWidget(ic_font)
        row_fonts.addWidget(lbl_fonts, 1)
        card_layout.addLayout(row_fonts)

        row_anom = QHBoxLayout()
        has_hidden = report.get("hidden_text_detected", False)
        dup_count = report.get("duplicate_count", 0)

        ic_eye = QLabel()
        ic_eye.setPixmap(get_icon("fa5s.eye-slash" if has_hidden else "fa5s.eye", color="#EF4444" if has_hidden else "#22C55E").pixmap(14, 14))
        ic_eye.setStyleSheet("background: transparent; border: none;")
        txt_hidden = (
            tr("ai_chat_panel.hidden_text_alert", "Alerta: micro-texto oculto detectado ({count})").format(
                count=len(report.get("hidden_text_samples", []))
            )
            if has_hidden
            else tr("ai_chat_panel.hidden_text_none", "Sin micro-texto oculto")
        )
        lbl_hidden = QLabel(f"<b>{tr('ai_chat_panel.hidden_text_label', 'Texto Oculto')}:</b> {txt_hidden}")
        lbl_hidden.setStyleSheet(f"color: {'#EF4444' if has_hidden else '#22C55E'}; font-size: 8.5pt; background: transparent; border: none;")

        ic_clone = QLabel()
        ic_clone.setPixmap(get_icon("fa5s.clone", color="#0EA5E9" if dup_count > 0 else "#22C55E").pixmap(14, 14))
        ic_clone.setStyleSheet("background: transparent; border: none;")
        txt_dup = (
            tr("ai_chat_panel.duplicates_found", "{count} párrafos idénticos repetidos").format(count=dup_count)
            if dup_count > 0
            else tr("ai_chat_panel.duplicates_none", "Sin duplicados anómalos")
        )
        lbl_dup = QLabel(f"<b>{tr('ai_chat_panel.duplicates_label', 'Duplicados')}:</b> {txt_dup}")
        lbl_dup.setStyleSheet(f"color: {'#0EA5E9' if dup_count > 0 else '#22C55E'}; font-size: 8.5pt; background: transparent; border: none;")

        row_anom.addWidget(ic_eye)
        row_anom.addWidget(lbl_hidden)
        row_anom.addSpacing(16)
        row_anom.addWidget(ic_clone)
        row_anom.addWidget(lbl_dup)
        row_anom.addStretch()
        card_layout.addLayout(row_anom)

        self.report_layout.addWidget(card)
        self.report_container.show()

    def attach_result_actions(self, output_path, theme_mode: Optional[str] = None):
        """Muestra las acciones del resultado: tarjeta de archivo único o lista multi-archivo (2 a 10)."""
        self.prog_bar.hide()
        self._current_output = output_path

        while self.actions_row.count() > 0:
            it = self.actions_row.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        while self.multi_files_layout.count() > 0:
            it = self.multi_files_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                while it.layout().count() > 0:
                    child = it.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

        is_dark = (theme_mode if theme_mode is not None else get_resolved_theme()) == "dark"

        if isinstance(output_path, (list, tuple)) and len(output_path) >= 2:
            self._render_multi_files_card(output_path, is_dark)
        else:
            single_path = output_path[0] if isinstance(output_path, (list, tuple)) else str(output_path)
            self._render_single_file_actions(single_path, is_dark)

    def _render_single_file_actions(self, output_path: str, is_dark: bool):
        self.multi_files_container.hide()
        self.actions_widget.show()

        is_folder = os.path.isdir(output_path)
        btn_open_bg = "#133A2E" if is_dark else "#DCFCE7"
        btn_open_txt = "#FFFFFF" if is_dark else "#15803D"
        btn_open_hov = "#1B4D3E" if is_dark else "#BBF7D0"
        btn_folder_bg = "#242628" if is_dark else "#F1F5F9"
        btn_folder_bdr = "#27272A" if is_dark else "#CBD5E1"
        btn_folder_txt = "#FFFFFF" if is_dark else "#111827"
        btn_folder_hov = "#33363A" if is_dark else "#E2E8F0"
        btn_cont_bg = "#242628" if is_dark else "#F1F5F9"
        btn_cont_bdr = "#27272A" if is_dark else "#CBD5E1"
        btn_cont_txt = "#FFFFFF" if is_dark else "#111827"
        btn_cont_hov = "#33363A" if is_dark else "#E2E8F0"

        btn_open = QPushButton(tr("buttons.open_folder", "Abrir Carpeta") if is_folder else tr("buttons.open_file", "Abrir Archivo"))
        open_icon_col = "#FFFFFF" if is_dark else "#15803D"
        btn_open.setIcon(get_icon("fa5s.folder-open" if is_folder else "fa5s.file-alt", color=open_icon_col))
        btn_open.setMinimumHeight(32)
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_open_bg};
                border: 1px solid {ACCENT};
                border-radius: 6px;
                color: {btn_open_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 5px 12px;
                min-height: 32px;
            }}
            QPushButton:hover {{
                background-color: {btn_open_hov};
            }}
        """)
        btn_open.clicked.connect(lambda: self._open_file_or_dir(output_path))
        self.actions_row.addWidget(btn_open)

        btn_folder = QPushButton(tr("buttons.show_in_explorer", "Mostrar en Explorador"))
        btn_folder.setIcon(get_icon("fa5s.search-location", color=ACCENT))
        btn_folder.setMinimumHeight(32)
        btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_folder.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_folder_bg};
                border: 1px solid {btn_folder_bdr};
                border-radius: 6px;
                color: {btn_folder_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 5px 12px;
                min-height: 32px;
            }}
            QPushButton:hover {{
                background-color: {btn_folder_hov};
                border-color: #22C55E;
            }}
        """)
        btn_folder.clicked.connect(lambda: self._open_folder(output_path))
        self.actions_row.addWidget(btn_folder)

        btn_cont = QPushButton(tr("buttons.continue_in", "Continuar en..."))
        btn_cont.setIcon(get_icon("fa5s.share-square", color=ACCENT))
        btn_cont.setMinimumHeight(32)
        btn_cont.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cont.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_cont_bg};
                border: 1px solid {btn_cont_bdr};
                border-radius: 6px;
                color: {btn_cont_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 5px 12px;
                min-height: 32px;
            }}
            QPushButton:hover {{
                background-color: {btn_cont_hov};
                border-color: #22C55E;
            }}
        """)
        menu = build_continue_menu(
            self,
            lambda tid, p=output_path: pipeline_manager.transfer_to_tool(tid, p),
            current_tool_id="ai_assistant",
        )
        btn_cont.setMenu(menu)
        self.actions_row.addWidget(btn_cont)

        self.actions_row.addStretch()

    def _render_multi_files_card(self, files: list, is_dark: bool):
        self.actions_widget.hide()
        self.multi_files_container.show()

        card_bg = "#121E19" if is_dark else "#F8FAFC"
        card_bdr = "#27272A" if is_dark else "#CBD5E1"
        fname_col = "#FFFFFF" if is_dark else "#0F172A"
        fsize_col = "#9CA3AF" if is_dark else "#64748B"
        btn_bg = "#202623" if is_dark else "#FFFFFF"
        btn_bdr = "#27272A" if is_dark else "#CBD5E1"
        btn_hov = "#2A3630" if is_dark else "#E2E8F0"

        btn_folder_bg = "#242628" if is_dark else "#F1F5F9"
        btn_folder_bdr = "#27272A" if is_dark else "#CBD5E1"
        btn_folder_txt = "#FFFFFF" if is_dark else "#111827"
        btn_folder_hov = "#33363A" if is_dark else "#E2E8F0"
        btn_cont_bg = "#242628" if is_dark else "#F1F5F9"
        btn_cont_bdr = "#27272A" if is_dark else "#CBD5E1"
        btn_cont_txt = "#FFFFFF" if is_dark else "#111827"
        btn_cont_hov = "#33363A" if is_dark else "#E2E8F0"

        file_list = [str(f) for f in files[:10]]

        # Lista vertical de tarjetas de archivo generadas
        for fp in file_list:
            item_frame = QFrame()
            item_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {card_bg};
                    border: 1px solid {card_bdr};
                    border-radius: 6px;
                }}
            """)
            item_layout = QHBoxLayout(item_frame)
            item_layout.setContentsMargins(10, 6, 10, 6)
            item_layout.setSpacing(8)

            ic_pdf = QLabel()
            ic_pdf.setPixmap(get_icon("fa5s.file-pdf", color=ACCENT).pixmap(18, 18))
            ic_pdf.setStyleSheet("background: transparent; border: none;")
            item_layout.addWidget(ic_pdf)

            info_box = QVBoxLayout()
            info_box.setSpacing(1)
            lbl_name = QLabel(Path(fp).name)
            lbl_name.setStyleSheet(f"color: {fname_col}; font-size: 9pt; font-weight: 600; background: transparent; border: none;")
            info_box.addWidget(lbl_name)

            size_str = ""
            if os.path.exists(fp):
                try:
                    sb = os.path.getsize(fp)
                    if sb >= 1024 * 1024:
                        size_str = f"{sb / (1024 * 1024):.2f} MB"
                    else:
                        size_str = f"{sb / 1024:.1f} KB"
                    try:
                        doc = fitz.open(fp)
                        cnt = doc.page_count
                        doc.close()
                        pg_txt = tr("ai_assistant.pages_count", "{count} págs").replace("{count}", str(cnt))
                        size_str = f"{pg_txt} • {size_str}"
                    except Exception:
                        pass
                except Exception:
                    pass

            lbl_size = QLabel(size_str)
            lbl_size.setStyleSheet(f"color: {fsize_col}; font-size: 8pt; background: transparent; border: none;")
            info_box.addWidget(lbl_size)
            item_layout.addLayout(info_box, 1)

            btn_open = QPushButton()
            btn_open.setFixedSize(32, 32)
            btn_open.setIcon(get_icon("fa5s.external-link-alt", color=ACCENT))
            btn_open.setIconSize(QSize(16, 16))
            btn_open.setToolTip(f"{tr('buttons.open_file', 'Abrir Archivo')}: {Path(fp).name}")
            btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_open.setStyleSheet(f"""
                QPushButton {{
                    background-color: {btn_bg};
                    border: 1px solid {btn_bdr};
                    border-radius: 6px;
                    padding: 0px;
                }}
                QPushButton:hover {{
                    background-color: {btn_hov};
                    border-color: #22C55E;
                }}
            """)
            btn_open.clicked.connect(lambda _, f=fp: self._open_file_or_dir(f))
            item_layout.addWidget(btn_open)

            btn_folder = QPushButton()
            btn_folder.setFixedSize(32, 32)
            btn_folder.setIcon(get_icon("fa5s.search-location", color=ACCENT))
            btn_folder.setIconSize(QSize(16, 16))
            btn_folder.setToolTip(tr("ai_chat_panel.tooltip_show_in_folder", "Mostrar en explorador"))
            btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_folder.setStyleSheet(f"""
                QPushButton {{
                    background-color: {btn_bg};
                    border: 1px solid {btn_bdr};
                    border-radius: 6px;
                    padding: 0px;
                }}
                QPushButton:hover {{
                    background-color: {btn_hov};
                    border-color: #22C55E;
                }}
            """)
            btn_folder.clicked.connect(lambda _, f=fp: self._open_folder(f))
            item_layout.addWidget(btn_folder)

            self.multi_files_layout.addWidget(item_frame)

        # Fila de resumen de acciones inferiores
        summary_row = QHBoxLayout()
        summary_row.setSpacing(8)

        btn_folder_all = QPushButton(tr("ai_assistant.btn_open_output_folder", "Mostrar Carpeta de Salidas"))
        btn_folder_all.setIcon(get_icon("fa5s.folder-open", color=ACCENT))
        btn_folder_all.setMinimumHeight(32)
        btn_folder_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_folder_all.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_folder_bg};
                border: 1px solid {btn_folder_bdr};
                border-radius: 6px;
                color: {btn_folder_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 5px 12px;
                min-height: 32px;
            }}
            QPushButton:hover {{
                background-color: {btn_folder_hov};
                border-color: #22C55E;
            }}
        """)
        out_dir = os.path.dirname(file_list[0]) if file_list else ""
        btn_folder_all.clicked.connect(lambda _, d=out_dir: self._open_folder(d))
        summary_row.addWidget(btn_folder_all)

        btn_cont = QPushButton(tr("buttons.continue_in", "Continuar en..."))
        btn_cont.setIcon(get_icon("fa5s.share-square", color=ACCENT))
        btn_cont.setMinimumHeight(32)
        btn_cont.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cont.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_cont_bg};
                border: 1px solid {btn_cont_bdr};
                border-radius: 6px;
                color: {btn_cont_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 5px 12px;
                min-height: 32px;
            }}
            QPushButton:hover {{
                background-color: {btn_cont_hov};
                border-color: #22C55E;
            }}
        """)
        menu = build_continue_menu(
            self,
            lambda tid, p=file_list[0]: pipeline_manager.transfer_to_tool(tid, p),
            current_tool_id="ai_assistant",
        )
        btn_cont.setMenu(menu)
        summary_row.addWidget(btn_cont)
        summary_row.addStretch()

        self.multi_files_layout.addLayout(summary_row)

    def _open_file_or_dir(self, path: str):
        if os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _open_folder(self, path: str):
        target = path if os.path.isdir(path) else os.path.dirname(path)
        if os.path.exists(target):
            if os.name == "nt":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(target))


# ──────────────────────────────────────────────────────────────────────────────
# PANEL PRINCIPAL DEL ASISTENTE IA MULTIFORMATO
# ──────────────────────────────────────────────────────────────────────────────


class _FlowLayout(QLayout):
    """Layout ligero con salto automático de línea (wrap) para chips de adjuntos."""

    def __init__(self, parent=None, margin: int = 0, h_spacing: int = 6, v_spacing: int = 6):
        super().__init__(parent)
        self._items = []
        self.h_spacing = h_spacing
        self.v_spacing = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item):
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        m = self.contentsMargins()
        effective = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0

        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            item_size = item.sizeHint()
            next_x = x + item_size.width() + self.h_spacing
            if next_x - self.h_spacing > effective.right() + 1 and line_height > 0:
                x = effective.x()
                y = y + line_height + self.v_spacing
                next_x = x + item_size.width() + self.h_spacing
                line_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item_size))

            x = next_x
            line_height = max(line_height, item_size.height())

        return y + line_height - rect.y() + m.bottom()


class AttachmentDockWidget(QFrame):
    """Dock compacto de archivos adjuntos situado inmediatamente encima de la entrada de texto (AI03)."""

    file_removed = Signal()
    single_file_removed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_files: list[str] = []
        self._chip_widgets: list[QFrame] = []
        self._theme_mode: str = get_resolved_theme()
        self._setup_ui()
        self.setVisible(False)

    @staticmethod
    def _norm_path(fp: str) -> str:
        return os.path.normcase(os.path.abspath(fp))

    @staticmethod
    def _icon_name_for_ext(ext: str) -> str:
        ext_l = ext.lower()
        if ext_l == ".pdf":
            return "fa5s.file-pdf"
        if ext_l in (".md", ".markdown"):
            return "fa5s.file-code"
        if ext_l in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            return "fa5s.file-image"
        if ext_l in (".docx", ".doc"):
            return "fa5s.file-word"
        if ext_l in (".xlsx", ".xls"):
            return "fa5s.file-excel"
        if ext_l in (".pptx", ".ppt"):
            return "fa5s.file-powerpoint"
        return "fa5s.file-alt"

    @staticmethod
    def _truncate_filename(name: str, max_len: int = 24) -> str:
        if len(name) <= max_len:
            return name
        p = Path(name)
        ext = p.suffix
        stem = p.stem
        avail = max(6, max_len - len(ext) - 1)
        return f"{stem[:avail]}…{ext}"

    @staticmethod
    def _get_pdf_page_count(fp: str) -> Optional[int]:
        try:
            doc = fitz.open(fp)
            cnt = doc.page_count
            doc.close()
            return cnt
        except Exception:
            return None

    def _setup_ui(self):
        self.setObjectName("AttachmentDockWidget")
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(10, 6, 10, 6)
        outer_layout.setSpacing(5)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)

        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(get_icon("fa5s.file-pdf", color=ACCENT).pixmap(16, 16))
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        header_layout.addWidget(self.icon_lbl)

        self.name_lbl = QLabel(tr("ai_chat_panel.no_file", "Sin archivo"))
        self.name_lbl.setStyleSheet("font-size: 8.5pt; font-weight: 600; background: transparent; border: none;")
        header_layout.addWidget(self.name_lbl)

        self.page_badge = QLabel("")
        self.page_badge.setStyleSheet(f"""
            background-color: #122B24;
            border: 1px solid {ACCENT};
            border-radius: 4px;
            color: #FFFFFF;
            font-size: 7.5pt;
            font-weight: 600;
            padding: 1px 6px;
        """)
        self.page_badge.hide()
        header_layout.addWidget(self.page_badge)

        header_layout.addStretch()

        self.btn_remove = QToolButton()
        self.btn_remove.setIcon(get_icon("fa5s.times", color="#EF4444"))
        self.btn_remove.setIconSize(QSize(14, 14))
        self.btn_remove.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_remove.setToolTip(tr("ai_assistant.tooltip_remove_file", "Quitar archivo adjunto"))
        self.btn_remove.setStyleSheet("background: transparent; border: none;")
        self.btn_remove.clicked.connect(self._on_remove_clicked)
        header_layout.addWidget(self.btn_remove)

        outer_layout.addLayout(header_layout)

        # Contenedor de chips individuales estilo Gmail con FlowLayout (hasta 2 filas + scroll vertical)
        self._chips_scroll = QScrollArea(self)
        self._chips_scroll.setObjectName("AttachmentChipsScroll")
        self._chips_scroll.setWidgetResizable(True)
        self._chips_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._chips_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._chips_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._chips_scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._chips_scroll.setFixedHeight(36)

        self._chips_container = QWidget()
        self._chips_container.setObjectName("AttachmentChipsContainer")
        self._chips_layout = _FlowLayout(self._chips_container, margin=2, h_spacing=6, v_spacing=6)

        self._chips_scroll.setWidget(self._chips_container)
        self._chips_scroll.hide()
        outer_layout.addWidget(self._chips_scroll)

        self.update_theme(get_resolved_theme())

    def _update_chips_scroll_height(self):
        if not self._chip_widgets:
            self._chips_scroll.setFixedHeight(0)
            return

        vp_width = self._chips_scroll.viewport().width()
        if vp_width <= 20:
            vp_width = max(240, self.width() - 24)

        content_height = self._chips_layout.heightForWidth(vp_width)
        row_h = max((c.sizeHint().height() for c in self._chip_widgets), default=28)
        m = self._chips_layout.contentsMargins()
        v_pad = m.top() + m.bottom() + 2
        min_one_row = row_h + v_pad
        max_two_rows = (row_h * 2) + self._chips_layout.v_spacing + v_pad
        target_h = max(min_one_row, min(content_height + 2, max_two_rows))
        self._chips_scroll.setFixedHeight(target_h)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._chip_widgets:
            self._update_chips_scroll_height()

    def showEvent(self, event):
        super().showEvent(event)
        if self._chip_widgets:
            self._update_chips_scroll_height()
            QTimer.singleShot(0, self._update_chips_scroll_height)

    def _clear_chips(self):
        self._chip_widgets.clear()
        while self._chips_layout.count() > 0:
            item = self._chips_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    def _rebuild_chips(self, page_counts: dict[str, Optional[int]]):
        self._clear_chips()

        for fp in self._current_files:
            p = Path(fp)
            ext = p.suffix.lower()
            chip = QFrame(self._chips_container)
            chip.setObjectName("AttachmentChip")
            chip.filepath = fp
            chip.setToolTip(fp)
            chip.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

            chip_layout = QHBoxLayout(chip)
            chip_layout.setContentsMargins(8, 2, 5, 2)
            chip_layout.setSpacing(5)

            lbl_icon = QLabel(chip)
            lbl_icon.setPixmap(get_icon(self._icon_name_for_ext(ext), color=ACCENT).pixmap(12, 12))
            lbl_icon.setStyleSheet("background: transparent; border: none;")
            chip_layout.addWidget(lbl_icon)

            lbl_name = QLabel(self._truncate_filename(p.name), chip)
            lbl_name.setToolTip(fp)
            chip_layout.addWidget(lbl_name)
            chip.lbl_name = lbl_name

            badge_text = ""
            if ext == ".pdf":
                cnt = page_counts.get(fp)
                if cnt is not None:
                    badge_text = tr("ai_assistant.pages_count", "{count} págs").replace("{count}", str(cnt))
            elif ext:
                badge_text = ext.upper().lstrip(".")

            lbl_badge = QLabel(badge_text, chip)
            if not badge_text:
                lbl_badge.hide()
            chip_layout.addWidget(lbl_badge)
            chip.lbl_badge = lbl_badge

            btn_close = QToolButton(chip)
            btn_close.setObjectName("AttachmentChipClose")
            btn_close.setIconSize(QSize(10, 10))
            btn_close.setFixedSize(18, 18)
            btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
            remove_prefix = tr("ai_assistant.tooltip_remove_file", "Quitar archivo adjunto")
            btn_close.setToolTip(f"{remove_prefix}: {p.name}")
            btn_close.clicked.connect(lambda _checked=False, path=fp: self._on_chip_close_clicked(path))
            chip_layout.addWidget(btn_close)
            chip.btn_close = btn_close

            self._chips_layout.addWidget(chip)
            self._chip_widgets.append(chip)

        self._apply_chips_theme(self._theme_mode)
        self._chips_scroll.setVisible(bool(self._chip_widgets))
        self._update_chips_scroll_height()
        QTimer.singleShot(0, self._update_chips_scroll_height)

    def _on_chip_close_clicked(self, filepath: str):
        target_norm = self._norm_path(filepath)
        remaining = [f for f in self._current_files if self._norm_path(f) != target_norm]
        if remaining:
            self.set_file(remaining)
        else:
            self.clear_file()
        self.single_file_removed.emit(filepath)

    def get_chip_widgets(self) -> list[QFrame]:
        return list(self._chip_widgets)

    def get_chip_close_button(self, filepath: str) -> Optional[QToolButton]:
        target_norm = self._norm_path(filepath)
        for chip in self._chip_widgets:
            if self._norm_path(getattr(chip, "filepath", "")) == target_norm:
                return getattr(chip, "btn_close", None)
        return None

    def _on_remove_clicked(self):
        self.clear_file()
        self.file_removed.emit()

    def set_file(self, file_path_or_list):
        if not file_path_or_list:
            self.clear_file()
            return

        if isinstance(file_path_or_list, (list, tuple)):
            self._current_files = list(file_path_or_list)
        else:
            self._current_files = [str(file_path_or_list)]

        if not self._current_files:
            self.clear_file()
            return

        page_counts: dict[str, Optional[int]] = {}
        for fp in self._current_files:
            if Path(fp).suffix.lower() == ".pdf":
                page_counts[fp] = self._get_pdf_page_count(fp)

        count = len(self._current_files)
        self.icon_lbl.setPixmap(get_icon("fa5s.paperclip", color=ACCENT).pixmap(15, 15))
        self.name_lbl.setText(
            tr("ai_assistant.attachments_header", "Archivos adjuntos ({count})").format(count=count)
        )
        self.page_badge.setText("")
        self.page_badge.hide()

        if count == 1:
            self.btn_remove.setToolTip(tr("ai_assistant.tooltip_remove_file", "Quitar archivo adjunto"))
        else:
            self.btn_remove.setToolTip(tr("ai_assistant.tooltip_remove_all", "Quitar todos los archivos adjuntos"))

        self.btn_remove.show()
        self._rebuild_chips(page_counts)
        self.setVisible(True)

    def clear_file(self):
        self._current_files = []
        self._clear_chips()
        self._chips_scroll.hide()
        self.name_lbl.setText("")
        self.page_badge.hide()
        self.setVisible(False)

    def is_attached(self) -> bool:
        return bool(self._current_files)

    def retranslate_ui(self, lang_code: str = None):
        if self._current_files:
            self.set_file(list(self._current_files))
        else:
            self.btn_remove.setToolTip(tr("ai_assistant.tooltip_remove_file", "Quitar archivo adjunto"))
            if self.name_lbl.text():
                self.name_lbl.setText(tr("ai_chat_panel.no_file", "Sin archivo"))

    def _apply_chips_theme(self, mode: str):
        if mode == "light":
            scroll_bg = "transparent"
            sb_handle = "#86EFAC"
            chip_style = f"""
                #AttachmentChip {{
                    background-color: #FFFFFF;
                    border: 1px solid #86EFAC;
                    border-radius: 11px;
                }}
                #AttachmentChip:hover {{
                    border-color: {ACCENT};
                }}
            """
            name_style = "color: #14532D; font-size: 8pt; font-weight: 600; background: transparent; border: none;"
            badge_style = "background-color: #DCFCE7; color: #166534; border: none; border-radius: 4px; font-size: 7pt; font-weight: 600; padding: 0px 4px;"
            close_style = """
                QToolButton#AttachmentChipClose {
                    background: transparent;
                    border: none;
                    border-radius: 9px;
                }
                QToolButton#AttachmentChipClose:hover {
                    background-color: #FEE2E2;
                }
            """
            close_icon_color = "#DC2626"
        else:
            scroll_bg = "transparent"
            sb_handle = "#166534"
            chip_style = f"""
                #AttachmentChip {{
                    background-color: #1A3329;
                    border: 1px solid {ACCENT};
                    border-radius: 11px;
                }}
                #AttachmentChip:hover {{
                    background-color: #204034;
                }}
            """
            name_style = "color: #F4F4F5; font-size: 8pt; font-weight: 600; background: transparent; border: none;"
            badge_style = "background-color: #122B24; color: #86EFAC; border: none; border-radius: 4px; font-size: 7pt; font-weight: 600; padding: 0px 4px;"
            close_style = """
                QToolButton#AttachmentChipClose {
                    background: transparent;
                    border: none;
                    border-radius: 9px;
                }
                QToolButton#AttachmentChipClose:hover {
                    background-color: #451A1A;
                }
            """
            close_icon_color = "#F87171"

        self._chips_scroll.setStyleSheet(f"""
            QScrollArea#AttachmentChipsScroll {{
                background: {scroll_bg};
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {sb_handle};
                border-radius: 3px;
                min-height: 18px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)
        self._chips_container.setStyleSheet("background: transparent; border: none;")

        for chip in self._chip_widgets:
            chip.setStyleSheet(chip_style)
            if hasattr(chip, "lbl_name"):
                chip.lbl_name.setStyleSheet(name_style)
            if hasattr(chip, "lbl_badge"):
                chip.lbl_badge.setStyleSheet(badge_style)
            if hasattr(chip, "btn_close"):
                chip.btn_close.setStyleSheet(close_style)
                chip.btn_close.setIcon(get_icon("fa5s.times", color=close_icon_color))

    def update_theme(self, mode: str):
        self._theme_mode = mode
        if mode == "light":
            self.setStyleSheet("""
                #AttachmentDockWidget {
                    background-color: #F0FDF4;
                    border: 1px solid #86EFAC;
                    border-radius: 6px;
                }
            """)
            self.name_lbl.setStyleSheet("color: #166534; font-size: 8.5pt; font-weight: 600; background: transparent; border: none;")
            self.page_badge.setStyleSheet(f"""
                background-color: #DCFCE7;
                border: 1px solid {ACCENT};
                border-radius: 4px;
                color: #15803D;
                font-size: 7.5pt;
                font-weight: 600;
                padding: 1px 6px;
            """)
        else:
            self.setStyleSheet("""
                #AttachmentDockWidget {
                    background-color: #13251E;
                    border: 1px solid #166534;
                    border-radius: 6px;
                }
            """)
            self.name_lbl.setStyleSheet("color: #E4E4E7; font-size: 8.5pt; font-weight: 600; background: transparent; border: none;")
            self.page_badge.setStyleSheet(f"""
                background-color: #122B24;
                border: 1px solid {ACCENT};
                border-radius: 4px;
                color: #86EFAC;
                font-size: 7.5pt;
                font-weight: 600;
                padding: 1px 6px;
            """)
        self._apply_chips_theme(mode)


class AIChatPanel(BasePanel):
    """Panel de Asistente IA 100% Offline con soporte multiformato y nombramiento inteligente."""

    def __init__(self, parent=None, repository: Optional[ChatRepository] = None):
        super().__init__(parent)
        self.chat_repo = repository or ChatRepository()
        self._current_conversation_id: Optional[str] = None
        self._onboarding_checked: bool = False
        self._current_file: Optional[str] = None
        self._current_files: list[str] = []
        self._nlu = LocalNLUEngine()
        self._worker: Optional[PDFWorker] = None
        self._active_ai_bubble: Optional[AIMessageBubble] = None
        self._chip_buttons: list[QPushButton] = []
        self._session_counter: int = 1
        self.last_generated_artifact: Optional[str] = None
        self.active_session_context: dict = {
            "session_id": self._session_counter,
            "attached_files": [],
            "history_steps": [],
            "last_output_pdf": None,
            "last_output_file": None,
        }
        self._waiting_parameter: Optional[str] = None
        self._pending_clarification: Optional[NLUResult] = None
        self._threads_visible: bool = True
        self._last_threads_width: int = 240

        self.setAcceptDrops(True)
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        self.update_theme(get_resolved_theme())

    def _iter_chat_bubbles(self):
        """Itera sobre todas las burbujas activas del área conversacional (bienvenida y mensajes)."""
        if not hasattr(self, "chat_layout"):
            return
        for i in range(self.chat_layout.count()):
            item = self.chat_layout.itemAt(i)
            if not item:
                continue
            w = item.widget()
            if w is not None and isinstance(w, (AIMessageBubble, UserMessageBubble)):
                yield w
                continue
            row_layout = item.layout()
            if row_layout is not None:
                for j in range(row_layout.count()):
                    child = row_layout.itemAt(j)
                    if child:
                        cw = child.widget()
                        if cw is not None and isinstance(cw, (AIMessageBubble, UserMessageBubble)):
                            yield cw

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del asistente IA al cambiar de idioma."""
        self.lbl_title.setText(tr("panels.ai_assistant.title", "Asistente IA Offline"))
        self.lbl_subtitle.setText(tr("panels.ai_assistant.subtitle", "Inteligencia documental 100% offline y privada — Cero dependencias en la nube (Onyx)"))
        if hasattr(self, "btn_help"):
            self.btn_help.setText("")
            help_tip = tr("ai_assistant.tooltip_help", "¿Qué puedo hacer? — Ver capacidades del Asistente IA")
            self.btn_help.setToolTip(help_tip)
            self.btn_help.setAccessibleName(help_tip)
        if hasattr(self, "btn_clear_chat"):
            self.btn_clear_chat.setText("")
            clear_tip = tr("ai_assistant.tooltip_clear", "Limpiar conversación en pantalla")
            self.btn_clear_chat.setToolTip(clear_tip)
            self.btn_clear_chat.setAccessibleName(clear_tip)
        if hasattr(self, "btn_toggle_threads"):
            self.btn_toggle_threads.setText("")
            self._sync_toggle_threads_visual(get_resolved_theme())
        if hasattr(self, "btn_attach"):
            self.btn_attach.setToolTip(tr("ai_assistant.tooltip_attach", "Adjuntar archivos (.PDF, .MD, .PNG, .JPG, .PPTX, .DOCX, .XLSX)"))
        if hasattr(self, "txt_input"):
            self.txt_input.setPlaceholderText(tr("ai_assistant.input_placeholder", "Escribe una instrucción (ej: 'resume este archivo', 'auditar metadatos')..."))
        if hasattr(self, "btn_send"):
            self.btn_send.setText(tr("ai_assistant.btn_send", "Enviar"))
        if hasattr(self, "lbl_chips"):
            self.lbl_chips.setText(tr("panels.ai_assistant.quick_suggestions", "Sugerencias rápidas:"))
        for btn in getattr(self, "_chip_buttons", []):
            if hasattr(btn, "_i18n_key"):
                btn.setText(tr(btn._i18n_key, getattr(btn, "_default_prompt", "")))
        for bubble in self._iter_chat_bubbles():
            if hasattr(bubble, "retranslate_ui"):
                bubble.retranslate_ui(lang_code)
        if hasattr(self, "threads_widget") and hasattr(self.threads_widget, "retranslate_ui"):
            self.threads_widget.retranslate_ui(lang_code)
        if hasattr(self, "attachment_dock") and hasattr(self.attachment_dock, "retranslate_ui"):
            self.attachment_dock.retranslate_ui(lang_code)
        if hasattr(self, "output_name_bar"):
            self.output_name_bar.lbl_label.setText(tr("ai_assistant.output_file_label", "Archivo de salida:"))
            default_stem_names = {
                "documento_procesado", "processed_document", "document_traite",
                "documento_processado", "обработанный_документ", "已处理文档"
            }
            cur_name = self.output_name_bar.name_input.text().strip()
            cur_stem = Path(cur_name).stem if "." in cur_name else cur_name
            if not cur_stem or cur_stem.lower() in default_stem_names:
                new_stem = tr("ai_assistant.default_output_name", "Documento_Procesado")
                ext = self.output_name_bar._default_ext or ".pdf"
                self.output_name_bar.set_suggested_name(f"{new_stem}{ext}", ext=ext, force=True)

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, "_onboarding_checked", False):
            self._onboarding_checked = True
            if "pytest" not in sys.modules and should_show_ai_onboarding():
                QTimer.singleShot(150, self._open_help_dialog)

    def _open_help_dialog(self):
        """Abre el diálogo modal de bienvenida y capacidades (AI04)."""
        dlg = AIHelpDialog(self.window() if self.window() else self)
        dlg.exec()

    def _sync_toggle_threads_visual(self, mode: str):
        """Actualiza icono, estilo Onyx compacto solo-icono y tooltip accesible del toggle de Chats."""
        if not hasattr(self, "btn_toggle_threads"):
            return
        is_light = mode == "light"
        expanded = self._threads_visible
        tip = (
            tr("ai_assistant.tooltip_collapse_threads", "Ocultar chats")
            if expanded
            else tr("ai_assistant.tooltip_expand_threads", "Mostrar chats")
        )
        self.btn_toggle_threads.setText("")
        self.btn_toggle_threads.setToolTip(tip)
        self.btn_toggle_threads.setAccessibleName(tip)

        icon_name = "fa5s.columns" if expanded else "fa5s.chevron-right"
        if is_light:
            icon_col = "#16A34A" if expanded else "#475569"
            self.btn_toggle_threads.setIcon(get_icon(icon_name, color=icon_col))
            self.btn_toggle_threads.setStyleSheet("""
                QPushButton {
                    background-color: #F1F5F9;
                    border: 1px solid #CBD5E1;
                    border-radius: 6px;
                    padding: 0px;
                }
                QPushButton:checked {
                    background-color: #DCFCE7;
                    border-color: #16A34A;
                }
                QPushButton:hover {
                    border-color: #22C55E;
                    background-color: #E2E8F0;
                }
                QPushButton:checked:hover {
                    background-color: #BBF7D0;
                }
            """)
        else:
            icon_col = ACCENT if expanded else "#94A3B8"
            self.btn_toggle_threads.setIcon(get_icon(icon_name, color=icon_col))
            self.btn_toggle_threads.setStyleSheet("""
                QPushButton {
                    background-color: #202023;
                    border: 1px solid #27272A;
                    border-radius: 6px;
                    padding: 0px;
                }
                QPushButton:checked {
                    background-color: #143D2A;
                    border-color: #22C55E;
                }
                QPushButton:hover {
                    border-color: #22C55E;
                    background-color: #27272A;
                }
                QPushButton:checked:hover {
                    background-color: #194D35;
                }
            """)

    def set_threads_panel_visible(self, visible: bool):
        """Muestra u oculta el panel lateral de Chats restaurando/liberando el ancho conversacional."""
        visible = bool(visible)
        if not visible and self._threads_visible:
            cur_w = self.threads_widget.width()
            if cur_w >= self.threads_widget.minimumWidth():
                self._last_threads_width = cur_w

        self._threads_visible = visible
        self.threads_widget.setVisible(visible)

        if hasattr(self, "main_splitter"):
            total_w = max(self.main_splitter.width(), self.width(), 640)
            if visible:
                restored = max(
                    self.threads_widget.minimumWidth(),
                    min(self._last_threads_width or 240, self.threads_widget.maximumWidth()),
                )
                self.main_splitter.setSizes([restored, max(320, total_w - restored)])
            else:
                self.main_splitter.setSizes([0, total_w])

        if hasattr(self, "btn_toggle_threads"):
            self.btn_toggle_threads.blockSignals(True)
            self.btn_toggle_threads.setChecked(visible)
            self.btn_toggle_threads.blockSignals(False)
            self._sync_toggle_threads_visual(get_resolved_theme())

    def _toggle_threads_panel(self):
        """Alterna la visibilidad del panel lateral de historial de conversaciones."""
        self.set_threads_panel_visible(not self._threads_visible)

    def _show_clean_welcome(self):
        """Muestra el saludo limpio inicial erradicando el muro de texto (AI04)."""
        row = QHBoxLayout()
        bubble = AIMessageBubble(
            tr("ai_assistant.welcome_msg", "¿En qué puedo ayudarte hoy?\n\n100% Privado y Offline • Analiza, redacta y consulta tus documentos."),
            intent_badge=tr("ai_assistant.badge_ready", "Listo"),
            is_welcome=True,
        )
        bubble.setMaximumWidth(860)
        row.addWidget(bubble)
        row.addStretch()
        self.chat_layout.addLayout(row)
        self._scroll_to_bottom()

    def _on_conversation_selected(self, conv_id: str):
        """Carga y despliega los mensajes del hilo seleccionado desde ChatRepository (AI02)."""
        self._current_conversation_id = conv_id
        while self.chat_layout.count() > 0:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count() > 0:
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

        messages = self.chat_repo.get_messages(conv_id)
        if not messages:
            self._show_clean_welcome()
            return

        for msg in messages:
            role = msg.get("role")
            content_text = msg.get("content", "")
            meta = msg.get("metadata") or {}
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except Exception:
                    meta = {}
            if role == "user":
                attached = meta.get("attached_file")
                fcount = meta.get("file_count", 1)
                row = QHBoxLayout()
                row.addStretch()
                bubble = UserMessageBubble(content_text, attached_file=attached, file_count=fcount)
                bubble.setMaximumWidth(680)
                row.addWidget(bubble)
                self.chat_layout.addLayout(row)
            else:
                badge = meta.get("intent_badge")
                row = QHBoxLayout()
                bubble = AIMessageBubble(content_text, intent_badge=badge)
                bubble.setMaximumWidth(700)
                row.addWidget(bubble)
                row.addStretch()
                self.chat_layout.addLayout(row)
        self._scroll_to_bottom()


    def update_theme(self, mode: str):
        """Actualiza los estilos del panel de asistente IA ante cambios de tema."""
        if mode == "light":
            self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #64748B; background: transparent; border: none;")
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #E2E8F0; max-height: 1px; border: none;")
            icon_btn_qss = """
                QPushButton {
                    background-color: #F1F5F9;
                    border: 1px solid #CBD5E1;
                    border-radius: 6px;
                    padding: 0px;
                }
                QPushButton:hover {
                    border-color: #22C55E;
                    background-color: #E2E8F0;
                }
            """
            if hasattr(self, "btn_clear_chat"):
                self.btn_clear_chat.setStyleSheet(icon_btn_qss)
                self.btn_clear_chat.setIcon(get_icon("fa5s.broom", color="#334155"))
            if hasattr(self, "btn_new_chat"):
                self.btn_new_chat.setStyleSheet(icon_btn_qss)
                self.btn_new_chat.setIcon(get_icon("fa5s.plus-circle", color=ACCENT))
            if hasattr(self, "btn_attach"):
                self.btn_attach.setStyleSheet("""
                    QPushButton {
                        background-color: #F1F5F9;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                    }
                    QPushButton:hover {
                        border-color: #22C55E;
                        background-color: #E2E8F0;
                    }
                """)
                self.btn_attach.setIcon(get_icon("fa5s.paperclip", color="#334155"))
            if hasattr(self, "file_banner"):
                self.file_banner.setStyleSheet("""
                    QFrame {
                        background-color: #F8FAFC;
                        border: 1px solid #CBD5E1;
                        border-radius: 8px;
                    }
                """)
            if hasattr(self, "lbl_file_name"):
                self.lbl_file_name.setStyleSheet("color: #0F172A; font-size: 9pt; font-weight: 600; background: transparent; border: none;")
            if hasattr(self, "lbl_file_details"):
                self.lbl_file_details.setStyleSheet("color: #64748B; font-size: 8.5pt; background: transparent; border: none;")
            if hasattr(self, "txt_input"):
                self.txt_input.setStyleSheet(f"""
                    QLineEdit {{
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        color: #0F172A;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        padding: 6px 14px;
                        min-height: 38px;
                    }}
                    QLineEdit:focus {{
                        border: 1.5px solid {ACCENT};
                    }}
                """)
            if hasattr(self, "btn_send"):
                self.btn_send.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {ACCENT};
                        border: none;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 600;
                        padding: 6px 18px;
                        min-height: 38px;
                    }}
                    QPushButton:hover {{
                        background-color: #059669;
                    }}
                    QPushButton:disabled {{
                        background-color: #E2E8F0;
                        color: #94A3B8;
                    }}
                """)
            if hasattr(self, "lbl_chips"):
                self.lbl_chips.setStyleSheet("color: #64748B; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
            for btn in getattr(self, "_chip_buttons", []):
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 8px;
                        color: #374151;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 8.5pt;
                        font-weight: 500;
                        padding: 5px 12px;
                        min-height: 28px;
                    }}
                    QPushButton:hover {{
                        background-color: #F8FAFC;
                        border-color: {ACCENT};
                        color: #111827;
                    }}
                """)
        else:
            self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;")
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
            dark_icon_qss = """
                QPushButton {
                    background-color: #202023;
                    border: 1px solid #27272A;
                    border-radius: 6px;
                    padding: 0px;
                }
                QPushButton:hover {
                    border-color: #22C55E;
                    background-color: #27272A;
                }
            """
            if hasattr(self, "btn_clear_chat"):
                self.btn_clear_chat.setStyleSheet(dark_icon_qss)
                self.btn_clear_chat.setIcon(get_icon("fa5s.broom", color="#ABABAB"))
            if hasattr(self, "btn_new_chat"):
                self.btn_new_chat.setStyleSheet(dark_icon_qss)
                self.btn_new_chat.setIcon(get_icon("fa5s.plus-circle", color=ACCENT))
            if hasattr(self, "btn_attach"):
                self.btn_attach.setStyleSheet("""
                    QPushButton {
                        background-color: #202023;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                    }
                    QPushButton:hover {
                        border-color: #22C55E;
                        background-color: #27272A;
                    }
                """)
                self.btn_attach.setIcon(get_icon("fa5s.paperclip", color="#ABABAB"))
            if hasattr(self, "file_banner"):
                self.file_banner.setStyleSheet("""
                    QFrame {
                        background-color: #16221E;
                        border: 1px solid #27272A;
                        border-radius: 8px;
                    }
                """)
            if hasattr(self, "lbl_file_name"):
                self.lbl_file_name.setStyleSheet("color: #FFFFFF; font-size: 9pt; font-weight: 600; background: transparent; border: none;")
            if hasattr(self, "lbl_file_details"):
                self.lbl_file_details.setStyleSheet("color: #9CA3AF; font-size: 8.5pt; background: transparent; border: none;")
            if hasattr(self, "txt_input"):
                self.txt_input.setStyleSheet(f"""
                    QLineEdit {{
                        background-color: #242628;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        padding: 6px 14px;
                        min-height: 38px;
                    }}
                    QLineEdit:focus {{
                        border: 1.5px solid {ACCENT};
                    }}
                """)
            if hasattr(self, "btn_send"):
                self.btn_send.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {ACCENT};
                        border: none;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 600;
                        padding: 6px 18px;
                        min-height: 38px;
                    }}
                    QPushButton:hover {{
                        background-color: #059669;
                    }}
                    QPushButton:disabled {{
                        background-color: #2A2A2C;
                        color: #555558;
                    }}
                """)
            if hasattr(self, "lbl_chips"):
                self.lbl_chips.setStyleSheet("color: #9CA3AF; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
            for btn in getattr(self, "_chip_buttons", []):
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: #1A221E;
                        border: 1px solid #27272A;
                        border-radius: 8px;
                        color: #E4E4E7;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 8.5pt;
                        font-weight: 500;
                        padding: 5px 12px;
                        min-height: 28px;
                    }}
                    QPushButton:hover {{
                        background-color: #203328;
                        border-color: {ACCENT};
                        color: #FFFFFF;
                    }}
                """)
        if hasattr(self, "threads_widget"):
            self.threads_widget.update_theme(mode)
        if hasattr(self, "attachment_dock"):
            self.attachment_dock.update_theme(mode)
        if hasattr(self, "btn_help"):
            if mode == "light":
                self.btn_help.setStyleSheet("""
                    QPushButton {
                        background-color: #F1F5F9;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        padding: 0px;
                    }
                    QPushButton:hover {
                        border-color: #22C55E;
                        background-color: #E2E8F0;
                    }
                """)
                self.btn_help.setIcon(get_icon("fa5s.question-circle", color="#16A34A"))
            else:
                self.btn_help.setStyleSheet("""
                    QPushButton {
                        background-color: #202023;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                        padding: 0px;
                    }
                    QPushButton:hover {
                        border-color: #22C55E;
                        background-color: #27272A;
                    }
                """)
                self.btn_help.setIcon(get_icon("fa5s.question-circle", color=ACCENT))
        if hasattr(self, "main_splitter"):
            handle_col = "#E2E8F0" if mode == "light" else "#27272A"
            self.main_splitter.setStyleSheet(
                f"QSplitter::handle {{ background-color: {handle_col}; width: 1px; }}"
            )
        if hasattr(self, "lbl_title"):
            title_col = "#16A34A" if mode == "light" else ACCENT
            self.lbl_title.setStyleSheet(
                f"font-size: 16pt; font-weight: 700; color: {title_col}; background: transparent; border: none;"
            )
        if hasattr(self, "chat_container"):
            self.chat_container.setStyleSheet("background: transparent; border: none;")
        if hasattr(self, "btn_toggle_threads"):
            self._sync_toggle_threads_visual(mode)
        for bubble in self._iter_chat_bubbles():
            if hasattr(bubble, "update_theme"):
                bubble.update_theme(mode)

    def _setup_ui(self):
        outer_layout = QHBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # ── Splitter horizontal: Panel lateral de Chats + Área conversacional ──
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.setHandleWidth(1)

        # ── Panel lateral de historial de conversaciones con FTS5 (Sprint 9B - AI02) ──
        self.threads_widget = ChatThreadsWidget(repository=self.chat_repo, parent=self)
        try:
            self.threads_widget.btn_new_conversation.clicked.disconnect()
        except Exception:
            pass
        self.threads_widget.btn_new_conversation.clicked.connect(lambda: self.create_new_chat())
        self.threads_widget.conversation_selected.connect(self._on_conversation_selected)
        self.threads_widget.collapse_requested.connect(self._toggle_threads_panel)
        self.main_splitter.addWidget(self.threads_widget)

        # ── Contenedor principal de Chat ──
        self.chat_pane = QWidget()
        chat_pane = self.chat_pane
        main_layout = QVBoxLayout(chat_pane)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(8)

        # ── Encabezado ──
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        # Toggle de panel lateral de Chats anclado en el BORDE IZQUIERDO del área de chat
        self.btn_toggle_threads = QPushButton("")
        self.btn_toggle_threads.setObjectName("btn_toggle_threads")
        self.btn_toggle_threads.setIcon(get_icon("fa5s.columns", color=ACCENT))
        self.btn_toggle_threads.setIconSize(QSize(15, 15))
        self.btn_toggle_threads.setFixedSize(34, 34)
        self.btn_toggle_threads.setCheckable(True)
        self.btn_toggle_threads.setChecked(True)
        toggle_tip = tr("ai_assistant.tooltip_collapse_threads", "Ocultar chats")
        self.btn_toggle_threads.setToolTip(toggle_tip)
        self.btn_toggle_threads.setAccessibleName(toggle_tip)
        self.btn_toggle_threads.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_threads.clicked.connect(lambda _checked=False: self._toggle_threads_panel())
        header_row.addWidget(self.btn_toggle_threads, 0, Qt.AlignmentFlag.AlignVCenter)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title_line = QHBoxLayout()
        title_line.setSpacing(10)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.robot", color=ACCENT).pixmap(24, 24))
        self.lbl_title = QLabel(tr("panels.ai_assistant.title", "Asistente IA Offline"))
        self.lbl_title.setStyleSheet(
            f"font-size: 16pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        title_line.addWidget(icon_title)
        title_line.addWidget(self.lbl_title)
        title_line.addStretch()

        self.lbl_subtitle = QLabel(
            tr("panels.ai_assistant.subtitle", "Inteligencia documental 100% offline y privada — Cero dependencias en la nube (Onyx)")
        )
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet("font-size: 9pt; color: #ABABAB; background: transparent; border: none;")
        title_box.addLayout(title_line)
        title_box.addWidget(self.lbl_subtitle)
        header_row.addLayout(title_box, 1)

        # Botones compactos solo-icono a la derecha: Ayuda contextual + Limpiar conversación
        self.btn_help = QPushButton("")
        self.btn_help.setObjectName("btn_ai_help")
        self.btn_help.setIcon(get_icon("fa5s.question-circle", color=ACCENT))
        self.btn_help.setIconSize(QSize(15, 15))
        self.btn_help.setFixedSize(34, 34)
        help_tip = tr("ai_assistant.tooltip_help", "¿Qué puedo hacer? — Ver capacidades del Asistente IA")
        self.btn_help.setToolTip(help_tip)
        self.btn_help.setAccessibleName(help_tip)
        self.btn_help.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_help.clicked.connect(self._open_help_dialog)

        self.btn_clear_chat = QPushButton("")
        self.btn_clear_chat.setObjectName("btn_clear_chat")
        self.btn_clear_chat.setIcon(get_icon("fa5s.broom", color="#ABABAB"))
        self.btn_clear_chat.setIconSize(QSize(15, 15))
        self.btn_clear_chat.setFixedSize(34, 34)
        clear_tip = tr("ai_assistant.tooltip_clear", "Limpiar conversación en pantalla")
        self.btn_clear_chat.setToolTip(clear_tip)
        self.btn_clear_chat.setAccessibleName(clear_tip)
        self.btn_clear_chat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_chat.clicked.connect(self._clear_chat)

        header_row.addWidget(self.btn_help, 0, Qt.AlignmentFlag.AlignVCenter)
        header_row.addWidget(self.btn_clear_chat, 0, Qt.AlignmentFlag.AlignVCenter)
        main_layout.addLayout(header_row)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        main_layout.addWidget(self.sep)

        # ── Área de Conversación Scrolleable ──
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chat_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(4, 8, 4, 8)
        self.chat_layout.setSpacing(12)
        self.chat_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.chat_scroll.setWidget(self.chat_container)
        main_layout.addWidget(self.chat_scroll, 1)

        # ── Iniciadores de Instrucción Rápidos (AI03 - Sin puntos suspensivos) ──
        chips_box = QVBoxLayout()
        chips_box.setSpacing(4)
        self.lbl_chips = QLabel(tr("panels.ai_assistant.quick_suggestions", "Sugerencias rápidas:"))
        self.lbl_chips.setStyleSheet("color: #9CA3AF; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
        chips_box.addWidget(self.lbl_chips)

        chips_grid = QGridLayout()
        chips_grid.setContentsMargins(0, 0, 0, 0)
        chips_grid.setSpacing(8)
        self.lbl_chips.setText(tr("panels.ai_assistant.quick_suggestions", "Sugerencias rápidas:"))
        starters = [
            ("panels.ai_assistant.chip_summary", "Resume los puntos clave de este documento", "fa5s.file-alt"),
            ("panels.ai_assistant.chip_dates", "¿Cuáles son las fechas y cifras más importantes?", "fa5s.calendar-alt"),
            ("panels.ai_assistant.chip_metadata", "Audita los metadatos y riesgos de este archivo", "fa5s.fingerprint"),
            ("panels.ai_assistant.chip_conclusions", "Extrae las conclusiones principales", "fa5s.lightbulb"),
        ]
        self._chip_buttons = []
        for idx, (key, prompt, icon_name) in enumerate(starters):
            btn_chip = self._make_chip(key, prompt, icon_name)
            row = idx // 2
            col = idx % 2
            chips_grid.addWidget(btn_chip, row, col)
        chips_box.addLayout(chips_grid)
        main_layout.addLayout(chips_box)

        # ── Barra de Nombre de Archivo de Salida Inteligente ──
        self.output_name_bar = SmartOutputNameWidget(
            label_text=tr("ai_assistant.output_file_label", "Archivo de salida:"),
            default_stem=tr("ai_assistant.default_output_name", "Documento_Procesado"),
            extension=".pdf",
            accent_color=ACCENT,
            parent=self,
        )
        self.output_name_bar.enter_pressed.connect(self._on_send_clicked)
        main_layout.addWidget(self.output_name_bar)

        # ── Dock de Archivos Adjuntos Adyacente a la Entrada de Texto (AI03) ──
        self.attachment_dock = AttachmentDockWidget(self)
        self.attachment_dock.file_removed.connect(self._remove_file)
        self.attachment_dock.single_file_removed.connect(self._remove_single_file)
        main_layout.addWidget(self.attachment_dock)

        # Referencias de compatibilidad hacia atrás
        self.file_banner = self.attachment_dock
        self.lbl_file_name = self.attachment_dock.name_lbl
        self.lbl_file_details = self.attachment_dock.page_badge
        self.btn_remove_file = self.attachment_dock.btn_remove

        # ── Campo de Entrada y Botón de Envío ──
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.btn_attach = QPushButton()
        self.btn_attach.setIcon(get_icon("fa5s.paperclip", color="#ABABAB"))
        self.btn_attach.setIconSize(QSize(18, 18))
        self.btn_attach.setFixedSize(36, 36)
        self.btn_attach.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_attach.setToolTip(tr("ai_assistant.tooltip_attach", "Adjuntar archivos (.PDF, .MD, .PNG, .JPG, .PPTX, .DOCX, .XLSX)"))
        self.btn_attach.clicked.connect(self._choose_file)
        self.btn_load_file = self.btn_attach  # Alias de compatibilidad
        self.btn_add_more_files = self.btn_attach  # Alias de compatibilidad hacia adjuntar más archivos

        self.txt_input = QLineEdit()
        self.txt_input.setPlaceholderText(tr("ai_assistant.input_placeholder", "Escribe una instrucción (ej: 'resume este archivo', 'auditar metadatos')..."))
        self.txt_input.setMinimumHeight(38)
        self.txt_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: #242628;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                padding: 6px 14px;
                min-height: 38px;
            }}
            QLineEdit:focus {{
                border: 1.5px solid {ACCENT};
            }}
        """
        )
        self.txt_input.textChanged.connect(self._on_chat_text_changed)
        self.txt_input.returnPressed.connect(self._on_send_clicked)

        self.btn_send = QPushButton(tr("ai_assistant.btn_send", "Enviar"))
        self.btn_send.setIcon(get_icon("fa5s.paper-plane", color="#FFFFFF"))
        self.btn_send.setMinimumHeight(38)
        self.btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_send.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: none;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 600;
                padding: 6px 18px;
                min-height: 38px;
            }}
            QPushButton:hover {{
                background-color: #059669;
            }}
            QPushButton:disabled {{
                background-color: #2A2A2C;
                color: #555558;
            }}
        """
        )
        self.btn_send.clicked.connect(self._on_send_clicked)

        input_row.addWidget(self.btn_attach)
        input_row.addWidget(self.txt_input, 1)
        input_row.addWidget(self.btn_send)
        main_layout.addLayout(input_row)

        self.main_splitter.addWidget(chat_pane)
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([self._last_threads_width, 760])
        outer_layout.addWidget(self.main_splitter, 1)

        # Mensaje de bienvenida inicial limpio y cálido (AI04 - Sin muro de texto)
        self._show_clean_welcome()

        if pipeline_manager.active_file_path and os.path.exists(pipeline_manager.active_file_path):
            self._load_file([pipeline_manager.active_file_path])

    def _make_chip(self, key: str, prompt: str, icon_name: str) -> QPushButton:
        btn = QPushButton(tr(key, prompt))
        btn._i18n_key = key
        btn._default_prompt = prompt
        btn.setIcon(get_icon(icon_name, color=ACCENT))
        btn.setIconSize(QSize(14, 14))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumWidth(0)
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        mode = get_resolved_theme()
        if mode == "light":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: #FFFFFF;
                    border: 1px solid #CBD5E1;
                    border-radius: 8px;
                    color: #374151;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 8.5pt;
                    font-weight: 500;
                    padding: 5px 12px;
                    min-height: 28px;
                }}
                QPushButton:hover {{
                    background-color: #F8FAFC;
                    border-color: {ACCENT};
                    color: #111827;
                }}
            """)
        else:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: #1A221E;
                    border: 1px solid #27272A;
                    border-radius: 8px;
                    color: #E4E4E7;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 8.5pt;
                    font-weight: 500;
                    padding: 5px 12px;
                    min-height: 28px;
                }}
                QPushButton:hover {{
                    background-color: #203328;
                    border-color: {ACCENT};
                    color: #FFFFFF;
                }}
            """)
        btn.clicked.connect(lambda _, b=btn: self._on_chip_clicked(tr(b._i18n_key, b._default_prompt)))
        self._chip_buttons.append(btn)
        return btn

    def _on_chat_text_changed(self, text: str):
        """Sincroniza en tiempo real la extensión y nombre sugerido según la instrucción."""
        query = text.strip()
        if not query:
            self.output_name_bar.set_as_prefix_mode(False)
            if len(self._current_files) > 1:
                self.output_name_bar.set_suggested_name("Documento_Unido", ".pdf")
            return

        parsed = self._nlu.parse(query)
        is_multi_output = (
            parsed.intent in ("SPLIT_PAGES", "SPLIT_RANGES", "BATCH_CONVERT_PDF")
            or any(p.search(query) for p in self._nlu.PATTERNS_SPLIT)
            or any(p.search(query) for p in getattr(self._nlu, "PATTERNS_BATCH_CONVERT", []))
        )
        self.output_name_bar.set_as_prefix_mode(is_multi_output)

        if parsed.intent != "UNKNOWN":
            if parsed.intent in ("CONVERT_PPTX", "CONVERT_WORD", "CONVERT_EXCEL", "CONVERT_MD"):
                self.output_name_bar.set_category("conversion")
            elif parsed.intent in ("EXTRACT_IMAGES", "CONVERT_IMAGES"):
                self.output_name_bar.set_category("image")
            elif parsed.intent == "REPAIR_PDF":
                self.output_name_bar.set_category("security")
            elif parsed.intent == "NUMBER_PAGES":
                self.output_name_bar.set_category("organize")
            else:
                self.output_name_bar.set_category("pdf")

            stem = Path(self._current_file).stem if self._current_file else "Documento"
            sug_stem, sug_ext = get_intent_output_suggestion(parsed.intent, stem)
            self.output_name_bar.set_suggested_name(sug_stem, sug_ext)

    # ──────────────────────────────────────────────────────────────────────────
    # SOPORTE DRAG & DROP MULTIFORMATO
    # ──────────────────────────────────────────────────────────────────────────

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in SUPPORTED_MULTIFORMAT_EXTS:
                    event.acceptProposedAction()
                    return
        event.ignore()

    @staticmethod
    def _norm_path(fp: str) -> str:
        return os.path.normcase(os.path.abspath(fp))

    def dropEvent(self, event):
        files = []
        for url in event.mimeData().urls():
            raw_fp = url.toLocalFile()
            if not raw_fp:
                continue
            fp = os.path.normpath(raw_fp)
            if os.path.isfile(fp) and Path(fp).suffix.lower() in SUPPORTED_MULTIFORMAT_EXTS:
                files.append(fp)
        if files:
            self._load_file(files, append=True)
            event.acceptProposedAction()

    # ──────────────────────────────────────────────────────────────────────────
    # GESTIÓN DE ARCHIVOS MULTIFORMATO
    # ──────────────────────────────────────────────────────────────────────────

    def _choose_file(self):
        initial_dir = get_default_open_dir()
        all_supported = tr(
            "ai_chat_panel.filter_all_supported",
            "Todos los formatos compatibles (*.pdf *.md *.markdown *.png *.jpg *.jpeg *.webp *.bmp *.pptx *.ppt *.docx *.doc *.xlsx *.xls)",
        )
        filepaths, _ = QFileDialog.getOpenFileNames(
            self,
            tr(
                "ai_chat_panel.dialog_select_files",
                "Seleccionar archivos (.PDF, .MD, .PNG, .JPG, .PPTX, .DOCX, .XLSX)",
            ),
            initial_dir,
            f"{all_supported};;"
            "PDF (*.pdf);;"
            f"{tr('convert.filter_markdown', 'Documentos Markdown (*.md *.markdown)')};;"
            "Images (*.png *.jpg *.jpeg *.webp *.bmp);;"
            "Office (*.pptx *.ppt *.docx *.doc *.xlsx *.xls)"
        )
        if filepaths:
            remember_last_open_dir(filepaths[0])
            self._load_file(filepaths, append=True)

    def _add_more_files(self):
        self._choose_file()

    def _load_file(self, filepaths: list, append: bool = False):
        if not filepaths:
            return
        if isinstance(filepaths, str):
            filepaths = [filepaths]

        valid_incoming: list[str] = []
        seen_incoming: set[str] = set()
        for fp in filepaths:
            if not fp or not os.path.exists(fp):
                continue
            norm = self._norm_path(fp)
            if norm in seen_incoming:
                continue
            ext = Path(fp).suffix.lower()
            if ext == ".pdf":
                valid, error = validate_pdf_file(fp)
                if not valid:
                    QMessageBox.warning(
                        self,
                        tr("ai_chat_panel.invalid_pdf_title", "Archivo PDF no válido"),
                        f"{Path(fp).name}: {error}",
                    )
                    continue
            elif ext not in SUPPORTED_MULTIFORMAT_EXTS:
                continue
            seen_incoming.add(norm)
            valid_incoming.append(fp)

        if not valid_incoming:
            return

        if append and self._current_files:
            combined = list(self._current_files)
            existing_norms = {self._norm_path(f) for f in combined}
            for fp in valid_incoming:
                norm = self._norm_path(fp)
                if norm not in existing_norms:
                    existing_norms.add(norm)
                    combined.append(fp)
            final_files = combined
        else:
            final_files = valid_incoming

        self._current_files = final_files
        self._current_file = final_files[0] if final_files else None
        self.active_session_context["attached_files"] = list(final_files)
        self._refresh_file_banner()

    def _refresh_file_banner(self):
        if not self._current_files:
            self._remove_file()
            return

        if len(self._current_files) == 1:
            fp = self._current_files[0]
            ext = Path(fp).suffix.lower()
            if ext == ".pdf":
                self.output_name_bar.set_suggested_name(f"{Path(fp).stem}_Procesado", ".pdf")
            else:
                self.output_name_bar.set_suggested_name(f"{Path(fp).stem}_Consolidado", ".pdf")
        else:
            self.output_name_bar.set_suggested_name("Documento_Unido", ".pdf")

        if hasattr(self, "attachment_dock"):
            self.attachment_dock.set_file(self._current_files)

    def _remove_single_file(self, filepath: str):
        if not filepath or not self._current_files:
            return
        target_norm = self._norm_path(filepath)
        remaining = [f for f in self._current_files if self._norm_path(f) != target_norm]
        if not remaining:
            self._remove_file()
            return
        self._current_files = remaining
        self._current_file = remaining[0]
        self.active_session_context["attached_files"] = list(remaining)
        self._refresh_file_banner()

    def _remove_file(self):
        self._current_file = None
        self._current_files.clear()
        self.active_session_context["attached_files"] = []
        if hasattr(self, "attachment_dock"):
            self.attachment_dock.clear_file()
        if hasattr(self, "output_name_bar"):
            default_stem = tr("ai_assistant.default_output_name", "Documento_Procesado")
            self.output_name_bar.set_suggested_name(default_stem, ".pdf")

    # ──────────────────────────────────────────────────────────────────────────
    # INTERACCIÓN DEL CHAT Y GESTIÓN DE SESIONES
    # ──────────────────────────────────────────────────────────────────────────

    def _on_chip_clicked(self, prompt: str):
        clean_prompt = prompt.rstrip(". ").strip()
        self.txt_input.setText(clean_prompt)
        self.txt_input.setCursorPosition(len(clean_prompt))
        self.txt_input.setFocus()
        if self._current_file:
            self._on_send_clicked()

    def create_new_chat(self) -> str:
        """Inicia una nueva sesión limpia persistente en ChatRepository (AI02)."""
        self._session_counter += 1
        self.last_generated_artifact = None
        self._waiting_parameter = None
        self._pending_clarification = None
        self.active_session_context = {
            "session_id": self._session_counter,
            "attached_files": [],
            "history_steps": [],
            "last_output_pdf": None,
            "last_output_file": None,
        }
        self._remove_file()
        if hasattr(self, "attachment_dock"):
            self.attachment_dock.clear_file()
        self.txt_input.clear()
        self.output_name_bar.name_edit.clear()
        self.output_name_bar.set_suggested_name(
            tr("ai_assistant.default_output_name", "Documento_Procesado"), ".pdf"
        )

        new_conv_id = self.threads_widget.create_conversation(
            tr("ai_assistant.default_conversation_title", "Nueva conversación")
        )
        self._current_conversation_id = new_conv_id

        while self.chat_layout.count() > 0:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count() > 0:
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

        self._show_clean_welcome()
        return new_conv_id

    _start_new_chat = create_new_chat

    def _clear_chat(self):
        """Limpia los mensajes visibles en pantalla mostrando el saludo limpio (AI04)."""
        self._waiting_parameter = None
        self._pending_clarification = None
        self.active_session_context["history_steps"] = []
        while self.chat_layout.count() > 0:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count() > 0:
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

        self._show_clean_welcome()

    def _add_user_message(self, text: str, attached_file: Optional[str] = None, file_count: int = 1):
        if not self._current_conversation_id:
            title = text[:35].strip() or "Conversación"
            self._current_conversation_id = self.threads_widget.create_conversation(title=title)
        meta = {"attached_file": attached_file, "file_count": file_count}
        self.chat_repo.add_message(self._current_conversation_id, "user", text, metadata=meta)

        row = QHBoxLayout()
        row.addStretch()
        bubble = UserMessageBubble(text, attached_file=attached_file, file_count=file_count)
        bubble.setMaximumWidth(680)
        row.addWidget(bubble)
        self.chat_layout.addLayout(row)
        self._scroll_to_bottom()

    def _add_ai_message(self, text: str, intent_badge: Optional[str] = None) -> AIMessageBubble:
        if self._current_conversation_id:
            meta = {"intent_badge": intent_badge} if intent_badge else {}
            self.chat_repo.add_message(self._current_conversation_id, "assistant", text, metadata=meta)

        row = QHBoxLayout()
        bubble = AIMessageBubble(text, intent_badge=intent_badge)
        bubble.setMaximumWidth(700)
        row.addWidget(bubble)
        row.addStretch()
        self.chat_layout.addLayout(row)
        self._scroll_to_bottom()
        return bubble

    def _scroll_to_bottom(self):
        QTimer.singleShot(60, lambda: self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()
        ))

    # ──────────────────────────────────────────────────────────────────────────
    # PROCESAMIENTO Y EJECUCIÓN NLU MULTIFORMATO
    # ──────────────────────────────────────────────────────────────────────────

    def _on_send_clicked(self):
        query = self.txt_input.text().strip()
        if not query and len(self._current_files) > 1:
            query = "consolidar archivos en un solo pdf"
        if not query:
            return

        self.txt_input.clear()
        self._add_user_message(
            query,
            attached_file=self._current_file,
            file_count=len(self._current_files),
        )

        # ── Diálogo de Clarificación Interactivo (NLU Resiliente) ──
        if self._waiting_parameter and self._pending_clarification:
            param_key = self._waiting_parameter
            result = self._pending_clarification
            self._waiting_parameter = None
            self._pending_clarification = None

            if query.lower() in ("cancelar", "cancel", "cancelar operación", "olvídalo", "abortar"):
                self._add_ai_message("Operación cancelada. ¿En qué más puedo ayudarte?", intent_badge="Cancelado")
                return

            if param_key == "PASSWORD":
                result.parameters["password"] = query
                result.parameters.pop("waiting_parameter", None)
                result.explanation = f"Cifrado de seguridad: Proteger el documento con contraseña AES-256 ('{query}')."
                result.action_label = "Encriptar PDF"
            elif param_key == "WATERMARK_TEXT":
                result.parameters["text"] = query
                result.parameters.pop("waiting_parameter", None)
                result.explanation = f"Marca de agua: Estampar texto semitransparente '{query}'."
                result.action_label = f"Aplicar Marca '{query}'"
            elif param_key == "PAGE_RANGES":
                result.parameters["page_ranges_str"] = query
                result.parameters.pop("waiting_parameter", None)
                result.explanation = f"Dividir PDF: Extraer o separar páginas seleccionadas ({query})."
            else:
                result.parameters[param_key.lower()] = query
                result.parameters.pop("waiting_parameter", None)

        else:
            # Analizar intención con el motor NLU
            result = self._nlu.parse(query)

            # Si hay un parámetro requerido faltante, iniciar diálogo de clarificación
            waiting_param = result.parameters.get("waiting_parameter")
            if waiting_param:
                self._waiting_parameter = waiting_param
                self._pending_clarification = result
                self._add_ai_message(result.explanation, intent_badge="Clarificación requerida")
                return

            # Si hay múltiples archivos o un archivo no-PDF y la intención es UNKNOWN, consolidar a PDF
            if result.intent == "UNKNOWN" and self._current_files:
                if len(self._current_files) > 1 or Path(self._current_files[0]).suffix.lower() != ".pdf":
                    result = NLUResult(
                        intent="CONSOLIDATE_TO_PDF",
                        confidence=0.90,
                        parameters={},
                        explanation="Consolidación multiformato: Unificar los archivos seleccionados en un único documento PDF.",
                        action_label="Consolidar en PDF",
                    )

        # Si no hay archivo cargado en el panel, buscar en memoria de sesión o pipeline activo
        if not self._current_files:
            candidate = (
                self.last_generated_artifact
                or self.active_session_context.get("last_output_file")
                or self.active_session_context.get("last_output_pdf")
                or pipeline_manager.active_file_path
            )
            if candidate and os.path.exists(candidate):
                self._current_file = candidate
                self._current_files = [candidate]
                self.active_session_context["attached_files"] = [candidate]
                self._refresh_file_banner()

        # Si aún no hay archivo cargado
        if not self._current_files:
            self._add_ai_message(
                f"{result.explanation}\n\n"
                "Para ejecutar esta acción, primero carga uno o más archivos (.PDF, .MD, .PNG, .JPG, .PPTX, .DOCX, .XLSX) "
                "usando el botón de adjuntar o arrastrándolos a esta ventana.",
                intent_badge=result.intent if result.intent != "UNKNOWN" else "Atención"
            )
            return

        # Si la intención no fue reconocida
        if result.intent == "UNKNOWN":
            self._add_ai_message(result.explanation, intent_badge="Consulta no reconocida")
            return

        # Validar la Invariante de Dominio PDF (archivos externos no-PDF deben producir siempre un .PDF)
        is_valid_inv, result, inv_msg = validate_pdf_invariant(self._current_files, result, strict_reject=False)
        if not is_valid_inv and inv_msg:
            self._add_ai_message(
                f"{inv_msg}\nSe procederá a consolidar los archivos de entrada en un documento .PDF estándar.",
                intent_badge="Invariante PDF"
            )

        if result.intent in ("SPLIT_PAGES", "SPLIT_RANGES", "BATCH_CONVERT_PDF"):
            self.output_name_bar.set_as_prefix_mode(True)

        # Sincronizar extensión exacta y resolver ruta de salida personalizada
        if result.intent in ("CONVERT_PPTX", "CONVERT_WORD", "CONVERT_EXCEL", "CONVERT_MD"):
            self.output_name_bar.set_category("conversion")
        elif result.intent in ("EXTRACT_IMAGES", "CONVERT_IMAGES"):
            self.output_name_bar.set_category("image")
        elif result.intent == "REPAIR_PDF":
            self.output_name_bar.set_category("security")
        elif result.intent == "NUMBER_PAGES":
            self.output_name_bar.set_category("organize")
        else:
            self.output_name_bar.set_category("pdf")

        stem = Path(self._current_file).stem if self._current_file else "Documento"
        sug_stem, sug_ext = get_intent_output_suggestion(result.intent, stem)
        self.output_name_bar.set_suggested_name(sug_stem, sug_ext)

        resolved_out: Optional[str] = None
        if not result.parameters.get("target_path") and result.intent not in ("COPYPASTE_INSPECTOR", "EXTRACT_IMAGES"):
            resolved_out = self.output_name_bar.resolve_output_path(
                reference_file=self._current_file,
                fallback_stem=sug_stem,
            )

        target_desc = (
            f"{len(self._current_files)} archivos multiformato"
            if len(self._current_files) > 1
            else f"'{Path(self._current_file).name}'"
        )
        ai_bubble = self._add_ai_message(
            f"Entendido: {result.explanation}\nProcesando {target_desc}...",
            intent_badge=tr("ai_assistant.status_executing", "Ejecutando: {action}").replace("{action}", result.intent)
        )
        ai_bubble.show_progress(10)
        self._active_ai_bubble = ai_bubble

        self.btn_send.setEnabled(False)

        input_payload = list(self._current_files) if len(self._current_files) > 1 else self._current_file

        # Lanzar tarea en segundo plano con PDFWorker
        self._worker = PDFWorker(
            execute_nlu_action,
            result,
            input_payload,
            resolved_out,
        )
        self._worker.progress.connect(self._on_worker_progress)
        self._worker.status_message.connect(self._on_worker_status)
        self._worker.finished.connect(lambda ok, msg: self._on_worker_finished(ok, msg, result))
        self._worker.start()

    def _on_worker_progress(self, val: int):
        if self._active_ai_bubble:
            self._active_ai_bubble.show_progress(val)

    def _on_worker_status(self, msg: str):
        if self._active_ai_bubble:
            self._active_ai_bubble.set_status_text(msg)

    def _on_worker_finished(self, success: bool, output_or_err, result: NLUResult):
        self.btn_send.setEnabled(True)

        if not success:
            if self._active_ai_bubble:
                self._active_ai_bubble.set_status_text(
                    f"Ocurrió un error al procesar el documento:\n{output_or_err}\n\n"
                    "Por favor verifica que el archivo no esté protegido o bloqueado por otra aplicación."
                )
            return

        # Caso especial: Salida Multi-archivo (2 a 10 archivos generados)
        if isinstance(output_or_err, (list, tuple)) and len(output_or_err) >= 2:
            out_files = [str(p) for p in output_or_err[:10]]
            first_file = out_files[0]
            self.last_generated_artifact = first_file
            self.active_session_context["last_output_file"] = first_file

            # Registrar en HistoryRepository
            HistoryRepository().add_record(
                tool_id="ai_assistant",
                input_path=self._current_file or "",
                output_path=first_file,
                status="SUCCESS"
            )

            # Actualizar pipeline_manager con los múltiples archivos
            pipeline_manager.set_active_files(out_files)

            # Actualizar contexto de sesión activa
            self.active_session_context["history_steps"].append({
                "turn": len(self.active_session_context["history_steps"]) + 1,
                "intent": result.intent,
                "inputs": list(self._current_files),
                "output": out_files,
            })
            self.active_session_context["last_output_pdf"] = first_file
            self.active_session_context["attached_files"] = list(out_files)
            self._current_file = first_file
            self._current_files = list(out_files)
            self._refresh_file_banner()
            self.output_name_bar.name_edit.clear()

            if self._active_ai_bubble:
                self._active_ai_bubble.set_status_text(
                    f"¡Operación completada con éxito!\n"
                    f"Se han generado {len(out_files)} documentos PDF independientes:"
                )
                self._active_ai_bubble.attach_result_actions(out_files)
                self._scroll_to_bottom()
            return

        if isinstance(output_or_err, (list, tuple)):
            output_or_err = str(output_or_err[0]) if output_or_err else ""

        # Caso especial 1: Auditoría e Inspección de Copy-Paste
        if result.intent == "COPYPASTE_INSPECTOR":
            try:
                report_dict = json.loads(output_or_err)
                HistoryRepository().add_record(
                    tool_id="ai_assistant",
                    input_path=self._current_file or "",
                    output_path=self._current_file or "",
                    status="SUCCESS"
                )
                if self._active_ai_bubble:
                    self._active_ai_bubble.set_status_text("Auditoría de integridad y análisis de copy-paste completada exitosamente:")
                    self._active_ai_bubble.attach_inspector_report(report_dict)
                    self._scroll_to_bottom()
                return
            except Exception:
                pass

        # Caso especial 2: Anotación Dinámica (Highlighter / Box / Circle / Redact / Underline)
        if result.intent == "DYNAMIC_ANNOTATION":
            try:
                data = json.loads(output_or_err)
                out_p = data.get("output_path", "")
                natural_msg = data.get("message", "Operación de marcado completada.")
                HistoryRepository().add_record(
                    tool_id="ai_assistant",
                    input_path=self._current_file or "",
                    output_path=out_p,
                    status="SUCCESS"
                )
                if os.path.isfile(out_p):
                    pipeline_manager.set_active_file(out_p)
                    self.last_generated_artifact = out_p
                    self.active_session_context["last_output_file"] = out_p
                    if out_p.lower().endswith(".pdf"):
                        self.active_session_context["attached_files"] = [out_p]
                        self._current_file = out_p
                        self._current_files = [out_p]
                        self._refresh_file_banner()
                        self.output_name_bar.name_edit.clear()

                if self._active_ai_bubble:
                    self._active_ai_bubble.set_status_text(
                        f"{natural_msg}\n\n"
                        f"• Archivo generado: {Path(out_p).name}\n"
                        f"• Ubicación: {out_p}"
                    )
                    self._active_ai_bubble.attach_result_actions(out_p)
                    self._scroll_to_bottom()
                return
            except Exception:
                pass

        # Caso especial: Análisis RAG / Resumen / Metadatos Forenses (QA Audit)
        if result.intent in ("SUMMARIZE_DOCUMENT", "INSPECT_METADATA", "QUERY_CONTENT"):
            try:
                res_obj = json.loads(output_or_err)
                data = res_obj.get("data", {})
                HistoryRepository().add_record(
                    tool_id="ai_assistant",
                    input_path=self._current_file or "",
                    output_path="",
                    status="SUCCESS"
                )
                if self._active_ai_bubble:
                    self._active_ai_bubble.prog_bar.hide()
                    if result.intent == "SUMMARIZE_DOCUMENT":
                        overall = data.get("overall_summary", "Resumen completado.")
                        pages = data.get("summary_by_page", [])
                        text_lines = [overall, ""]
                        for p in pages:
                            pg_num = p.get("page", 1)
                            points = p.get("key_points", [])
                            if points:
                                text_lines.append(f"• Página {pg_num}:")
                                for pt in points:
                                    text_lines.append(f"   - {pt}")
                        formatted_text = "\n".join(text_lines)
                        self._active_ai_bubble.set_status_text(formatted_text)
                    elif result.intent == "QUERY_CONTENT":
                        answer = data.get("answer_summary", "Consulta completada.")
                        citations = data.get("citations", [])
                        text_lines = [answer, ""]
                        if citations:
                            text_lines.append("Citas y evidencia documental:")
                            for c in citations:
                                text_lines.append(f"• [Pág. {c.get('page')}] \"{c.get('snippet')}\"")
                        formatted_text = "\n".join(text_lines)
                        self._active_ai_bubble.set_status_text(formatted_text)
                    elif result.intent == "INSPECT_METADATA":
                        info = data.get("info", {})
                        risks = data.get("risks", []) or data.get("risks_identified", [])
                        pdf_ver = data.get("pdf_version", "1.7")
                        pages = data.get("page_count", 1)
                        is_enc = "Sí" if data.get("is_encrypted") else "No"
                        text_lines = [
                            "Auditoría Forense de Metadatos completada:",
                            f"• Versión PDF: {pdf_ver} | Páginas: {pages} | Cifrado: {is_enc}",
                            f"• Título: {info.get('title') or '(No definido)'}",
                            f"• Autor: {info.get('author') or '(No definido)'}",
                            f"• Productor: {info.get('producer') or '(No definido)'}",
                            f"• Creador: {info.get('creator') or '(No definido)'}",
                        ]
                        if risks:
                            text_lines.append("\nRiesgos e información sensible identificada:")
                            for r in risks:
                                text_lines.append(f"  ⚠️ {r}")
                        else:
                            text_lines.append("\nNo se identificaron riesgos críticos ni metadatos sensibles ocultos.")
                        formatted_text = "\n".join(text_lines)
                        self._active_ai_bubble.set_status_text(formatted_text)
                    self._scroll_to_bottom()
                return
            except Exception:
                pass

        out_p = output_or_err

        # Registrar en HistoryRepository
        HistoryRepository().add_record(
            tool_id="ai_assistant",
            input_path=self._current_file or "",
            output_path=out_p,
            status="SUCCESS"
        )

        # Actualizar PipelineManager, contexto de sesión activo y archivo activo del chat para encadenar N operaciones seguidas
        self.active_session_context["history_steps"].append({
            "turn": len(self.active_session_context["history_steps"]) + 1,
            "intent": result.intent,
            "inputs": list(self._current_files),
            "output": out_p,
        })
        if os.path.exists(out_p):
            self.last_generated_artifact = out_p
            self.active_session_context["last_output_file"] = out_p
        if os.path.isfile(out_p):
            pipeline_manager.set_active_file(out_p)
            if out_p.lower().endswith(".pdf"):
                self.active_session_context["last_output_pdf"] = out_p
                self.active_session_context["attached_files"] = [out_p]
                self._current_file = out_p
                self._current_files = [out_p]
                self._refresh_file_banner()
                self.output_name_bar.name_edit.clear()

        # Caso especial 3: Extracción de imágenes
        if result.intent == "EXTRACT_IMAGES":
            if self._active_ai_bubble:
                self._active_ai_bubble.set_status_text(
                    f"¡Extracción de imágenes completada con éxito!\n"
                    f"• Carpeta de destino: {out_p}"
                )
                self._active_ai_bubble.attach_result_actions(out_p)
                self._scroll_to_bottom()
            return

        # Para todos los demás comandos generadores de archivos
        if self._active_ai_bubble:
            self._active_ai_bubble.set_status_text(
                f"¡Operación completada con éxito!\n"
                f"• Archivo generado: {Path(out_p).name if os.path.isfile(out_p) else out_p}\n"
                f"• Ubicación: {out_p}"
            )
            self._active_ai_bubble.attach_result_actions(out_p)
            self._scroll_to_bottom()
