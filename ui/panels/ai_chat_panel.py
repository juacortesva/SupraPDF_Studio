"""
Panel de Asistente IA Local Offline para PrivatePDF Pro — v1.2.0-dev.
Color de herramienta: Menta Neon (#34D399).

Características:
  - Motor NLU local 100% offline (sin llamadas a API externa ni consumo de GPU)
  - Soporte de intenciones completas del sistema: N-up, rotación, marca de agua,
    compresión, conversión a Word/imágenes, cifrado AES-256, unión, división,
    eliminación de páginas, extracción de imágenes y auditoría de plagio/copy-paste.
  - Soporte para extracción de parámetros dinámicos (TARGET_PATH, PASSWORD, PAGE_RANGES).
  - Tarjeta de reporte interactiva para inspección de integridad, fuentes y metadatos.
  - Ejecución en segundo plano con PDFWorker sin congelar la interfaz.
  - Acciones rápidas post-procesado (Abrir Archivo, Abrir Carpeta) y menú de continuidad con PipelineManager.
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
    QProgressBar, QSizePolicy, QGridLayout
)
from PySide6.QtCore import Qt, QTimer, QSize, QUrl
from PySide6.QtGui import QDesktopServices
import qtawesome as qta
import pymupdf as fitz

from ui.drop_zone import DropZone
from core.nlu_engine import LocalNLUEngine, NLUResult, execute_nlu_action
from core.worker import PDFWorker
from core.history_repository import HistoryRepository
from core.pipeline_manager import pipeline_manager
from utils.helpers import validate_pdf_file
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style

ACCENT = TOOL_COLORS.get("ai_assistant", "#34D399")  # Menta Neon


# ──────────────────────────────────────────────────────────────────────────────
# WIDGETS DE BURBUJAS DE MENSAJE DE CHAT
# ──────────────────────────────────────────────────────────────────────────────

class UserMessageBubble(QFrame):
    """Burbuja de mensaje enviada por el usuario (alineada a la derecha)."""

    def __init__(self, text: str, attached_file: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            UserMessageBubble {
                background-color: #1A312B;
                border: 1px solid #34D39955;
                border-radius: 14px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        header.addStretch()
        lbl_user = QLabel("Tú")
        lbl_user.setStyleSheet("color: #34D399; font-size: 8pt; font-weight: 700; background: transparent; border: none;")
        icon_user = QLabel()
        icon_user.setPixmap(get_icon("fa5s.user", color=ACCENT).pixmap(14, 14))
        icon_user.setStyleSheet("background: transparent; border: none;")
        header.addWidget(lbl_user)
        header.addWidget(icon_user)
        layout.addLayout(header)

        msg_lbl = QLabel(text)
        msg_lbl.setWordWrap(True)
        msg_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        msg_lbl.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; background: transparent; border: none;")
        layout.addWidget(msg_lbl)

        if attached_file:
            file_pill = QFrame()
            file_pill.setStyleSheet("""
                background-color: #12221E;
                border: 1px solid #34D39944;
                border-radius: 6px;
            """)
            pill_layout = QHBoxLayout(file_pill)
            pill_layout.setContentsMargins(8, 4, 8, 4)
            pill_layout.setSpacing(6)
            pill_icon = QLabel()
            pill_icon.setPixmap(get_icon("fa5s.file-pdf", color=ACCENT).pixmap(14, 14))
            pill_icon.setStyleSheet("background: transparent; border: none;")
            pill_text = QLabel(Path(attached_file).name)
            pill_text.setStyleSheet("color: #D1D5DB; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
            pill_layout.addWidget(pill_icon)
            pill_layout.addWidget(pill_text)
            pill_layout.addStretch()
            layout.addWidget(file_pill)


class AIMessageBubble(QFrame):
    """Burbuja de respuesta de la IA con soporte de tarjetas de reporte, progreso y botones."""

    def __init__(self, text: str, intent_badge: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            AIMessageBubble {{
                background-color: #16201D;
                border: 1px solid {ACCENT}77;
                border-radius: 14px;
            }}
        """)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(14, 12, 14, 12)
        self.main_layout.setSpacing(8)

        # Header con icono de robot
        header = QHBoxLayout()
        header.setSpacing(8)
        icon_ai = QLabel()
        icon_ai.setPixmap(get_icon("fa5s.robot", color=ACCENT).pixmap(16, 16))
        icon_ai.setStyleSheet("background: transparent; border: none;")
        lbl_ai = QLabel("Asistente IA • 100% Offline")
        lbl_ai.setStyleSheet(f"color: {ACCENT}; font-size: 8.5pt; font-weight: 700; background: transparent; border: none;")
        header.addWidget(icon_ai)
        header.addWidget(lbl_ai)

        if intent_badge:
            badge = QLabel(f"  {intent_badge}  ")
            badge.setStyleSheet(f"""
                background-color: {ACCENT}22;
                border: 1px solid {ACCENT}55;
                border-radius: 8px;
                color: #FFFFFF;
                font-size: 7.5pt;
                font-weight: 600;
            """)
            header.addWidget(badge)

        header.addStretch()
        self.main_layout.addLayout(header)

        # Cuerpo del texto
        self.msg_lbl = QLabel(text)
        self.msg_lbl.setWordWrap(True)
        self.msg_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.msg_lbl.setStyleSheet("color: #F3F4F6; font-size: 9.5pt; line-height: 1.4; background: transparent; border: none;")
        self.main_layout.addWidget(self.msg_lbl)

        # Contenedor para tarjeta de reporte de auditoría (oculto por defecto)
        self.report_container = QWidget()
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
        self.prog_bar.hide()
        self.main_layout.addWidget(self.prog_bar)

        # Fila de acciones (oculta hasta que termine)
        self.actions_row = QHBoxLayout()
        self.actions_row.setSpacing(8)
        self.actions_widget = QWidget()
        self.actions_widget.setLayout(self.actions_row)
        self.actions_widget.hide()
        self.main_layout.addWidget(self.actions_widget)

    def show_progress(self, value: int):
        self.prog_bar.show()
        self.prog_bar.setValue(value)

    def set_status_text(self, text: str):
        self.msg_lbl.setText(text)

    def attach_inspector_report(self, report: dict):
        """Construye y renderiza una tarjeta ejecutiva de reporte de integridad y copy-paste."""
        self.prog_bar.hide()

        # Limpiar contenedor de reporte si ya tenía contenido
        while self.report_layout.count() > 0:
            it = self.report_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: #111A16;
                border: 1px solid {ACCENT}66;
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
        card_title = QLabel("Informe de Integridad y Análisis de Copy-Paste")
        card_title.setStyleSheet("color: #FFFFFF; font-size: 10pt; font-weight: 700; background: transparent; border: none;")
        header_row.addWidget(icon_shield)
        header_row.addWidget(card_title)
        header_row.addStretch()

        # Badge de Nivel de Riesgo
        risk_lvl = report.get("risk_level", "Bajo")
        if risk_lvl == "Bajo":
            risk_color = "#10B981"
            risk_icon = "fa5s.check-circle"
            risk_text = "Riesgo Bajo • Documento Íntegro"
        elif risk_lvl == "Medio":
            risk_color = "#EAB308"
            risk_icon = "fa5s.exclamation-triangle"
            risk_text = "Riesgo Medio • Edición Mixta"
        else:
            risk_color = "#EF4444"
            risk_icon = "fa5s.exclamation-circle"
            risk_text = "Riesgo Alto • Posible Copy-Paste"

        badge_risk = QFrame()
        badge_risk.setStyleSheet(f"""
            background-color: {risk_color}22;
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
        sep.setStyleSheet("background-color: #2D3E37; max-height: 1px;")
        card_layout.addWidget(sep)

        # 2. Resumen ejecutivo
        lbl_summary = QLabel(report.get("risk_desc", ""))
        lbl_summary.setWordWrap(True)
        lbl_summary.setStyleSheet("color: #D1D5DB; font-size: 9pt; font-style: italic; background: transparent; border: none;")
        card_layout.addWidget(lbl_summary)

        # 3. Metadatos del Documento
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
            tx.setStyleSheet("color: #E5E7EB; font-size: 8.5pt; background: transparent; border: none;")
            box.addWidget(ic)
            box.addWidget(tx)
            box.addStretch()
            meta_grid.addLayout(box, row_idx, col_idx)

        _meta_row(0, 0, "fa5s.user", "Autor", meta.get("author", "N/A"))
        _meta_row(0, 1, "fa5s.laptop-code", "Creador", meta.get("creator", "N/A"))
        _meta_row(1, 0, "fa5s.print", "Productor", meta.get("producer", "N/A"))
        _meta_row(1, 1, "fa5s.calendar-alt", "Modificación", meta.get("mod_date", "N/A"))
        card_layout.addLayout(meta_grid)

        # 4. Sección de Fuentes y Tipografías
        fonts_info = report.get("fonts", {})
        total_f = fonts_info.get("total_fonts", 0)
        font_samples = ", ".join(fonts_info.get("font_list", [])[:4]) or "Ninguna detectada"
        row_fonts = QHBoxLayout()
        ic_font = QLabel()
        ic_font.setPixmap(get_icon("fa5s.font", color=ACCENT).pixmap(14, 14))
        ic_font.setStyleSheet("background: transparent; border: none;")
        lbl_fonts = QLabel(f"<b>Tipografías detectadas:</b> {total_f} fuentes ({font_samples})")
        lbl_fonts.setWordWrap(True)
        lbl_fonts.setStyleSheet("color: #E5E7EB; font-size: 8.5pt; background: transparent; border: none;")
        row_fonts.addWidget(ic_font)
        row_fonts.addWidget(lbl_fonts, 1)
        card_layout.addLayout(row_fonts)

        # 5. Sección de Anomalías: Texto Oculto y Duplicados
        row_anom = QHBoxLayout()
        has_hidden = report.get("hidden_text_detected", False)
        dup_count = report.get("duplicate_count", 0)

        ic_eye = QLabel()
        ic_eye.setPixmap(get_icon("fa5s.eye-slash" if has_hidden else "fa5s.eye", color="#EF4444" if has_hidden else "#10B981").pixmap(14, 14))
        ic_eye.setStyleSheet("background: transparent; border: none;")
        txt_hidden = f"Alerta: micro-texto oculto detectado ({len(report.get('hidden_text_samples', []))})" if has_hidden else "Sin micro-texto oculto"
        lbl_hidden = QLabel(f"<b>Texto Oculto:</b> {txt_hidden}")
        lbl_hidden.setStyleSheet(f"color: {'#EF4444' if has_hidden else '#10B981'}; font-size: 8.5pt; background: transparent; border: none;")

        ic_clone = QLabel()
        ic_clone.setPixmap(get_icon("fa5s.clone", color="#EAB308" if dup_count > 0 else "#10B981").pixmap(14, 14))
        ic_clone.setStyleSheet("background: transparent; border: none;")
        txt_dup = f"{dup_count} párrafos idénticos repetidos" if dup_count > 0 else "Sin duplicados anómalos"
        lbl_dup = QLabel(f"<b>Duplicados:</b> {txt_dup}")
        lbl_dup.setStyleSheet(f"color: {'#EAB308' if dup_count > 0 else '#10B981'}; font-size: 8.5pt; background: transparent; border: none;")

        row_anom.addWidget(ic_eye)
        row_anom.addWidget(lbl_hidden)
        row_anom.addSpacing(16)
        row_anom.addWidget(ic_clone)
        row_anom.addWidget(lbl_dup)
        row_anom.addStretch()
        card_layout.addLayout(row_anom)

        self.report_layout.addWidget(card)
        self.report_container.show()

    def attach_result_actions(self, output_path: str):
        """Muestra los botones de Abrir Archivo, Abrir Carpeta y Continuar en..."""
        self.prog_bar.hide()
        self.actions_widget.show()

        # Limpiar acciones anteriores si las hubiese
        while self.actions_row.count() > 0:
            it = self.actions_row.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        is_folder = os.path.isdir(output_path)

        # Botón Abrir Archivo / Carpeta
        btn_open = QPushButton("Abrir Carpeta" if is_folder else "Abrir Archivo")
        btn_open.setIcon(get_icon("fa5s.folder-open" if is_folder else "fa5s.file-pdf", color="#FFFFFF"))
        btn_open.setFixedHeight(30)
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.setStyleSheet(f"""
            QPushButton {{
                background-color: #203830;
                border: 1px solid {ACCENT};
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 8.5pt;
                padding: 4px 10px;
            }}
            QPushButton:hover {{
                background-color: #2B4E43;
            }}
        """)
        btn_open.clicked.connect(lambda: self._open_file_or_dir(output_path))
        self.actions_row.addWidget(btn_open)

        # Botón Revelar en Explorador
        btn_folder = QPushButton("Mostrar en Explorador")
        btn_folder.setIcon(get_icon("fa5s.search-location", color=ACCENT))
        btn_folder.setFixedHeight(30)
        btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_folder.setStyleSheet("""
            QPushButton {{
                background-color: #242628;
                border: 1px solid #3D3D3F;
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 8.5pt;
                padding: 4px 10px;
            }}
            QPushButton:hover {{
                background-color: #33363A;
            }}
        """)
        btn_folder.clicked.connect(lambda: self._open_folder(output_path))
        self.actions_row.addWidget(btn_folder)

        # Menú Continuar en...
        btn_cont = QPushButton("Continuar en...")
        btn_cont.setIcon(get_icon("fa5s.share-square", color=ACCENT))
        btn_cont.setFixedHeight(30)
        btn_cont.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cont.setStyleSheet(f"""
            QPushButton {{
                background-color: #242628;
                border: 1px solid #3D3D3F;
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 8.5pt;
                padding: 4px 10px;
            }}
            QPushButton:hover {{
                border-color: {ACCENT};
            }}
        """)
        menu = QMenu(self)
        tools = [
            ("editor",   "fa5s.edit",                "Editor Visual", TOOL_COLORS.get("editor", "#06B6D4")),
            ("compress", "fa5s.compress-arrows-alt", "Comprimir PDF", TOOL_COLORS.get("compress", "#EF4444")),
            ("security", "fa5s.lock",                "Seguridad",     TOOL_COLORS.get("security", "#EAB308")),
            ("convert",  "fa5s.exchange-alt",        "Conversiones",  TOOL_COLORS.get("convert", "#10B981")),
            ("organize", "fa5s.th-large",            "Organizar",     TOOL_COLORS.get("organize", "#8B5CF6")),
        ]
        for tid, ticon, tlabel, tcolor in tools:
            act = menu.addAction(get_icon(ticon, color=tcolor), tlabel)
            act.triggered.connect(lambda _, t=tid: pipeline_manager.transfer_to_tool(t, output_path))
        btn_cont.setMenu(menu)
        self.actions_row.addWidget(btn_cont)

        self.actions_row.addStretch()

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
# PANEL PRINCIPAL DEL ASISTENTE IA
# ──────────────────────────────────────────────────────────────────────────────

class AIChatPanel(QWidget):
    """Panel de Asistente IA 100% Offline con procesamiento NLU omnipresente."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._nlu = LocalNLUEngine()
        self._worker: Optional[PDFWorker] = None
        self._active_ai_bubble: Optional[AIMessageBubble] = None

        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 18, 24, 18)
        main_layout.setSpacing(10)

        # ── Encabezado ──
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title_line = QHBoxLayout()
        title_line.setSpacing(10)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.robot", color=ACCENT).pixmap(26, 26))
        title = QLabel("Asistente IA")
        title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        title_line.addWidget(icon_title)
        title_line.addWidget(title)
        title_line.addStretch()

        subtitle = QLabel(
            "Automatización omnipresente mediante comandos en lenguaje natural en español. Rápido, privado y 100% offline."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;")
        title_box.addLayout(title_line)
        title_box.addWidget(subtitle)
        header_row.addLayout(title_box, 1)

        # Botones de cabecera
        self.btn_load_file = QPushButton("Cargar PDF")
        self.btn_load_file.setIcon(get_icon("fa5s.folder-open", color=ACCENT))
        self.btn_load_file.setFixedHeight(38)
        self.btn_load_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_load_file.clicked.connect(self._choose_file)

        self.btn_clear_chat = QPushButton("Limpiar Chat")
        self.btn_clear_chat.setIcon(get_icon("fa5s.broom", color="#ABABAB"))
        self.btn_clear_chat.setFixedHeight(38)
        self.btn_clear_chat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_chat.clicked.connect(self._clear_chat)

        header_row.addWidget(self.btn_load_file)
        header_row.addWidget(self.btn_clear_chat)
        main_layout.addLayout(header_row)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {ACCENT}44; max-height: 1px;")
        main_layout.addWidget(sep)

        # ── Barra de Archivo Activo ──
        self.file_banner = QFrame()
        self.file_banner.setStyleSheet(f"""
            QFrame {{
                background-color: #172420;
                border: 1px solid {ACCENT}55;
                border-radius: 8px;
            }}
        """)
        fb_layout = QHBoxLayout(self.file_banner)
        fb_layout.setContentsMargins(12, 6, 12, 6)
        fb_layout.setSpacing(10)

        self.fb_icon = QLabel()
        self.fb_icon.setPixmap(get_icon("fa5s.file-pdf", color=ACCENT).pixmap(18, 18))
        self.fb_icon.setStyleSheet("background: transparent; border: none;")
        self.lbl_file_name = QLabel("Ningún archivo PDF cargado actualmente.")
        self.lbl_file_name.setStyleSheet("color: #FFFFFF; font-size: 9pt; font-weight: 600; background: transparent; border: none;")
        self.lbl_file_details = QLabel("(Selecciona uno para empezar o escribe un comando)")
        self.lbl_file_details.setStyleSheet("color: #9CA3AF; font-size: 8.5pt; background: transparent; border: none;")

        self.btn_remove_file = QToolButton()
        self.btn_remove_file.setIcon(get_icon("fa5s.times", color="#EF4444"))
        self.btn_remove_file.setToolTip("Quitar archivo adjunto")
        self.btn_remove_file.setFixedSize(24, 24)
        self.btn_remove_file.setStyleSheet("background: transparent; border: none;")
        self.btn_remove_file.clicked.connect(self._remove_file)
        self.btn_remove_file.hide()

        fb_layout.addWidget(self.fb_icon)
        fb_layout.addWidget(self.lbl_file_name)
        fb_layout.addWidget(self.lbl_file_details)
        fb_layout.addStretch()
        fb_layout.addWidget(self.btn_remove_file)
        main_layout.addWidget(self.file_banner)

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

        # ── Chips de Sugerencias Rápidas Expandidos ──
        chips_box = QVBoxLayout()
        chips_box.setSpacing(5)
        lbl_chips = QLabel("Acciones sugeridas:")
        lbl_chips.setStyleSheet("color: #9CA3AF; font-size: 8pt; font-weight: 600; background: transparent; border: none;")
        chips_box.addWidget(lbl_chips)

        # Fila 1 de sugerencias
        chips_row_1 = QHBoxLayout()
        chips_row_1.setSpacing(6)
        suggestions_1 = [
            ("Resaltar montos y fechas",     "fa5s.highlighter",         "resalta los montos en verde y enmarca las fechas en azul"),
            ("Subrayar emails en rojo",      "fa5s.envelope",            "subraya los emails en rojo"),
            ("Censurar cifras en negro",     "fa5s.user-secret",         "censura los montos"),
            ("Auditar Copy-Paste",           "fa5s.search",              "analizar copy paste y metadatos"),
            ("2 páginas en 1 hoja",          "fa5s.columns",             "convertir 2 paginas por hoja"),
        ]
        for label, icon_name, prompt in suggestions_1:
            btn_chip = self._make_chip(label, icon_name, prompt)
            chips_row_1.addWidget(btn_chip)
        chips_row_1.addStretch()
        chips_box.addLayout(chips_row_1)

        # Fila 2 de sugerencias
        chips_row_2 = QHBoxLayout()
        chips_row_2.setSpacing(6)
        suggestions_2 = [
            ("Encriptar con Clave",          "fa5s.lock",                "proteger con contraseña 'Secret2026'"),
            ("Eliminar Páginas",             "fa5s.trash-alt",           "eliminar pagina 2"),
            ("Marca 'CONFIDENCIAL'",         "fa5s.tint",                "marca de agua 'CONFIDENCIAL'"),
            ("Comprimir PDF",                "fa5s.compress-arrows-alt", "comprimir pdf al maximo"),
            ("Convertir a Word",             "fa5s.file-word",           "convertir a word"),
        ]
        for label, icon_name, prompt in suggestions_2:
            btn_chip = self._make_chip(label, icon_name, prompt)
            chips_row_2.addWidget(btn_chip)
        chips_row_2.addStretch()
        chips_box.addLayout(chips_row_2)

        main_layout.addLayout(chips_box)

        # ── Campo de Entrada y Botón de Envío ──
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.txt_input = QLineEdit()
        self.txt_input.setPlaceholderText("Escribe una instrucción (ej: 'analizar copy paste', 'eliminar páginas 2, 4' o 'guardar en C:\\Temp')...")
        self.txt_input.setFixedHeight(42)
        self.txt_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: #242628;
                border: 1px solid #3D3D3F;
                border-radius: 8px;
                color: #FFFFFF;
                font-size: 9.5pt;
                padding: 4px 14px;
            }}
            QLineEdit:focus {{
                border: 1.5px solid {ACCENT};
            }}
        """)
        self.txt_input.returnPressed.connect(self._on_send_clicked)

        self.btn_send = QPushButton("Enviar")
        self.btn_send.setIcon(get_icon("fa5s.paper-plane", color="#000000"))
        self.btn_send.setFixedHeight(42)
        self.btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_send.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: none;
                border-radius: 8px;
                color: #000000;
                font-size: 9.5pt;
                font-weight: 700;
                padding: 6px 18px;
            }}
            QPushButton:hover {{
                background-color: #4ADE80;
            }}
            QPushButton:disabled {{
                background-color: #2A2A2C;
                color: #555558;
            }}
        """)
        self.btn_send.clicked.connect(self._on_send_clicked)

        input_row.addWidget(self.txt_input, 1)
        input_row.addWidget(self.btn_send)
        main_layout.addLayout(input_row)

        # Mensaje de bienvenida inicial de la IA
        self._add_ai_message(
            "¡Hola! Soy tu Agente Conversacional Omnipresente 100% local y offline.\n"
            "Puedo ejecutar cualquier herramienta de PrivatePDF Pro y procesar anotaciones semánticas abiertas mediante comandos en español.\n\n"
            "Ejemplos que puedes probar:\n"
            " • \"Resalta los montos en verde y enmarca las fechas en azul\"\n"
            " • \"Subraya los correos en rojo y censura los montos\"\n"
            " • \"Auditar si tiene copy paste y revisar fuentes\"\n"
            " • \"Extraer todas las imágenes a carpeta\"\n"
            " • \"Proteger con contraseña 'MiClave2026'\"\n"
            " • \"Eliminar páginas 2, 4 y guardar en C:\\Temp\"\n"
            " • \"Pon 2 páginas por hoja (imposición 2-up)\"\n"
            " • \"Rotar 90 grados a la derecha\"\n"
            " • \"Convertir a Word\"",
            intent_badge="Listo para procesar"
        )

        if pipeline_manager.active_file_path and os.path.exists(pipeline_manager.active_file_path):
            self._load_file([pipeline_manager.active_file_path])

    def _make_chip(self, label: str, icon_name: str, prompt: str) -> QPushButton:
        btn = QPushButton(label)
        btn.setIcon(get_icon(icon_name, color=ACCENT))
        btn.setFixedHeight(26)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #202E29;
                border: 1px solid {ACCENT}55;
                border-radius: 13px;
                color: #FFFFFF;
                font-size: 8pt;
                padding: 2px 10px;
            }}
            QPushButton:hover {{
                background-color: #2A423B;
                border-color: {ACCENT};
            }}
        """)
        btn.clicked.connect(lambda _, p=prompt: self._on_chip_clicked(p))
        return btn

    # ──────────────────────────────────────────────────────────────────────────
    # GESTIÓN DE ARCHIVOS
    # ──────────────────────────────────────────────────────────────────────────

    def _choose_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar documento PDF", "", "Archivos PDF (*.pdf)"
        )
        if filepath:
            self._load_file([filepath])

    def _load_file(self, filepaths: list):
        if not filepaths:
            return
        fp = filepaths[0]
        valid, error = validate_pdf_file(fp)
        if not valid:
            QMessageBox.warning(self, "Archivo no válido", error)
            return

        self._current_file = fp
        try:
            doc = fitz.open(fp)
            cnt = doc.page_count
            doc.close()
            size_mb = os.path.getsize(fp) / (1024 * 1024)
            self.lbl_file_name.setText(Path(fp).name)
            self.lbl_file_details.setText(f"• {cnt} páginas • {size_mb:.2f} MB")
            self.btn_remove_file.show()
        except Exception:
            self.lbl_file_name.setText(Path(fp).name)
            self.lbl_file_details.setText("")
            self.btn_remove_file.show()

    def _remove_file(self):
        self._current_file = None
        self.lbl_file_name.setText("Ningún archivo PDF cargado actualmente.")
        self.lbl_file_details.setText("(Selecciona uno para empezar o escribe un comando)")
        self.btn_remove_file.hide()

    # ──────────────────────────────────────────────────────────────────────────
    # INTERACCIÓN DEL CHAT
    # ──────────────────────────────────────────────────────────────────────────

    def _on_chip_clicked(self, prompt: str):
        self.txt_input.setText(prompt)
        if self._current_file:
            self._on_send_clicked()
        else:
            self.txt_input.setFocus()

    def _clear_chat(self):
        while self.chat_layout.count() > 0:
            item = self.chat_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self._add_ai_message(
            "Conversación reiniciada. ¿En qué puedo ayudarte hoy?",
            intent_badge="Listo"
        )

    def _add_user_message(self, text: str, attached_file: Optional[str] = None):
        row = QHBoxLayout()
        row.addStretch()
        bubble = UserMessageBubble(text, attached_file=attached_file)
        bubble.setMaximumWidth(680)
        row.addWidget(bubble)
        self.chat_layout.addLayout(row)
        self._scroll_to_bottom()

    def _add_ai_message(self, text: str, intent_badge: Optional[str] = None) -> AIMessageBubble:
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
    # PROCESAMIENTO Y EJECUCIÓN NLU
    # ──────────────────────────────────────────────────────────────────────────

    def _on_send_clicked(self):
        query = self.txt_input.text().strip()
        if not query:
            return

        self.txt_input.clear()
        self._add_user_message(query, attached_file=self._current_file)

        # Analizar intención con el motor NLU
        result = self._nlu.parse(query)

        # Si no hay archivo cargado
        if not self._current_file:
            self._add_ai_message(
                f"{result.explanation}\n\n"
                "⚠️ Para poder ejecutar esta acción, por favor carga un documento PDF primero "
                "usando el botón 'Cargar PDF' o arrastrando el archivo a la ventana.",
                intent_badge=result.intent if result.intent != "UNKNOWN" else "Atención"
            )
            return

        # Si la intención no fue reconocida
        if result.intent == "UNKNOWN":
            self._add_ai_message(result.explanation, intent_badge="Consulta no reconocida")
            return

        # Confirmar y comenzar procesamiento
        ai_bubble = self._add_ai_message(
            f"Entendido: {result.explanation}\nProcesando el documento '{Path(self._current_file).name}'...",
            intent_badge=f"Ejecutando: {result.intent}"
        )
        ai_bubble.show_progress(10)
        self._active_ai_bubble = ai_bubble

        self.btn_send.setEnabled(False)

        # Lanzar tarea en segundo plano con PDFWorker
        self._worker = PDFWorker(
            execute_nlu_action,
            result,
            self._current_file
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

    def _on_worker_finished(self, success: bool, output_or_err: str, result: NLUResult):
        self.btn_send.setEnabled(True)

        if not success:
            if self._active_ai_bubble:
                self._active_ai_bubble.set_status_text(
                    f"Ocurrió un error al procesar el documento:\n{output_or_err}\n\n"
                    "Por favor verifica que el archivo no esté protegido o bloqueado por otra aplicación."
                )
            return

        # Caso especial 1: Auditoría e Inspección de Copy-Paste
        if result.intent == "COPYPASTE_INSPECTOR":
            try:
                report_dict = json.loads(output_or_err)
                HistoryRepository().add_record(
                    tool_id="ai_assistant",
                    input_path=self._current_file,
                    output_path=self._current_file,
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
                    input_path=self._current_file,
                    output_path=out_p,
                    status="SUCCESS"
                )
                if os.path.isfile(out_p):
                    pipeline_manager.set_active_file(out_p)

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

        out_p = output_or_err

        # Registrar en HistoryRepository
        HistoryRepository().add_record(
            tool_id="ai_assistant",
            input_path=self._current_file,
            output_path=out_p,
            status="SUCCESS"
        )

        # Actualizar PipelineManager si es un archivo individual
        if os.path.isfile(out_p):
            pipeline_manager.set_active_file(out_p)

        # Caso especial 2: Extracción de imágenes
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
