"""
Diálogo Modal de Reparación y Recuperación de PDFs Dañados para SupraPDF Studio (v1.1.0 Onyx).
Permite reconstruir tablas XRef corruptas, árboles de objetos rotos y desfragmentar PDFs dañados
de forma independiente y desacoplada del módulo de seguridad.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QFileDialog, QProgressBar,
    QFrame, QMessageBox, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta

from core.pdf_repair import repair_pdf
from core.worker import PDFWorker
from core.settings_manager import settings_manager
from core.i18n import tr, i18n
from utils.helpers import validate_pdf_file, format_file_size, get_default_open_dir, remember_last_open_dir
from utils.theme import get_icon, TOOL_COLORS, get_resolved_theme

ACCENT = TOOL_COLORS.get("security", "#22C55E")


class RepairDialog(QDialog):
    """Diálogo modal utilitario para la reparación profunda de archivos PDF dañados."""

    file_repaired = Signal(str)

    def __init__(self, initial_pdf: Optional[str] = None, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = initial_pdf
        self._worker: Optional[PDFWorker] = None
        self._output_file: Optional[str] = None

        self.setWindowTitle(tr("dialogs.repair.window_title", "Reparar PDF dañado — SupraPDF Studio"))
        self.setFixedSize(540, 420)
        self.setModal(True)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._setup_ui()
        if self._current_file and os.path.exists(self._current_file):
            self._set_file(self._current_file)

    def _setup_ui(self):
        is_dark = get_resolved_theme() == "dark"
        bg_col = "#121212" if is_dark else "#FFFFFF"
        card_bg = "#18181B" if is_dark else "#F9FAFB"
        card_bdr = "#27272A" if is_dark else "#E5E7EB"
        txt_main = "#FFFFFF" if is_dark else "#111827"
        txt_sub = "#A1A1AA" if is_dark else "#4B5563"
        inp_bg = "#18181B" if is_dark else "#FFFFFF"
        inp_bdr = "#27272A" if is_dark else "#D1D5DB"

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg_col};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        # ── 1. Encabezado ──
        head_row = QHBoxLayout()
        head_row.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(get_icon("fa5s.wrench", color=ACCENT).pixmap(28, 28))
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        head_row.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        head_v.setSpacing(2)
        self.lbl_title = QLabel(tr("dialogs.repair.title", "Reparar Documento PDF"))
        self.lbl_title.setStyleSheet(f"font-size: 13pt; font-weight: 800; color: {txt_main}; background: transparent; border: none;")
        self.lbl_subtitle = QLabel(
            tr("dialogs.repair.subtitle", "Reconstruye tablas XRef rotas, sanea objetos huérfanos y desfragmenta el documento.")
        )
        self.lbl_subtitle.setStyleSheet(f"font-size: 8.5pt; color: {txt_sub}; background: transparent; border: none;")
        self.lbl_subtitle.setWordWrap(True)
        head_v.addWidget(self.lbl_title)
        head_v.addWidget(self.lbl_subtitle)
        head_row.addLayout(head_v, 1)
        layout.addLayout(head_row)

        # ── 2. Tarjeta de selección de archivo ──
        card_file = QFrame()
        card_file.setStyleSheet(f"""
            QFrame {{
                background-color: {card_bg};
                border: 1px solid {card_bdr};
                border-radius: 8px;
            }}
        """)
        card_layout = QVBoxLayout(card_file)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(8)

        lbl_select = QLabel(tr("dialogs.repair.lbl_source", "Archivo PDF dañado:"))
        lbl_select.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {txt_main}; background: transparent; border: none;")
        card_layout.addWidget(lbl_select)

        file_row = QHBoxLayout()
        file_row.setSpacing(8)

        self.txt_path = QLineEdit()
        self.txt_path.setReadOnly(True)
        self.txt_path.setPlaceholderText(tr("dialogs.repair.placeholder_path", "Selecciona un archivo PDF a reparar..."))
        self.txt_path.setStyleSheet(f"""
            QLineEdit {{
                background-color: {inp_bg};
                border: 1px solid {inp_bdr};
                border-radius: 6px;
                color: {txt_main};
                padding: 6px 10px;
                font-size: 9pt;
            }}
        """)
        file_row.addWidget(self.txt_path, 1)

        self.btn_browse = QPushButton(tr("buttons.browse", "Examinar..."))
        self.btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_browse.setStyleSheet(f"""
            QPushButton {{
                background-color: {inp_bg};
                border: 1px solid {inp_bdr};
                border-radius: 6px;
                color: {txt_main};
                padding: 6px 14px;
                font-size: 9pt;
                font-weight: 600;
            }}
            QPushButton:hover {{
                border-color: {ACCENT};
                color: {ACCENT};
            }}
        """)
        self.btn_browse.clicked.connect(self._browse_file)
        file_row.addWidget(self.btn_browse)
        card_layout.addLayout(file_row)

        self.lbl_file_info = QLabel("")
        self.lbl_file_info.setStyleSheet(f"font-size: 8.5pt; color: {ACCENT}; background: transparent; border: none;")
        card_layout.addWidget(self.lbl_file_info)

        layout.addWidget(card_file)

        # ── 3. Características de rescate ──
        features_lbl = QLabel(
            tr("dialogs.repair.features", "• Recuperación profunda de tablas XRef dañadas (pikepdf recover=True).\n"
                                          "• Saneamiento del árbol de páginas y desfragmentación de flujos de objetos.\n"
                                          "• Verificación de integridad post-reconstrucción.")
        )
        features_lbl.setStyleSheet(f"font-size: 8.5pt; color: {txt_sub}; line-height: 1.4; background: transparent; border: none;")
        layout.addWidget(features_lbl)

        # ── 4. Barra de progreso y estado ──
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {card_bdr};
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background-color: {ACCENT};
                border-radius: 3px;
            }}
        """)
        layout.addWidget(self.progress_bar)

        self.lbl_status = QLabel(tr("dialogs.repair.ready", "Listo para iniciar reparación."))
        self.lbl_status.setStyleSheet(f"font-size: 8.5pt; color: {txt_sub}; background: transparent; border: none;")
        layout.addWidget(self.lbl_status)

        layout.addStretch()

        # ── 5. Botones de acción ──
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch()

        self.btn_cancel = QPushButton(tr("common.cancel", "Cancelar"))
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {card_bdr};
                border-radius: 6px;
                color: {txt_main};
                padding: 8px 18px;
                font-size: 9pt;
                font-weight: 600;
            }}
            QPushButton:hover {{
                border-color: #EF4444;
                color: #EF4444;
            }}
        """)
        self.btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_cancel)

        self.btn_repair = QPushButton(tr("dialogs.repair.btn_action", "Reparar PDF"))
        self.btn_repair.setIcon(get_icon("fa5s.wrench", color="#FFFFFF"))
        self.btn_repair.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_repair.setEnabled(False)
        self.btn_repair.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: none;
                border-radius: 6px;
                color: #FFFFFF;
                padding: 8px 22px;
                font-size: 9.5pt;
                font-weight: 700;
            }}
            QPushButton:hover {{
                background-color: #16A34A;
            }}
            QPushButton:disabled {{
                background-color: #27272A;
                color: #71717A;
            }}
        """)
        self.btn_repair.clicked.connect(self._start_repair)
        btn_row.addWidget(self.btn_repair)

        layout.addLayout(btn_row)

    def _browse_file(self):
        f, _ = QFileDialog.getOpenFileName(
            self,
            tr("dialogs.repair.select_title", "Seleccionar PDF dañado"),
            get_default_open_dir(),
            "Archivos PDF (*.pdf);;Todos los archivos (*.*)"
        )
        if f:
            remember_last_open_dir(f)
            self._set_file(f)

    def _set_file(self, file_path: str):
        valid, err = validate_pdf_file(file_path)
        if not valid:
            QMessageBox.warning(self, tr("dialogs.repair.invalid_file", "Archivo Inválido"), err)
            return
        self._current_file = file_path
        self.txt_path.setText(file_path)
        sz = os.path.getsize(file_path)
        self.lbl_file_info.setText(f"{os.path.basename(file_path)} • {format_file_size(sz)}")
        self.btn_repair.setEnabled(True)
        self.lbl_status.setText(tr("dialogs.repair.ready", "Listo para iniciar reparación."))
        self.progress_bar.setValue(0)

    def _resolve_output_path(self, input_path: str) -> str:
        stem = Path(input_path).stem
        out_dir = settings_manager.get("output_directory") or os.path.dirname(input_path) or "."
        os.makedirs(out_dir, exist_ok=True)
        target = os.path.join(out_dir, f"{stem}_Reparado.pdf")
        counter = 1
        while os.path.exists(target):
            target = os.path.join(out_dir, f"{stem}_Reparado_{counter}.pdf")
            counter += 1
        return target

    def _start_repair(self):
        if not self._current_file or not os.path.exists(self._current_file):
            return

        self._output_file = self._resolve_output_path(self._current_file)
        self.btn_repair.setEnabled(False)
        self.btn_browse.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.lbl_status.setText(tr("dialogs.repair.in_progress", "Reparando documento..."))
        self.progress_bar.setValue(10)

        def _do_work(inp, out, progress_callback=None, status_callback=None):
            ok = repair_pdf(inp, out, progress_callback=progress_callback, status_callback=status_callback)
            if ok:
                return out
            raise RuntimeError("La reparación no pudo completarse.")

        self._worker = PDFWorker(
            _do_work,
            self._current_file,
            self._output_file
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.status_message.connect(self._on_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_progress(self, val: int):
        self.progress_bar.setValue(val)

    def _on_status(self, msg: str):
        self.lbl_status.setText(msg)

    def _on_finished(self, success: bool, message: str):
        self.btn_browse.setEnabled(True)
        self.btn_cancel.setEnabled(True)
        if success:
            self.progress_bar.setValue(100)
            self.lbl_status.setText(tr("dialogs.repair.success", "¡Reparación completada exitosamente!"))
            QMessageBox.information(
                self,
                tr("dialogs.repair.done_title", "Reparación Exitosa"),
                f"{tr('dialogs.repair.done_msg', 'El archivo ha sido reparado y guardado en:')}\n\n{self._output_file}"
            )
            self.file_repaired.emit(self._output_file)
            self.accept()
        else:
            self.btn_repair.setEnabled(True)
            self.progress_bar.setValue(0)
            self.lbl_status.setText(tr("dialogs.repair.failed", "Error durante la reparación."))
            QMessageBox.critical(
                self,
                tr("dialogs.repair.error_title", "Error de Reparación"),
                f"{tr('dialogs.repair.error_msg', 'No se pudo reparar el documento:')}\n\n{message}"
            )
