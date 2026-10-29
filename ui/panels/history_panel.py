from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Historial y Auditoría Local para SupraPDF Studio (v1.0.2 Verdant).
Color de herramienta: Gris Slate (#64748B).
Muestra registros de base de datos SQLite con tamaño ahorrado, accesos directos y continuidad de pipeline.
"""

import os
import subprocess
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame, QScrollArea,
    QSizePolicy, QMenu
)
from PySide6.QtCore import Qt, QUrl, QSize
from PySide6.QtGui import QDesktopServices, QAction, QColor
import qtawesome as qta

from utils.theme import get_icon, TOOL_COLORS, COLORS, get_resolved_theme, theme_manager, configure_floating_menu
from utils.helpers import format_file_size
from core.history_repository import history_repo
from core.pipeline_manager import pipeline_manager
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("history", "#64748B")  # Gris Slate


class HistoryPanel(BasePanel):
    """Panel para visualizar y gestionar el historial local de operaciones."""

    TOOL_NAMES = {
        "merge":    ("Unir PDFs",      "fa5s.link",                TOOL_COLORS.get("merge", "#22C55E")),
        "split":    ("Dividir PDF",    "fa5s.cut",                 TOOL_COLORS.get("split", "#22C55E")),
        "compress": ("Comprimir PDF",  "fa5s.compress-arrows-alt", TOOL_COLORS.get("compress", "#22C55E")),
        "security": ("Seguridad",      "fa5s.lock",                TOOL_COLORS.get("security", "#22C55E")),
        "organize": ("Organizar",      "fa5s.th-large",            TOOL_COLORS.get("organize", "#22C55E")),
        "convert":  ("Conversiones",   "fa5s.exchange-alt",        TOOL_COLORS.get("convert", "#22C55E")),
        "editor":   ("Editor Visual",  "fa5s.edit",                TOOL_COLORS.get("editor", "#06B6D4")),
        "ai_chat":  ("Agente IA",      "fa5s.robot",               TOOL_COLORS.get("ai_chat", "#22C55E")),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_history()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del historial al cambiar el idioma."""
        self.lbl_title.setText(tr("panels.history.title", "Historial de Operaciones"))
        self.lbl_subtitle.setText(tr("panels.history.subtitle", "Registro local y privado de todas las operaciones realizadas."))
        self.btn_clear.setText(tr("buttons.clear", "Limpiar Historial"))

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del historial según el tema."""
        if mode == "light":
            self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #64748B; background: transparent; border: none;")
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #E2E8F0; max-height: 1px; border: none;")
            if hasattr(self, "lbl_stats"):
                self.lbl_stats.setStyleSheet("color: #64748B; font-size: 9pt; font-weight: 600;")
            if hasattr(self, "btn_refresh"):
                self.btn_refresh.setStyleSheet("""
                    QPushButton {
                        background-color: #F1F5F9;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        color: #0F172A;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 500;
                        padding: 6px 16px;
                        min-height: 34px;
                    }
                    QPushButton:hover {
                        border-color: #22C55E;
                        background-color: #E2E8F0;
                    }
                """)
            if hasattr(self, "table"):
                self.table.setStyleSheet(f"""
                    QTableWidget {{
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 10px;
                        gridline-color: transparent;
                    }}
                    QHeaderView::section {{
                        background-color: #F8FAFC;
                        color: #475569;
                        padding: 10px 8px;
                        border: none;
                        border-bottom: 1px solid #CBD5E1;
                        font-size: 9pt;
                        font-weight: 600;
                    }}
                    QTableWidget::item {{
                        padding: 8px;
                        color: #0F172A;
                        border-bottom: 1px solid #F1F5F9;
                    }}
                    QTableWidget::item:selected {{
                        background-color: {ACCENT}22;
                    }}
                """)
        else:
            self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;")
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
            if hasattr(self, "lbl_stats"):
                self.lbl_stats.setStyleSheet("color: #ABABAB; font-size: 9pt; font-weight: 600;")
            if hasattr(self, "btn_refresh"):
                self.btn_refresh.setStyleSheet("""
                    QPushButton {
                        background-color: #202023;
                        border: 1px solid #27272A;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                        font-size: 13px;
                        font-weight: 500;
                        padding: 6px 16px;
                        min-height: 34px;
                    }
                    QPushButton:hover {
                        border-color: #22C55E;
                        background-color: #27272A;
                    }
                """)
            if hasattr(self, "table"):
                self.table.setStyleSheet(f"""
                    QTableWidget {{
                        background-color: #242426;
                        border: 1px solid #38383B;
                        border-radius: 10px;
                        gridline-color: transparent;
                    }}
                    QHeaderView::section {{
                        background-color: #1C1C1E;
                        color: #ABABAB;
                        padding: 10px 8px;
                        border: none;
                        border-bottom: 1px solid #38383B;
                        font-size: 9pt;
                        font-weight: 600;
                    }}
                    QTableWidget::item {{
                        padding: 8px;
                        color: #FFFFFF;
                        border-bottom: 1px solid #2C2C2E;
                    }}
                    QTableWidget::item:selected {{
                        background-color: {ACCENT}33;
                    }}
                """)
        if hasattr(self, "table"):
            self.load_history()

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
        icon_title.setPixmap(get_icon("fa5s.history", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.history.title", "Historial de Operaciones"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        # Botones de cabecera
        self.btn_refresh = QPushButton(tr("buttons.refresh", "Actualizar"))
        self.btn_refresh.setIcon(get_icon("fa5s.sync-alt", color="#ABABAB"))
        self.btn_refresh.setMinimumHeight(34)
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.setStyleSheet("""
            QPushButton {
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 6px 16px;
                min-height: 34px;
            }
            QPushButton:hover {
                border-color: #22C55E;
                background-color: #27272A;
            }
        """)
        self.btn_refresh.clicked.connect(self.load_history)

        self.btn_clear = QPushButton(tr("buttons.clear", "Limpiar Historial"))
        self.btn_clear.setIcon(get_icon("fa5s.trash-alt", color="#EF4444"))
        self.btn_clear.setMinimumHeight(34)
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setObjectName("btn_danger")
        self.btn_clear.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: 1px solid #EF4444;
                border-radius: 6px;
                color: #EF4444;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 6px 16px;
                min-height: 34px;
            }
            QPushButton:hover {
                background-color: #EF4444;
                color: #FFFFFF;
            }
        """)
        self.btn_clear.clicked.connect(self._confirm_clear_history)

        header_row.addWidget(self.btn_refresh)
        header_row.addWidget(self.btn_clear)
        layout.addLayout(header_row)

        self.lbl_subtitle = QLabel(tr("panels.history.subtitle", "Registro local y auditoría privada de documentos procesados con acceso rápido a archivos generados."))
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;")
        layout.addWidget(self.lbl_subtitle)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(self.sep)

        # Contador de registros
        self.lbl_stats = QLabel(tr("panels.history.loading", "Cargando historial..."))
        self.lbl_stats.setStyleSheet("color: #ABABAB; font-size: 9pt; font-weight: 600;")
        layout.addWidget(self.lbl_stats)

        # === Tabla de Historial ===
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            tr("panels.history.col_datetime", "Fecha y Hora"), tr("panels.history.col_tool", "Herramienta"), tr("panels.history.col_file", "Archivo Resultado"), tr("panels.history.col_size", "Tamaño / Ahorro"), tr("panels.history.col_status", "Estado"), tr("panels.history.col_actions", "Acciones")
        ])
        self.table.setMinimumHeight(350)
        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: #242426;
                border: 1px solid #38383B;
                border-radius: 10px;
                gridline-color: transparent;
            }}
            QHeaderView::section {{
                background-color: #1C1C1E;
                color: #ABABAB;
                padding: 10px 8px;
                border: none;
                border-bottom: 1px solid #38383B;
                font-size: 9pt;
                font-weight: 600;
            }}
            QTableWidget::item {{
                padding: 8px;
                color: #FFFFFF;
                border-bottom: 1px solid #2C2C2E;
            }}
            QTableWidget::item:selected {{
                background-color: {ACCENT}33;
            }}
        """)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table, 1)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def showEvent(self, event):
        super().showEvent(event)
        self.load_history()

    def load_history(self):
        """Carga los registros de la base de datos SQLite en la tabla."""
        records = history_repo.get_history(limit=100)
        self.table.setRowCount(0)
        self.lbl_stats.setText(f"Operaciones registradas: {len(records)}")

        for row_idx, r in enumerate(records):
            self.table.insertRow(row_idx)

            # 0. Fecha y hora
            dt_str = r.get("timestamp", "")
            item_date = QTableWidgetItem(dt_str)
            item_date.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 0, item_date)

            # 1. Herramienta
            tid = r.get("tool_id", "generic")
            tname, ticon, tcolor = self.TOOL_NAMES.get(tid, ("Operación", "fa5s.cog", ACCENT))
            item_tool = QTableWidgetItem(f" {tname}")
            item_tool.setIcon(get_icon(ticon, color=tcolor))
            self.table.setItem(row_idx, 1, item_tool)

            # 2. Archivo Resultado
            out_p = r.get("output_path", "") or r.get("input_path", "")
            base_name = os.path.basename(out_p) if out_p else "—"
            item_file = QTableWidgetItem(base_name)
            item_file.setToolTip(out_p)
            self.table.setItem(row_idx, 2, item_file)

            # 3. Tamaño / Ahorro
            sb = r.get("file_size_before", 0) or 0
            sa = r.get("file_size_after", 0) or 0
            if sa > 0 and sb > 0 and sa < sb:
                saving_pct = int((1.0 - (sa / sb)) * 100)
                size_str = f"{format_file_size(sa)} (-{saving_pct}%)"
            elif sa > 0:
                size_str = format_file_size(sa)
            elif sb > 0:
                size_str = format_file_size(sb)
            else:
                size_str = "—"
            item_size = QTableWidgetItem(size_str)
            item_size.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 3, item_size)

            # 4. Estado
            status = r.get("status", "SUCCESS")
            item_status = QTableWidgetItem("Completado" if status == "SUCCESS" else "Fallo")
            item_status.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if status == "SUCCESS":
                item_status.setForeground(QColor("#22C55E"))
            else:
                item_status.setForeground(QColor("#EF4444"))
            self.table.setItem(row_idx, 4, item_status)

            # 5. Acciones
            actions_cell = QWidget()
            actions_cell.setStyleSheet("background: transparent; border: none;")
            actions_layout = QHBoxLayout(actions_cell)
            actions_layout.setContentsMargins(4, 2, 4, 2)
            actions_layout.setSpacing(6)
            actions_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            mode = get_resolved_theme()
            action_btn_qss = """
                QPushButton {
                    background-color: #F1F5F9;
                    border: 1px solid #CBD5E1;
                    border-radius: 6px;
                    padding: 0px;
                    margin: 0px;
                    min-width: 32px;
                    max-width: 32px;
                    min-height: 32px;
                    max-height: 32px;
                }
                QPushButton:hover {
                    border-color: #22C55E;
                    background-color: #E2E8F0;
                }
                QPushButton::menu-indicator {
                    image: none;
                    width: 0px;
                }
            """ if mode == "light" else """
                QPushButton {
                    background-color: #2C2C2E;
                    border: 1px solid #3D3D3F;
                    border-radius: 6px;
                    padding: 0px;
                    margin: 0px;
                    min-width: 32px;
                    max-width: 32px;
                    min-height: 32px;
                    max-height: 32px;
                }
                QPushButton:hover {
                    border-color: #22C55E;
                    background-color: #38383B;
                }
                QPushButton::menu-indicator {
                    image: none;
                    width: 0px;
                }
            """

            if out_p and os.path.exists(out_p):
                btn_open = QPushButton()
                btn_open.setIcon(get_icon("fa5s.external-link-alt", color="#22C55E"))
                btn_open.setIconSize(QSize(16, 16))
                btn_open.setToolTip(tr("panels.history.tooltip_open", "Abrir archivo o carpeta"))
                btn_open.setFixedSize(32, 32)
                btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_open.setStyleSheet(action_btn_qss)
                btn_open.clicked.connect(lambda _, p=out_p: self._open_path(p))
                actions_layout.addWidget(btn_open, 0, Qt.AlignmentFlag.AlignVCenter)

                # Si es un PDF, botón de continuidad
                if out_p.lower().endswith(".pdf"):
                    btn_cont = QPushButton()
                    cont_icon_col = "#334155" if mode == "light" else "#22C55E"
                    btn_cont.setIcon(get_icon("fa5s.share", color=cont_icon_col))
                    btn_cont.setIconSize(QSize(16, 16))
                    btn_cont.setToolTip(tr("panels.history.tooltip_continue", "Continuar procesando en otra herramienta..."))
                    btn_cont.setFixedSize(32, 32)
                    btn_cont.setCursor(Qt.CursorShape.PointingHandCursor)
                    btn_cont.setStyleSheet(action_btn_qss)
                    self._attach_continuity_menu(btn_cont, out_p)
                    actions_layout.addWidget(btn_cont, 0, Qt.AlignmentFlag.AlignVCenter)

            self.table.setRowHeight(row_idx, 46)
            self.table.setCellWidget(row_idx, 5, actions_cell)

    def _attach_continuity_menu(self, btn: QPushButton, file_path: str):
        """Asigna un menú contextual de continuidad para enviar el archivo a otra herramienta."""
        menu = QMenu(self)
        configure_floating_menu(menu)

        targets = [
            ("editor",   "Editor Visual",     "fa5s.edit",                TOOL_COLORS.get("editor", "#06B6D4")),
            ("organize", "Organizar Páginas", "fa5s.th-large",            TOOL_COLORS.get("organize", "#22C55E")),
            ("compress", "Comprimir PDF",     "fa5s.compress-arrows-alt", TOOL_COLORS.get("compress", "#22C55E")),
            ("split",    "Dividir PDF",       "fa5s.cut",                 TOOL_COLORS.get("split", "#22C55E")),
            ("security", "Seguridad",         "fa5s.lock",                TOOL_COLORS.get("security", "#22C55E")),
            ("ai_chat",  "Agente IA",         "fa5s.robot",               TOOL_COLORS.get("ai_chat", "#22C55E")),
        ]

        for tool_id, label, icon_name, color in targets:
            action = QAction(get_icon(icon_name, color=color), label, self)
            action.triggered.connect(lambda checked, tid=tool_id, p=file_path: pipeline_manager.transfer_to_tool(tid, p))
            menu.addAction(action)

        btn.setMenu(menu)

    def _open_path(self, path: str):
        """Abre el archivo con su aplicación predeterminada o la carpeta."""
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, tr("dialogs.warning", "Aviso"), tr("panels.history.file_not_found", "El archivo ya no existe en la ruta registrada."))
            return
        try:
            os.startfile(os.path.normpath(path))
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _confirm_clear_history(self):
        reply = QMessageBox.question(
            self,
            "Limpiar Historial",
            "¿Estás seguro de que deseas eliminar todos los registros de auditoría?\nEsta acción no eliminará tus archivos en disco.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            history_repo.clear_history()
            self.load_history()
