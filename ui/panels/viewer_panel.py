"""
Panel de Visor PDF Nativo de alto rendimiento para SupraPDF Studio (v1.1.0 Onyx).
Implementa DEC-004 (Alternativa A: PySide6.QtPdf / QPdfView) y Requisito F21.
Proporciona renderizado C++ acelerado por hardware (60 FPS), búsqueda interactiva
de texto (QPdfSearchModel), árbol de marcadores (QPdfBookmarkModel), miniaturas de página
y puentes de integración continua con Editor Visual y Metadatos Forenses.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QPushButton, QToolButton, QSpinBox, QLineEdit, QTreeView,
    QListWidget, QListWidgetItem, QTabWidget, QFrame,
    QFileDialog, QMessageBox, QSizePolicy, QHeaderView, QMenu
)
from PySide6.QtCore import Qt, Signal, QPointF, QPoint, QRectF, QSize, QSizeF, QModelIndex, QEvent, QTimer
from PySide6.QtGui import (
    QIcon, QPixmap, QImage, QKeySequence, QShortcut, QPalette, QColor,
    QGuiApplication, QPainter, QPolygonF,
)
from PySide6.QtPdf import (
    QPdfDocument, QPdfPageNavigator, QPdfSearchModel, QPdfBookmarkModel
)
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
import qtawesome as qta

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from utils.helpers import get_default_open_dir, remember_last_open_dir, format_file_size
from utils.theme import TOOL_COLORS, get_resolved_theme, theme_manager, get_theme_tokens, ThemeTokens
from utils.tooltip import show_message
from core.i18n import tr, i18n
from core.settings_manager import settings_manager
from core.worker import PDFWorker
from core.ocr.ocr_engine import ocr_engine
from core.ocr.ocr_tasks import run_ocr_job, DEFAULT_LANG

ACCENT = TOOL_COLORS.get("viewer", "#22C55E")  # Verde Esmeralda Onyx

# Debounce de la búsqueda y tiempo tras el cual se declara «Sin coincidencias»
SEARCH_DEBOUNCE_MS = 300
SEARCH_SETTLE_MS = 700
# Lote de miniaturas por tick de QTimer para no bloquear la UI en PDFs extensos
THUMBNAIL_BATCH_SIZE = 8


class _SelectionOverlay(QWidget):
    """Capa transparente sobre el viewport de QPdfView que pinta la selección de texto activa."""

    def __init__(self, viewport: QWidget, painter_fn):
        super().__init__(viewport)
        self._painter_fn = painter_fn
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        # Estilo local propio: el QSS sin selector del viewport se heredaría y la volvería opaca.
        self.setStyleSheet("background: transparent; border: none;")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._painter_fn(painter)
        painter.end()


class ViewerPanel(BasePanel):
    """Panel de visualización documental nativa con PySide6.QtPdf."""

    # Señal para puentes de integración hacia otros módulos: (target_tool_id, file_path)
    action_requested = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: Optional[str] = None
        self._rotation_angle: int = 0
        self._current_match_idx: int = 0
        self._rotated_temp_file: Optional[str] = None
        self._current_theme: str = "dark"
        self._separators: list[QFrame] = []

        # Búsqueda: debounce + estado (evita búsquedas concurrentes y saltos reentrantes)
        self._pending_query: str = ""
        self._jump_pending: bool = False
        self._search_generation: int = 0
        self.search_results: list = []
        self.current_search_index: int = -1
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(SEARCH_DEBOUNCE_MS)
        self._search_timer.timeout.connect(self._execute_search)
        self._search_settle_timer = QTimer(self)
        self._search_settle_timer.setSingleShot(True)
        self._search_settle_timer.setInterval(SEARCH_SETTLE_MS)
        self._search_settle_timer.timeout.connect(self._on_search_settled)

        # Selección de texto (QPdfView no expone API de selección: se implementa sobre QPdfDocument)
        self._text_flags = (
            Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self._selection = None          # QPdfSelection activa
        self._selection_page: int = -1
        self._sel_anchor: Optional[tuple[int, QPointF]] = None

        # OCR en segundo plano
        self._ocr_worker: Optional[PDFWorker] = None
        self._ocr_output: Optional[str] = None

        # Carga progresiva de miniaturas por lotes con token de generación
        self._thumb_generation: int = 0
        self._thumb_next_page: int = 0
        self._thumb_total_pages: int = 0
        self._thumb_timer = QTimer(self)
        self._thumb_timer.setInterval(0)
        self._thumb_timer.timeout.connect(self._load_next_thumbnail_batch)

        # Componentes base del motor QtPdf
        self.pdf_document = QPdfDocument(self)
        self.search_model = QPdfSearchModel(self)
        self.search_model.setDocument(self.pdf_document)
        self.search_model.countChanged.connect(self._on_search_count_changed)
        self.bookmark_model = QPdfBookmarkModel(self)
        self.bookmark_model.setDocument(self.pdf_document)

        self._setup_ui()
        self._setup_shortcuts()

        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def load_pdf(self, path: str):
        """Carga programática de un archivo PDF en el visor."""
        self._load_file(path)

    def load_document(self, path: str):
        """Alias público para cargar un nuevo documento con reseteo preventivo de búsqueda."""
        self._load_file(path)

    def open_file(self, path: str):
        """Alias público para abrir un documento PDF en el visor."""
        self._load_file(path)

    def set_document(self, path: str):
        """Alias público para establecer el documento activo en el visor."""
        self._load_file(path)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ══════════════════════════════════════════════════════════════════════
        # 1. ESTADO VACÍO: DROPZONE
        # ══════════════════════════════════════════════════════════════════════
        self.drop_container = QWidget()
        drop_layout = QVBoxLayout(self.drop_container)
        drop_layout.setContentsMargins(36, 36, 36, 36)
        drop_layout.setSpacing(16)

        # Cabecera de estado inicial
        h_info = QHBoxLayout()
        icon_head = QLabel()
        icon_head.setPixmap(qta.icon("fa5s.book-open", color=ACCENT).pixmap(32, 32))
        icon_head.setStyleSheet("background: transparent; border: none;")
        h_info.addWidget(icon_head)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        self.lbl_init_title = QLabel(tr("panels.viewer.title", "Visor PDF Nativo C++"))
        self.lbl_init_title.setStyleSheet("font-size: 16pt; font-weight: 800; color: #FFFFFF; background: transparent; border: none;")
        self.lbl_init_subtitle = QLabel(tr("panels.viewer.subtitle", "Lectura fluida a 60 FPS, navegación por marcadores, miniaturas y búsqueda de alta precisión."))
        self.lbl_init_subtitle.setStyleSheet("font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;")
        v_head.addWidget(self.lbl_init_title)
        v_head.addWidget(self.lbl_init_subtitle)
        h_info.addLayout(v_head)
        h_info.addStretch()
        drop_layout.addLayout(h_info)

        self.drop_zone = DropZone(
            single_file=True,
            allowed_extensions=[".pdf"],
            dialog_filter="Archivos PDF (*.pdf)",
            dialog_title="Seleccionar PDF para Visualizar",
            accent_color=ACCENT
        )
        self.drop_zone.files_dropped.connect(self._load_file)
        drop_layout.addWidget(self.drop_zone, 1)

        main_layout.addWidget(self.drop_container)

        # ══════════════════════════════════════════════════════════════════════
        # 2. CONTENEDOR PRINCIPAL DEL VISOR (OCULTO INICIALMENTE)
        # ══════════════════════════════════════════════════════════════════════
        self.viewer_container = QWidget()
        v_layout = QVBoxLayout(self.viewer_container)
        v_layout.setContentsMargins(0, 0, 0, 0)
        v_layout.setSpacing(0)

        # --- BARRA DE HERRAMIENTAS SUPERIOR ---
        self.toolbar_widget = QFrame()
        self.toolbar_widget.setObjectName("viewer_toolbar")
        self.toolbar_widget.setFixedHeight(44)
        tb_layout = QHBoxLayout(self.toolbar_widget)
        tb_layout.setContentsMargins(10, 4, 10, 4)
        tb_layout.setSpacing(6)

        # Botón Colapsar/Expandir Panel Lateral
        self.btn_toggle_sidebar = QToolButton()
        self.btn_toggle_sidebar.setIcon(qta.icon("fa5s.columns", color="#CBD5E1"))
        self.btn_toggle_sidebar.setToolTip(tr("panels.viewer.tooltip_toggle_sidebar", "Mostrar/Ocultar Marcadores y Miniaturas"))
        self.btn_toggle_sidebar.setCheckable(True)
        self.btn_toggle_sidebar.setChecked(True)
        self.btn_toggle_sidebar.clicked.connect(self._toggle_side_panel)
        tb_layout.addWidget(self.btn_toggle_sidebar)

        tb_layout.addWidget(self._create_v_separator())

        # Paginación
        self.btn_first_page = QToolButton()
        self.btn_first_page.setIcon(qta.icon("fa5s.angle-double-left", color="#CBD5E1"))
        self.btn_first_page.setToolTip(tr("panels.viewer.tooltip_first_page", "Primera página"))
        self.btn_first_page.clicked.connect(self._first_page)
        tb_layout.addWidget(self.btn_first_page)

        self.btn_prev_page = QToolButton()
        self.btn_prev_page.setIcon(qta.icon("fa5s.angle-left", color="#CBD5E1"))
        self.btn_prev_page.setToolTip(tr("panels.viewer.tooltip_prev_page", "Página anterior (RePág)"))
        self.btn_prev_page.clicked.connect(self._prev_page)
        tb_layout.addWidget(self.btn_prev_page)

        self.spin_page = QSpinBox()
        self.spin_page.setMinimum(1)
        self.spin_page.setMaximum(1)
        self.spin_page.setFixedWidth(56)
        self.spin_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_page.valueChanged.connect(self._on_spin_page_changed)
        tb_layout.addWidget(self.spin_page)

        self.lbl_total_pages = QLabel("/ 1")
        self.lbl_total_pages.setStyleSheet("color: #94A3B8; font-size: 9pt; font-weight: 600;")
        tb_layout.addWidget(self.lbl_total_pages)

        self.btn_next_page = QToolButton()
        self.btn_next_page.setIcon(qta.icon("fa5s.angle-right", color="#CBD5E1"))
        self.btn_next_page.setToolTip(tr("panels.viewer.tooltip_next_page", "Página siguiente (AvPág)"))
        self.btn_next_page.clicked.connect(self._next_page)
        tb_layout.addWidget(self.btn_next_page)

        self.btn_last_page = QToolButton()
        self.btn_last_page.setIcon(qta.icon("fa5s.angle-double-right", color="#CBD5E1"))
        self.btn_last_page.setToolTip(tr("panels.viewer.tooltip_last_page", "Última página"))
        self.btn_last_page.clicked.connect(self._last_page)
        tb_layout.addWidget(self.btn_last_page)

        tb_layout.addWidget(self._create_v_separator())

        # Modo de visualización: SinglePage vs MultiPage
        self.btn_view_mode = QToolButton()
        self.btn_view_mode.setIcon(qta.icon("fa5s.scroll", color="#CBD5E1"))
        self.btn_view_mode.setToolTip(tr("panels.viewer.tooltip_view_mode", "Alternar modo continuo / página única"))
        self.btn_view_mode.setCheckable(True)
        self.btn_view_mode.setChecked(True)
        self.btn_view_mode.clicked.connect(self._toggle_view_mode)
        tb_layout.addWidget(self.btn_view_mode)

        # Rotar vista
        self.btn_rotate = QToolButton()
        self.btn_rotate.setIcon(qta.icon("fa5s.redo", color="#CBD5E1"))
        self.btn_rotate.setToolTip(tr("panels.viewer.tooltip_rotate", "Rotar documento en pantalla (+90°)"))
        self.btn_rotate.clicked.connect(self._rotate_view)
        tb_layout.addWidget(self.btn_rotate)

        tb_layout.addWidget(self._create_v_separator())

        # Controles de Zoom
        self.btn_zoom_out = QToolButton()
        self.btn_zoom_out.setIcon(qta.icon("fa5s.search-minus", color="#CBD5E1"))
        self.btn_zoom_out.setToolTip(tr("panels.viewer.tooltip_zoom_out", "Reducir zoom (Ctrl -)"))
        self.btn_zoom_out.clicked.connect(self._zoom_out)
        tb_layout.addWidget(self.btn_zoom_out)

        self.lbl_zoom = QLabel("100%")
        self.lbl_zoom.setFixedWidth(44)
        self.lbl_zoom.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_zoom.setStyleSheet("color: #CBD5E1; font-size: 8.5pt; font-weight: 600;")
        tb_layout.addWidget(self.lbl_zoom)

        self.btn_zoom_in = QToolButton()
        self.btn_zoom_in.setIcon(qta.icon("fa5s.search-plus", color="#CBD5E1"))
        self.btn_zoom_in.setToolTip(tr("panels.viewer.tooltip_zoom_in", "Aumentar zoom (Ctrl +)"))
        self.btn_zoom_in.clicked.connect(self._zoom_in)
        tb_layout.addWidget(self.btn_zoom_in)

        self.btn_fit_width = QToolButton()
        self.btn_fit_width.setIcon(qta.icon("fa5s.arrows-alt-h", color="#CBD5E1"))
        self.btn_fit_width.setToolTip(tr("panels.viewer.tooltip_fit_width", "Ajustar al ancho de la ventana"))
        self.btn_fit_width.clicked.connect(self._zoom_fit_width)
        tb_layout.addWidget(self.btn_fit_width)

        self.btn_fit_page = QToolButton()
        self.btn_fit_page.setIcon(qta.icon("fa5s.expand", color="#CBD5E1"))
        self.btn_fit_page.setToolTip(tr("panels.viewer.tooltip_fit_page", "Ajustar página completa"))
        self.btn_fit_page.clicked.connect(self._zoom_fit_page)
        tb_layout.addWidget(self.btn_fit_page)

        self.btn_zoom_reset = QToolButton()
        self.btn_zoom_reset.setText("1:1")
        self.btn_zoom_reset.setToolTip(tr("panels.viewer.tooltip_zoom_reset", "Restablecer zoom al 100%"))
        self.btn_zoom_reset.clicked.connect(self._zoom_reset)
        tb_layout.addWidget(self.btn_zoom_reset)

        tb_layout.addStretch()

        # Búsqueda
        self.btn_toggle_search = QToolButton()
        self.btn_toggle_search.setIcon(qta.icon("fa5s.search", color="#CBD5E1"))
        self.btn_toggle_search.setToolTip(tr("panels.viewer.tooltip_search", "Buscar texto en documento (Ctrl+F)"))
        self.btn_toggle_search.setCheckable(True)
        self.btn_toggle_search.clicked.connect(self._toggle_search_bar)
        tb_layout.addWidget(self.btn_toggle_search)

        # Imprimir
        self.btn_print = QToolButton()
        self.btn_print.setIcon(qta.icon("fa5s.print", color="#CBD5E1"))
        self.btn_print.setToolTip(tr("panels.viewer.tooltip_print", "Imprimir documento (Ctrl+P)"))
        self.btn_print.setEnabled(False)
        self.btn_print.clicked.connect(self._print_document)
        tb_layout.addWidget(self.btn_print)

        tb_layout.addWidget(self._create_v_separator())

        # OCR: reconocer texto en documentos escaneados (Requisito F07)
        self.btn_ocr = QPushButton(tr("panels.viewer.btn_ocr", "OCR"))
        self.btn_ocr.setIcon(qta.icon("fa5s.magic", color=ACCENT))
        self.btn_ocr.setToolTip(tr("panels.viewer.tooltip_ocr", "Reconocer texto con OCR en este documento"))
        self.btn_ocr.clicked.connect(self._start_ocr)
        tb_layout.addWidget(self.btn_ocr)
        self.update_beta_visibility()

        # Puentes hacia Editor y Metadatos
        self.btn_bridge_editor = QPushButton(tr("panels.viewer.btn_editor", "Editar"))
        self.btn_bridge_editor.setIcon(qta.icon("fa5s.edit", color=ACCENT))
        self.btn_bridge_editor.setToolTip(tr("panels.viewer.tooltip_editor", "Transferir y abrir documento en Editor Visual"))
        self.btn_bridge_editor.clicked.connect(self._bridge_to_editor)
        tb_layout.addWidget(self.btn_bridge_editor)

        self.btn_bridge_meta = QPushButton(tr("panels.viewer.btn_meta", "Metadatos"))
        self.btn_bridge_meta.setIcon(qta.icon("fa5s.fingerprint", color="#22C55E"))
        self.btn_bridge_meta.setToolTip(tr("panels.viewer.tooltip_metadata", "Auditar metadatos forenses de este documento"))
        self.btn_bridge_meta.clicked.connect(self._bridge_to_metadata)
        tb_layout.addWidget(self.btn_bridge_meta)

        self.btn_open_another = QToolButton()
        self.btn_open_another.setIcon(qta.icon("fa5s.folder-open", color="#CBD5E1"))
        self.btn_open_another.setToolTip(tr("panels.viewer.tooltip_open", "Abrir otro documento PDF"))
        self.btn_open_another.clicked.connect(self._open_file_dialog)
        tb_layout.addWidget(self.btn_open_another)

        v_layout.addWidget(self.toolbar_widget)

        # --- BARRA DE BÚSQUEDA INTERACTIVA (DESPLEGABLE) ---
        self.search_bar_frame = QFrame()
        self.search_bar_frame.setObjectName("search_bar")
        self.search_bar_frame.setFixedHeight(38)
        sb_layout = QHBoxLayout(self.search_bar_frame)
        sb_layout.setContentsMargins(14, 2, 14, 2)
        sb_layout.setSpacing(8)

        lbl_s_icon = QLabel()
        lbl_s_icon.setPixmap(qta.icon("fa5s.search", color=ACCENT).pixmap(14, 14))
        lbl_s_icon.setStyleSheet("background: transparent; border: none;")
        sb_layout.addWidget(lbl_s_icon)

        self.txt_search = QLineEdit()
        self.search_bar = self.txt_search
        self.txt_search.setPlaceholderText(tr("panels.viewer.search_placeholder", "Buscar palabra o frase en el documento..."))
        self.txt_search.textChanged.connect(self._on_search_text_changed)
        self.txt_search.returnPressed.connect(self._next_match)
        sb_layout.addWidget(self.txt_search, 1)

        self.lbl_match_count = QLabel(tr("panels.viewer.search_matches", "{n} coincidencias").format(n=0))
        self.lbl_match_count.setStyleSheet("color: #94A3B8; font-size: 8pt; font-weight: 600;")
        sb_layout.addWidget(self.lbl_match_count)

        self.btn_prev_match = QToolButton()
        self.btn_prev_match.setIcon(qta.icon("fa5s.chevron-up", color="#CBD5E1"))
        self.btn_prev_match.setToolTip(tr("panels.viewer.tooltip_prev_match", "Coincidencia anterior (Shift+F3)"))
        self.btn_prev_match.clicked.connect(self._prev_match)
        sb_layout.addWidget(self.btn_prev_match)

        self.btn_next_match = QToolButton()
        self.btn_next_match.setIcon(qta.icon("fa5s.chevron-down", color="#CBD5E1"))
        self.btn_next_match.setToolTip(tr("panels.viewer.tooltip_next_match", "Coincidencia siguiente (F3 o Enter)"))
        self.btn_next_match.clicked.connect(self._next_match)
        sb_layout.addWidget(self.btn_next_match)

        self.btn_close_search = QToolButton()
        self.btn_close_search.setIcon(qta.icon("fa5s.times", color="#94A3B8"))
        self.btn_close_search.setToolTip(tr("panels.viewer.tooltip_close_search", "Cerrar barra de búsqueda (Esc)"))
        self.btn_close_search.clicked.connect(lambda: self._toggle_search_bar(False))
        sb_layout.addWidget(self.btn_close_search)

        self.search_bar_frame.setVisible(False)
        v_layout.addWidget(self.search_bar_frame)

        # --- CUERPO DIVIDIDO: PANEL LATERAL + QPDFVIEW ---
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)

        # Panel Lateral (Bookmarks / Miniaturas)
        self.side_panel = QFrame()
        self.side_panel.setFixedWidth(230)
        side_layout = QVBoxLayout(self.side_panel)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)

        self.tabs_side = QTabWidget()

        # Pestaña 1: Marcadores / Índice
        self.tree_bookmarks = QTreeView()
        self.tree_bookmarks.setModel(self.bookmark_model)
        self.tree_bookmarks.setHeaderHidden(True)
        self.tree_bookmarks.clicked.connect(self._on_bookmark_clicked)
        self.tabs_side.addTab(self.tree_bookmarks, "Índice")

        # Pestaña 2: Miniaturas
        self.list_thumbnails = QListWidget()
        self.list_thumbnails.setViewMode(QListWidget.ViewMode.IconMode)
        self.list_thumbnails.setIconSize(QSize(120, 140))
        self.list_thumbnails.setGridSize(QSize(140, 168))
        self.list_thumbnails.setMovement(QListWidget.Movement.Static)
        self.list_thumbnails.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list_thumbnails.itemClicked.connect(self._on_thumbnail_clicked)
        self.tabs_side.addTab(self.list_thumbnails, "Miniaturas")

        side_layout.addWidget(self.tabs_side)
        self.splitter.addWidget(self.side_panel)

        # QPdfView nativo de alto rendimiento
        self.pdf_view = QPdfView()
        self.pdf_view.setDocument(self.pdf_document)
        self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        self.pdf_view.setSearchModel(self.search_model)
        self.pdf_view.zoomFactorChanged.connect(self._on_zoom_factor_changed)

        self.navigator = self.pdf_view.pageNavigator()
        self.navigator.currentPageChanged.connect(self._on_current_page_changed)

        self.splitter.addWidget(self.pdf_view)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)

        self.pdf_view.installEventFilter(self)
        viewport = self.pdf_view.viewport()
        self.viewport = viewport
        if viewport:
            viewport.installEventFilter(self)
            # Capa de selección de texto sobre el viewport
            self._selection_overlay = _SelectionOverlay(viewport, self._paint_selection)
            self._selection_overlay.setGeometry(viewport.rect())
            self._selection_overlay.raise_()
            self._selection_overlay.show()
            # Repintar la selección al desplazarse o cambiar el zoom/modo de página
            self.pdf_view.verticalScrollBar().valueChanged.connect(self._selection_overlay.update)
            self.pdf_view.horizontalScrollBar().valueChanged.connect(self._selection_overlay.update)
            self.pdf_view.zoomFactorChanged.connect(lambda _f: self._selection_overlay.update())
            self.pdf_view.zoomModeChanged.connect(lambda _m: self._selection_overlay.update())
            self.pdf_view.pageModeChanged.connect(lambda _m: self._selection_overlay.update())
        self.pdf_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.pdf_view.customContextMenuRequested.connect(self._show_context_menu)
        self._apply_text_flags()

        v_layout.addWidget(self.splitter, 1)
        main_layout.addWidget(self.viewer_container)

        self.viewer_container.setVisible(False)

    def _setup_shortcuts(self):
        """Configura atajos de teclado estándar para navegación y búsqueda."""
        QShortcut(QKeySequence("F3"), self, self._next_match)
        QShortcut(QKeySequence("Shift+F3"), self, self._prev_match)
        QShortcut(QKeySequence.Find, self, lambda: self._toggle_search_bar(True))
        QShortcut(QKeySequence("Escape"), self, self._on_escape_pressed)
        QShortcut(QKeySequence.ZoomIn, self, self._zoom_in)
        QShortcut(QKeySequence.ZoomOut, self, self._zoom_out)

        # Copiado nativo de texto seleccionado (Ctrl+C), selección de página (Ctrl+A) e impresión (Ctrl+P)
        sc_copy = QShortcut(QKeySequence.StandardKey.Copy, self, self._copy_selection)
        sc_copy.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        sc_all = QShortcut(QKeySequence.StandardKey.SelectAll, self, self._select_all_page_text)
        sc_all.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        sc_print = QShortcut(QKeySequence.StandardKey.Print, self, self._print_document)
        sc_print.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)

    def _create_v_separator(self) -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        is_dark = getattr(self, "_current_theme", "dark") == "dark"
        bdr = "#27272A" if is_dark else "#E2E8F0"
        sep.setStyleSheet(f"background-color: {bdr}; max-width: 1px; border: none;")
        self._separators.append(sep)
        return sep

    # ══════════════════════════════════════════════════════════════════════════
    # CARGA Y DESPLIEGUE DE DOCUMENTO
    # ══════════════════════════════════════════════════════════════════════════

    def _load_file(self, files: list[str] | str):
        """Carga el PDF en el motor QPdfDocument y activa la vista interactiva."""
        if isinstance(files, (list, tuple)):
            if not files:
                return
            path = files[0]
        else:
            path = str(files)

        if not os.path.exists(path) or not path.lower().endswith(".pdf"):
            QMessageBox.critical(self, "Error", f"Archivo PDF inválido o no encontrado:\n'{path}'")
            return

        try:
            # Paso 0 (Reseteo preventivo): limpiar barra de búsqueda, abortar búsquedas en curso,
            # cancelar carga de miniaturas pendiente, vaciar resultados/rectángulos del documento anterior
            # y desacoplar modelos C++
            self._cancel_thumbnail_loading()
            self._reset_search_state(clear_input=True)
            self._clear_selection()

            self.pdf_view.setSearchModel(None)
            self._replace_search_model()
            self.bookmark_model.setDocument(None)
            self._close_and_release_document()
            self._cleanup_rotated_temp()

            self._current_file = os.path.abspath(path)
            remember_last_open_dir(self._current_file)
            self._rotation_angle = 0

            # Carga en QPdfDocument
            self.pdf_document.load(self._current_file)

            # Reconectar modelos al nuevo documento
            self.search_model.setDocument(self.pdf_document)
            self.pdf_view.setSearchModel(self.search_model)
            self.bookmark_model.setDocument(self.pdf_document)

            if self.pdf_document.status() != QPdfDocument.Status.Ready:
                self.btn_print.setEnabled(False)
                QMessageBox.critical(self, "Error de Lectura", f"No se pudo cargar el archivo PDF:\n'{path}'")
                return

            self.btn_print.setEnabled(True)
            total_pages = self.pdf_document.pageCount()
            self.spin_page.setMaximum(total_pages)
            self.lbl_total_pages.setText(f"/ {total_pages}")
            self.spin_page.setValue(1)

            # Mostrar visor y ocultar DropZone
            self.drop_container.setVisible(False)
            self.viewer_container.setVisible(True)

            # Ajuste de zoom inicial y repintado limpio del viewport
            self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
            vp = self.pdf_view.viewport()
            if vp is not None:
                vp.update()

            # Generar miniaturas de forma progresiva
            self._populate_thumbnails()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Fallo al abrir el visor:\n{str(e)}")

    def _open_file_dialog(self):
        """Abre diálogo para seleccionar otro documento PDF."""
        default_dir = get_default_open_dir()
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("panels.viewer.open_dialog", "Abrir Documento PDF"),
            default_dir,
            "Archivos PDF (*.pdf)"
        )
        if path:
            remember_last_open_dir(path)
            self._load_file(path)

    # ══════════════════════════════════════════════════════════════════════════
    # NAVEGACIÓN Y PAGINACIÓN
    # ══════════════════════════════════════════════════════════════════════════

    def _first_page(self):
        if self.pdf_document.pageCount() > 0:
            self.navigator.jump(0, QPointF())

    def _prev_page(self):
        curr = self.navigator.currentPage()
        if curr > 0:
            self.navigator.jump(curr - 1, QPointF())

    def _next_page(self):
        curr = self.navigator.currentPage()
        if curr < self.pdf_document.pageCount() - 1:
            self.navigator.jump(curr + 1, QPointF())

    def _last_page(self):
        total = self.pdf_document.pageCount()
        if total > 0:
            self.navigator.jump(total - 1, QPointF())

    def _on_spin_page_changed(self, val: int):
        target_idx = val - 1
        if 0 <= target_idx < self.pdf_document.pageCount():
            if self.navigator.currentPage() != target_idx:
                self.navigator.jump(target_idx, QPointF())

    def _on_current_page_changed(self, page_idx: int):
        self.spin_page.blockSignals(True)
        self.spin_page.setValue(page_idx + 1)
        self.spin_page.blockSignals(False)

        # Sincronizar selección en miniaturas
        if self.list_thumbnails.count() > page_idx:
            self.list_thumbnails.setCurrentRow(page_idx)

    # ══════════════════════════════════════════════════════════════════════════
    # ZOOM Y ROTACIÓN
    # ══════════════════════════════════════════════════════════════════════════

    def _zoom_in(self):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
        new_factor = min(5.0, self.pdf_view.zoomFactor() * 1.25)
        self.pdf_view.setZoomFactor(new_factor)

    def _zoom_out(self):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
        new_factor = max(0.2, self.pdf_view.zoomFactor() / 1.25)
        self.pdf_view.setZoomFactor(new_factor)

    def _zoom_reset(self):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
        self.pdf_view.setZoomFactor(1.0)

    def _zoom_fit_width(self):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)

    def _zoom_fit_page(self):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)

    def _on_zoom_factor_changed(self, factor: float):
        self.lbl_zoom.setText(f"{int(round(factor * 100))}%")

    def _toggle_view_mode(self):
        is_dark = getattr(self, "_current_theme", "dark") == "dark"
        ico_color = "#CBD5E1" if is_dark else "#1E293B"
        if self.btn_view_mode.isChecked():
            self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
            self.btn_view_mode.setIcon(qta.icon("fa5s.scroll", color=ico_color))
        else:
            self.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)
            self.btn_view_mode.setIcon(qta.icon("fa5s.file", color=ico_color))

    def _replace_search_model(self) -> None:
        """Reemplaza QPdfSearchModel para evitar QObject::connect con nullptr en Qt 6."""
        old_model = getattr(self, "search_model", None)
        if old_model is not None:
            try:
                old_model.countChanged.disconnect(self._on_search_count_changed)
            except (TypeError, RuntimeError):
                pass
        new_model = QPdfSearchModel(self)
        new_model.countChanged.connect(self._on_search_count_changed)
        self.search_model = new_model
        if old_model is not None:
            old_model.setParent(None)
            del old_model

    def _close_and_release_document(self) -> None:
        """Cierra QPdfDocument y libera de forma determinista el handle de archivo en Windows."""
        old_doc = getattr(self, "pdf_document", None)
        if old_doc is None:
            return
        old_doc.close()
        new_doc = QPdfDocument(self)
        if hasattr(self, "pdf_view") and self.pdf_view is not None:
            self.pdf_view.setDocument(new_doc)
        self.pdf_document = new_doc
        old_doc.setParent(None)
        del old_doc

    def _remove_temp_file(self, path: str | None) -> None:
        """Elimina de forma segura un archivo temporal si existe."""
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

    def _cleanup_rotated_temp(self) -> None:
        """Elimina el temporal de rotación activo y limpia su referencia."""
        self._remove_temp_file(self._rotated_temp_file)
        self._rotated_temp_file = None

    def _rotate_view(self):
        """Rota las páginas del documento 90° en pantalla de forma transaccional."""
        if not self._current_file:
            return

        next_angle = (self._rotation_angle + 90) % 360
        old_temp = self._rotated_temp_file
        prev_target = old_temp or self._current_file
        new_temp: Optional[str] = None

        if next_angle == 0:
            target_path = self._current_file
        else:
            try:
                import pymupdf as fitz
                fd, new_temp = tempfile.mkstemp(prefix="supra_viewer_rot_", suffix=".pdf")
                os.close(fd)
                with fitz.open(self._current_file) as doc:
                    for page in doc:
                        page.set_rotation((page.rotation + next_angle) % 360)
                    doc.save(new_temp)
                target_path = new_temp
            except Exception as e:
                self._remove_temp_file(new_temp)
                QMessageBox.warning(self, "Rotación", f"No se pudo rotar la vista:\n{str(e)}")
                return

        curr_page = self.navigator.currentPage()
        zoom_mode = self.pdf_view.zoomMode()
        zoom_factor = self.pdf_view.zoomFactor()
        page_mode = self.pdf_view.pageMode()

        self._cancel_thumbnail_loading()
        self._reset_search_state(clear_input=False)
        self._clear_selection()
        self.pdf_view.setSearchModel(None)
        self._replace_search_model()
        self.bookmark_model.setDocument(None)
        self._close_and_release_document()
        self.pdf_document.load(target_path)

        if self.pdf_document.status() != QPdfDocument.Status.Ready:
            self._close_and_release_document()
            if prev_target and os.path.exists(prev_target):
                self.pdf_document.load(prev_target)
            self.search_model.setDocument(self.pdf_document)
            self.pdf_view.setSearchModel(self.search_model)
            self.bookmark_model.setDocument(self.pdf_document)
            self.pdf_view.setPageMode(page_mode)
            self.pdf_view.setZoomMode(zoom_mode)
            if zoom_mode == QPdfView.ZoomMode.Custom:
                self.pdf_view.setZoomFactor(zoom_factor)
            self._on_zoom_factor_changed(self.pdf_view.zoomFactor())
            prev_count = self.pdf_document.pageCount()
            if prev_count > 0:
                safe_prev_page = min(max(curr_page, 0), prev_count - 1)
                self.navigator.jump(safe_prev_page, QPointF())
            self._remove_temp_file(new_temp)
            QMessageBox.warning(self, "Rotación", "No se pudo cargar la vista rotada del documento.")
            return

        self._rotation_angle = next_angle
        self._rotated_temp_file = new_temp
        if old_temp and old_temp != new_temp:
            self._remove_temp_file(old_temp)

        self.search_model.setDocument(self.pdf_document)
        self.pdf_view.setSearchModel(self.search_model)
        self.bookmark_model.setDocument(self.pdf_document)

        self.pdf_view.setPageMode(page_mode)
        self.pdf_view.setZoomMode(zoom_mode)
        if zoom_mode == QPdfView.ZoomMode.Custom:
            self.pdf_view.setZoomFactor(zoom_factor)
        self._on_zoom_factor_changed(self.pdf_view.zoomFactor())

        page_count = self.pdf_document.pageCount()
        safe_page = min(max(curr_page, 0), page_count - 1) if page_count > 0 else 0
        if page_count > 0:
            self.navigator.jump(safe_page, QPointF())
            self.spin_page.blockSignals(True)
            self.spin_page.setValue(safe_page + 1)
            self.spin_page.blockSignals(False)

        self._populate_thumbnails()
        if self.list_thumbnails.count() > safe_page:
            self.list_thumbnails.blockSignals(True)
            self.list_thumbnails.setCurrentRow(safe_page)
            self.list_thumbnails.blockSignals(False)

        vp = self.pdf_view.viewport()
        if vp is not None:
            vp.update()

        self._rerun_search_if_active()

    # ══════════════════════════════════════════════════════════════════════════
    # BÚSQUEDA INTERACTIVA
    # ══════════════════════════════════════════════════════════════════════════

    def _document_ready(self) -> bool:
        """True si hay un documento cargado y listo para consultar (búsqueda, selección, saltos)."""
        return self.pdf_document.status() == QPdfDocument.Status.Ready and self.pdf_document.pageCount() > 0

    def _toggle_search_bar(self, show: Optional[bool] = None):
        if show is None:
            show = not self.search_bar_frame.isVisible()
        self.search_bar_frame.setVisible(show)
        self.btn_toggle_search.setChecked(show)
        if show:
            self.txt_search.setFocus()
            self.txt_search.selectAll()
        else:
            self._reset_search_state()

    def _reset_search_state(self, clear_input: bool = False):
        """Detiene temporizadores, limpia resultados y vacía el modelo de búsqueda de forma segura."""
        self._search_generation += 1
        self._search_timer.stop()
        self._search_settle_timer.stop()
        self._jump_pending = False
        self._pending_query = ""
        self._current_match_idx = 0
        self.search_results = []
        self.current_search_index = -1
        if clear_input and hasattr(self, "txt_search") and self.txt_search is not None:
            self.txt_search.blockSignals(True)
            self.txt_search.clear()
            self.txt_search.blockSignals(False)
        if hasattr(self, "search_model") and self.search_model is not None:
            if self.search_model.searchString():
                self.search_model.setSearchString("")
        if hasattr(self, "lbl_match_count") and self.lbl_match_count is not None:
            self.lbl_match_count.setText(tr("panels.viewer.search_matches", "{n} coincidencias").format(n=0))
        vp = self.pdf_view.viewport() if hasattr(self, "pdf_view") and self.pdf_view is not None else None
        if vp is not None:
            vp.update()

    def _rerun_search_if_active(self):
        """Relanza la búsqueda (con debounce) tras recargar el documento si la barra sigue abierta."""
        if self.search_bar_frame.isVisible() and self.txt_search.text().strip():
            self._pending_query = self.txt_search.text().strip()
            self._search_timer.start()

    def _on_search_text_changed(self, text: str):
        """Búsqueda reactiva con salvaguardas (desacoplada de saltos síncronos de navegación)."""
        query = text.strip()
        self._pending_query = query
        self._current_match_idx = 0
        self._jump_pending = True
        if not query or not self._document_ready():
            self._reset_search_state(clear_input=False)
            return
        self.search_model.setSearchString(query)
        if self.search_model.count() == 0:
            self.search_results = []
            self.current_search_index = -1
            self.lbl_match_count.setText(tr("panels.viewer.search_no_matches", "Sin coincidencias"))

    def _execute_search(self):
        """Ejecuta la búsqueda de forma segura."""
        self._on_search_text_changed(self._pending_query)

    def _on_search_settled(self):
        if self.search_model.searchString().strip() and self.search_model.count() == 0:
            self.lbl_match_count.setText(tr("panels.viewer.search_no_matches", "Sin coincidencias"))

    def _on_search_count_changed(self):
        if not self._document_ready():
            self.search_results = []
            self.current_search_index = -1
            self.lbl_match_count.setText(tr("panels.viewer.search_matches", "{n} coincidencias").format(n=0))
            return
        query = self.search_model.searchString().strip()
        total = self.search_model.count()
        if not query:
            self.search_results = []
            self.current_search_index = -1
            self.lbl_match_count.setText(tr("panels.viewer.search_matches", "{n} coincidencias").format(n=0))
        elif total == 0:
            self.search_results = []
            self.current_search_index = -1
            self.lbl_match_count.setText(tr("panels.viewer.search_no_matches", "Sin coincidencias"))
        else:
            self._current_match_idx = min(self._current_match_idx, total - 1)
            self.current_search_index = self._current_match_idx
            self.search_results = [self.search_model.resultAtIndex(i) for i in range(total)]
            self.lbl_match_count.setText(f"{self._current_match_idx + 1} de {total}")
            if self._jump_pending:
                self._jump_pending = False
                # NO saltar de forma síncrona: reentrar en el navegador dentro de countChanged mientras
                # QPdfView procesa ese mismo cambio provoca un access violation nativo (reproducido).
                self._schedule_jump()

    def _schedule_jump(self):
        gen = self._search_generation
        QTimer.singleShot(0, lambda g=gen: self._jump_to_current_match(g))

    def _next_match(self):
        total = self.search_model.count()
        if total > 0 and self._document_ready():
            self._current_match_idx = (self._current_match_idx + 1) % total
            self.current_search_index = self._current_match_idx
            self.lbl_match_count.setText(f"{self._current_match_idx + 1} de {total}")
            self._schedule_jump()

    def _prev_match(self):
        total = self.search_model.count()
        if total > 0 and self._document_ready():
            self._current_match_idx = (self._current_match_idx - 1) % total
            self.current_search_index = self._current_match_idx
            self.lbl_match_count.setText(f"{self._current_match_idx + 1} de {total}")
            self._schedule_jump()

    def _jump_to_current_match(self, generation: Optional[int] = None):
        if generation is not None and generation != self._search_generation:
            return
        if not self._document_ready() or not self.search_model.searchString().strip():
            return
        total = self.search_model.count()
        if 0 <= self._current_match_idx < total:
            link = self.search_model.resultAtIndex(self._current_match_idx)
            if link.isValid() and 0 <= link.page() < self.pdf_document.pageCount():
                self.navigator.jump(link)

    def _on_escape_pressed(self):
        if self.search_bar_frame.isVisible():
            self._toggle_search_bar(False)
        else:
            self._clear_selection()

    # ══════════════════════════════════════════════════════════════════════════
    # SELECCIÓN Y COPIADO DE TEXTO
    # QPdfView (Qt 6.12) no expone API de selección/interacción de texto: se implementa sobre
    # QPdfDocument.getSelection() replicando el layout de páginas de QPdfView.
    # ══════════════════════════════════════════════════════════════════════════

    def textInteractionFlags(self):
        """Flags de interacción de texto del visor (mismo contrato que QLabel/QTextEdit)."""
        return self._text_flags

    def setTextInteractionFlags(self, flags):
        self._text_flags = flags
        self._apply_text_flags()

    def _apply_text_flags(self):
        viewport = self.pdf_view.viewport()
        if viewport is None:
            return
        if self._text_flags & Qt.TextInteractionFlag.TextSelectableByMouse:
            viewport.setCursor(Qt.CursorShape.IBeamCursor)
        else:
            viewport.unsetCursor()
            self._clear_selection()

    def selected_text(self) -> str:
        sel = self._selection
        return sel.text() if sel is not None and sel.isValid() else ""

    def _clear_selection(self):
        self._selection = None
        self._selection_page = -1
        self._sel_anchor = None
        overlay = getattr(self, "_selection_overlay", None)
        if overlay is not None:
            overlay.update()

    @staticmethod
    def _screen_scale() -> float:
        screen = QGuiApplication.primaryScreen()
        return (screen.logicalDotsPerInchX() if screen else 96.0) / 72.0

    def _page_geometries(self) -> dict[int, QRectF]:
        """
        Rectángulos de página en coordenadas de viewport (ya descontado el scroll).
        Replica QPdfViewPrivate::calculateDocumentLayout (zoom Custom / FitToWidth / FitInView).
        """
        if not self._document_ready():
            return {}
        doc, view = self.pdf_document, self.pdf_view
        vp = view.viewport()
        margins = view.documentMargins()
        spacing = view.pageSpacing()
        res = self._screen_scale()
        zoom_mode = view.zoomMode()

        if view.pageMode() == QPdfView.PageMode.SinglePage:
            start = self.navigator.currentPage()
            end = start + 1
        else:
            start, end = 0, doc.pageCount()

        sizes: dict[int, QSize] = {}
        total_width = 0
        for page in range(start, end):
            ps = doc.pagePointSize(page)
            base = QSizeF(ps.width() * res, ps.height() * res).toSize()
            if zoom_mode == QPdfView.ZoomMode.Custom:
                size = QSizeF(ps.width() * res * view.zoomFactor(), ps.height() * res * view.zoomFactor()).toSize()
            elif zoom_mode == QPdfView.ZoomMode.FitToWidth:
                avail = vp.width() - margins.left() - margins.right()
                factor = avail / base.width() if base.width() else 1.0
                size = QSizeF(base.width() * factor, base.height() * factor).toSize()
            else:  # FitInView
                target = QSize(vp.width() - margins.left() - margins.right(), vp.height() - spacing)
                size = base.scaled(target, Qt.AspectRatioMode.KeepAspectRatio)
            sizes[page] = size
            total_width = max(total_width, size.width())
        total_width += margins.left() + margins.right()

        hbar = view.horizontalScrollBar().value()
        vbar = view.verticalScrollBar().value()
        geometries: dict[int, QRectF] = {}
        page_y = margins.top()
        for page in range(start, end):
            size = sizes[page]
            page_x = (max(total_width, vp.width()) - size.width()) // 2
            geometries[page] = QRectF(page_x - hbar, page_y - vbar, size.width(), size.height())
            page_y += size.height() + spacing
        return geometries

    def _viewport_to_page(self, pos: QPointF, clamp_page: Optional[int] = None):
        """(página, punto en coordenadas PDF) para una posición de viewport; None si no hay página."""
        geoms = self._page_geometries()
        page = None
        if clamp_page is not None:
            rect = geoms.get(clamp_page)
            if rect is None:
                return None
            page = clamp_page
            x = min(max(pos.x(), rect.left()), rect.right())
            y = min(max(pos.y(), rect.top()), rect.bottom())
        else:
            for pg, rect in geoms.items():
                if rect.contains(pos):
                    page, x, y = pg, pos.x(), pos.y()
                    break
            if page is None:
                return None
        rect = geoms[page]
        ps = self.pdf_document.pagePointSize(page)
        pt = QPointF(
            (x - rect.left()) / rect.width() * ps.width(),
            (y - rect.top()) / rect.height() * ps.height(),
        )
        return page, pt

    def _begin_selection(self, pos: QPoint):
        self._clear_selection()
        hit = self._viewport_to_page(QPointF(pos))
        if hit is not None:
            self._sel_anchor = hit

    def _update_selection(self, pos: QPoint):
        if self._sel_anchor is None:
            return
        page, anchor_pt = self._sel_anchor
        hit = self._viewport_to_page(QPointF(pos), clamp_page=page)
        if hit is None:
            return
        sel = self.pdf_document.getSelection(page, anchor_pt, hit[1])
        self._selection = sel if sel.isValid() else None
        self._selection_page = page
        self._selection_overlay.update()

    def _end_selection(self):
        self._sel_anchor = None

    def _select_all_page_text(self):
        """Selecciona todo el texto de la página actual (Ctrl+A)."""
        if not self._document_ready() or not (self._text_flags & Qt.TextInteractionFlag.TextSelectableByKeyboard):
            return
        page = self.navigator.currentPage()
        sel = self.pdf_document.getAllText(page)
        self._selection = sel if sel.isValid() else None
        self._selection_page = page
        self._selection_overlay.update()

    def _copy_selection(self) -> bool:
        """Copia la selección activa al portapapeles (Ctrl+C). Devuelve True si había texto."""
        text = self.selected_text()
        if not text:
            return False
        QGuiApplication.clipboard().setText(text)
        show_message(self.pdf_view, f"Texto copiado ({len(text)} caracteres)")
        return True

    def _show_context_menu(self, pos: QPoint):
        menu = QMenu(self.pdf_view)
        accent = get_theme_tokens(self._current_theme).accent
        act_copy = menu.addAction(qta.icon("fa5s.copy", color=accent), "Copiar texto seleccionado")
        act_copy.setEnabled(bool(self.selected_text()))
        act_copy.triggered.connect(self._copy_selection)
        act_all = menu.addAction(qta.icon("fa5s.i-cursor", color=accent), "Seleccionar texto de la página")
        act_all.setEnabled(self._document_ready())
        act_all.triggered.connect(self._select_all_page_text)
        menu.exec(self.pdf_view.viewport().mapToGlobal(pos))

    def _paint_selection(self, painter: QPainter):
        """Pinta la selección activa sobre el viewport (llamado por _SelectionOverlay)."""
        sel = self._selection
        if sel is None or not sel.isValid() or self._selection_page < 0:
            return
        rect = self._page_geometries().get(self._selection_page)
        if rect is None:
            return
        ps = self.pdf_document.pagePointSize(self._selection_page)
        sx, sy = rect.width() / ps.width(), rect.height() / ps.height()
        color = QColor(get_theme_tokens(self._current_theme).accent)
        color.setAlpha(90)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        for polygon in sel.bounds():
            mapped = QPolygonF([QPointF(rect.left() + p.x() * sx, rect.top() + p.y() * sy) for p in polygon])
            painter.drawPolygon(mapped)

    # ══════════════════════════════════════════════════════════════════════════
    # OCR EN SEGUNDO PLANO (Requisito F07)
    # ══════════════════════════════════════════════════════════════════════════

    def _ocr_available(self) -> bool:
        return ocr_engine.is_available()

    def _ocr_output_path(self) -> str:
        """Ruta del PDF con OCR: junto al original (no destructivo) o en temporal si no hay permisos."""
        src = Path(self._current_file)
        folder = src.parent if os.access(src.parent, os.W_OK) else Path(tempfile.gettempdir())
        out = folder / f"{src.stem}_OCR.pdf"
        n = 2
        while out.exists() or out == src:
            out = folder / f"{src.stem}_OCR_{n}.pdf"
            n += 1
        return str(out)

    def _set_ocr_busy(self, busy: bool, text: Optional[str] = None):
        self.btn_ocr.setEnabled(not busy)
        self.btn_ocr.setText(text if text is not None else tr("panels.viewer.btn_ocr", "OCR"))

    def _start_ocr(self):
        """Reconoce el texto del documento actual en segundo plano y recarga el resultado en el visor."""
        if not self._current_file:
            QMessageBox.information(self, "OCR", tr("panels.viewer.ocr_no_doc", "Abre primero un documento PDF para reconocer su texto."))
            return
        if self._ocr_worker is not None and self._ocr_worker.isRunning():
            return
        if not self._ocr_available():
            QMessageBox.information(
                self,
                "OCR no disponible",
                "El motor OCR nativo de Windows (Windows.Media.Ocr / WinRT) no está disponible en este equipo.\n"
                "Verifica que los paquetes de idioma de Windows estén instalados para reconocer texto en documentos escaneados.",
            )
            return

        self._ocr_output = self._ocr_output_path()
        self._set_ocr_busy(True, "OCR 0%")
        self._ocr_worker = PDFWorker(run_ocr_job, self._current_file, self._ocr_output, DEFAULT_LANG)
        self._ocr_worker.progress.connect(lambda pct: self.btn_ocr.setText(f"OCR {pct}%"))
        self._ocr_worker.status_message.connect(self.btn_ocr.setToolTip)
        self._ocr_worker.finished.connect(self._on_ocr_finished)
        self._ocr_worker.start()

    def _on_ocr_finished(self, ok: bool, result):
        self._set_ocr_busy(False)
        self.btn_ocr.setToolTip(tr("panels.viewer.tooltip_ocr", "Reconocer texto con OCR en este documento"))
        if not ok:
            QMessageBox.warning(self, "OCR", f"No se pudo completar el OCR:\n{result}")
            return
        out_path = str(result)
        self._load_file(out_path)
        show_message(self.btn_ocr, "OCR completado: el texto ya es seleccionable y buscable")

    def _stop_ocr_worker(self):
        worker = getattr(self, "_ocr_worker", None)
        if worker is not None and worker.isRunning():
            worker.cancel()
            worker.wait(3000)

    # ══════════════════════════════════════════════════════════════════════════
    # IMPRESIÓN NATIVA DEL DOCUMENTO (QPrinter + QPrintDialog)
    # ══════════════════════════════════════════════════════════════════════════

    def _print_document(self):
        """Imprime el documento activo (incluyendo rotación temporal si aplica) vía QPrinter y QPrintDialog."""
        active_path = self._rotated_temp_file or self._current_file
        if not active_path or not os.path.exists(active_path):
            QMessageBox.information(
                self,
                tr("panels.viewer.print_title", "Imprimir"),
                tr("panels.viewer.print_no_doc", "Abre primero un documento PDF para imprimir."),
            )
            return

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        total_pages = self.pdf_document.pageCount()
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle(tr("panels.viewer.print_dialog_title", "Imprimir documento PDF"))
        dialog.setOption(QPrintDialog.PrintDialogOption.PrintPageRange, True)
        dialog.setOption(QPrintDialog.PrintDialogOption.PrintCurrentPage, True)
        if total_pages > 0:
            dialog.setMinMax(1, total_pages)
            dialog.setFromTo(1, total_pages)

        if dialog.exec() != QPrintDialog.DialogCode.Accepted:
            return

        import pymupdf as fitz

        doc = None
        painter = QPainter()
        try:
            doc = fitz.open(active_path)
            doc_pages = len(doc)
            if doc_pages == 0:
                return

            print_range = printer.printRange()
            if print_range == QPrinter.PrintRange.PageRange:
                from_page = max(1, printer.fromPage() or 1)
                to_page = min(doc_pages, printer.toPage() or doc_pages)
                if from_page > to_page:
                    from_page, to_page = to_page, from_page
                page_indices = list(range(from_page - 1, to_page))
            elif print_range == QPrinter.PrintRange.CurrentPage:
                curr = self.navigator.currentPage()
                page_indices = [curr] if 0 <= curr < doc_pages else [0]
            else:
                page_indices = list(range(doc_pages))

            if not page_indices:
                return

            copies = max(1, printer.copyCount())
            manual_copies = 1 if printer.supportsMultipleCopies() else copies
            if manual_copies > 1:
                if printer.collateCopies():
                    pages_to_render = page_indices * manual_copies
                else:
                    pages_to_render = [idx for idx in page_indices for _ in range(manual_copies)]
            else:
                pages_to_render = page_indices

            if not painter.begin(printer):
                QMessageBox.warning(
                    self,
                    tr("panels.viewer.print_title", "Imprimir"),
                    tr("panels.viewer.print_error", "No se pudo imprimir el documento."),
                )
                return

            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            dpi = max(150, min(printer.resolution() or 300, 300))
            zoom = dpi / 72.0
            matrix = fitz.Matrix(zoom, zoom)

            for step_idx, page_idx in enumerate(pages_to_render):
                if step_idx > 0 and not printer.newPage():
                    break
                page = doc.load_page(page_idx)
                pix = page.get_pixmap(matrix=matrix, alpha=False)
                qimg = QImage(
                    pix.samples,
                    pix.width,
                    pix.height,
                    pix.stride,
                    QImage.Format.Format_RGB888,
                ).copy()

                viewport = painter.viewport()
                target_size = qimg.size().scaled(
                    viewport.width(),
                    viewport.height(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                )
                x = (viewport.width() - target_size.width()) / 2.0
                y = (viewport.height() - target_size.height()) / 2.0
                painter.drawImage(QRectF(x, y, target_size.width(), target_size.height()), qimg)
        except Exception as e:
            QMessageBox.warning(
                self,
                tr("panels.viewer.print_title", "Imprimir"),
                f"{tr('panels.viewer.print_error', 'No se pudo imprimir el documento.')}\n{e}",
            )
        finally:
            if painter.isActive():
                painter.end()
            if doc is not None:
                doc.close()

    # ══════════════════════════════════════════════════════════════════════════
    # PANEL LATERAL: MARCADORES Y MINIATURAS
    # ══════════════════════════════════════════════════════════════════════════

    def _toggle_side_panel(self):
        visible = self.btn_toggle_sidebar.isChecked()
        self.side_panel.setVisible(visible)

    def _on_bookmark_clicked(self, index: QModelIndex):
        page = index.data(QPdfBookmarkModel.Role.Page)
        loc = index.data(QPdfBookmarkModel.Role.Location)
        if page is not None and page >= 0:
            self.navigator.jump(page, loc if isinstance(loc, QPointF) else QPointF())

    def _cancel_thumbnail_loading(self) -> None:
        """Detiene cualquier carga progresiva de miniaturas en curso e invalida su token."""
        self._thumb_generation += 1
        if hasattr(self, "_thumb_timer") and self._thumb_timer is not None:
            self._thumb_timer.stop()
        self._thumb_next_page = 0
        self._thumb_total_pages = 0

    THUMBNAIL_MAX_SIZE = QSize(120, 140)

    def _compute_thumbnail_size(self, page_idx: int) -> QSize:
        """Calcula el tamaño proporcional de miniatura a partir de pagePointSize() respetando THUMBNAIL_MAX_SIZE."""
        pt_size = self.pdf_document.pagePointSize(page_idx)
        if pt_size.isValid() and pt_size.width() > 0 and pt_size.height() > 0:
            raw = QSize(max(1, round(pt_size.width())), max(1, round(pt_size.height())))
            scaled = raw.scaled(self.THUMBNAIL_MAX_SIZE, Qt.AspectRatioMode.KeepAspectRatio)
            return QSize(max(1, scaled.width()), max(1, scaled.height()))
        return QSize(100, 140)

    def _render_thumbnail_pixmap(self, page_idx: int) -> Optional[QPixmap]:
        """Renderiza una miniatura proporcional compuesta sobre lienzo blanco (#FFFFFF)."""
        target_size = self._compute_thumbnail_size(page_idx)
        img = self.pdf_document.render(page_idx, target_size)
        if img.isNull():
            return None
        canvas = QImage(img.size(), QImage.Format.Format_ARGB32_Premultiplied)
        canvas.fill(QColor("#FFFFFF"))
        painter = QPainter(canvas)
        painter.drawImage(0, 0, img)
        painter.end()
        return QPixmap.fromImage(canvas)

    def _populate_thumbnails(self):
        """Inicia la carga progresiva de miniaturas por lotes con QTimer sin bloquear la UI."""
        self._cancel_thumbnail_loading()
        self.list_thumbnails.clear()
        total = self.pdf_document.pageCount()
        if total <= 0:
            return

        self._thumb_total_pages = total
        self._thumb_next_page = 0
        gen = self._thumb_generation

        # Primer lote inmediato; el resto se encadena progresivamente vía QTimer
        self._load_thumbnail_batch(gen)
        if self._thumb_generation == gen and self._thumb_next_page < self._thumb_total_pages:
            self._thumb_timer.start()

    def _load_next_thumbnail_batch(self):
        """Renderiza el siguiente lote programado por el QTimer."""
        gen = self._thumb_generation
        self._load_thumbnail_batch(gen)
        if self._thumb_generation != gen or self._thumb_next_page >= self._thumb_total_pages:
            self._thumb_timer.stop()

    def _load_thumbnail_batch(self, generation: int):
        """Renderiza hasta THUMBNAIL_BATCH_SIZE miniaturas si el token de generación sigue vigente."""
        if generation != self._thumb_generation or not self._document_ready():
            self._thumb_timer.stop()
            return

        end_idx = min(self._thumb_next_page + THUMBNAIL_BATCH_SIZE, self._thumb_total_pages)
        current_page = self.navigator.currentPage()

        for i in range(self._thumb_next_page, end_idx):
            if generation != self._thumb_generation:
                return
            pix = self._render_thumbnail_pixmap(i)
            if pix is not None:
                item = QListWidgetItem(QIcon(pix), f"Pág. {i + 1}")
                item.setData(Qt.ItemDataRole.UserRole, i)
                self.list_thumbnails.addItem(item)

        self._thumb_next_page = end_idx

        if 0 <= current_page < self.list_thumbnails.count():
            self.list_thumbnails.blockSignals(True)
            self.list_thumbnails.setCurrentRow(current_page)
            self.list_thumbnails.blockSignals(False)

    def _on_thumbnail_clicked(self, item: QListWidgetItem):
        page_idx = item.data(Qt.ItemDataRole.UserRole)
        if page_idx is not None:
            self.navigator.jump(page_idx, QPointF())

    # ══════════════════════════════════════════════════════════════════════════
    # PUENTES HACIA OTROS MÓDULOS DE LA SUITE
    # ══════════════════════════════════════════════════════════════════════════

    def _bridge_to_editor(self):
        if self._current_file:
            self.action_requested.emit("editor", self._current_file)

    def _bridge_to_metadata(self):
        if self._current_file:
            self.action_requested.emit("metadata", self._current_file)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza textos al cambiar el idioma en la aplicación."""
        self.lbl_init_title.setText(tr("panels.viewer.title", "Visor PDF Nativo C++"))
        self.lbl_init_subtitle.setText(tr("panels.viewer.subtitle", "Lectura fluida a 60 FPS, navegación por marcadores, miniaturas y búsqueda de alta precisión."))
        self.txt_search.setPlaceholderText(tr("panels.viewer.search_placeholder", "Buscar palabra o frase en el documento..."))
        self.btn_bridge_editor.setText(tr("panels.viewer.btn_editor", "Editar"))
        self.btn_bridge_meta.setText(tr("panels.viewer.btn_meta", "Metadatos"))
        if not (self._ocr_worker is not None and self._ocr_worker.isRunning()):
            self.btn_ocr.setText(tr("panels.viewer.btn_ocr", "OCR"))
        self.update_beta_visibility()

        if hasattr(self, "btn_toggle_sidebar"):
            self.btn_toggle_sidebar.setToolTip(tr("panels.viewer.tooltip_toggle_sidebar", "Mostrar/Ocultar Marcadores y Miniaturas"))
        if hasattr(self, "btn_first_page"):
            self.btn_first_page.setToolTip(tr("panels.viewer.tooltip_first_page", "Primera página"))
        if hasattr(self, "btn_prev_page"):
            self.btn_prev_page.setToolTip(tr("panels.viewer.tooltip_prev_page", "Página anterior (RePág)"))
        if hasattr(self, "btn_next_page"):
            self.btn_next_page.setToolTip(tr("panels.viewer.tooltip_next_page", "Página siguiente (AvPág)"))
        if hasattr(self, "btn_last_page"):
            self.btn_last_page.setToolTip(tr("panels.viewer.tooltip_last_page", "Última página"))
        if hasattr(self, "btn_view_mode"):
            self.btn_view_mode.setToolTip(tr("panels.viewer.tooltip_view_mode", "Alternar modo continuo / página única"))
        if hasattr(self, "btn_rotate"):
            self.btn_rotate.setToolTip(tr("panels.viewer.tooltip_rotate", "Rotar documento en pantalla (+90°)"))
        if hasattr(self, "btn_zoom_out"):
            self.btn_zoom_out.setToolTip(tr("panels.viewer.tooltip_zoom_out", "Reducir zoom (Ctrl -)"))
        if hasattr(self, "btn_zoom_in"):
            self.btn_zoom_in.setToolTip(tr("panels.viewer.tooltip_zoom_in", "Aumentar zoom (Ctrl +)"))
        if hasattr(self, "btn_fit_width"):
            self.btn_fit_width.setToolTip(tr("panels.viewer.tooltip_fit_width", "Ajustar al ancho de la ventana"))
        if hasattr(self, "btn_fit_page"):
            self.btn_fit_page.setToolTip(tr("panels.viewer.tooltip_fit_page", "Ajustar página completa"))
        if hasattr(self, "btn_zoom_reset"):
            self.btn_zoom_reset.setToolTip(tr("panels.viewer.tooltip_zoom_reset", "Restablecer zoom al 100%"))
        if hasattr(self, "btn_toggle_search"):
            self.btn_toggle_search.setToolTip(tr("panels.viewer.tooltip_search", "Buscar texto en documento (Ctrl+F)"))
        if hasattr(self, "btn_print"):
            self.btn_print.setToolTip(tr("panels.viewer.tooltip_print", "Imprimir documento (Ctrl+P)"))
        if hasattr(self, "btn_ocr"):
            self.btn_ocr.setToolTip(tr("panels.viewer.tooltip_ocr", "Reconocer texto con OCR en este documento"))
        if hasattr(self, "btn_bridge_editor"):
            self.btn_bridge_editor.setToolTip(tr("panels.viewer.tooltip_editor", "Transferir y abrir documento en Editor Visual"))
        if hasattr(self, "btn_bridge_meta"):
            self.btn_bridge_meta.setToolTip(tr("panels.viewer.tooltip_metadata", "Auditar metadatos forenses de este documento"))
        if hasattr(self, "btn_open_another"):
            self.btn_open_another.setToolTip(tr("panels.viewer.tooltip_open", "Abrir otro documento PDF"))
        if hasattr(self, "btn_prev_match"):
            self.btn_prev_match.setToolTip(tr("panels.viewer.tooltip_prev_match", "Coincidencia anterior (Shift+F3)"))
        if hasattr(self, "btn_next_match"):
            self.btn_next_match.setToolTip(tr("panels.viewer.tooltip_next_match", "Coincidencia siguiente (F3 o Enter)"))
        if hasattr(self, "btn_close_search"):
            self.btn_close_search.setToolTip(tr("panels.viewer.tooltip_close_search", "Cerrar barra de búsqueda (Esc)"))

    def update_beta_visibility(self):
        """Oculta o muestra el botón de OCR según la preferencia beta_features."""
        enabled = bool(settings_manager.get("enable_beta_features", False))
        if hasattr(self, "btn_ocr"):
            self.btn_ocr.setVisible(enabled)

    def _ensure_viewport_background(self):
        """Garantiza que el viewport interno de QPdfView mantenga el fondo del tema sin revertirse a oscuro."""
        if not hasattr(self, "pdf_view") or self.pdf_view is None:
            return
        is_dark = getattr(self, "_current_theme", "dark") == "dark"
        canvas_bg = "#121215" if is_dark else "#E2E8F0"
        col = QColor(canvas_bg)

        # Idempotente y barato: solo reaplica lo que difiera (evita bucles de repintado vía setStyleSheet).
        def _sync_palette(widget):
            pal = widget.palette()
            if any(pal.color(role) != col for role in
                   (QPalette.ColorRole.Window, QPalette.ColorRole.Base, QPalette.ColorRole.Dark)):
                pal.setColor(QPalette.ColorRole.Window, col)
                pal.setColor(QPalette.ColorRole.Base, col)
                pal.setColor(QPalette.ColorRole.Dark, col)
                widget.setPalette(pal)

        view_qss = f"QPdfView {{ background-color: {canvas_bg}; border: none; }}"
        if self.pdf_view.styleSheet() != view_qss:
            self.pdf_view.setStyleSheet(view_qss)
        _sync_palette(self.pdf_view)

        viewport = self.pdf_view.viewport()
        if viewport:
            if not viewport.autoFillBackground():
                viewport.setAutoFillBackground(True)
            vp_qss = f"background-color: {canvas_bg}; border: none;"
            if viewport.styleSheet() != vp_qss:
                viewport.setStyleSheet(vp_qss)
            _sync_palette(viewport)

    def resizeEvent(self, event):
        """Sobrescribe resizeEvent para preservar el fondo del viewport al redimensionar o maximizar."""
        super().resizeEvent(event)
        self._ensure_viewport_background()

    def eventFilter(self, obj, event):
        """Filtro de eventos sobre QPdfView y su viewport para interceptar redimensionados nativos."""
        if hasattr(self, "pdf_view"):
            viewport = self.pdf_view.viewport()
            if obj is self.pdf_view or obj is viewport:
                et = event.type()
                if et in (QEvent.Type.Resize, QEvent.Type.Show):
                    self._ensure_viewport_background()
                    overlay = getattr(self, "_selection_overlay", None)
                    if obj is viewport and overlay is not None and et == QEvent.Type.Resize:
                        overlay.setGeometry(viewport.rect())
                elif obj is viewport and (self._text_flags & Qt.TextInteractionFlag.TextSelectableByMouse):
                    if et == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                        self._begin_selection(event.position().toPoint())
                    elif et == QEvent.Type.MouseMove and (event.buttons() & Qt.MouseButton.LeftButton):
                        self._update_selection(event.position().toPoint())
                    elif et == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                        self._end_selection()
        return super().eventFilter(obj, event)

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self._current_theme = mode
        self.update_theme(mode)
        self._ensure_viewport_background()

    def update_theme(self, mode: str):
        """Ajusta colores y hojas de estilo para temas claro y oscuro."""
        self._current_theme = mode
        is_dark = mode == "dark"

        # Paleta de colores: tokens semánticos Onyx (acento esmeralda, sin cian)
        tokens = get_theme_tokens(mode)
        accent = tokens.accent
        bg_tb = "#18181B" if is_dark else "#F8FAFC"
        bdr_tb = "#27272A" if is_dark else "#E2E8F0"
        txt_main = tokens.text_primary
        txt_sub = tokens.text_secondary
        btn_hover = tokens.bg_table_header
        ico_color = tokens.text_primary

        # 1. Lienzo de QPdfView (Canvas de flotación)
        self._ensure_viewport_background()

        # 2. Barra de Herramientas
        self.toolbar_widget.setStyleSheet(f"""
            QFrame#viewer_toolbar {{
                background-color: {bg_tb};
                border-bottom: 1px solid {bdr_tb};
            }}
            QToolButton {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 4px;
                color: {txt_main};
            }}
            QToolButton:hover {{
                background-color: {btn_hover};
                border-color: {bdr_tb};
            }}
            QToolButton:checked {{
                background-color: {'#143D2A' if is_dark else '#DCFCE7'};
                border-color: {accent};
            }}
        """)

        # Actualizar iconos de la barra de herramientas
        self.btn_toggle_sidebar.setIcon(qta.icon("fa5s.columns", color=ico_color))
        self.btn_first_page.setIcon(qta.icon("fa5s.angle-double-left", color=ico_color))
        self.btn_prev_page.setIcon(qta.icon("fa5s.angle-left", color=ico_color))
        self.btn_next_page.setIcon(qta.icon("fa5s.angle-right", color=ico_color))
        self.btn_last_page.setIcon(qta.icon("fa5s.angle-double-right", color=ico_color))

        vm_icon = "fa5s.scroll" if self.btn_view_mode.isChecked() else "fa5s.file"
        self.btn_view_mode.setIcon(qta.icon(vm_icon, color=ico_color))

        self.btn_rotate.setIcon(qta.icon("fa5s.redo", color=ico_color))
        self.btn_zoom_out.setIcon(qta.icon("fa5s.search-minus", color=ico_color))
        self.btn_zoom_in.setIcon(qta.icon("fa5s.search-plus", color=ico_color))
        self.btn_fit_width.setIcon(qta.icon("fa5s.arrows-alt-h", color=ico_color))
        self.btn_fit_page.setIcon(qta.icon("fa5s.expand", color=ico_color))
        self.btn_toggle_search.setIcon(qta.icon("fa5s.search", color=ico_color))
        self.btn_print.setIcon(qta.icon("fa5s.print", color=ico_color))
        self.btn_open_another.setIcon(qta.icon("fa5s.folder-open", color=ico_color))

        self.btn_prev_match.setIcon(qta.icon("fa5s.chevron-up", color=ico_color))
        self.btn_next_match.setIcon(qta.icon("fa5s.chevron-down", color=ico_color))
        self.btn_close_search.setIcon(qta.icon("fa5s.times", color=txt_sub))

        # Controles y etiquetas de barra de herramientas
        input_bg = tokens.bg_input
        input_bdr = tokens.border_subtle

        self.spin_page.setStyleSheet(f"""
            QSpinBox {{
                background-color: {input_bg};
                border: 1px solid {input_bdr};
                border-radius: 4px;
                color: {txt_main};
                font-size: 8.5pt;
                font-weight: 600;
                padding: 2px 20px 2px 6px;
            }}
        """)
        self.lbl_zoom.setStyleSheet(f"color: {txt_main}; font-size: 8.5pt; font-weight: 600;")
        self.lbl_total_pages.setStyleSheet(f"color: {txt_sub}; font-size: 9pt; font-weight: 600;")
        self.btn_zoom_reset.setStyleSheet(f"""
            QToolButton {{
                background-color: transparent;
                border: 1px solid {input_bdr};
                border-radius: 4px;
                color: {txt_main};
                font-size: 8pt;
                font-weight: 700;
                padding: 3px 6px;
            }}
            QToolButton:hover {{
                background-color: {btn_hover};
                border-color: {accent};
            }}
        """)

        # Separadores
        for sep in self._separators:
            sep.setStyleSheet(f"background-color: {bdr_tb}; max-width: 1px; border: none;")

        # Puentes hacia Editor y Metadatos
        bridge_border = "#3F3F46" if is_dark else "#CBD5E1"
        self.btn_bridge_editor.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {bridge_border};
                border-radius: 6px;
                color: {txt_main};
                font-size: 8.5pt;
                font-weight: 600;
                padding: 4px 10px;
            }}
            QPushButton:hover {{
                background-color: {btn_hover};
                border-color: {accent};
                color: {'#FFFFFF' if is_dark else '#0F172A'};
            }}
        """)

        self.btn_bridge_meta.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {bridge_border};
                border-radius: 6px;
                color: {txt_main};
                font-size: 8.5pt;
                font-weight: 600;
                padding: 4px 10px;
            }}
            QPushButton:hover {{
                background-color: {btn_hover};
                border-color: #22C55E;
                color: {'#FFFFFF' if is_dark else '#0F172A'};
            }}
        """)

        # OCR: mismo estilo que los puentes + iconografía con acento esmeralda
        self.btn_ocr.setStyleSheet(self.btn_bridge_meta.styleSheet())
        self.btn_ocr.setIcon(qta.icon("fa5s.magic", color=accent))
        self.btn_bridge_editor.setIcon(qta.icon("fa5s.edit", color=accent))
        self.btn_bridge_meta.setIcon(qta.icon("fa5s.fingerprint", color=accent))

        # 3. Barra de Búsqueda
        self.search_bar_frame.setStyleSheet(f"""
            QFrame#search_bar {{
                background-color: {tokens.bg_table_alt};
                border-bottom: 1px solid {bdr_tb};
            }}
        """)
        self.txt_search.setStyleSheet(f"""
            QLineEdit {{
                background-color: {input_bg};
                border: 1px solid {input_bdr};
                border-radius: 4px;
                color: {txt_main};
                font-size: 8.5pt;
                padding: 3px 8px;
            }}
            QLineEdit:focus {{
                border-color: {accent};
            }}
        """)
        self.lbl_match_count.setStyleSheet(f"color: {txt_sub}; font-size: 8pt; font-weight: 600;")

        # 4. Panel Lateral (side_panel, tabs_side, tree_bookmarks, list_thumbnails)
        side_panel_bg = "#18181B" if is_dark else "#F8FAFC"
        side_panel_bdr = "#27272A" if is_dark else "#E2E8F0"
        side_content_bg = "#18181B" if is_dark else "#FFFFFF"
        tab_bg = "#121215" if is_dark else "#F1F5F9"
        tab_txt = "#94A3B8" if is_dark else "#334155"
        tab_sel_bg = "#18181B" if is_dark else "#FFFFFF"
        tab_sel_txt = "#F8FAFC" if is_dark else "#0F172A"
        tab_sel_bdr = "#22C55E" if is_dark else "#16A34A"
        item_txt = "#F8FAFC" if is_dark else "#0F172A"
        item_sub_txt = "#94A3B8" if is_dark else "#475569"
        item_sel_bg = "#064E3B" if is_dark else "#DCFCE7"
        item_sel_txt = "#86EFAC" if is_dark else "#166534"
        item_sel_bdr = "#22C55E" if is_dark else "#16A34A"

        self.side_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {side_panel_bg};
                border-right: 1px solid {side_panel_bdr};
            }}
        """)

        self.tabs_side.setStyleSheet(f"""
            QTabWidget::pane {{
                border: none;
                background-color: {side_content_bg};
            }}
            QTabBar::tab {{
                background: {tab_bg};
                color: {tab_txt};
                padding: 6px 12px;
                font-size: 8.5pt;
                font-weight: 600;
                border-bottom: 2px solid transparent;
            }}
            QTabBar::tab:selected {{
                background: {tab_sel_bg};
                color: {tab_sel_txt};
                border-bottom: 2px solid {tab_sel_bdr};
            }}
        """)

        self.tree_bookmarks.setStyleSheet(f"""
            QTreeView {{
                background-color: {side_content_bg};
                color: {item_txt};
                border: none;
                font-size: 8.5pt;
                padding: 6px;
            }}
            QTreeView::item:selected {{
                background-color: {item_sel_bg};
                color: {item_sel_txt};
                border-radius: 4px;
            }}
        """)

        self.list_thumbnails.setStyleSheet(f"""
            QListWidget {{
                background-color: {side_content_bg};
                color: {item_sub_txt};
                border: none;
                font-size: 7.5pt;
                padding: 4px;
            }}
            QListWidget::item:selected {{
                background-color: {item_sel_bg};
                color: {item_sel_txt};
                border: 1px solid {item_sel_bdr};
                border-radius: 4px;
            }}
        """)

        # 5. Cabecera estado inicial
        self.lbl_init_title.setStyleSheet(f"font-size: 16pt; font-weight: 800; color: {txt_main}; background: transparent; border: none;")
        self.lbl_init_subtitle.setStyleSheet(f"font-size: 9.5pt; color: {txt_sub}; background: transparent; border: none;")

    def close_document(self):
        """Cierra el documento y libera los bloqueos de archivo del sistema operativo."""
        self._stop_ocr_worker()
        self._cancel_thumbnail_loading()
        if hasattr(self, "search_model") and hasattr(self, "lbl_match_count"):
            self._reset_search_state(clear_input=True)
        self._clear_selection()
        if hasattr(self, "pdf_view") and self.pdf_view is not None:
            self.pdf_view.setSearchModel(None)
        if hasattr(self, "search_model") and self.search_model is not None:
            self._replace_search_model()
        if hasattr(self, "bookmark_model") and self.bookmark_model is not None:
            self.bookmark_model.setDocument(None)
        if hasattr(self, "pdf_document") and self.pdf_document is not None:
            self._close_and_release_document()
        self._current_file = None
        self._rotation_angle = 0
        self._cleanup_rotated_temp()
        if hasattr(self, "btn_print") and self.btn_print is not None:
            self.btn_print.setEnabled(False)

    def closeEvent(self, event):
        """Limpia recursos, archivos temporales de rotación y cierra el documento."""
        self.close_document()
        super().closeEvent(event)
