from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Unión de PDFs (Merge) — v0.5.0-dev.
Color de herramienta: Verde Verdant (#22C55E). Incluye nombramiento inteligente de salida y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QMessageBox, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, QSize, QTimer

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from ui.panels.convert_panel import QueueFileRowWidget
from core.merger import merge_pdfs
from core.settings_manager import settings_manager
from core.worker import PDFWorker
from utils.helpers import format_file_size, validate_pdf_file
from utils.theme import (
    get_icon, TOOL_COLORS, get_accent_button_style,
    get_resolved_theme, get_theme_tokens, theme_manager
)
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS["merge"]  # #22C55E Verde Verdant
ROLE_FILE_SIZE = Qt.ItemDataRole.UserRole + 1


class MergePanel(BasePanel):
    """Panel para unir múltiples PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def update_theme(self, mode: str = None):
        """Actualiza la apariencia del panel de unión para tema claro y oscuro."""
        resolved = get_resolved_theme() if mode is None else mode
        tokens = get_theme_tokens(resolved)
        is_dark = resolved == "dark"
        list_bg = "#1E1E22" if is_dark else tokens.bg_card
        list_bdr = tokens.border_subtle if is_dark else "#CBD5E1"
        item_bg = tokens.bg_card if is_dark else "#F8FAFC"
        list_txt = tokens.text_primary
        sel_bg = "#133A2E" if is_dark else "#DCFCE7"
        sel_txt = tokens.text_primary if is_dark else "#15803D"
        sep_col = tokens.border_subtle

        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        if hasattr(self, "file_list"):
            self.file_list.setStyleSheet(f"""
                QListWidget {{
                    background-color: {list_bg};
                    border: 1px solid {list_bdr};
                    border-radius: 10px;
                    color: {list_txt};
                    padding: 6px;
                }}
                QListWidget:focus {{
                    border-color: {ACCENT};
                }}
                QListWidget::item {{
                    background-color: {item_bg};
                    color: {list_txt};
                    border-radius: 6px;
                    padding: 2px 4px;
                    margin-bottom: 3px;
                }}
                QListWidget::item:selected {{
                    background-color: {sel_bg};
                    border: 1px solid {ACCENT};
                    color: {sel_txt};
                }}
            """)
            for i in range(self.file_list.count()):
                w = self.file_list.itemWidget(self.file_list.item(i))
                if isinstance(w, QueueFileRowWidget):
                    w.update_theme(resolved)
        if hasattr(self, "drop_zone") and hasattr(self.drop_zone, "update_theme"):
            self.drop_zone.update_theme(resolved)
        if hasattr(self, "output_name_bar") and hasattr(self.output_name_bar, "update_theme"):
            self.output_name_bar.update_theme(resolved)
        if hasattr(self, "progress_panel") and hasattr(self.progress_panel, "update_theme"):
            self.progress_panel.update_theme(resolved)

        sq_bg = "#202024" if is_dark else "#F1F5F9"
        sq_bdr = tokens.border_subtle if is_dark else "#CBD5E1"
        sq_hov = "#27272A" if is_dark else "#E2E8F0"
        sq_qss = f"""
            QPushButton {{
                background-color: {sq_bg};
                border: 1px solid {sq_bdr};
                border-radius: 6px;
                padding: 0px;
                margin: 0px;
                min-width: 32px;
                max-width: 32px;
                min-height: 32px;
                max-height: 32px;
            }}
            QPushButton:hover {{
                background-color: {sq_hov};
                border-color: {ACCENT};
            }}
            QPushButton:disabled {{
                background-color: {'#141416' if is_dark else '#F8FAFC'};
                border-color: {sq_bdr};
            }}
        """
        for btn_attr in ("btn_up", "btn_down", "btn_clear"):
            if hasattr(self, btn_attr):
                getattr(self, btn_attr).setStyleSheet(sq_qss)
        if hasattr(self, "btn_clear"):
            clr_col = "#94A3B8" if is_dark else "#334155"
            self.btn_clear.setIcon(get_icon("fa5s.broom", color=clr_col))

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de unión al cambiar de idioma."""
        self.lbl_title.setText(tr("panels.merge.title", "Unir PDFs"))
        self.lbl_subtitle.setText(tr("panels.merge.subtitle", "Combina múltiples archivos PDF en un único documento con el orden deseado."))
        self.btn_merge.setText(tr("buttons.merge_documents", "Unir Documentos"))
        self.btn_up.setToolTip(tr("buttons.move_up", "Mover arriba"))
        self.btn_down.setToolTip(tr("buttons.move_down", "Mover abajo"))
        self.btn_clear.setToolTip(tr("panels.convert.btn_clear_list", "Limpiar lista"))
        if hasattr(self, "list_label"):
            self.list_label.setText(tr("panels.merge.list_label", "Archivos a unir (arrastra para reordenar):"))
        if hasattr(self, "output_name_bar") and hasattr(self.output_name_bar, "lbl_label"):
            self.output_name_bar.lbl_label.setText(tr("panels.merge.output_label", "Nombre del PDF unido:"))
        if hasattr(self, "file_list"):
            for i in range(self.file_list.count()):
                w = self.file_list.itemWidget(self.file_list.item(i))
                if isinstance(w, QueueFileRowWidget):
                    w.retranslate_ui()
        self._update_count()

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
        icon_title.setPixmap(get_icon("fa5s.link", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.merge.title", "Unir PDFs"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.lbl_subtitle = QLabel(tr("panels.merge.subtitle", "Combina múltiples archivos PDF en un único documento con el orden deseado."))
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;"
        )
        layout.addLayout(header_row)
        layout.addWidget(self.lbl_subtitle)

        # Separador neutro corporativo
        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(self.sep)

        # === Zona de Drop ===
        self.drop_zone = DropZone(self, single_file=False, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._add_files)
        layout.addWidget(self.drop_zone)

        # === Lista de archivos + controles ===
        self.list_label = QLabel(tr("panels.merge.list_label", "Archivos a unir (arrastra para reordenar):"))
        self.list_label.setStyleSheet(
            "color: #94A3B8; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.list_label)

        list_row = QHBoxLayout()
        list_row.setSpacing(10)

        self.file_list = QListWidget()
        self.file_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.file_list.setAlternatingRowColors(False)
        self.file_list.setMinimumHeight(140)
        self.file_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.file_list.setStyleSheet(f"""
            QListWidget {{
                background-color: #242628;
                border: 1px solid #27272A;
                border-radius: 10px;
                padding: 4px;
            }}
            QListWidget:focus {{
                border-color: {ACCENT};
            }}
            QListWidget::item:selected {{
                background-color: #133A2E;
                border: 1px solid {ACCENT};
                color: #FFFFFF;
            }}
        """)
        self.file_list.currentRowChanged.connect(self._on_selection_changed)
        self.file_list.model().rowsMoved.connect(self._on_rows_moved)
        list_row.addWidget(self.file_list)

        # Controles de reordenamiento y limpieza global
        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)

        self.btn_up = QPushButton()
        self.btn_up.setIcon(get_icon("fa5s.arrow-up", color=ACCENT))
        self.btn_up.setIconSize(QSize(16, 16))
        self.btn_up.setFixedSize(32, 32)
        self.btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_up.setToolTip(tr("buttons.move_up", "Mover arriba"))
        self.btn_up.clicked.connect(self._move_up)
        self.btn_up.setEnabled(False)

        self.btn_down = QPushButton()
        self.btn_down.setIcon(get_icon("fa5s.arrow-down", color=ACCENT))
        self.btn_down.setIconSize(QSize(16, 16))
        self.btn_down.setFixedSize(32, 32)
        self.btn_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_down.setToolTip(tr("buttons.move_down", "Mover abajo"))
        self.btn_down.clicked.connect(self._move_down)
        self.btn_down.setEnabled(False)

        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(get_icon("fa5s.broom", color="#94A3B8"))
        self.btn_clear.setIconSize(QSize(16, 16))
        self.btn_clear.setFixedSize(32, 32)
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setToolTip(tr("panels.convert.btn_clear_list", "Limpiar lista"))
        self.btn_clear.clicked.connect(self._clear_list)

        btn_col.addWidget(self.btn_up)
        btn_col.addWidget(self.btn_down)
        btn_col.addSpacing(8)
        btn_col.addWidget(self.btn_clear)
        btn_col.addStretch()

        list_row.addLayout(btn_col)
        layout.addLayout(list_row)

        # === Nombramiento inteligente de archivo de salida ===
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Unido.pdf",
            default_ext=".pdf",
            label_text=tr("panels.merge.output_label", "Nombre del PDF unido:"),
            parent=self,
            category="pdf"
        )
        self.output_name_bar.enter_pressed.connect(self._start_merge)
        layout.addWidget(self.output_name_bar)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="merge")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        # === Botón de acción ===
        action_row = QHBoxLayout()

        self.count_label = QLabel(tr("panels.merge.files_selected", "0 archivos seleccionados").format(n=0))
        self.count_label.setStyleSheet(
            "color: #94A3B8; font-size: 9pt; background: transparent; border: none;"
        )

        self.btn_merge = QPushButton(tr("buttons.merge_documents", "Unir Documentos"))
        self.btn_merge.setIcon(get_icon("fa5s.link", color="#FFFFFF"))
        self.btn_merge.setMinimumWidth(180)
        self.btn_merge.setMinimumHeight(44)
        self.btn_merge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_merge.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_merge.clicked.connect(self._start_merge)

        action_row.addWidget(self.count_label)
        action_row.addStretch()
        action_row.addWidget(self.btn_merge)

        layout.addLayout(action_row)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _add_files(self, filepaths: list):
        """Añade archivos a la lista."""
        self.progress_panel.reset()
        self.btn_merge.setEnabled(True)

        for fp in filepaths:
            valid, error = validate_pdf_file(fp)
            if not valid:
                QMessageBox.warning(self, "Archivo inválido", f"{os.path.basename(fp)}: {error}")
                continue

            if error == "ENCRYPTED":
                QMessageBox.warning(
                    self, "Archivo Protegido",
                    f"'{os.path.basename(fp)}' está protegido con contraseña.\n\n"
                    "Por favor descífralo en la pestaña 'Seguridad' antes de unirlo."
                )
                continue

            existing = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                        for i in range(self.file_list.count())]
            if fp not in existing:
                size_str = format_file_size(os.path.getsize(fp))
                item = QListWidgetItem()
                item.setData(Qt.ItemDataRole.UserRole, fp)
                item.setData(ROLE_FILE_SIZE, size_str)
                self.file_list.addItem(item)
                self._attach_row_widget(item)

        self._update_suggested_output_name()
        self._update_count()
        self._on_selection_changed(self.file_list.currentRow())

    def _attach_row_widget(self, item: QListWidgetItem):
        """Adjunta una fila QueueFileRowWidget con botón × individual al QListWidgetItem."""
        fp = item.data(Qt.ItemDataRole.UserRole)
        size_str = item.data(ROLE_FILE_SIZE)
        if not size_str and fp and os.path.exists(fp):
            size_str = format_file_size(os.path.getsize(fp))
            item.setData(ROLE_FILE_SIZE, size_str)
        item.setSizeHint(QSize(0, 36))
        row_widget = QueueFileRowWidget(fp, "fa5s.file-pdf", ACCENT, size_str or "", parent=self.file_list)
        row_widget.btn_remove.clicked.connect(lambda _checked=False, it=item: self._remove_item(it))
        self.file_list.setItemWidget(item, row_widget)

    def _on_rows_moved(self, *_args):
        """Reconstruye los widgets de fila tras reordenar por drag-and-drop."""
        QTimer.singleShot(0, self._rebuild_missing_row_widgets)

    def _rebuild_missing_row_widgets(self):
        for i in range(self.file_list.count()):
            item = self.file_list.item(i)
            if item is not None and self.file_list.itemWidget(item) is None:
                self._attach_row_widget(item)
        self._update_suggested_output_name()
        self._on_selection_changed(self.file_list.currentRow())

    def _update_suggested_output_name(self):
        if self.file_list.count() > 0:
            first_fp = self.file_list.item(0).data(Qt.ItemDataRole.UserRole)
            self.output_name_bar.set_suggested_name(f"{Path(first_fp).stem}_Unido.pdf", ".pdf")
        else:
            self.output_name_bar.set_suggested_name("Documento_Unido.pdf", ".pdf", force=True)

    def _update_count(self):
        count = self.file_list.count()
        self.count_label.setText(tr("panels.merge.files_selected", "{n} archivos seleccionados").format(n=count))

    def _on_selection_changed(self, row: int):
        has_sel = row >= 0
        self.btn_up.setEnabled(has_sel and row > 0)
        self.btn_down.setEnabled(has_sel and row < self.file_list.count() - 1)

    def _move_up(self):
        row = self.file_list.currentRow()
        if row > 0:
            item = self.file_list.takeItem(row)
            self.file_list.insertItem(row - 1, item)
            self._attach_row_widget(item)
            self.file_list.setCurrentRow(row - 1)
            self._update_suggested_output_name()
            self._on_selection_changed(row - 1)

    def _move_down(self):
        row = self.file_list.currentRow()
        if row >= 0 and row < self.file_list.count() - 1:
            item = self.file_list.takeItem(row)
            self.file_list.insertItem(row + 1, item)
            self._attach_row_widget(item)
            self.file_list.setCurrentRow(row + 1)
            self._update_suggested_output_name()
            self._on_selection_changed(row + 1)

    def _remove_item(self, item: QListWidgetItem):
        """Elimina un PDF individual de la lista al pulsar su botón ×."""
        row = self.file_list.row(item)
        if row >= 0:
            self.file_list.takeItem(row)
            self._update_suggested_output_name()
            self._update_count()
            self._on_selection_changed(self.file_list.currentRow())

    def _clear_list(self):
        self.file_list.clear()
        self.progress_panel.reset()
        self.output_name_bar.set_suggested_name("Documento_Unido.pdf", ".pdf", force=True)
        self._update_count()
        self._on_selection_changed(-1)

    def _start_merge(self):
        if self.file_list.count() < 2:
            QMessageBox.warning(self, tr("dialogs.few_files", "Pocos archivos"), tr("panels.merge.msg_min_files", "Añade al menos 2 archivos PDF para unir."))
            return

        files = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(self.file_list.count())]

        output_path = self.output_name_bar.resolve_output_path(files[0])

        self.progress_panel.start(tr("panels.merge.progress_merging", "Uniendo PDFs..."), output_path=output_path, input_path=files[0], tool_id="merge")
        self.btn_merge.setEnabled(False)

        self._worker = PDFWorker(merge_pdfs, files, output_path)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_merge.setEnabled(True)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
        self.progress_panel.reset()
        self.btn_merge.setEnabled(True)
