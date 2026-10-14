"""
Panel de Editor y Visor interactivo de PDFs para PrivatePDF Pro.
Incluye:
  - Miniaturas laterales de páginas con carga asíncrona (multihilo)
  - Reordenamiento, rotación y eliminación de páginas individuales
  - Visor central en alta definición con zoom y controles de navegación
  - Panel de herramientas: Marca de Agua, Firma / Estampado y Numeración
  - Previsualización en tiempo real de modificaciones
"""

import os
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QComboBox, QFileDialog, QMessageBox, QFrame,
    QStackedWidget, QTabWidget, QScrollArea,
    QLineEdit, QSlider, QSpinBox, QRadioButton,
    QButtonGroup, QSplitter, QSizePolicy, QToolButton
)
from PySide6.QtCore import Qt, Signal, QThread, QTimer, QSize
from PySide6.QtGui import QPixmap, QImage, QIcon, QFont, QColor

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.editor import (
    render_page_thumbnail, render_page_hd,
    apply_watermark_text, apply_watermark_image,
    stamp_signature, add_page_numbers,
    save_reordered_document, generate_live_preview
)
from core.worker import PDFWorker
from utils.helpers import format_file_size, validate_pdf_file, parse_page_ranges
import pymupdf as fitz


# ──────────────────────────────────────────────────────────────────────────────
# WORKER MULTIHILO PARA CARGA ASÍNCRONA DE MINIATURAS
# ──────────────────────────────────────────────────────────────────────────────

class ThumbnailLoaderThread(QThread):
    """Carga miniaturas de páginas en segundo plano sin congelar la interfaz."""
    thumbnail_ready = Signal(int, QImage)  # (page_index, image)
    finished_loading = Signal()

    def __init__(self, filepath: str, page_indices: list[int], target_width: int = 150):
        super().__init__()
        self.filepath = filepath
        self.page_indices = page_indices
        self.target_width = target_width
        self._is_cancelled = False

    def run(self):
        try:
            doc = fitz.open(self.filepath)
            for idx in self.page_indices:
                if self.isInterruptionRequested() or self._is_cancelled:
                    break
                if idx < 0 or idx >= doc.page_count:
                    continue

                page = doc[idx]
                scale = self.target_width / max(1.0, page.rect.width)
                mat = fitz.Matrix(scale, scale)
                pix = page.get_pixmap(matrix=mat, alpha=False)

                # Convertir a QImage
                img_format = QImage.Format.Format_RGB888
                qimg = QImage(
                    pix.samples, pix.width, pix.height, pix.stride, img_format
                ).copy()

                self.thumbnail_ready.emit(idx, qimg)
            doc.close()
        except Exception:
            pass
        finally:
            self.finished_loading.emit()

    def cancel(self):
        self._is_cancelled = True
        self.requestInterruption()


# ──────────────────────────────────────────────────────────────────────────────
# PANEL PRINCIPAL DEL EDITOR Y VISOR
# ──────────────────────────────────────────────────────────────────────────────

class EditorPanel(QWidget):
    """Panel interactivo de edición y visor de páginas PDF."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._current_page_idx: int = 0
        self._page_order: list[int] = []       # Índices de páginas en el orden actual
        self._rotations: dict[int, int] = {}    # Rotaciones adicionales por índice de visualización
        self._thumb_thread: Optional[ThumbnailLoaderThread] = None
        self._worker: Optional[PDFWorker] = None
        self._zoom_factor: float = 1.0

        # Ruta temporal de firma en imagen
        self._signature_image_path: Optional[str] = None

        # Timer para debouncing suave de previsualizaciones
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._render_current_page_preview)

        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(12)

        # ── Encabezado ──
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("✏️  Editor y Visor PDF")
        title.setStyleSheet(
            "font-size: 20pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;"
        )
        subtitle = QLabel("Visualiza, reordena y aplica marcas de agua, firmas o numeración en tiempo real.")
        subtitle.setStyleSheet(
            "font-size: 10pt; color: #ABABAB; background: transparent; border: none;"
        )
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header_row.addLayout(title_box)
        header_row.addStretch()

        # Botones de cabecera
        self.btn_open_file = QPushButton("📂 Abrir PDF")
        self.btn_open_file.setFixedHeight(38)
        self.btn_open_file.setToolTip("Cargar un documento PDF para ver y editar sus páginas")
        self.btn_open_file.clicked.connect(self._choose_file)

        self.btn_save_all = QPushButton("💾 Guardar Como...")
        self.btn_save_all.setObjectName("btn_primary")
        self.btn_save_all.setFixedHeight(38)
        self.btn_save_all.setToolTip("Guardar el documento completo con el nuevo orden de páginas y rotaciones")
        self.btn_save_all.setEnabled(False)
        self.btn_save_all.clicked.connect(self._save_modified_pdf)

        header_row.addWidget(self.btn_open_file)
        header_row.addWidget(self.btn_save_all)
        main_layout.addLayout(header_row)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #3D3D3F; max-height: 1px;")
        main_layout.addWidget(sep)

        # ── Contenedor central (Stack: Vista vacía / Vista de trabajo) ──
        self.view_stack = QStackedWidget()

        # Vista 0: DropZone vacía
        self.empty_view = QWidget()
        empty_layout = QVBoxLayout(self.empty_view)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_zone = DropZone(self, single_file=True)
        self.drop_zone.setFixedHeight(260)
        self.drop_zone.setFixedWidth(550)
        self.drop_zone.files_dropped.connect(self._load_file)
        empty_layout.addWidget(self.drop_zone)
        self.view_stack.addWidget(self.empty_view)

        # Vista 1: Editor interactivo
        self.editor_view = QWidget()
        self._setup_editor_view()
        self.view_stack.addWidget(self.editor_view)

        main_layout.addWidget(self.view_stack, 1)

        # Barra de progreso común para operaciones
        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel_worker)
        main_layout.addWidget(self.progress_panel)

        self.view_stack.setCurrentIndex(0)

    # ──────────────────────────────────────────────────────────────────────────
    # CONSTRUCCIÓN DE LA VISTA DE EDICIÓN (3 COLUMNAS)
    # ──────────────────────────────────────────────────────────────────────────

    def _setup_editor_view(self):
        layout = QHBoxLayout(self.editor_view)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background-color: #3D3D3F; width: 2px; }")

        # ══════════════════════════════════════════════════════════════════════
        # COLUMNA 1: MINIATURAS DE PÁGINAS (Izquierda)
        # ══════════════════════════════════════════════════════════════════════
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(8)

        # Título y acciones rápidas
        top_bar = QHBoxLayout()
        self.lbl_pages_count = QLabel("PÁGINAS")
        self.lbl_pages_count.setStyleSheet(
            "color: #ABABAB; font-size: 9pt; font-weight: 700; background: transparent; border: none;"
        )
        top_bar.addWidget(self.lbl_pages_count)
        top_bar.addStretch()

        self.btn_move_up = _mini_btn("▲", "Mover arriba", self._move_page_up)
        self.btn_move_down = _mini_btn("▼", "Mover abajo", self._move_page_down)
        self.btn_rotate_page = _mini_btn("↻", "Rotar página 90°", self._rotate_current_page)
        self.btn_delete_page = _mini_btn("🗑️", "Eliminar página", self._delete_current_page)
        self.btn_delete_page.setObjectName("btn_danger")

        for b in (self.btn_move_up, self.btn_move_down, self.btn_rotate_page, self.btn_delete_page):
            top_bar.addWidget(b)
        left_layout.addLayout(top_bar)

        # Lista de miniaturas
        self.thumb_list = QListWidget()
        self.thumb_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.thumb_list.setIconSize(QSize(130, 170))
        self.thumb_list.setSpacing(6)
        self.thumb_list.setFixedWidth(200)
        self.thumb_list.setStyleSheet("""
            QListWidget {
                background-color: #161618;
                border: 1px solid #3D3D3F;
                border-radius: 10px;
                padding: 6px;
            }
            QListWidget::item {
                background-color: #242426;
                color: #FFFFFF;
                border-radius: 8px;
                padding: 6px;
                margin-bottom: 4px;
            }
            QListWidget::item:selected {
                background-color: #383478;
                border: 2px solid #6E6AE8;
            }
        """)
        self.thumb_list.currentRowChanged.connect(self._on_page_selected)
        self.thumb_list.model().rowsMoved.connect(self._on_rows_moved)
        left_layout.addWidget(self.thumb_list)

        splitter.addWidget(left_widget)

        # ══════════════════════════════════════════════════════════════════════
        # COLUMNA 2: VISOR CENTRAL HD (Centro)
        # ══════════════════════════════════════════════════════════════════════
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(8, 0, 8, 0)
        center_layout.setSpacing(8)

        # Barra superior del visor con navegación y zoom
        nav_bar = QHBoxLayout()
        self.btn_prev_page = QPushButton("◀ Anterior")
        self.btn_prev_page.setFixedHeight(32)
        self.btn_prev_page.clicked.connect(self._prev_page)

        self.lbl_current_page = QLabel("Página 1 de 1")
        self.lbl_current_page.setStyleSheet(
            "font-weight: 600; font-size: 10pt; color: #FFFFFF; background: transparent; border: none;"
        )

        self.btn_next_page = QPushButton("Siguiente ▶")
        self.btn_next_page.setFixedHeight(32)
        self.btn_next_page.clicked.connect(self._next_page)

        nav_bar.addWidget(self.btn_prev_page)
        nav_bar.addWidget(self.lbl_current_page)
        nav_bar.addWidget(self.btn_next_page)
        nav_bar.addStretch()

        # Controles de Zoom
        self.btn_zoom_out = _mini_btn("－", "Alejar", self._zoom_out)
        self.lbl_zoom = QLabel("100%")
        self.lbl_zoom.setStyleSheet("color: #ABABAB; font-size: 9pt; background: transparent; border: none;")
        self.btn_zoom_in = _mini_btn("＋", "Acercar", self._zoom_in)
        self.btn_zoom_fit = QPushButton("Ajustar")
        self.btn_zoom_fit.setFixedHeight(28)
        self.btn_zoom_fit.setStyleSheet("padding: 2px 10px; font-size: 8pt;")
        self.btn_zoom_fit.clicked.connect(self._zoom_reset)

        nav_bar.addWidget(self.btn_zoom_out)
        nav_bar.addWidget(self.lbl_zoom)
        nav_bar.addWidget(self.btn_zoom_in)
        nav_bar.addWidget(self.btn_zoom_fit)

        center_layout.addLayout(nav_bar)

        # Área de Scroll del Visor
        self.viewer_scroll = QScrollArea()
        self.viewer_scroll.setWidgetResizable(True)
        self.viewer_scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.viewer_scroll.setStyleSheet("""
            QScrollArea {
                background-color: #111113;
                border: 1px solid #3D3D3F;
                border-radius: 12px;
            }
        """)

        # Label contenedor de la imagen de la página
        self.viewer_label = QLabel()
        self.viewer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.viewer_label.setStyleSheet("background: transparent; border: none;")
        self.viewer_scroll.setWidget(self.viewer_label)
        center_layout.addWidget(self.viewer_scroll, 1)

        # Botón para actualizar vista previa en vivo
        preview_bar = QHBoxLayout()
        self.btn_refresh_preview = QPushButton("👁️ Actualizar Vista Previa")
        self.btn_refresh_preview.setFixedHeight(34)
        self.btn_refresh_preview.setStyleSheet("""
            QPushButton {
                background-color: #2C2C2E;
                border: 1px solid #6E6AE8;
                border-radius: 8px;
                color: #FFFFFF;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #383478;
            }
        """)
        self.btn_refresh_preview.clicked.connect(self._render_current_page_preview)
        preview_bar.addStretch()
        preview_bar.addWidget(self.btn_refresh_preview)
        center_layout.addLayout(preview_bar)

        splitter.addWidget(center_widget)

        # ══════════════════════════════════════════════════════════════════════
        # COLUMNA 3: HERRAMIENTAS DE EDICIÓN (Derecha)
        # ══════════════════════════════════════════════════════════════════════
        tools_widget = QWidget()
        tools_layout = QVBoxLayout(tools_widget)
        tools_layout.setContentsMargins(8, 0, 0, 0)
        tools_layout.setSpacing(10)
        tools_widget.setFixedWidth(330)

        tools_title = QLabel("HERRAMIENTAS")
        tools_title.setStyleSheet(
            "color: #ABABAB; font-size: 9pt; font-weight: 700; background: transparent; border: none;"
        )
        tools_layout.addWidget(tools_title)

        # Tabs de herramientas
        self.tool_tabs = QTabWidget()
        self.tool_tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 8px 12px;
                font-size: 9pt;
            }
        """)

        # ── TAB 1: MARCA DE AGUA ──
        tab_wm = QWidget()
        tab_wm_layout = QVBoxLayout(tab_wm)
        tab_wm_layout.setContentsMargins(8, 12, 8, 8)
        tab_wm_layout.setSpacing(10)

        # Tipo
        self.radio_wm_text = QRadioButton("Texto personalizado")
        self.radio_wm_text.setChecked(True)
        self.radio_wm_img = QRadioButton("Imagen (.PNG)")
        tab_wm_layout.addWidget(self.radio_wm_text)

        # Opciones de Texto
        self.wm_text_input = QLineEdit()
        self.wm_text_input.setPlaceholderText("Ej. CONFIDENCIAL")
        self.wm_text_input.setText("CONFIDENCIAL")
        self.wm_text_input.textChanged.connect(self._on_tool_input_changed)
        tab_wm_layout.addWidget(self.wm_text_input)

        # Presets rápidos
        presets_row = QHBoxLayout()
        for preset in ("CONFIDENCIAL", "BORRADOR", "COPIA"):
            pbtn = QPushButton(preset)
            pbtn.setFixedHeight(24)
            pbtn.setStyleSheet("font-size: 7.5pt; padding: 2px 6px; border-radius: 4px;")
            pbtn.clicked.connect(lambda _, txt=preset: self.wm_text_input.setText(txt))
            presets_row.addWidget(pbtn)
        tab_wm_layout.addLayout(presets_row)

        tab_wm_layout.addWidget(self.radio_wm_img)

        # Selector de imagen para marca de agua
        self.wm_img_btn = QPushButton("📁 Seleccionar Imagen PNG...")
        self.wm_img_btn.setFixedHeight(30)
        self.wm_img_btn.clicked.connect(self._select_wm_image)
        tab_wm_layout.addWidget(self.wm_img_btn)
        self.lbl_wm_img_name = QLabel("Ninguna imagen seleccionada")
        self.lbl_wm_img_name.setStyleSheet("color: #6E6AE8; font-size: 8pt; background: transparent; border: none;")
        tab_wm_layout.addWidget(self.lbl_wm_img_name)

        # Slider Ángulo
        tab_wm_layout.addWidget(_label("Ángulo de rotación:"))
        rot_row = QHBoxLayout()
        self.slider_wm_angle = QSlider(Qt.Orientation.Horizontal)
        self.slider_wm_angle.setRange(-90, 90)
        self.slider_wm_angle.setValue(45)
        self.lbl_wm_angle_val = QLabel("45°")
        self.slider_wm_angle.valueChanged.connect(
            lambda v: (self.lbl_wm_angle_val.setText(f"{v}°"), self._on_tool_input_changed())
        )
        rot_row.addWidget(self.slider_wm_angle)
        rot_row.addWidget(self.lbl_wm_angle_val)
        tab_wm_layout.addLayout(rot_row)

        # Slider Opacidad
        tab_wm_layout.addWidget(_label("Opacidad / Transparencia:"))
        op_row = QHBoxLayout()
        self.slider_wm_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_wm_opacity.setRange(10, 90)
        self.slider_wm_opacity.setValue(30)
        self.lbl_wm_op_val = QLabel("30%")
        self.slider_wm_opacity.valueChanged.connect(
            lambda v: (self.lbl_wm_op_val.setText(f"{v}%"), self._on_tool_input_changed())
        )
        op_row.addWidget(self.slider_wm_opacity)
        op_row.addWidget(self.lbl_wm_op_val)
        tab_wm_layout.addLayout(op_row)

        # Ámbito
        tab_wm_layout.addWidget(_label("Aplicar en:"))
        self.combo_wm_scope = QComboBox()
        self.combo_wm_scope.addItems(["Todas las páginas", "Solo página actual"])
        tab_wm_layout.addWidget(self.combo_wm_scope)

        self.btn_apply_watermark = QPushButton("💧 Aplicar Marca de Agua")
        self.btn_apply_watermark.setObjectName("btn_primary")
        self.btn_apply_watermark.setFixedHeight(38)
        self.btn_apply_watermark.clicked.connect(self._apply_watermark_action)
        tab_wm_layout.addStretch()
        tab_wm_layout.addWidget(self.btn_apply_watermark)

        self.tool_tabs.addTab(tab_wm, "💧 Marca Agua")

        # ── TAB 2: FIRMA / ESTAMPAR ──
        tab_sig = QWidget()
        tab_sig_layout = QVBoxLayout(tab_sig)
        tab_sig_layout.setContentsMargins(8, 12, 8, 8)
        tab_sig_layout.setSpacing(10)

        tab_sig_layout.addWidget(_label("Imagen de la firma (.png transparente):"))
        self.btn_select_sig = QPushButton("📁 Cargar Firma...")
        self.btn_select_sig.setFixedHeight(32)
        self.btn_select_sig.clicked.connect(self._select_sig_image)
        tab_sig_layout.addWidget(self.btn_select_sig)

        self.lbl_sig_file = QLabel("Ninguna firma cargada")
        self.lbl_sig_file.setStyleSheet("color: #6E6AE8; font-size: 8pt; background: transparent; border: none;")
        tab_sig_layout.addWidget(self.lbl_sig_file)

        tab_sig_layout.addWidget(_label("Texto aclaratorio / pie:"))
        self.sig_text_input = QLineEdit()
        self.sig_text_input.setPlaceholderText("Ej. Firmado digitalmente")
        self.sig_text_input.textChanged.connect(self._on_tool_input_changed)
        tab_sig_layout.addWidget(self.sig_text_input)

        tab_sig_layout.addWidget(_label("Posición en la página:"))
        self.combo_sig_pos = QComboBox()
        self.combo_sig_pos.addItem("Inferior Derecha", "bottom-right")
        self.combo_sig_pos.addItem("Inferior Izquierda", "bottom-left")
        self.combo_sig_pos.addItem("Inferior Centro", "bottom-center")
        self.combo_sig_pos.addItem("Superior Derecha", "top-right")
        self.combo_sig_pos.addItem("Centro", "center")
        self.combo_sig_pos.currentIndexChanged.connect(self._on_tool_input_changed)
        tab_sig_layout.addWidget(self.combo_sig_pos)

        tab_sig_layout.addWidget(_label("Destino:"))
        self.combo_sig_scope = QComboBox()
        self.combo_sig_scope.addItems(["Página actual", "Todas las páginas"])
        tab_sig_layout.addWidget(self.combo_sig_scope)

        self.btn_apply_signature = QPushButton("✍️ Estampar Firma")
        self.btn_apply_signature.setObjectName("btn_primary")
        self.btn_apply_signature.setFixedHeight(38)
        self.btn_apply_signature.clicked.connect(self._apply_signature_action)
        tab_sig_layout.addStretch()
        tab_sig_layout.addWidget(self.btn_apply_signature)

        self.tool_tabs.addTab(tab_sig, "✍️ Firma")

        # ── TAB 3: NUMERACIÓN ──
        tab_num = QWidget()
        tab_num_layout = QVBoxLayout(tab_num)
        tab_num_layout.setContentsMargins(8, 12, 8, 8)
        tab_num_layout.setSpacing(10)

        tab_num_layout.addWidget(_label("Formato de numeración:"))
        self.combo_num_fmt = QComboBox()
        self.combo_num_fmt.addItem("Página {page} de {total}", "Página {page} de {total}")
        self.combo_num_fmt.addItem("Pág. {page}/{total}", "Pág. {page}/{total}")
        self.combo_num_fmt.addItem("{page} / {total}", "{page} / {total}")
        self.combo_num_fmt.addItem("- {page} -", "- {page} -")
        self.combo_num_fmt.addItem("{page}", "{page}")
        self.combo_num_fmt.currentIndexChanged.connect(self._on_tool_input_changed)
        tab_num_layout.addWidget(self.combo_num_fmt)

        tab_num_layout.addWidget(_label("Ubicación:"))
        self.combo_num_pos = QComboBox()
        self.combo_num_pos.addItem("Pie de página (Centro)", "bottom-center")
        self.combo_num_pos.addItem("Pie de página (Derecha)", "bottom-right")
        self.combo_num_pos.addItem("Pie de página (Izquierda)", "bottom-left")
        self.combo_num_pos.addItem("Encabezado (Centro)", "top-center")
        self.combo_num_pos.addItem("Encabezado (Derecha)", "top-right")
        self.combo_num_pos.currentIndexChanged.connect(self._on_tool_input_changed)
        tab_num_layout.addWidget(self.combo_num_pos)

        tab_num_layout.addWidget(_label("Iniciar en número:"))
        self.spin_num_start = QSpinBox()
        self.spin_num_start.setRange(1, 9999)
        self.spin_num_start.setValue(1)
        self.spin_num_start.valueChanged.connect(self._on_tool_input_changed)
        tab_num_layout.addWidget(self.spin_num_start)

        self.btn_apply_numbers = QPushButton("🔢 Insertar Numeración")
        self.btn_apply_numbers.setObjectName("btn_primary")
        self.btn_apply_numbers.setFixedHeight(38)
        self.btn_apply_numbers.clicked.connect(self._apply_numbering_action)
        tab_num_layout.addStretch()
        tab_num_layout.addWidget(self.btn_apply_numbers)

        self.tool_tabs.addTab(tab_num, "🔢 Numeración")

        tools_layout.addWidget(self.tool_tabs)
        splitter.addWidget(tools_widget)

        # Ajuste de proporciones iniciales: 20% lista, 50% visor, 30% herramientas
        splitter.setSizes([200, 520, 320])
        layout.addWidget(splitter)

    # ──────────────────────────────────────────────────────────────────────────
    # CARGA DE ARCHIVO Y MINIATURAS MULTIHILO
    # ──────────────────────────────────────────────────────────────────────────

    def _choose_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Abrir documento PDF", "", "Archivos PDF (*.pdf)"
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

        if error == "ENCRYPTED":
            QMessageBox.warning(
                self, "Documento Protegido",
                f"El archivo '{Path(fp).name}' tiene contraseña de protección.\n\n"
                "Para poder editarlo o visualizarlo, descífralo primero en la pestaña '🔐 Seguridad' de PrivatePDF Pro."
            )
            return

        self._current_file = fp
        self._current_page_idx = 0
        self._rotations.clear()

        try:
            doc = fitz.open(fp)
            total_pages = doc.page_count
            doc.close()
        except Exception as e:
            QMessageBox.warning(self, "Error al abrir", f"No se pudo leer el PDF: {e}")
            return

        self._page_order = list(range(total_pages))
        self.lbl_pages_count.setText(f"PÁGINAS ({total_pages})")
        self.btn_save_all.setEnabled(True)

        # Cambiar al modo de edición interactiva
        self.view_stack.setCurrentIndex(1)

        # Poblar lista de miniaturas e iniciar carga asíncrona
        self._start_async_thumbnail_loading()

        # Renderizar la primera página en el visor central
        self._render_current_page_preview()

    def _start_async_thumbnail_loading(self):
        """Inicializa los ítems en la lista y lanza el QThread para renderizar miniaturas."""
        # Cancelar thread anterior si existía
        if self._thumb_thread and self._thumb_thread.isRunning():
            self._thumb_thread.cancel()
            self._thumb_thread.wait(1000)

        self.thumb_list.clear()

        # Crear placeholders rápidos
        for i, orig_idx in enumerate(self._page_order):
            item = QListWidgetItem(f"Página {i + 1}")
            item.setData(Qt.ItemDataRole.UserRole, orig_idx)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.thumb_list.addItem(item)

        if self.thumb_list.count() > 0:
            self.thumb_list.setCurrentRow(0)

        # Lanzar loader multihilo
        self._thumb_thread = ThumbnailLoaderThread(self._current_file, self._page_order)
        self._thumb_thread.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._thumb_thread.start()

    def _on_thumbnail_ready(self, page_index: int, image: QImage):
        """Recibe una miniatura procesada desde el thread y la asigna al ítem correspondiente."""
        # Buscar el ítem que corresponde a este page_index
        for row in range(self.thumb_list.count()):
            item = self.thumb_list.item(row)
            if item.data(Qt.ItemDataRole.UserRole) == page_index:
                pix = QPixmap.fromImage(image)
                item.setIcon(QIcon(pix))
                break

    # ──────────────────────────────────────────────────────────────────────────
    # RENDERIZADO DEL VISOR CENTRAL HD
    # ──────────────────────────────────────────────────────────────────────────

    def _render_current_page_preview(self):
        """Renderiza en alta calidad la página activa con previsualización de cambios."""
        if not self._current_file or not self._page_order:
            return

        total = len(self._page_order)
        if self._current_page_idx >= total:
            self._current_page_idx = max(0, total - 1)

        orig_idx = self._page_order[self._current_page_idx]
        rot_offset = self._rotations.get(self._current_page_idx, 0)

        self.lbl_current_page.setText(f"Página {self._current_page_idx + 1} de {total}")
        self.btn_prev_page.setEnabled(self._current_page_idx > 0)
        self.btn_next_page.setEnabled(self._current_page_idx < total - 1)

        # Parámetros en vivo de Marca de agua
        wm_text = None
        wm_angle = 45
        wm_opacity = 0.3
        if self.radio_wm_text.isChecked():
            wm_text = self.wm_text_input.text()
            wm_angle = self.slider_wm_angle.value()
            wm_opacity = self.slider_wm_opacity.value() / 100.0

        # Parámetros en vivo de Firma
        sig_img = self._signature_image_path
        sig_pos = self.combo_sig_pos.currentData()

        # Parámetros en vivo de Numeración
        num_fmt = self.combo_num_fmt.currentData()
        num_pos = self.combo_num_pos.currentData()

        try:
            png_data = generate_live_preview(
                input_path=self._current_file,
                page_index=orig_idx,
                watermark_text=wm_text,
                watermark_opacity=wm_opacity,
                watermark_angle=wm_angle,
                stamp_img_path=sig_img,
                stamp_position=sig_pos,
                numbering_format=num_fmt,
                numbering_position=num_pos,
                rotation_offset=rot_offset
            )
            pix = QPixmap()
            pix.loadFromData(png_data)

            # Aplicar zoom
            if self._zoom_factor != 1.0:
                scaled_w = int(pix.width() * self._zoom_factor)
                scaled_h = int(pix.height() * self._zoom_factor)
                pix = pix.scaled(scaled_w, scaled_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

            self.viewer_label.setPixmap(pix)
            self.lbl_zoom.setText(f"{int(self._zoom_factor * 100)}%")
        except Exception as e:
            pass

    def _on_tool_input_changed(self):
        """Debounce sutil para actualizar la vista previa interactiva sin congelar."""
        if hasattr(self, '_preview_timer'):
            self._preview_timer.start(120)
        else:
            self._render_current_page_preview()

    def _on_page_selected(self, row: int):
        if row >= 0 and row != self._current_page_idx:
            self._current_page_idx = row
            self._render_current_page_preview()

    def _on_rows_moved(self, parent, start, end, destination, row):
        """Actualiza el orden de las páginas tras arrastrar y soltar en la lista."""
        new_order = []
        for i in range(self.thumb_list.count()):
            new_order.append(self.thumb_list.item(i).data(Qt.ItemDataRole.UserRole))
        self._page_order = new_order
        self._current_page_idx = self.thumb_list.currentRow()
        self._render_current_page_preview()

    # ──────────────────────────────────────────────────────────────────────────
    # NAVEGACIÓN Y ZOOM
    # ──────────────────────────────────────────────────────────────────────────

    def _prev_page(self):
        if self._current_page_idx > 0:
            self.thumb_list.setCurrentRow(self._current_page_idx - 1)

    def _next_page(self):
        if self._current_page_idx < len(self._page_order) - 1:
            self.thumb_list.setCurrentRow(self._current_page_idx + 1)

    def _zoom_in(self):
        if self._zoom_factor < 3.0:
            self._zoom_factor += 0.2
            self._render_current_page_preview()

    def _zoom_out(self):
        if self._zoom_factor > 0.4:
            self._zoom_factor -= 0.2
            self._render_current_page_preview()

    def _zoom_reset(self):
        self._zoom_factor = 1.0
        self._render_current_page_preview()

    # ──────────────────────────────────────────────────────────────────────────
    # ACCIONES RÁPIDAS DE PÁGINAS
    # ──────────────────────────────────────────────────────────────────────────

    def _move_page_up(self):
        row = self.thumb_list.currentRow()
        if row > 0:
            item = self.thumb_list.takeItem(row)
            self.thumb_list.insertItem(row - 1, item)
            self.thumb_list.setCurrentRow(row - 1)
            self._page_order.insert(row - 1, self._page_order.pop(row))
            self._render_current_page_preview()

    def _move_page_down(self):
        row = self.thumb_list.currentRow()
        if row < self.thumb_list.count() - 1:
            item = self.thumb_list.takeItem(row)
            self.thumb_list.insertItem(row + 1, item)
            self.thumb_list.setCurrentRow(row + 1)
            self._page_order.insert(row + 1, self._page_order.pop(row))
            self._render_current_page_preview()

    def _rotate_current_page(self):
        curr = self._rotations.get(self._current_page_idx, 0)
        self._rotations[self._current_page_idx] = (curr + 90) % 360
        self._render_current_page_preview()

    def _delete_current_page(self):
        if len(self._page_order) <= 1:
            QMessageBox.warning(self, "Acción no permitida", "No puedes eliminar la única página del documento.")
            return

        row = self.thumb_list.currentRow()
        if row >= 0:
            self.thumb_list.takeItem(row)
            self._page_order.pop(row)
            self._current_page_idx = min(row, len(self._page_order) - 1)
            self.thumb_list.setCurrentRow(self._current_page_idx)
            self.lbl_pages_count.setText(f"PÁGINAS ({len(self._page_order)})")
            self._render_current_page_preview()

    # ──────────────────────────────────────────────────────────────────────────
    # OPERACIONES DEL PANEL DE HERRAMIENTAS
    # ──────────────────────────────────────────────────────────────────────────

    def _select_wm_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar imagen para marca de agua", "", "Imágenes (*.png *.jpg *.jpeg *.webp)"
        )
        if path:
            self._signature_image_path = path
            self.lbl_wm_img_name.setText(Path(path).name)
            self._render_current_page_preview()

    def _select_sig_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar firma en imagen", "", "Imágenes (*.png *.jpg *.jpeg)"
        )
        if path:
            self._signature_image_path = path
            self.lbl_sig_file.setText(f"✓ {Path(path).name}")
            self._render_current_page_preview()

    def _apply_watermark_action(self):
        if not self._current_file:
            return
        default_dir = os.path.dirname(self._current_file)
        default_name = os.path.join(default_dir, f"marca_agua_{Path(self._current_file).name}")
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF con Marca de Agua", default_name, "PDF (*.pdf)"
        )
        if not out_path:
            return

        scope = self.combo_wm_scope.currentIndex()
        pages = [self._page_order[self._current_page_idx]] if scope == 1 else None

        self.progress_panel.start("Aplicando marca de agua...")

        if self.radio_wm_text.isChecked():
            text = self.wm_text_input.text()
            angle = self.slider_wm_angle.value()
            opacity = self.slider_wm_opacity.value() / 100.0
            self._worker = PDFWorker(
                apply_watermark_text, self._current_file, out_path,
                text, opacity=opacity, angle=angle, pages=pages
            )
        else:
            if not self._signature_image_path or not os.path.exists(self._signature_image_path):
                QMessageBox.warning(self, "Sin imagen", "Selecciona una imagen PNG para la marca de agua.")
                self.progress_panel.reset()
                return
            opacity = self.slider_wm_opacity.value() / 100.0
            self._worker = PDFWorker(
                apply_watermark_image, self._current_file, out_path,
                self._signature_image_path, opacity=opacity, pages=pages
            )

        self._start_worker()

    def _apply_signature_action(self):
        if not self._current_file:
            return
        default_dir = os.path.dirname(self._current_file)
        default_name = os.path.join(default_dir, f"firmado_{Path(self._current_file).name}")
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF con Firma", default_name, "PDF (*.pdf)"
        )
        if not out_path:
            return

        pos = self.combo_sig_pos.currentData()
        target_p = self._page_order[self._current_page_idx]

        self.progress_panel.start("Estampando firma en documento...")
        self._worker = PDFWorker(
            stamp_signature,
            self._current_file, out_path,
            sig_image_path=self._signature_image_path,
            sig_text=self.sig_text_input.text(),
            target_page=target_p,
            position=pos
        )
        self._start_worker()

    def _apply_numbering_action(self):
        if not self._current_file:
            return
        default_dir = os.path.dirname(self._current_file)
        default_name = os.path.join(default_dir, f"numerado_{Path(self._current_file).name}")
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF con Numeración", default_name, "PDF (*.pdf)"
        )
        if not out_path:
            return

        fmt = self.combo_num_fmt.currentData()
        pos = self.combo_num_pos.currentData()
        start = self.spin_num_start.value()

        self.progress_panel.start("Insertando números de página...")
        self._worker = PDFWorker(
            add_page_numbers,
            self._current_file, out_path,
            format_str=fmt,
            position=pos,
            start_num=start
        )
        self._start_worker()

    def _save_modified_pdf(self):
        """Guarda el PDF con el orden reordenado y rotaciones aplicadas."""
        if not self._current_file:
            return
        default_dir = os.path.dirname(self._current_file)
        default_name = os.path.join(default_dir, f"editado_{Path(self._current_file).name}")
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar Documento Reorganizado", default_name, "PDF (*.pdf)"
        )
        if not out_path:
            return

        self.progress_panel.start("Guardando documento modificado...")
        self._worker = PDFWorker(
            save_reordered_document,
            self._current_file, out_path,
            self._page_order,
            rotations=self._rotations
        )
        self._start_worker()

    def _start_worker(self):
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()

    def _on_worker_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        if success:
            QTimer.singleShot(4500, self.progress_panel.reset)

    def _cancel_worker(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
            self.progress_panel.reset()


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS DE UI
# ──────────────────────────────────────────────────────────────────────────────

def _mini_btn(icon: str, tooltip: str, slot) -> QToolButton:
    btn = QToolButton()
    btn.setText(icon)
    btn.setToolTip(tooltip)
    btn.setFixedSize(30, 30)
    btn.setStyleSheet("""
        QToolButton {
            background-color: #2C2C2E;
            border: 1px solid #3D3D3F;
            border-radius: 6px;
            color: #FFFFFF;
            font-size: 10pt;
        }
        QToolButton:hover {
            border-color: #6E6AE8;
            background-color: #3A3A3C;
        }
    """)
    btn.clicked.connect(slot)
    return btn


def _label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "color: #ABABAB; font-size: 8.5pt; font-weight: 600; background: transparent; border: none;"
    )
    return lbl
