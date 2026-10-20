"""
Panel de Unión de PDFs (Merge) — v1.2.0-dev.
Color de herramienta: Azul (#3B82F6). Contenedor QScrollArea responsivo y acciones post-procesado.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.merger import merge_pdfs
from core.worker import PDFWorker
from utils.helpers import format_file_size, validate_pdf_file
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style

ACCENT = TOOL_COLORS["merge"]  # #3B82F6 Azul


class MergePanel(QWidget):
    """Panel para unir múltiples PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._setup_ui()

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
        title = QLabel("Unir PDFs")
        title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(title)
        header_row.addStretch()

        subtitle = QLabel("Combina múltiples archivos PDF en uno solo. Reordena la lista antes de unir.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;"
        )
        layout.addLayout(header_row)
        layout.addWidget(subtitle)

        # Separador con acento
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {ACCENT}55; max-height: 1px;")
        layout.addWidget(sep)

        # === Zona de Drop ===
        self.drop_zone = DropZone(self, single_file=False, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._add_files)
        layout.addWidget(self.drop_zone)

        # === Lista de archivos + controles ===
        list_label = QLabel("Archivos a unir (arrastra para reordenar):")
        list_label.setStyleSheet(
            "color: #ABABAB; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(list_label)

        list_row = QHBoxLayout()
        list_row.setSpacing(10)

        # Lista de archivos
        self.file_list = QListWidget()
        self.file_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.file_list.setAlternatingRowColors(False)
        self.file_list.setMinimumHeight(150)
        self.file_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.file_list.setStyleSheet(f"""
            QListWidget {{
                background-color: #242426;
                border: 1px solid #3D3D3F;
                border-radius: 10px;
                padding: 4px;
            }}
            QListWidget:focus {{
                border-color: {ACCENT};
            }}
            QListWidget::item:selected {{
                background-color: {ACCENT}33;
                border: 1px solid {ACCENT};
                color: #FFFFFF;
            }}
        """)
        self.file_list.currentRowChanged.connect(self._on_selection_changed)
        list_row.addWidget(self.file_list)

        # Controles de reordenamiento
        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)

        self.btn_up = QPushButton()
        self.btn_up.setIcon(get_icon("fa5s.arrow-up", color=ACCENT))
        self.btn_up.setFixedSize(40, 40)
        self.btn_up.setToolTip("Mover arriba")
        self.btn_up.clicked.connect(self._move_up)
        self.btn_up.setEnabled(False)

        self.btn_down = QPushButton()
        self.btn_down.setIcon(get_icon("fa5s.arrow-down", color=ACCENT))
        self.btn_down.setFixedSize(40, 40)
        self.btn_down.setToolTip("Mover abajo")
        self.btn_down.clicked.connect(self._move_down)
        self.btn_down.setEnabled(False)

        self.btn_remove = QPushButton()
        self.btn_remove.setIcon(get_icon("fa5s.trash-alt", color="#EF4444"))
        self.btn_remove.setFixedSize(40, 40)
        self.btn_remove.setObjectName("btn_danger")
        self.btn_remove.setToolTip("Eliminar de la lista")
        self.btn_remove.clicked.connect(self._remove_file)
        self.btn_remove.setEnabled(False)

        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(get_icon("fa5s.times", color="#ABABAB"))
        self.btn_clear.setFixedSize(40, 40)
        self.btn_clear.setToolTip("Limpiar lista")
        self.btn_clear.clicked.connect(self._clear_list)

        btn_col.addWidget(self.btn_up)
        btn_col.addWidget(self.btn_down)
        btn_col.addSpacing(8)
        btn_col.addWidget(self.btn_remove)
        btn_col.addWidget(self.btn_clear)
        btn_col.addStretch()

        list_row.addLayout(btn_col)
        layout.addLayout(list_row)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="merge")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        # === Botón de acción ===
        action_row = QHBoxLayout()

        self.count_label = QLabel("0 archivos seleccionados")
        self.count_label.setStyleSheet(
            "color: #ABABAB; font-size: 9pt; background: transparent; border: none;"
        )

        self.btn_merge = QPushButton("Unir PDFs")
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
                size = os.path.getsize(fp)
                item = QListWidgetItem(f"{os.path.basename(fp)}  —  {format_file_size(size)}")
                item.setIcon(get_icon("fa5s.file-pdf", color=ACCENT))
                item.setData(Qt.ItemDataRole.UserRole, fp)
                self.file_list.addItem(item)

        self._update_count()

    def _update_count(self):
        count = self.file_list.count()
        self.count_label.setText(f"{count} archivo(s) seleccionado(s)")

    def _on_selection_changed(self, row: int):
        has_sel = row >= 0
        self.btn_up.setEnabled(has_sel and row > 0)
        self.btn_down.setEnabled(has_sel and row < self.file_list.count() - 1)
        self.btn_remove.setEnabled(has_sel)

    def _move_up(self):
        row = self.file_list.currentRow()
        if row > 0:
            item = self.file_list.takeItem(row)
            self.file_list.insertItem(row - 1, item)
            self.file_list.setCurrentRow(row - 1)

    def _move_down(self):
        row = self.file_list.currentRow()
        if row < self.file_list.count() - 1:
            item = self.file_list.takeItem(row)
            self.file_list.insertItem(row + 1, item)
            self.file_list.setCurrentRow(row + 1)

    def _remove_file(self):
        row = self.file_list.currentRow()
        if row >= 0:
            self.file_list.takeItem(row)
            self._update_count()

    def _clear_list(self):
        self.file_list.clear()
        self._update_count()

    def _start_merge(self):
        if self.file_list.count() < 2:
            QMessageBox.warning(self, "Pocos archivos", "Añade al menos 2 archivos PDF para unir.")
            return

        files = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(self.file_list.count())]

        default_dir = os.path.dirname(files[0])
        default_out = os.path.join(default_dir, "pdf_unido.pdf")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF unido", default_out,
            "Archivos PDF (*.pdf)"
        )
        if not output_path:
            return

        self.progress_panel.start("Uniendo PDFs...", output_path=output_path, input_path=files[0], tool_id="merge")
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
