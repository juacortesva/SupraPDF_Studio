from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Historial y Auditoría Local para SupraPDF Studio (v1.1.0 Onyx).
Muestra registros de base de datos SQLite con tamaño ahorrado, accesos directos y continuidad de pipeline.
"""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame,
    QSizePolicy, QAbstractItemView
)
from PySide6.QtCore import Qt, QUrl, QSize, Signal
from PySide6.QtGui import QDesktopServices, QColor

from utils.theme import (
    get_icon, get_resolved_theme, get_theme_tokens, theme_manager
)
from utils.tool_catalog import build_continue_menu, get_tool_meta, get_tool_label
from utils.helpers import format_file_size
from core.history_repository import history_repo
from core.pipeline_manager import pipeline_manager
from core.i18n import tr, i18n


class HistoryPanel(BasePanel):
    """Panel para visualizar y gestionar el historial local de operaciones."""

    history_cleared = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load_history()
        i18n.language_changed.connect(self.retranslate_ui)
        self.update_theme(get_resolved_theme())

    def _table_headers(self) -> list[str]:
        return [
            tr("panels.history.col_datetime", "Fecha y Hora"),
            tr("panels.history.col_tool", "Herramienta"),
            tr("panels.history.col_file", "Archivo Resultado"),
            tr("panels.history.col_size", "Tamaño / Ahorro"),
            tr("panels.history.col_status", "Estado"),
            tr("panels.history.col_actions", "Acciones"),
        ]

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos, cabeceras y filas del historial al cambiar el idioma."""
        self.lbl_title.setText(tr("panels.history.title", "Historial y Auditoría Local"))
        self.lbl_subtitle.setText(
            tr("panels.history.subtitle", "Registro local y privado de todas las operaciones realizadas.")
        )
        self.btn_refresh.setText(tr("buttons.refresh", "Actualizar"))
        self.btn_clear.setText(tr("panels.history.btn_clear", "Limpiar Historial"))
        if hasattr(self, "lbl_empty_state"):
            self.lbl_empty_state.setText(
                tr("panels.history.empty_state", "No hay operaciones registradas en el historial.")
            )
        if hasattr(self, "table"):
            self.table.setHorizontalHeaderLabels(self._table_headers())
            self.load_history()

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del historial según los tokens neutros Onyx del tema."""
        tokens = get_theme_tokens(mode)
        is_light = mode == "light"
        title_col = tokens.text_primary
        accent_col = tokens.accent
        sub_col = tokens.text_secondary
        sep_col = tokens.border_subtle

        if hasattr(self, "icon_title"):
            self.icon_title.setPixmap(get_icon("fa5s.history", color=accent_col).pixmap(26, 26))
        if hasattr(self, "lbl_title"):
            self.lbl_title.setStyleSheet(
                f"font-size: 19pt; font-weight: 700; color: {title_col}; background: transparent; border: none;"
            )
        self.lbl_subtitle.setStyleSheet(
            f"font-size: 9.5pt; color: {sub_col}; background: transparent; border: none;"
        )
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        if hasattr(self, "lbl_stats"):
            self.lbl_stats.setStyleSheet(
                f"color: {sub_col}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
            )
        if hasattr(self, "lbl_empty_state"):
            empty_bg = "#F8FAFC" if is_light else "#18181B"
            empty_bdr = "#CBD5E1" if is_light else tokens.border_subtle
            self.lbl_empty_state.setStyleSheet(
                f"color: {sub_col}; font-size: 9pt; font-weight: 500; "
                f"background-color: {empty_bg}; border: 1px dashed {empty_bdr}; "
                f"border-radius: 8px; padding: 12px 16px;"
            )
        if hasattr(self, "btn_refresh"):
            ref_bg = "#F1F5F9" if is_light else "#202023"
            ref_bdr = "#CBD5E1" if is_light else tokens.border_subtle
            ref_hov = "#E2E8F0" if is_light else "#27272A"
            self.btn_refresh.setIcon(get_icon("fa5s.sync-alt", color=sub_col))
            self.btn_refresh.setStyleSheet(f"""
                QPushButton {{
                    background-color: {ref_bg};
                    border: 1px solid {ref_bdr};
                    border-radius: 6px;
                    color: {tokens.text_primary};
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    font-weight: 500;
                    padding: 6px 16px;
                    min-height: 34px;
                }}
                QPushButton:hover {{
                    border-color: {accent_col};
                    background-color: {ref_hov};
                }}
            """)
        if hasattr(self, "table"):
            tbl_bg = tokens.bg_table
            tbl_bdr = "#CBD5E1" if is_light else tokens.border_subtle
            hdr_bg = "#F8FAFC" if is_light else tokens.bg_table_alt
            row_bdr = "#F1F5F9" if is_light else tokens.border_subtle
            sel_bg = "#DCFCE7" if is_light else "#143D2A"
            sel_txt = "#15803D" if is_light else tokens.text_primary
            self.table.setStyleSheet(f"""
                QTableWidget {{
                    background-color: {tbl_bg};
                    border: 1px solid {tbl_bdr};
                    border-radius: 10px;
                    gridline-color: transparent;
                }}
                QHeaderView::section {{
                    background-color: {hdr_bg};
                    color: {sub_col};
                    padding: 10px 8px;
                    border: none;
                    border-bottom: 1px solid {tbl_bdr};
                    font-size: 9pt;
                    font-weight: 600;
                }}
                QTableWidget::item {{
                    padding: 8px;
                    color: {tokens.text_primary};
                    border-bottom: 1px solid {row_bdr};
                }}
                QTableWidget::item:selected {{
                    background-color: {sel_bg};
                    color: {sel_txt};
                }}
            """)
            self.load_history()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(14)

        tokens = get_theme_tokens()

        # === Encabezado ===
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        self.icon_title = QLabel()
        self.icon_title.setPixmap(get_icon("fa5s.history", color=tokens.accent).pixmap(26, 26))
        self.icon_title.setStyleSheet("background: transparent; border: none;")
        self.lbl_title = QLabel(tr("panels.history.title", "Historial y Auditoría Local"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {tokens.text_primary}; background: transparent; border: none;"
        )
        header_row.addWidget(self.icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        # Botones de cabecera
        self.btn_refresh = QPushButton(tr("buttons.refresh", "Actualizar"))
        self.btn_refresh.setIcon(get_icon("fa5s.sync-alt", color=tokens.text_secondary))
        self.btn_refresh.setMinimumHeight(34)
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.load_history)

        self.btn_clear = QPushButton(tr("panels.history.btn_clear", "Limpiar Historial"))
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

        self.lbl_subtitle = QLabel(
            tr("panels.history.subtitle", "Registro local y privado de todas las operaciones realizadas.")
        )
        self.lbl_subtitle.setWordWrap(True)
        layout.addWidget(self.lbl_subtitle)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(self.sep)

        # Contador de registros
        self.lbl_stats = QLabel(tr("panels.history.loading", "Cargando historial..."))
        layout.addWidget(self.lbl_stats)

        # Estado vacío (visible únicamente cuando no hay registros)
        self.lbl_empty_state = QLabel(
            tr("panels.history.empty_state", "No hay operaciones registradas en el historial.")
        )
        self.lbl_empty_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty_state.setVisible(False)
        layout.addWidget(self.lbl_empty_state)

        # === Tabla de Historial (sin QScrollArea anidado: la tabla hace scroll nativo y se expande) ===
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(self._table_headers())
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.setMinimumHeight(160)
        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)

        header = self.table.horizontalHeader()
        header.setMinimumSectionSize(72)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 108)

        layout.addWidget(self.table, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.load_history()

    def load_history(self):
        """Carga los registros de la base de datos SQLite en la tabla."""
        records = history_repo.get_history(limit=100)
        self.table.setRowCount(0)
        self.lbl_stats.setText(
            tr("panels.history.ops_registered", "Operaciones registradas: {n}").format(n=len(records))
        )
        if hasattr(self, "lbl_empty_state"):
            self.lbl_empty_state.setVisible(len(records) == 0)

        mode = get_resolved_theme()
        tokens = get_theme_tokens(mode)
        is_light = mode == "light"
        action_btn_bg = "#F1F5F9" if is_light else "#27272A"
        action_btn_bdr = "#CBD5E1" if is_light else "#38383B"
        action_btn_hov = "#E2E8F0" if is_light else "#38383B"
        action_btn_qss = f"""
            QPushButton {{
                background-color: {action_btn_bg};
                border: 1px solid {action_btn_bdr};
                border-radius: 6px;
                padding: 0px;
                margin: 0px;
            }}
            QPushButton:hover {{
                border-color: {tokens.accent};
                background-color: {action_btn_hov};
            }}
            QPushButton::menu-indicator {{
                image: none;
                width: 0px;
                height: 0px;
            }}
        """

        for row_idx, r in enumerate(records):
            self.table.insertRow(row_idx)

            # 0. Fecha y hora
            dt_str = r.get("timestamp", "")
            item_date = QTableWidgetItem(dt_str)
            item_date.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 0, item_date)

            # 1. Herramienta (vía catálogo compartido con resolución de alias e i18n)
            tid = r.get("tool_id", "generic")
            meta = get_tool_meta(tid)
            tname = get_tool_label(tid)
            ticon = meta.get("icon", "fa5s.file-pdf")
            tcolor = meta.get("color", tokens.accent)
            if tcolor == "#64748B":
                tcolor = tokens.accent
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
            status_text = (
                tr("panels.history.status_completed", "Completado")
                if status == "SUCCESS"
                else tr("panels.history.status_failed", "Fallo")
            )
            item_status = QTableWidgetItem(status_text)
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
            actions_layout.setContentsMargins(0, 0, 0, 0)
            actions_layout.setSpacing(6)
            actions_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            if out_p and os.path.exists(out_p):
                btn_open = QPushButton()
                btn_open.setIcon(get_icon("fa5s.external-link-alt", color="#22C55E"))
                btn_open.setIconSize(QSize(14, 14))
                btn_open.setToolTip(tr("panels.history.tooltip_open", "Abrir archivo o carpeta"))
                btn_open.setFixedSize(30, 30)
                btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_open.setStyleSheet(action_btn_qss)
                btn_open.clicked.connect(lambda _checked=False, p=out_p: self._open_path(p))
                actions_layout.addWidget(btn_open, 0, Qt.AlignmentFlag.AlignCenter)

                # Si es un PDF, botón de continuidad unificado (recientes + ...more)
                if out_p.lower().endswith(".pdf"):
                    btn_cont = QPushButton()
                    cont_icon_col = "#334155" if is_light else "#22C55E"
                    btn_cont.setIcon(get_icon("fa5s.share", color=cont_icon_col))
                    btn_cont.setIconSize(QSize(14, 14))
                    btn_cont.setToolTip(
                        tr("panels.history.tooltip_continue", "Continuar procesando en otra herramienta...")
                    )
                    btn_cont.setFixedSize(30, 30)
                    btn_cont.setCursor(Qt.CursorShape.PointingHandCursor)
                    btn_cont.setStyleSheet(action_btn_qss)
                    self._attach_continuity_menu(btn_cont, out_p)
                    actions_layout.addWidget(btn_cont, 0, Qt.AlignmentFlag.AlignCenter)

            self.table.setRowHeight(row_idx, 48)
            self.table.setCellWidget(row_idx, 5, actions_cell)

    def _attach_continuity_menu(self, btn: QPushButton, file_path: str):
        """Asigna un menú contextual de continuidad unificado (recientes + ...more), parentado al botón para evitar fugas."""
        menu = build_continue_menu(
            btn,
            lambda tid, p=file_path: pipeline_manager.transfer_to_tool(tid, p),
            current_tool_id="history",
        )
        btn.setMenu(menu)

    def _open_path(self, path: str):
        """Abre el archivo con su aplicación predeterminada o la carpeta."""
        if not path or not os.path.exists(path):
            QMessageBox.warning(
                self,
                tr("dialogs.warning", "Aviso"),
                tr("panels.history.file_not_found", "El archivo ya no existe en la ruta registrada."),
            )
            return
        try:
            os.startfile(os.path.normpath(path))
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _confirm_clear_history(self):
        reply = QMessageBox.question(
            self,
            tr("panels.history.clear_confirm_title", "Limpiar Historial"),
            tr(
                "panels.history.clear_confirm_msg",
                "¿Estás seguro de que deseas eliminar todos los registros de auditoría?\n"
                "Esta acción no eliminará tus archivos en disco.",
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            cleared = history_repo.clear_history()
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr("dialogs.error", "Error"),
                tr(
                    "panels.history.clear_error_msg",
                    "No se pudo limpiar el historial de operaciones.\n{error}",
                ).format(error=str(exc)),
            )
            return

        if cleared:
            self.load_history()
            self.history_cleared.emit()
