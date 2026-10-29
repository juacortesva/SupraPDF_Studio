"""
Panel de Comparación de Documentos PDF para SupraPDF Studio (v1.1.0 Onyx).
Implementa DEC-005 (Alternativa B / Requisito F17).
Proporciona interfaz dual de carga (Original vs Modificado), ejecución asíncrona,
dashboard ejecutivo de discrepancias (Estructura, Similitud Textual, Diferencia Visual),
tabla interactiva de desglose página a página y exportación de informe PDF diferencial.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QPushButton, QToolButton, QCheckBox, QProgressBar,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
    QFileDialog, QMessageBox, QSizePolicy, QScrollArea
)
from PySide6.QtCore import Qt, Signal, QThread, QSize
from PySide6.QtGui import QIcon, QColor, QFont
import qtawesome as qta

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from core.comparison.pdf_comparator import compare_pdfs
from utils.helpers import (
    format_file_size, get_pdf_page_count,
    get_default_open_dir, remember_last_open_dir
)
from utils.theme import TOOL_COLORS, get_resolved_theme, theme_manager, get_theme_tokens, ThemeTokens
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("compare", "#8B5CF6")


class CompareWorker(QThread):
    """Hilo secundario para no congelar la UI durante el renderizado y diff pixel a pixel."""
    finished = Signal(bool, object)

    def __init__(self, path_a: str, path_b: str, output_diff: Optional[str] = None, dpi: int = 150):
        super().__init__()
        self.path_a = path_a
        self.path_b = path_b
        self.output_diff = output_diff
        self.dpi = dpi

    def run(self):
        try:
            res = compare_pdfs(
                pdf_path_a=self.path_a,
                pdf_path_b=self.path_b,
                output_diff_pdf=self.output_diff,
                dpi=self.dpi
            )
            self.finished.emit(True, res)
        except Exception as e:
            self.finished.emit(False, str(e))


class MetricCard(QFrame):
    """Tarjeta ejecutiva para métricas de similitud y discrepancias."""

    def __init__(self, title: str, default_val: str = "—", subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("metric_card")
        self.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("font-size: 8.5pt; font-weight: 600; color: #94A3B8; text-transform: uppercase;")

        self.lbl_value = QLabel(default_val)
        self.lbl_value.setStyleSheet("font-size: 14pt; font-weight: 800; color: #FFFFFF;")

        self.lbl_sub = QLabel(subtitle)
        self.lbl_sub.setStyleSheet("font-size: 8pt; color: #71717A;")

        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_value)
        layout.addWidget(self.lbl_sub)

    def update_data(self, value: str, sub: str = "", color: Optional[str] = None):
        self.lbl_value.setText(value)
        if sub:
            self.lbl_sub.setText(sub)
        if color:
            self.lbl_value.setStyleSheet(f"font-size: 14pt; font-weight: 800; color: {color};")


class ComparePanel(BasePanel):
    """Panel de comparación visual y textual entre dos documentos PDF."""

    # Señal para puentes hacia otros paneles: (target_tool_id, file_path)
    action_requested = Signal(str, str)
    comparison_completed = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._file_a: Optional[str] = None
        self._file_b: Optional[str] = None
        self._current_results: Optional[Dict[str, Any]] = None
        self._worker: Optional[CompareWorker] = None

        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ScrollArea principal para garantizar soporte responsivo en pantallas compactas (720p/768p)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        container = QWidget()
        self.main_layout = QVBoxLayout(container)
        self.main_layout.setContentsMargins(28, 24, 28, 24)
        self.main_layout.setSpacing(18)

        # ══════════════════════════════════════════════════════════════════════
        # 1. ENCABEZADO DE HERRAMIENTA
        # ══════════════════════════════════════════════════════════════════════
        header_h = QHBoxLayout()
        header_h.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon("fa5s.columns", color=ACCENT).pixmap(30, 30))
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        header_h.addWidget(icon_lbl)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        self.lbl_title = QLabel(tr("panels.compare.title", "Comparación de Documentos PDF"))
        self.lbl_title.setStyleSheet("font-size: 15pt; font-weight: 800; color: #FFFFFF;")
        self.lbl_subtitle = QLabel(
            tr("panels.compare.subtitle", "Auditoría estructural, textual y visual página por página con detección de diferencias en píxeles.")
        )
        self.lbl_subtitle.setStyleSheet("font-size: 9pt; color: #94A3B8;")
        v_head.addWidget(self.lbl_title)
        v_head.addWidget(self.lbl_subtitle)
        header_h.addLayout(v_head)
        header_h.addStretch()

        self.main_layout.addLayout(header_h)

        # ══════════════════════════════════════════════════════════════════════
        # 2. ZONAS DUALES DE CARGA (DOCUMENTO A vs DOCUMENTO B)
        # ══════════════════════════════════════════════════════════════════════
        dual_load_h = QHBoxLayout()
        dual_load_h.setSpacing(16)

        # Columna Documento A
        self.col_a_widget = self._create_doc_card(
            title_text=tr("panels.compare.doc_a_title", "Documento A (Original / Referencia)"),
            is_doc_a=True
        )
        dual_load_h.addWidget(self.col_a_widget, 1)

        # Columna Documento B
        self.col_b_widget = self._create_doc_card(
            title_text=tr("panels.compare.doc_b_title", "Documento B (Revisión / Modificado)"),
            is_doc_a=False
        )
        dual_load_h.addWidget(self.col_b_widget, 1)

        self.main_layout.addLayout(dual_load_h)

        # ══════════════════════════════════════════════════════════════════════
        # 3. BARRA DE ACCIONES Y CONTROLES
        # ══════════════════════════════════════════════════════════════════════
        actions_bar = QHBoxLayout()
        actions_bar.setSpacing(12)

        self.btn_compare = QPushButton(tr("panels.compare.btn_compare", "Comparar Documentos"))
        self.btn_compare.setIcon(qta.icon("fa5s.columns", color="#FFFFFF"))
        self.btn_compare.setFixedHeight(38)
        self.btn_compare.setEnabled(False)
        self.btn_compare.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_compare.clicked.connect(self._on_compare_clicked)
        actions_bar.addWidget(self.btn_compare)

        self.chk_generate_diff = QCheckBox(tr("panels.compare.chk_diff_pdf", "Generar PDF Diferencial Visual con mapa de discrepancias"))
        self.chk_generate_diff.setChecked(True)
        self.chk_generate_diff.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_generate_diff.setStyleSheet("color: #E2E8F0; font-size: 9pt;")
        actions_bar.addWidget(self.chk_generate_diff)

        actions_bar.addStretch()

        self.btn_reset = QPushButton(tr("panels.compare.btn_reset", "Limpiar"))
        self.btn_reset.setIcon(qta.icon("fa5s.trash-alt", color="#94A3B8"))
        self.btn_reset.setFixedHeight(38)
        self.btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset.clicked.connect(self._reset_panel)
        actions_bar.addWidget(self.btn_reset)

        self.main_layout.addLayout(actions_bar)

        # Barra de progreso para tareas asíncronas
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setVisible(False)
        self.main_layout.addWidget(self.progress_bar)

        # ══════════════════════════════════════════════════════════════════════
        # 4. DASHBOARD DE RESULTADOS Y MÉTRICAS
        # ══════════════════════════════════════════════════════════════════════
        self.results_container = QWidget()
        v_results = QVBoxLayout(self.results_container)
        v_results.setContentsMargins(0, 0, 0, 0)
        v_results.setSpacing(14)

        # Fila de tarjetas métricas
        badges_h = QHBoxLayout()
        badges_h.setSpacing(12)

        self.card_structural = MetricCard(tr("panels.compare.metric_structure", "Estructura Documental"))
        self.card_text_sim = MetricCard(tr("panels.compare.metric_text", "Similitud de Contenido"))
        self.card_vis_diff = MetricCard(tr("panels.compare.metric_visual", "Diferencia Gráfica"))

        badges_h.addWidget(self.card_structural, 1)
        badges_h.addWidget(self.card_text_sim, 1)
        badges_h.addWidget(self.card_vis_diff, 1)
        v_results.addLayout(badges_h)

        # Cabecera de tabla y botón de exportar
        table_top_h = QHBoxLayout()
        self.lbl_table_head = QLabel(tr("panels.compare.table_title", "Desglose Página por Página"))
        self.lbl_table_head.setStyleSheet("font-size: 11pt; font-weight: 700; color: #FFFFFF;")
        table_top_h.addWidget(self.lbl_table_head)
        table_top_h.addStretch()

        self.btn_open_diff_viewer = QPushButton(tr("panels.compare.btn_open_viewer", "Abrir en Visor"))
        self.btn_open_diff_viewer.setIcon(qta.icon("fa5s.book-open", color="#22C55E"))
        self.btn_open_diff_viewer.setFixedHeight(32)
        self.btn_open_diff_viewer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_diff_viewer.clicked.connect(self._open_diff_in_viewer)
        table_top_h.addWidget(self.btn_open_diff_viewer)

        self.btn_export_diff = QPushButton(tr("panels.compare.btn_export", "Exportar PDF Diferencial"))
        self.btn_export_diff.setIcon(qta.icon("fa5s.file-export", color="#22C55E"))
        self.btn_export_diff.setFixedHeight(32)
        self.btn_export_diff.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_export_diff.clicked.connect(self._export_diff_pdf)
        table_top_h.addWidget(self.btn_export_diff)

        v_results.addLayout(table_top_h)

        # Tabla de desglose
        self.table_diff = QTableWidget()
        self.table_diff.setColumnCount(5)
        self.table_diff.setHorizontalHeaderLabels([
            tr("panels.compare.col_page_a", "Pág. A"),
            tr("panels.compare.col_page_b", "Pág. B"),
            tr("panels.compare.col_text", "Cambio Textual"),
            tr("panels.compare.col_visual", "Dif. Visual"),
            tr("panels.compare.col_detail", "Detalle / Resumen")
        ])
        self.table_diff.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table_diff.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_diff.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table_diff.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table_diff.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table_diff.verticalHeader().setVisible(False)
        self.table_diff.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_diff.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_diff.setMinimumHeight(240)
        self.table_diff.cellDoubleClicked.connect(self._on_table_double_clicked)

        v_results.addWidget(self.table_diff)
        self.main_layout.addWidget(self.results_container)
        self.results_container.setVisible(False)

        scroll.setWidget(container)
        root_layout.addWidget(scroll)

    def _create_doc_card(self, title_text: str, is_doc_a: bool) -> QWidget:
        """Crea la caja contenedora de carga con DropZone y tarjeta informativa de archivo."""
        card_widget = QFrame()
        card_widget.setObjectName("doc_box_a" if is_doc_a else "doc_box_b")
        card_widget.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(card_widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Título
        lbl_col_title = QLabel(title_text)
        layout.addWidget(lbl_col_title)

        # DropZone
        drop_zone = DropZone(
            single_file=True,
            allowed_extensions=[".pdf"],
            dialog_filter="Archivos PDF (*.pdf)"
        )
        drop_zone.setMinimumHeight(140)

        # Tarjeta informativa de archivo cargado
        info_frame = QFrame()
        info_frame.setVisible(False)
        h_info = QHBoxLayout(info_frame)
        h_info.setContentsMargins(8, 8, 8, 8)
        h_info.setSpacing(10)

        icon_pdf = QLabel()
        icon_pdf.setPixmap(qta.icon("fa5s.file-pdf", color=ACCENT).pixmap(24, 24))
        icon_pdf.setStyleSheet("background: transparent; border: none;")
        h_info.addWidget(icon_pdf)

        v_text = QVBoxLayout()
        v_text.setSpacing(2)
        lbl_name = QLabel()
        lbl_name.setStyleSheet("font-size: 9.5pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;")
        lbl_meta = QLabel()
        lbl_meta.setStyleSheet("font-size: 8.5pt; color: #94A3B8; background: transparent; border: none;")
        v_text.addWidget(lbl_name)
        v_text.addWidget(lbl_meta)
        h_info.addLayout(v_text, 1)

        btn_clear = QToolButton()
        btn_clear.setIcon(qta.icon("fa5s.times", color="#94A3B8"))
        btn_clear.setStyleSheet("background: transparent; border: none; padding: 4px;")
        btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        h_info.addWidget(btn_clear)

        layout.addWidget(drop_zone)
        layout.addWidget(info_frame)

        if is_doc_a:
            self.lbl_col_title_a = lbl_col_title
            self.drop_zone_a = drop_zone
            self.info_frame_a = info_frame
            self.lbl_name_a = lbl_name
            self.lbl_meta_a = lbl_meta
            self.drop_zone_a.files_dropped.connect(self._load_doc_a)
            btn_clear.clicked.connect(self._clear_doc_a)
        else:
            self.lbl_col_title_b = lbl_col_title
            self.drop_zone_b = drop_zone
            self.info_frame_b = info_frame
            self.lbl_name_b = lbl_name
            self.lbl_meta_b = lbl_meta
            self.drop_zone_b.files_dropped.connect(self._load_doc_b)
            btn_clear.clicked.connect(self._clear_doc_b)

        return card_widget

    # ══════════════════════════════════════════════════════════════════════════
    # GESTIÓN DE CARGA Y ESTADO DE ARCHIVOS
    # ══════════════════════════════════════════════════════════════════════════

    def _load_doc_a(self, files: list[str] | str):
        path = files[0] if isinstance(files, (list, tuple)) else str(files)
        if not os.path.exists(path) or not path.lower().endswith(".pdf"):
            return
        self._file_a = os.path.abspath(path)
        remember_last_open_dir(self._file_a)

        pages = get_pdf_page_count(self._file_a)
        size = format_file_size(os.path.getsize(self._file_a))

        self.lbl_name_a.setText(os.path.basename(self._file_a))
        self.lbl_name_a.setToolTip(self._file_a)
        self.lbl_meta_a.setText(f"{size} • {pages} página{'s' if pages != 1 else ''}")

        self.drop_zone_a.setVisible(False)
        self.info_frame_a.setVisible(True)
        self._check_ready_state()

    def _clear_doc_a(self):
        self._file_a = None
        self.info_frame_a.setVisible(False)
        self.drop_zone_a.setVisible(True)
        self._check_ready_state()

    def _load_doc_b(self, files: list[str] | str):
        path = files[0] if isinstance(files, (list, tuple)) else str(files)
        if not os.path.exists(path) or not path.lower().endswith(".pdf"):
            return
        self._file_b = os.path.abspath(path)
        remember_last_open_dir(self._file_b)

        pages = get_pdf_page_count(self._file_b)
        size = format_file_size(os.path.getsize(self._file_b))

        self.lbl_name_b.setText(os.path.basename(self._file_b))
        self.lbl_name_b.setToolTip(self._file_b)
        self.lbl_meta_b.setText(f"{size} • {pages} página{'s' if pages != 1 else ''}")

        self.drop_zone_b.setVisible(False)
        self.info_frame_b.setVisible(True)
        self._check_ready_state()

    def _clear_doc_b(self):
        self._file_b = None
        self.info_frame_b.setVisible(False)
        self.drop_zone_b.setVisible(True)
        self._check_ready_state()

    def _check_ready_state(self):
        can_compare = bool(self._file_a and self._file_b and os.path.exists(self._file_a) and os.path.exists(self._file_b))
        self.btn_compare.setEnabled(can_compare)

    def _reset_panel(self):
        self._clear_doc_a()
        self._clear_doc_b()
        self.results_container.setVisible(False)
        self.table_diff.setRowCount(0)
        self._current_results = None

    # ══════════════════════════════════════════════════════════════════════════
    # EJECUCIÓN DE COMPARACIÓN
    # ══════════════════════════════════════════════════════════════════════════

    def compare_documents(self, sync: bool = False):
        """
        Ejecuta la comparación de los documentos cargados.
        Soporta modo síncrono para pruebas unitarias y modo asíncrono para la UI fluida.
        """
        if not self._file_a or not self._file_b:
            return

        out_diff = None
        if self.chk_generate_diff.isChecked():
            base_dir = os.path.dirname(self._file_a)
            name_a = Path(self._file_a).stem
            name_b = Path(self._file_b).stem
            out_diff = os.path.join(base_dir, f"diff_{name_a}_vs_{name_b}.pdf")

        if sync:
            try:
                res = compare_pdfs(
                    pdf_path_a=self._file_a,
                    pdf_path_b=self._file_b,
                    output_diff_pdf=out_diff
                )
                self._on_comparison_finished(True, res)
            except Exception as e:
                self._on_comparison_finished(False, str(e))
        else:
            self.progress_bar.setVisible(True)
            self.btn_compare.setEnabled(False)
            self._worker = CompareWorker(
                path_a=self._file_a,
                path_b=self._file_b,
                output_diff=out_diff
            )
            self._worker.finished.connect(self._on_comparison_finished)
            self._worker.start()

    def _on_compare_clicked(self):
        self.compare_documents(sync=False)

    def _on_comparison_finished(self, success: bool, data: Any):
        self.progress_bar.setVisible(False)
        self._check_ready_state()

        if not success:
            QMessageBox.critical(self, tr("dialogs.error", "Error"), f"Fallo al comparar documentos:\n{str(data)}")
            return

        self._current_results = data
        self._render_results(data)
        self.comparison_completed.emit(data)

    def _render_results(self, data: Dict[str, Any]):
        """Puebla las tarjetas métricas y la tabla de discrepancias página por página."""
        self.results_container.setVisible(True)

        # 1. Badge Estructural
        is_match = data.get("structural_match", False)
        pages_a = data.get("pages_doc_a", 0)
        pages_b = data.get("pages_doc_b", 0)

        struct_val = tr("panels.compare.struct_match", "Coincide") if is_match else tr("panels.compare.struct_diverge", "Diverge")
        struct_color = "#22C55E" if is_match else "#F59E0B"
        struct_sub = f"{pages_a} págs en ambos" if is_match else f"{pages_a} págs (A) vs {pages_b} págs (B)"
        self.card_structural.update_data(struct_val, struct_sub, struct_color)

        # 2. Badge Similitud Textual
        text_sim = data.get("text_similarity_ratio", 1.0)
        text_pct = round(text_sim * 100.0, 1)
        text_color = "#22C55E" if text_pct >= 95.0 else ("#F59E0B" if text_pct >= 80.0 else "#EF4444")
        self.card_text_sim.update_data(f"{text_pct}%", tr("panels.compare.text_sim_desc", "Similitud global"), text_color)

        # 3. Badge Diferencia Visual
        vis_diff = data.get("visual_difference_pct", 0.0)
        vis_color = "#22C55E" if vis_diff == 0.0 else ("#F59E0B" if vis_diff < 5.0 else "#EF4444")
        self.card_vis_diff.update_data(f"{vis_diff}%", tr("panels.compare.vis_diff_desc", "Píxeles alterados"), vis_color)

        # 4. Tabla de discrepancias
        page_diffs = data.get("page_differences", [])
        self.table_diff.setRowCount(len(page_diffs))

        for row_idx, diff in enumerate(page_diffs):
            page_num = str(diff.get("page", row_idx + 1))
            has_text_diff = diff.get("text_differs", False)
            vis_pct = diff.get("visual_diff_pct", 0.0)
            summary = diff.get("diff_summary", "")

            # Página A
            item_a = QTableWidgetItem(page_num)
            item_a.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table_diff.setItem(row_idx, 0, item_a)

            # Página B
            item_b = QTableWidgetItem(page_num)
            item_b.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table_diff.setItem(row_idx, 1, item_b)

            # Cambio Textual
            item_txt = QTableWidgetItem("Sí" if has_text_diff else "No")
            item_txt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_txt.setForeground(QColor("#EF4444" if has_text_diff else "#22C55E"))
            self.table_diff.setItem(row_idx, 2, item_txt)

            # Dif Visual
            item_vis = QTableWidgetItem(f"{vis_pct:.1f}%")
            item_vis.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_vis.setForeground(QColor("#EF4444" if vis_pct > 0 else "#22C55E"))
            self.table_diff.setItem(row_idx, 3, item_vis)

            # Detalle
            item_detail = QTableWidgetItem(summary)
            self.table_diff.setItem(row_idx, 4, item_detail)

        # Habilitar botones de acción sobre el diff PDF si fue generado
        has_diff_file = bool(data.get("output_diff_pdf") and os.path.exists(data["output_diff_pdf"]))
        self.btn_export_diff.setEnabled(has_diff_file)
        self.btn_open_diff_viewer.setEnabled(has_diff_file)

    def _on_table_double_clicked(self, row: int, col: int):
        """Al hacer doble clic en una fila, si hay PDF diferencial generado, abre el visor."""
        if self._current_results and self._current_results.get("output_diff_pdf"):
            self._open_diff_in_viewer()

    def _open_diff_in_viewer(self):
        """Transfiere el PDF diferencial generado al Visor Nativo."""
        if self._current_results and self._current_results.get("output_diff_pdf"):
            diff_path = self._current_results["output_diff_pdf"]
            if os.path.exists(diff_path):
                self.action_requested.emit("viewer", diff_path)

    def _export_diff_pdf(self):
        """Permite guardar una copia del PDF con diferencias en la ubicación seleccionada."""
        if not self._current_results or not self._current_results.get("output_diff_pdf"):
            return

        src_diff = self._current_results["output_diff_pdf"]
        if not os.path.exists(src_diff):
            QMessageBox.warning(self, tr("dialogs.warning", "Aviso"), tr("panels.compare.diff_not_on_disk", "El archivo de diferencias no está disponible en disco."))
            return

        default_dir = get_default_open_dir()
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("panels.compare.save_dialog", "Guardar PDF con Diferencias Visuales"),
            os.path.join(default_dir, os.path.basename(src_diff)),
            "Archivos PDF (*.pdf)"
        )
        if save_path:
            import shutil
            shutil.copy2(src_diff, save_path)
            remember_last_open_dir(save_path)
            QMessageBox.information(
                self,
                tr("dialogs.success", "Éxito"),
                f"PDF diferencial guardado exitosamente en:\n'{save_path}'"
            )

    # ══════════════════════════════════════════════════════════════════════════
    # TEMA E I18N
    # ══════════════════════════════════════════════════════════════════════════

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self.update_theme(mode)

    def update_theme(self, mode: str):
        is_dark = mode == "dark"
        bg_card = "#18181B" if is_dark else "#F8FAFC"
        bdr_card = "#27272A" if is_dark else "#E2E8F0"
        txt_main = "#FFFFFF" if is_dark else "#0F172A"
        txt_sub = "#94A3B8" if is_dark else "#64748B"

        card_style = f"""
            QFrame#doc_box_a, QFrame#doc_box_b, QFrame#metric_card {{
                background-color: {bg_card};
                border: 1px solid {bdr_card};
                border-radius: 10px;
            }}
        """
        self.col_a_widget.setStyleSheet(card_style)
        self.col_b_widget.setStyleSheet(card_style)
        self.card_structural.setStyleSheet(card_style)
        self.card_text_sim.setStyleSheet(card_style)
        self.card_vis_diff.setStyleSheet(card_style)

        self.btn_compare.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: 700;
                font-size: 9.5pt;
            }}
            QPushButton:hover {{
                background-color: #7C3AED;
            }}
            QPushButton:disabled {{
                background-color: {'#27272A' if is_dark else '#E2E8F0'};
                color: {'#71717A' if is_dark else '#94A3B8'};
            }}
        """)

        self.lbl_title.setStyleSheet(f"font-size: 15pt; font-weight: 800; color: {txt_main};")
        self.lbl_subtitle.setStyleSheet(f"font-size: 9pt; color: {txt_sub};")

        info_frame_style = f"""
            QFrame {{
                background-color: {'#121215' if is_dark else '#F1F5F9'};
                border: 1px solid {bdr_card};
                border-radius: 8px;
                padding: 10px;
            }}
        """
        if hasattr(self, "info_frame_a"):
            self.info_frame_a.setStyleSheet(info_frame_style)
        if hasattr(self, "info_frame_b"):
            self.info_frame_b.setStyleSheet(info_frame_style)

        if hasattr(self, "lbl_col_title_a"):
            self.lbl_col_title_a.setStyleSheet(f"font-size: 10pt; font-weight: 700; color: {txt_main};")
        if hasattr(self, "lbl_col_title_b"):
            self.lbl_col_title_b.setStyleSheet(f"font-size: 10pt; font-weight: 700; color: {txt_main};")

        for lbl_name in (getattr(self, "lbl_name_a", None), getattr(self, "lbl_name_b", None)):
            if lbl_name:
                lbl_name.setStyleSheet(f"font-size: 9.5pt; font-weight: 700; color: {txt_main}; background: transparent; border: none;")
        for lbl_meta in (getattr(self, "lbl_meta_a", None), getattr(self, "lbl_meta_b", None)):
            if lbl_meta:
                lbl_meta.setStyleSheet(f"font-size: 8.5pt; color: {txt_sub}; background: transparent; border: none;")

        self.table_diff.setStyleSheet(f"""
            QTableWidget {{
                background-color: {bg_card};
                border: 1px solid {bdr_card};
                border-radius: 8px;
                color: {txt_main};
                gridline-color: {bdr_card};
            }}
            QHeaderView::section {{
                background-color: {'#121215' if is_dark else '#F1F5F9'};
                color: {txt_sub};
                border: none;
                border-bottom: 1px solid {bdr_card};
                padding: 6px 8px;
                font-weight: 700;
                font-size: 8.5pt;
            }}
        """)

    def retranslate_ui(self, lang_code: str = None):
        self.lbl_title.setText(tr("panels.compare.title", "Comparación de Documentos PDF"))
        self.lbl_subtitle.setText(
            tr("panels.compare.subtitle", "Auditoría estructural, textual y visual página por página con detección de diferencias en píxeles.")
        )
        self.btn_compare.setText(tr("panels.compare.btn_compare", "Comparar Documentos"))
        self.chk_generate_diff.setText(tr("panels.compare.chk_diff_pdf", "Generar PDF Diferencial Visual con mapa de discrepancias"))
        self.btn_reset.setText(tr("panels.compare.btn_reset", "Limpiar"))
        self.lbl_table_head.setText(tr("panels.compare.table_title", "Desglose Página por Página"))
        self.btn_open_diff_viewer.setText(tr("panels.compare.btn_open_viewer", "Abrir en Visor"))
        self.btn_export_diff.setText(tr("panels.compare.btn_export", "Exportar PDF Diferencial"))
