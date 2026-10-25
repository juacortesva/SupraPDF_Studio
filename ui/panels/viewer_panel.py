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
    QFileDialog, QMessageBox, QSizePolicy, QHeaderView
)
from PySide6.QtCore import Qt, Signal, QPointF, QSize, QModelIndex, QEvent
from PySide6.QtGui import QIcon, QPixmap, QImage, QKeySequence, QShortcut, QPalette, QColor
from PySide6.QtPdf import (
    QPdfDocument, QPdfPageNavigator, QPdfSearchModel, QPdfBookmarkModel
)
from PySide6.QtPdfWidgets import QPdfView
import qtawesome as qta

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from utils.helpers import get_default_open_dir, remember_last_open_dir, format_file_size
from utils.theme import TOOL_COLORS, get_resolved_theme, theme_manager, get_theme_tokens, ThemeTokens
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("viewer", "#06B6D4")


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
        self.btn_toggle_sidebar.setToolTip("Mostrar/Ocultar Marcadores y Miniaturas")
        self.btn_toggle_sidebar.setCheckable(True)
        self.btn_toggle_sidebar.setChecked(True)
        self.btn_toggle_sidebar.clicked.connect(self._toggle_side_panel)
        tb_layout.addWidget(self.btn_toggle_sidebar)

        tb_layout.addWidget(self._create_v_separator())

        # Paginación
        self.btn_first_page = QToolButton()
        self.btn_first_page.setIcon(qta.icon("fa5s.angle-double-left", color="#CBD5E1"))
        self.btn_first_page.setToolTip("Primera página")
        self.btn_first_page.clicked.connect(self._first_page)
        tb_layout.addWidget(self.btn_first_page)

        self.btn_prev_page = QToolButton()
        self.btn_prev_page.setIcon(qta.icon("fa5s.angle-left", color="#CBD5E1"))
        self.btn_prev_page.setToolTip("Página anterior (RePág)")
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
        self.btn_next_page.setToolTip("Página siguiente (AvPág)")
        self.btn_next_page.clicked.connect(self._next_page)
        tb_layout.addWidget(self.btn_next_page)

        self.btn_last_page = QToolButton()
        self.btn_last_page.setIcon(qta.icon("fa5s.angle-double-right", color="#CBD5E1"))
        self.btn_last_page.setToolTip("Última página")
        self.btn_last_page.clicked.connect(self._last_page)
        tb_layout.addWidget(self.btn_last_page)

        tb_layout.addWidget(self._create_v_separator())

        # Modo de visualización: SinglePage vs MultiPage
        self.btn_view_mode = QToolButton()
        self.btn_view_mode.setIcon(qta.icon("fa5s.scroll", color="#CBD5E1"))
        self.btn_view_mode.setToolTip("Alternar modo continuo / página única")
        self.btn_view_mode.setCheckable(True)
        self.btn_view_mode.setChecked(True)
        self.btn_view_mode.clicked.connect(self._toggle_view_mode)
        tb_layout.addWidget(self.btn_view_mode)

        # Rotar vista
        self.btn_rotate = QToolButton()
        self.btn_rotate.setIcon(qta.icon("fa5s.redo", color="#CBD5E1"))
        self.btn_rotate.setToolTip("Rotar documento en pantalla (+90°)")
        self.btn_rotate.clicked.connect(self._rotate_view)
        tb_layout.addWidget(self.btn_rotate)

        tb_layout.addWidget(self._create_v_separator())

        # Controles de Zoom
        self.btn_zoom_out = QToolButton()
        self.btn_zoom_out.setIcon(qta.icon("fa5s.search-minus", color="#CBD5E1"))
        self.btn_zoom_out.setToolTip("Reducir zoom (Ctrl -)")
        self.btn_zoom_out.clicked.connect(self._zoom_out)
        tb_layout.addWidget(self.btn_zoom_out)

        self.lbl_zoom = QLabel("100%")
        self.lbl_zoom.setFixedWidth(44)
        self.lbl_zoom.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_zoom.setStyleSheet("color: #CBD5E1; font-size: 8.5pt; font-weight: 600;")
        tb_layout.addWidget(self.lbl_zoom)

        self.btn_zoom_in = QToolButton()
        self.btn_zoom_in.setIcon(qta.icon("fa5s.search-plus", color="#CBD5E1"))
        self.btn_zoom_in.setToolTip("Aumentar zoom (Ctrl +)")
        self.btn_zoom_in.clicked.connect(self._zoom_in)
        tb_layout.addWidget(self.btn_zoom_in)

        self.btn_fit_width = QToolButton()
        self.btn_fit_width.setIcon(qta.icon("fa5s.arrows-alt-h", color="#CBD5E1"))
        self.btn_fit_width.setToolTip("Ajustar al ancho de la ventana")
        self.btn_fit_width.clicked.connect(self._zoom_fit_width)
        tb_layout.addWidget(self.btn_fit_width)

        self.btn_fit_page = QToolButton()
        self.btn_fit_page.setIcon(qta.icon("fa5s.expand", color="#CBD5E1"))
        self.btn_fit_page.setToolTip("Ajustar página completa")
        self.btn_fit_page.clicked.connect(self._zoom_fit_page)
        tb_layout.addWidget(self.btn_fit_page)

        self.btn_zoom_reset = QToolButton()
        self.btn_zoom_reset.setText("1:1")
        self.btn_zoom_reset.setToolTip("Restablecer zoom al 100%")
        self.btn_zoom_reset.clicked.connect(self._zoom_reset)
        tb_layout.addWidget(self.btn_zoom_reset)

        tb_layout.addStretch()

        # Búsqueda
        self.btn_toggle_search = QToolButton()
        self.btn_toggle_search.setIcon(qta.icon("fa5s.search", color="#CBD5E1"))
        self.btn_toggle_search.setToolTip("Buscar texto en documento (Ctrl+F)")
        self.btn_toggle_search.setCheckable(True)
        self.btn_toggle_search.clicked.connect(self._toggle_search_bar)
        tb_layout.addWidget(self.btn_toggle_search)

        tb_layout.addWidget(self._create_v_separator())

        # Puentes hacia Editor y Metadatos
        self.btn_bridge_editor = QPushButton("Editar")
        self.btn_bridge_editor.setIcon(qta.icon("fa5s.edit", color="#06B6D4"))
        self.btn_bridge_editor.setToolTip("Transferir y abrir documento en Editor Visual")
        self.btn_bridge_editor.clicked.connect(self._bridge_to_editor)
        tb_layout.addWidget(self.btn_bridge_editor)

        self.btn_bridge_meta = QPushButton("Metadatos")
        self.btn_bridge_meta.setIcon(qta.icon("fa5s.fingerprint", color="#22C55E"))
        self.btn_bridge_meta.setToolTip("Auditar metadatos forenses de este documento")
        self.btn_bridge_meta.clicked.connect(self._bridge_to_metadata)
        tb_layout.addWidget(self.btn_bridge_meta)
        self.btn_bridge_meta.clicked.connect(self._bridge_to_metadata)
        tb_layout.addWidget(self.btn_bridge_meta)

        self.btn_open_another = QToolButton()
        self.btn_open_another.setIcon(qta.icon("fa5s.folder-open", color="#CBD5E1"))
        self.btn_open_another.setToolTip("Abrir otro documento PDF")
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
        lbl_s_icon.setPixmap(qta.icon("fa5s.search", color="#06B6D4").pixmap(14, 14))
        lbl_s_icon.setStyleSheet("background: transparent; border: none;")
        sb_layout.addWidget(lbl_s_icon)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText(tr("panels.viewer.search_placeholder", "Buscar palabra o frase en el documento..."))
        self.txt_search.textChanged.connect(self._on_search_text_changed)
        self.txt_search.returnPressed.connect(self._next_match)
        sb_layout.addWidget(self.txt_search, 1)

        self.lbl_match_count = QLabel("0 coincidencias")
        self.lbl_match_count.setStyleSheet("color: #94A3B8; font-size: 8pt; font-weight: 600;")
        sb_layout.addWidget(self.lbl_match_count)

        self.btn_prev_match = QToolButton()
        self.btn_prev_match.setIcon(qta.icon("fa5s.chevron-up", color="#CBD5E1"))
        self.btn_prev_match.setToolTip("Coincidencia anterior (Shift+F3)")
        self.btn_prev_match.clicked.connect(self._prev_match)
        sb_layout.addWidget(self.btn_prev_match)

        self.btn_next_match = QToolButton()
        self.btn_next_match.setIcon(qta.icon("fa5s.chevron-down", color="#CBD5E1"))
        self.btn_next_match.setToolTip("Coincidencia siguiente (F3 o Enter)")
        self.btn_next_match.clicked.connect(self._next_match)
        sb_layout.addWidget(self.btn_next_match)

        self.btn_close_search = QToolButton()
        self.btn_close_search.setIcon(qta.icon("fa5s.times", color="#94A3B8"))
        self.btn_close_search.setToolTip("Cerrar barra de búsqueda (Esc)")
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
        self.list_thumbnails.setIconSize(QSize(100, 140))
        self.list_thumbnails.setGridSize(QSize(110, 160))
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
        if self.pdf_view.viewport():
            self.pdf_view.viewport().installEventFilter(self)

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
            self._current_file = os.path.abspath(path)
            remember_last_open_dir(self._current_file)
            self._rotation_angle = 0

            # Carga en QPdfDocument
            self.pdf_document.load(self._current_file)

            if self.pdf_document.status() != QPdfDocument.Status.Ready:
                QMessageBox.critical(self, "Error de Lectura", f"No se pudo cargar el archivo PDF:\n'{path}'")
                return

            total_pages = self.pdf_document.pageCount()
            self.spin_page.setMaximum(total_pages)
            self.lbl_total_pages.setText(f"/ {total_pages}")
            self.spin_page.setValue(1)

            # Mostrar visor y ocultar DropZone
            self.drop_container.setVisible(False)
            self.viewer_container.setVisible(True)

            # Ajuste de zoom inicial
            self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)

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

    def _rotate_view(self):
        """Rota las páginas del documento 90° en pantalla recargando la vista nativa."""
        if not self._current_file:
            return

        try:
            import pymupdf as fitz
            doc = fitz.open(self._current_file)
            self._rotation_angle = (self._rotation_angle + 90) % 360
            for page in doc:
                page.set_rotation((page.rotation + 90) % 360)

            # Guardar en archivo temporal para que QPdfDocument lo cargue
            if not self._rotated_temp_file:
                fd, self._rotated_temp_file = tempfile.mkstemp(prefix="supra_viewer_rot_", suffix=".pdf")
                os.close(fd)

            doc.save(self._rotated_temp_file)
            doc.close()

            curr_page = self.navigator.currentPage()
            self.pdf_document.load(self._rotated_temp_file)
            self.navigator.jump(curr_page, QPointF())
            self._populate_thumbnails()
        except Exception as e:
            QMessageBox.warning(self, "Rotación", f"No se pudo rotar la vista:\n{str(e)}")

    # ══════════════════════════════════════════════════════════════════════════
    # BÚSQUEDA INTERACTIVA
    # ══════════════════════════════════════════════════════════════════════════

    def _toggle_search_bar(self, show: Optional[bool] = None):
        if show is None:
            show = not self.search_bar_frame.isVisible()
        self.search_bar_frame.setVisible(show)
        self.btn_toggle_search.setChecked(show)
        if show:
            self.txt_search.setFocus()
            self.txt_search.selectAll()
        else:
            self.search_model.setSearchString("")
            self.lbl_match_count.setText("0 coincidencias")

    def _on_search_text_changed(self, text: str):
        query = text.strip()
        self._current_match_idx = 0
        self.search_model.setSearchString(query)
        if not query:
            self.lbl_match_count.setText("0 coincidencias")
        elif self.search_model.count() == 0:
            self.lbl_match_count.setText("Sin coincidencias")

    def _on_search_count_changed(self):
        query = self.search_model.searchString().strip()
        total = self.search_model.count()
        if not query:
            self.lbl_match_count.setText("0 coincidencias")
        elif total == 0:
            self.lbl_match_count.setText("Sin coincidencias")
        else:
            self.lbl_match_count.setText(f"{self._current_match_idx + 1} de {total}")
            self._jump_to_current_match()

    def _next_match(self):
        total = self.search_model.count()
        if total > 0:
            self._current_match_idx = (self._current_match_idx + 1) % total
            self.lbl_match_count.setText(f"{self._current_match_idx + 1} de {total}")
            self._jump_to_current_match()

    def _prev_match(self):
        total = self.search_model.count()
        if total > 0:
            self._current_match_idx = (self._current_match_idx - 1) % total
            self.lbl_match_count.setText(f"{self._current_match_idx + 1} de {total}")
            self._jump_to_current_match()

    def _jump_to_current_match(self):
        total = self.search_model.count()
        if 0 <= self._current_match_idx < total:
            link = self.search_model.resultAtIndex(self._current_match_idx)
            self.navigator.jump(link)

    def _on_escape_pressed(self):
        if self.search_bar_frame.isVisible():
            self._toggle_search_bar(False)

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

    def _populate_thumbnails(self):
        """Genera miniaturas nativas para navegación visual rápida."""
        self.list_thumbnails.clear()
        total = self.pdf_document.pageCount()
        for i in range(total):
            # Renderizado nativo a imagen compacta
            img = self.pdf_document.render(i, QSize(100, 140))
            if not img.isNull():
                pix = QPixmap.fromImage(img)
                item = QListWidgetItem(QIcon(pix), f"Pág. {i + 1}")
                item.setData(Qt.ItemDataRole.UserRole, i)
                self.list_thumbnails.addItem(item)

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

    def _ensure_viewport_background(self):
        """Garantiza que el viewport interno de QPdfView mantenga el fondo del tema sin revertirse a oscuro."""
        if not hasattr(self, "pdf_view") or self.pdf_view is None:
            return
        is_dark = getattr(self, "_current_theme", "dark") == "dark"
        canvas_bg = "#0B0F17" if is_dark else "#E2E8F0"

        self.pdf_view.setStyleSheet(f"QPdfView {{ background-color: {canvas_bg}; border: none; }}")
        pal = self.pdf_view.palette()
        col = QColor(canvas_bg)
        pal.setColor(QPalette.ColorRole.Window, col)
        pal.setColor(QPalette.ColorRole.Base, col)
        pal.setColor(QPalette.ColorRole.Dark, col)
        self.pdf_view.setPalette(pal)

        viewport = self.pdf_view.viewport()
        if viewport:
            viewport.setAutoFillBackground(True)
            vp_pal = viewport.palette()
            vp_pal.setColor(QPalette.ColorRole.Window, col)
            vp_pal.setColor(QPalette.ColorRole.Base, col)
            vp_pal.setColor(QPalette.ColorRole.Dark, col)
            viewport.setPalette(vp_pal)
            viewport.setStyleSheet(f"background-color: {canvas_bg}; border: none;")

    def resizeEvent(self, event):
        """Sobrescribe resizeEvent para preservar el fondo del viewport al redimensionar o maximizar."""
        super().resizeEvent(event)
        self._ensure_viewport_background()

    def eventFilter(self, obj, event):
        """Filtro de eventos sobre QPdfView y su viewport para interceptar redimensionados nativos."""
        if hasattr(self, "pdf_view") and (obj is self.pdf_view or obj is self.pdf_view.viewport()):
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Paint, QEvent.Type.Show):
                self._ensure_viewport_background()
        return super().eventFilter(obj, event)

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self._current_theme = mode
        self.update_theme(mode)
        self._ensure_viewport_background()

    def update_theme(self, mode: str):
        """Ajusta colores y hojas de estilo para temas claro y oscuro."""
        self._current_theme = mode
        is_dark = mode == "dark"

        # Paleta de colores calculada
        bg_tb = "#18181B" if is_dark else "#F8FAFC"
        bdr_tb = "#27272A" if is_dark else "#E2E8F0"
        txt_main = "#FFFFFF" if is_dark else "#0F172A"
        txt_sub = "#94A3B8" if is_dark else "#64748B"
        btn_hover = "#27272A" if is_dark else "#E2E8F0"
        ico_color = "#CBD5E1" if is_dark else "#1E293B"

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
                border-color: #06B6D4;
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
        self.btn_open_another.setIcon(qta.icon("fa5s.folder-open", color=ico_color))

        self.btn_prev_match.setIcon(qta.icon("fa5s.chevron-up", color=ico_color))
        self.btn_next_match.setIcon(qta.icon("fa5s.chevron-down", color=ico_color))
        self.btn_close_search.setIcon(qta.icon("fa5s.times", color=txt_sub))

        # Controles y etiquetas de barra de herramientas
        input_bg = "#121215" if is_dark else "#FFFFFF"
        input_bdr = "#27272A" if is_dark else "#CBD5E1"

        self.spin_page.setStyleSheet(f"""
            QSpinBox {{
                background-color: {input_bg};
                border: 1px solid {input_bdr};
                border-radius: 4px;
                color: {txt_main};
                font-size: 8.5pt;
                font-weight: 600;
                padding: 2px 4px;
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
                border-color: #06B6D4;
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
                border-color: #06B6D4;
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

        # 3. Barra de Búsqueda
        self.search_bar_frame.setStyleSheet(f"""
            QFrame#search_bar {{
                background-color: {'#18181B' if is_dark else '#F1F5F9'};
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
                border-color: #06B6D4;
            }}
        """)
        self.lbl_match_count.setStyleSheet(f"color: {txt_sub}; font-size: 8pt; font-weight: 600;")

        # 4. Panel Lateral (side_panel, tabs_side, tree_bookmarks, list_thumbnails)
        side_panel_bg = "#18181B" if is_dark else "#F8FAFC"
        side_panel_bdr = "#1F2937" if is_dark else "#E2E8F0"
        side_content_bg = "#111827" if is_dark else "#FFFFFF"
        tab_bg = "#121215" if is_dark else "#F1F5F9"
        tab_txt = "#94A3B8" if is_dark else "#334155"
        tab_sel_bg = "#18181B" if is_dark else "#FFFFFF"
        tab_sel_txt = "#06B6D4" if is_dark else "#166534"
        tab_sel_bdr = "#06B6D4" if is_dark else "#16A34A"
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
        if hasattr(self, "pdf_document") and self.pdf_document is not None:
            self.pdf_document.close()
        self._current_file = None
        if self._rotated_temp_file and os.path.exists(self._rotated_temp_file):
            try:
                os.remove(self._rotated_temp_file)
            except Exception:
                pass
            self._rotated_temp_file = None

    def closeEvent(self, event):
        """Limpia recursos, archivos temporales de rotación y cierra el documento."""
        self.close_document()
        super().closeEvent(event)
