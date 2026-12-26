"""
Diálogo de Configuración de Encabezados, Pies de Página y Numeración Dinámica (v1.1.0 Onyx).
Implementa Requisito F04 y DEC-010 para SupraPDF Studio.
"""

from __future__ import annotations

import os
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
    QFrame, QMessageBox
)
from PySide6.QtCore import Qt
import qtawesome as qta

from core.pdf.headers_footers import apply_headers_footers
from core.i18n import tr
from utils.helpers import get_unique_output_path


class HeaderFooterDialog(QDialog):
    """Diálogo modal para configurar e insertar encabezados y pies de página."""

    def __init__(self, current_pdf: str, parent=None):
        super().__init__(parent)
        self.current_pdf = current_pdf
        self.output_pdf: str | None = None

        self.setWindowTitle(tr("dialogs.hf.title", "Encabezados, Pies y Numeración"))
        self.setFixedSize(500, 460)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        # Encabezado
        h_head = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon("fa5s.heading", color="#06B6D4").pixmap(24, 24))
        h_head.addWidget(icon_lbl)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        lbl_t = QLabel(tr("dialogs.hf.header", "Configuración de Encabezados y Numeración"))
        lbl_t.setStyleSheet("font-size: 11pt; font-weight: 800; color: #FFFFFF;")
        lbl_sub = QLabel(tr("dialogs.hf.sub", "Soporta variables dinámicas {page} para página y {total} para total."))
        lbl_sub.setStyleSheet("font-size: 8.5pt; color: #94A3B8;")
        v_head.addWidget(lbl_t)
        v_head.addWidget(lbl_sub)
        h_head.addLayout(v_head)
        h_head.addStretch()
        layout.addLayout(h_head)

        # Campo Encabezado
        layout.addWidget(QLabel(tr("dialogs.hf.lbl_header", "Texto del Encabezado (Superior):")))
        self.txt_header = QLineEdit()
        self.txt_header.setPlaceholderText(tr("dialogs.hf.placeholder_header", "Ej: Documento Confidencial - Proyecto Onyx"))
        layout.addWidget(self.txt_header)

        # Campo Pie de Página
        layout.addWidget(QLabel(tr("dialogs.hf.lbl_footer", "Texto del Pie de Página (Inferior):")))
        self.txt_footer = QLineEdit()
        self.txt_footer.setText(tr("dialogs.hf.default_footer", "Página {page} de {total}"))
        layout.addWidget(self.txt_footer)

        # Alineación y Posición
        h_pos = QHBoxLayout()
        h_pos.addWidget(QLabel(tr("dialogs.hf.lbl_pos", "Alineación:")))
        self.combo_pos = QComboBox()
        self.combo_pos.addItems([
            tr("dialogs.hf.pos_center", "Centro"),
            tr("dialogs.hf.pos_left", "Izquierda"),
            tr("dialogs.hf.pos_right", "Derecha")
        ])
        self.combo_pos.setCurrentIndex(0)
        h_pos.addWidget(self.combo_pos, 1)

        h_pos.addWidget(QLabel(tr("dialogs.hf.lbl_size", "Tamaño fuente:")))
        self.spin_size = QDoubleSpinBox()
        self.spin_size.setRange(6.0, 24.0)
        self.spin_size.setValue(10.0)
        self.spin_size.setSuffix(" pt")
        h_pos.addWidget(self.spin_size)

        layout.addLayout(h_pos)

        # Rango de páginas y número inicial
        h_pages = QHBoxLayout()
        h_pages.addWidget(QLabel(tr("dialogs.hf.lbl_range", "Rango de páginas:")))
        self.txt_range = QLineEdit()
        self.txt_range.setPlaceholderText(tr("dialogs.hf.placeholder_range", "Ej: 1-5, 8 (vacío = todas)"))
        h_pages.addWidget(self.txt_range, 1)

        h_pages.addWidget(QLabel(tr("dialogs.hf.lbl_start", "Iniciar en:")))
        self.spin_start = QSpinBox()
        self.spin_start.setRange(1, 9999)
        self.spin_start.setValue(1)
        h_pages.addWidget(self.spin_start)

        layout.addLayout(h_pages)

        # Margen en puntos
        h_margin = QHBoxLayout()
        h_margin.addWidget(QLabel(tr("dialogs.hf.lbl_margin", "Margen del borde:")))
        self.spin_margin = QDoubleSpinBox()
        self.spin_margin.setRange(18.0, 72.0)
        self.spin_margin.setValue(36.0)
        self.spin_margin.setSuffix(" pt")
        h_margin.addWidget(self.spin_margin)
        h_margin.addStretch()
        layout.addLayout(h_margin)

        layout.addStretch()

        # Botones
        h_btns = QHBoxLayout()
        h_btns.addStretch()
        self.btn_cancel = QPushButton(tr("dialogs.cancel", "Cancelar"))
        self.btn_cancel.clicked.connect(self.reject)
        h_btns.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton(tr("dialogs.hf.btn_apply", "Aplicar al PDF"))
        self.btn_apply.setIcon(qta.icon("fa5s.check", color="#FFFFFF"))
        self.btn_apply.setStyleSheet("""
            QPushButton {
                background-color: #06B6D4;
                color: #FFFFFF;
                font-weight: 700;
                padding: 6px 18px;
                border-radius: 6px;
                border: none;
            }
            QPushButton:hover {
                background-color: #0891B2;
            }
        """)
        self.btn_apply.clicked.connect(self._on_apply)
        h_btns.addWidget(self.btn_apply)

        layout.addLayout(h_btns)

    def _on_apply(self):
        h_txt = self.txt_header.text().strip()
        f_txt = self.txt_footer.text().strip()

        if not h_txt and not f_txt:
            QMessageBox.warning(self, "Aviso", tr("dialogs.hf.empty_warning", "Debe ingresar al menos un encabezado o pie de página."))
            return

        pos_map = {0: "CENTER", 1: "LEFT", 2: "RIGHT"}
        pos = pos_map.get(self.combo_pos.currentIndex(), "CENTER")

        base_dir = os.path.dirname(self.current_pdf)
        stem = os.path.splitext(os.path.basename(self.current_pdf))[0]
        out_path = get_unique_output_path(os.path.join(base_dir, f"{stem}_paginado.pdf"))

        try:
            self.output_pdf = apply_headers_footers(
                input_pdf=self.current_pdf,
                output_pdf=out_path,
                header_text=h_txt,
                footer_text=f_txt,
                position=pos,
                font_size=self.spin_size.value(),
                margin_pt=self.spin_margin.value(),
                page_range=self.txt_range.text().strip(),
                start_page_num=self.spin_start.value()
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Fallo al aplicar encabezados y numeración:\n{str(e)}")
