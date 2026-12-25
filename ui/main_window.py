"""
Ventana principal de SupraPDF Studio (v1.0.2 Verdant).
Incluye Barra de Título Dual Frameless estilo Antigravity, buscador rápido (Ctrl+K),
historial de navegación (Atrás/Adelante), toggle de Sidebar y pipeline continuo.
Soporte nativo de Windows (WM_NCHITTEST) para Aero Snap, dragging suave y redimensionamiento en 8px.
Integración con Windows JumpList y argumentos de línea de comandos (--panel=<nombre>).
"""
import sys
import os
import subprocess
from pathlib import Path
from typing import Optional
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLabel, QPushButton, QToolButton,
    QLineEdit, QMenu, QFileDialog, QMessageBox,
    QCompleter, QSizeGrip, QFrame, QSizePolicy,
    QAbstractButton, QTabBar, QComboBox, QMenuBar
)
from PySide6.QtCore import Qt, QPoint, QSize, QUrl, QStringListModel, QEvent, QTimer
from PySide6.QtGui import (
    QIcon, QPixmap, QAction, QDesktopServices,
    QShortcut, QKeySequence, QMouseEvent
)
import qtawesome as qta

# ── Constantes nativas de Windows para hit-testing (WM_NCHITTEST) y estilos ──
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    WM_NCCALCSIZE = 0x0083
    WM_NCHITTEST = 0x0084

    HTERROR = -2
    HTTRANSPARENT = -1
    HTNOWHERE = 0
    HTCLIENT = 1
    HTCAPTION = 2
    HTLEFT = 10
    HTRIGHT = 11
    HTTOP = 12
    HTTOPLEFT = 13
    HTTOPRIGHT = 14
    HTBOTTOM = 15
    HTBOTTOMLEFT = 16
    HTBOTTOMRIGHT = 17

    GWL_STYLE = -16
    WS_THICKFRAME = 0x00040000
    WS_CAPTION = 0x00C00000
    WS_MAXIMIZEBOX = 0x00010000
    WS_MINIMIZEBOX = 0x00020000
    WS_SYSMENU = 0x00080000

    SWP_FRAMECHANGED = 0x0020
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_NOZORDER = 0x0004
    SWP_NOACTIVATE = 0x0010

    def _get_x_lparam(lp: int) -> int:
        return ctypes.c_short(lp & 0xFFFF).value

    def _get_y_lparam(lp: int) -> int:
        return ctypes.c_short((lp >> 16) & 0xFFFF).value

from ui.sidebar import Sidebar
from ui.panels.home_panel import HomePanel
from ui.panels.viewer_panel import ViewerPanel
from ui.panels.compare_panel import ComparePanel
from ui.panels.merge_panel import MergePanel
from ui.panels.split_panel import SplitPanel
from ui.panels.compress_panel import CompressPanel
from ui.panels.security_panel import SecurityPanel
from ui.panels.organize_panel import OrganizePanel
from ui.panels.convert_panel import ConvertPanel
from ui.panels.editor_panel import EditorPanel
from ui.panels.image_extractor_panel import ImageExtractorPanel
from ui.panels.repair_panel import RepairPanel
from ui.panels.ocr_panel import OCRPanel
from ui.panels.history_panel import HistoryPanel
from ui.panels.ai_chat_panel import AIChatPanel
from ui.panels.metadata_panel import MetadataPanel
from ui.panels.settings_panel import SettingsPanel
from ui.lazy_panel_factory import LazyPanelFactory, LazyPanelList
# FeedbackDialog removed (UX05: 100% web routing)
from ui.about_dialog import AboutDialog
from core.pipeline_manager import pipeline_manager
from core.settings_manager import settings_manager
from core.i18n import tr, i18n
from utils.theme import theme_manager, get_resolved_theme, configure_floating_menu
from core.config import (
    APP_NAME, APP_VERSION, RELEASE_CODENAME, APP_USER_MODEL_ID, GITHUB_REPO_URL, GITHUB_ISSUES_URL,
    OFFICIAL_WEBSITE_URL, FEEDBACK_WEB_URL, APP_AUTHOR, get_asset_path, get_default_output_dir
)


class AntigravityDualHeader(QWidget):
    """
    Contenedor de encabezado de 2 filas estilo Antigravity (Frameless):
      - Fila Superior: Título Sans-Serif ("Supra" #FFFFFF bold + "PDF Studio" #22C55E bold),
        menú clásico (Archivo, Ver, Herramientas, Ayuda) y controles de ventana (Min, Max, Close).
      - Fila Inferior: Icono oficial flotante (icon.png), toggle de Sidebar, flechas Atrás/Adelante,
        buscador rápido centrado estilo Ctrl+K y botones con acento verde #22C55E (Salidas / GitHub).
    """

    def __init__(self, main_window: "MainWindow"):
        super().__init__(main_window)
        self.win = main_window
        self._drag_pos: QPoint | None = None
        self.setObjectName("antigravity_header")
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet("""
            QWidget#antigravity_header {
                background-color: #121215;
                border-top-left-radius: 13px;
                border-top-right-radius: 13px;
                border-bottom: 1px solid #27272A;
            }
        """)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ══════════════════════════════════════════════════════════════════════
        # FILA SUPERIOR: BARRA DE SISTEMA Y MENÚ
        # ══════════════════════════════════════════════════════════════════════
        self.top_row_widget = QWidget()
        self.top_row_widget.setFixedHeight(36)
        self.top_row_widget.setStyleSheet("""
            QWidget {
                background-color: #121215;
                border-top-left-radius: 13px;
                border-top-right-radius: 13px;
                border-bottom: 1px solid #27272A;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            }
        """)
        top_layout = QHBoxLayout(self.top_row_widget)
        top_layout.setContentsMargins(14, 0, 6, 0)
        top_layout.setSpacing(4)

        # Título plano único sin anidaciones ni cajas delimitadoras
        self.lbl_app_title = QLabel()
        self.lbl_app_title.setStyleSheet("border: none; border-bottom: none; outline: none; margin: 0px; padding: 0px 8px; background: transparent;")
        self.lbl_app_title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_app_title.setText("<span style='font-weight:700; font-size:13px; color:#F4F4F5;'>Supra</span><span style='font-weight:700; font-size:13px; color:#22C55E;'>PDF Studio</span>")
        self.lbl_app_title.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_app_title.setToolTip("Ir al Inicio (Dashboard)")
        self.lbl_app_title.mousePressEvent = lambda e: self.win.navigate_to_tool(0)
        self.lbl_app_title.adjustSize()

        # Aliases para compatibilidad
        self.lbl_supra = self.lbl_app_title
        self.lbl_pdfstudio = self.lbl_app_title
        self.brand_container = self.lbl_app_title
        self.btn_logo_home = self.lbl_app_title

        top_layout.addWidget(self.lbl_app_title, 0, Qt.AlignmentFlag.AlignVCenter)
        top_layout.addSpacing(8)

        # Menú clásico de texto (Archivo, Ver, Herramientas, Ayuda)
        self.menu_btn_style = """
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 5px;
                color: #94A3B8;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9pt;
                font-weight: 500;
                padding: 4px 10px;
                min-height: 24px;
            }
            QPushButton:hover {
                background-color: #27272A;
                color: #FFFFFF;
            }
            QPushButton::menu-indicator {
                image: none;
                width: 0px;
            }
        """

        # 1. Menú Archivo
        self.btn_archivo = QPushButton(tr("header.menu_file", "Archivo"))
        self.btn_archivo.setStyleSheet(self.menu_btn_style)
        self.menu_archivo = QMenu(self)
        configure_floating_menu(self.menu_archivo)
        self.act_open = QAction(qta.icon("fa5s.folder-open", color="#22C55E"), tr("header.action_load_doc", "Cargar documento en módulo activo..."), self)
        self.act_open.triggered.connect(self.win._quick_open_document)
        self.act_out_dir = QAction(qta.icon("fa5s.external-link-alt", color="#22C55E"), tr("header.action_open_outputs", "Abrir carpeta de salidas"), self)
        self.act_out_dir.triggered.connect(self.win._open_outputs_folder)
        self.act_exit = QAction(qta.icon("fa5s.power-off", color="#EF4444"), tr("header.action_exit", f"Salir de {APP_NAME}", name=APP_NAME), self)
        self.act_exit.triggered.connect(self.win.close)
        self.menu_archivo.addAction(self.act_open)
        self.menu_archivo.addAction(self.act_out_dir)
        self.menu_archivo.addSeparator()
        self.menu_archivo.addAction(self.act_exit)
        self.btn_archivo.setMenu(self.menu_archivo)
        top_layout.addWidget(self.btn_archivo)

        # 2. Menú Ver
        self.btn_ver = QPushButton(tr("header.menu_view", "Ver"))
        self.btn_ver.setStyleSheet(self.menu_btn_style)
        self.menu_ver = QMenu(self)
        configure_floating_menu(self.menu_ver)
        self.act_toggle_sb = QAction(qta.icon("fa5s.columns", color="#22C55E"), tr("header.action_toggle_sidebar", "Mostrar / Ocultar Barra Lateral"), self)
        self.act_toggle_sb.triggered.connect(self.win.toggle_sidebar)
        self.act_max = QAction(qta.icon("fa5s.expand", color="#22C55E"), tr("header.action_toggle_maximize", "Alternar Maximizar / Restaurar"), self)
        self.act_max.triggered.connect(self.win.toggle_maximize)
        self.act_hist = QAction(qta.icon("fa5s.history", color="#22C55E"), tr("header.action_view_history", "Ver Historial de Operaciones"), self)
        self.act_hist.triggered.connect(lambda: self.win.navigate_to_tool("history"))
        self.menu_ver.addAction(self.act_toggle_sb)
        self.menu_ver.addAction(self.act_max)
        self.menu_ver.addSeparator()
        self.menu_ver.addAction(self.act_hist)
        self.btn_ver.setMenu(self.menu_ver)
        top_layout.addWidget(self.btn_ver)

        # 3. Menú Herramientas
        self.btn_tools = QPushButton(tr("header.menu_tools", "Herramientas"))
        self.btn_tools.setStyleSheet(self.menu_btn_style)
        self.menu_tools = QMenu(self)
        configure_floating_menu(self.menu_tools)
        self.tool_entries_meta = [
            (0, "sidebar.home", "Inicio", "fa5s.home"),
            (1, "sidebar.ai_assistant", "Asistente IA (Motor NLU)", "fa5s.robot"),
            (2, "sidebar.viewer", "Visor PDF Nativo", "fa5s.book-open"),
            (3, "sidebar.merge", "Unir PDFs", "fa5s.link"),
            (4, "sidebar.split", "Dividir PDF", "fa5s.cut"),
            (5, "sidebar.compress", "Comprimir PDF", "fa5s.compress-arrows-alt"),
            (6, "sidebar.security", "Seguridad AES-256", "fa5s.lock"),
            (7, "sidebar.repair", "Reparar PDF", "fa5s.wrench"),
            (8, "sidebar.organize", "Organizar Páginas", "fa5s.th-large"),
            (9, "sidebar.convert", "Conversiones Bidireccionales", "fa5s.exchange-alt"),
            (10, "sidebar.editor", "Editor Visual Interactivo", "fa5s.edit"),
            (11, "sidebar.image_extractor", "Extraer Imágenes", "fa5s.images"),
            (12, "sidebar.history", "Historial y Auditoría", "fa5s.history"),
            (13, "sidebar.metadata", "Metadatos Forenses", "fa5s.fingerprint"),
            (14, "sidebar.compare", "Comparar Documentos", "fa5s.columns"),
            (15, "sidebar.ocr", "Reconocimiento OCR", "fa5s.eye"),
            (16, "sidebar.settings", "Configuración y Preferencias", "fa5s.cog"),
        ]
        self.tool_actions = []
        self.action_ocr = None
        for idx, key, tname, ticon in self.tool_entries_meta:
            act = QAction(qta.icon(ticon, color="#22C55E"), tr(key, tname), self)
            act.triggered.connect(lambda _, i=idx: self.win.navigate_to_tool(i))
            self.menu_tools.addAction(act)
            self.tool_actions.append((act, key, tname))
            if key == "sidebar.ocr":
                self.action_ocr = act

        self.btn_tools.setMenu(self.menu_tools)
        self.update_beta_visibility()
        top_layout.addWidget(self.btn_tools)

        # 4. Menú Ayuda
        self.btn_ayuda = QPushButton(tr("header.menu_help", "Ayuda"))
        self.btn_ayuda.setStyleSheet(self.menu_btn_style)
        self.menu_ayuda = QMenu(self)
        configure_floating_menu(self.menu_ayuda)
        self.act_website = QAction(qta.icon("fa5s.globe", color="#22C55E"), tr("header.btn_website", "Sitio Web Oficial"), self)
        self.act_website.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(OFFICIAL_WEBSITE_URL)))
        self.act_feedback = QAction(qta.icon("fa5s.comment-dots", color="#22C55E"), tr("header.btn_feedback", "Feedback & Sugerencias"), self)
        self.act_feedback.triggered.connect(self.win._open_feedback_dialog)
        self.act_repo = QAction(qta.icon("fa5b.github", color="#22C55E"), tr("header.action_github_repo", "Repositorio Oficial en GitHub"), self)
        self.act_repo.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL)))
        self.act_about = QAction(qta.icon("fa5s.info-circle", color="#22C55E"), tr("header.action_about", f"Acerca de {APP_NAME} v{APP_VERSION}", name=APP_NAME, version=APP_VERSION), self)
        self.act_about.triggered.connect(self.win._show_about_dialog)
        self.menu_ayuda.addAction(self.act_website)
        self.menu_ayuda.addAction(self.act_feedback)
        self.menu_ayuda.addSeparator()
        self.menu_ayuda.addAction(self.act_repo)
        self.menu_ayuda.addSeparator()
        self.menu_ayuda.addAction(self.act_about)
        self.btn_ayuda.setMenu(self.menu_ayuda)
        top_layout.addWidget(self.btn_ayuda)

        top_layout.addStretch(1)

        # Controles de ventana (Minimizar, Maximizar/Restaurar, Cerrar)
        win_ctrl_style = """
            QToolButton {
                background-color: transparent;
                border: none;
                border-radius: 4px;
                padding: 4px;
            }
            QToolButton:hover {
                background-color: #27272A;
            }
        """
        win_close_style = """
            QToolButton {
                background-color: transparent;
                border: none;
                border-radius: 4px;
                padding: 4px;
            }
            QToolButton:hover {
                background-color: #EF4444;
            }
        """

        self.btn_min = QToolButton()
        self.btn_min.setIcon(qta.icon("fa5s.window-minimize", color="#94A3B8"))
        self.btn_min.setFixedSize(36, 28)
        self.btn_min.setToolTip("Minimizar")
        self.btn_min.setStyleSheet(win_ctrl_style)
        self.btn_min.clicked.connect(self.win.showMinimized)

        self.btn_max = QToolButton()
        self.btn_max.setIcon(qta.icon("fa5s.expand", color="#94A3B8"))
        self.btn_max.setFixedSize(36, 28)
        self.btn_max.setToolTip("Maximizar / Restaurar")
        self.btn_max.setStyleSheet(win_ctrl_style)
        self.btn_max.clicked.connect(self.win.toggle_maximize)

        self.btn_close = QToolButton()
        self.btn_close.setIcon(qta.icon("fa5s.times", color="#94A3B8"))
        self.btn_close.setFixedSize(38, 28)
        self.btn_close.setToolTip("Cerrar")
        self.btn_close.setStyleSheet(win_close_style)
        self.btn_close.clicked.connect(self.win.close)

        top_layout.addWidget(self.btn_min)
        top_layout.addWidget(self.btn_max)
        top_layout.addWidget(self.btn_close)

        root_layout.addWidget(self.top_row_widget)

        # ══════════════════════════════════════════════════════════════════════
        # FILA INFERIOR: BARRA DE ACCIONES Y NAVEGACIÓN
        # ══════════════════════════════════════════════════════════════════════
        self.bottom_row_widget = QWidget()
        self.bottom_row_widget.setFixedHeight(50)
        self.bottom_row_widget.setStyleSheet("""
            QWidget {
                background-color: #18181B;
                border-bottom: 1px solid #27272A;
            }
        """)
        bot_layout = QHBoxLayout(self.bottom_row_widget)
        bot_layout.setContentsMargins(12, 4, 12, 0)
        bot_layout.setSpacing(8)
        bot_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # Izquierda: Isotipo oficial sin bordes (32x32 px) perfectamente alineado con Toggle Sidebar + Flechas (←, →)
        self.floating_logo_style_dark = """
            QToolButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 0px;
                margin: 0px;
                min-width: 32px;
                max-width: 32px;
                min-height: 32px;
                max-height: 32px;
            }
            QToolButton:hover {
                background-color: rgba(34, 197, 94, 0.12);
            }
        """
        self.floating_logo_style_light = """
            QToolButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 0px;
                margin: 0px;
                min-width: 32px;
                max-width: 32px;
                min-height: 32px;
                max-height: 32px;
            }
            QToolButton:hover {
                background-color: rgba(34, 197, 94, 0.15);
            }
        """

        nav_btn_style = """
            QToolButton, QPushButton {
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
                padding: 0px;
                margin: 0px;
                min-width: 32px;
                max-width: 32px;
                min-height: 32px;
                max-height: 32px;
            }
            QToolButton:hover, QPushButton:hover {
                background-color: #27272A;
                border-color: #22C55E;
            }
            QToolButton:disabled, QPushButton:disabled {
                background-color: #141416;
                border-color: #27272A;
            }
        """

        self.btn_floating_icon = QToolButton()
        self.btn_floating_icon.setFixedSize(32, 32)
        self.btn_floating_icon.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_floating_icon.setToolTip("Ir al Inicio (Dashboard)")
        self.btn_floating_icon.setStyleSheet(self.floating_logo_style_dark)
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            self.btn_floating_icon.setIcon(QIcon(icon_path))
            self.btn_floating_icon.setIconSize(QSize(26, 26))
        else:
            self.btn_floating_icon.setIcon(qta.icon("fa5s.shield-alt", color="#22C55E"))
            self.btn_floating_icon.setIconSize(QSize(24, 24))
        self.btn_floating_icon.clicked.connect(lambda: self.win.navigate_to_tool(0))
        bot_layout.addWidget(self.btn_floating_icon, 0, Qt.AlignmentFlag.AlignVCenter)

        self.btn_toggle_sidebar = QToolButton()
        self.btn_toggle_sidebar.setIcon(qta.icon("fa5s.columns", color="#22C55E"))
        self.btn_toggle_sidebar.setIconSize(QSize(16, 16))
        self.btn_toggle_sidebar.setFixedSize(32, 32)
        self.btn_toggle_sidebar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_sidebar.setToolTip("Ocultar / Mostrar Barra Lateral (Ctrl+B)")
        self.btn_toggle_sidebar.setStyleSheet(nav_btn_style)
        self.btn_toggle_sidebar.clicked.connect(self.win.toggle_sidebar)
        bot_layout.addWidget(self.btn_toggle_sidebar, 0, Qt.AlignmentFlag.AlignVCenter)

        self.btn_nav_back = QToolButton()
        self.btn_nav_back.setIcon(qta.icon("fa5s.arrow-left", color="#94A3B8"))
        self.btn_nav_back.setIconSize(QSize(16, 16))
        self.btn_nav_back.setFixedSize(32, 32)
        self.btn_nav_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_nav_back.setToolTip("Navegar atrás (Alt+Izquierda)")
        self.btn_nav_back.setStyleSheet(nav_btn_style)
        self.btn_nav_back.setEnabled(False)
        self.btn_nav_back.clicked.connect(self.win.navigate_back)
        bot_layout.addWidget(self.btn_nav_back, 0, Qt.AlignmentFlag.AlignVCenter)

        self.btn_nav_forward = QToolButton()
        self.btn_nav_forward.setIcon(qta.icon("fa5s.arrow-right", color="#94A3B8"))
        self.btn_nav_forward.setIconSize(QSize(16, 16))
        self.btn_nav_forward.setFixedSize(32, 32)
        self.btn_nav_forward.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_nav_forward.setToolTip("Navegar adelante (Alt+Derecha)")
        self.btn_nav_forward.setStyleSheet(nav_btn_style)
        self.btn_nav_forward.setEnabled(False)
        self.btn_nav_forward.clicked.connect(self.win.navigate_forward)
        bot_layout.addWidget(self.btn_nav_forward, 0, Qt.AlignmentFlag.AlignVCenter)

        bot_layout.addStretch(1)

        # Centro: Buscador rápido estilo Ctrl + K
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar herramienta o documento... (Ctrl+K)")
        self.search_input.setFixedWidth(400)
        self.search_input.setFixedHeight(34)
        self.search_input.addAction(
            qta.icon("fa5s.search", color="#22C55E"),
            QLineEdit.ActionPosition.LeadingPosition
        )
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #121215;
                border: 1px solid #27272A;
                border-radius: 7px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                padding: 4px 12px;
            }
            QLineEdit:hover {
                border-color: #3F3F46;
            }
            QLineEdit:focus {
                border: 1.5px solid #22C55E;
                background-color: #161619;
            }
        """)
        self._setup_quick_search()
        bot_layout.addWidget(self.search_input)

        bot_layout.addStretch(1)

        # Derecha: 5 Botones de solo icono estilo pestaña emergente sin borde inferior (UX05 & UX06)
        tab_action_style = """
            QPushButton.tab-action-btn, QPushButton[class~="tab-action-btn"] {
                border-top: 1px solid #22C55E;
                border-left: 1px solid #22C55E;
                border-right: 1px solid #22C55E;
                border-bottom: none; /* Elimina la línea inferior para fusionar con la base */
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
                background-color: #064E3B;
                padding: 6px 12px;
                min-width: 24px;
                margin: 0px;
                margin-bottom: 0px;
            }
            QPushButton.tab-action-btn:hover, QPushButton[class~="tab-action-btn"]:hover {
                background-color: #047857;
            }
        """

        self.tabs_container = QWidget()
        self.tabs_container.setStyleSheet("background: transparent; border: none; margin: 0px; padding: 0px;")
        tabs_layout = QHBoxLayout(self.tabs_container)
        tabs_layout.setContentsMargins(0, 0, 0, 0)
        tabs_layout.setSpacing(4)
        tabs_layout.setAlignment(Qt.AlignmentFlag.AlignBottom)

        # 1. Sitio Web Oficial
        self.btn_website = QPushButton("")
        self.btn_website.setProperty("class", "tab-action-btn")
        self.btn_website.setIcon(qta.icon("fa5s.globe", color="#22C55E"))
        self.btn_website.setIconSize(QSize(16, 16))
        self.btn_website.setFixedHeight(32)
        self.btn_website.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_website.setToolTip(f"Sitio Web Oficial ({OFFICIAL_WEBSITE_URL})")
        self.btn_website.setStyleSheet(tab_action_style)
        self.btn_website.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(OFFICIAL_WEBSITE_URL)))
        tabs_layout.addWidget(self.btn_website)

        # 2. Repositorio GitHub
        self.btn_github = QPushButton("")
        self.btn_github.setProperty("class", "tab-action-btn")
        self.btn_github.setIcon(qta.icon("fa5b.github", color="#22C55E"))
        self.btn_github.setIconSize(QSize(16, 16))
        self.btn_github.setFixedHeight(32)
        self.btn_github.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_github.setToolTip(tr("header.btn_github_tooltip", "Código Fuente del Proyecto en GitHub"))
        self.btn_github.setStyleSheet(tab_action_style)
        self.btn_github.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL)))
        tabs_layout.addWidget(self.btn_github)

        # 3. Feedback Web
        self.btn_feedback = QPushButton("")
        self.btn_feedback.setProperty("class", "tab-action-btn")
        self.btn_feedback.setIcon(qta.icon("fa5s.comment-dots", color="#22C55E"))
        self.btn_feedback.setIconSize(QSize(16, 16))
        self.btn_feedback.setFixedHeight(32)
        self.btn_feedback.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_feedback.setToolTip(tr("header.btn_feedback_tooltip", "Enviar Comentarios o Sugerencias"))
        self.btn_feedback.setStyleSheet(tab_action_style)
        self.btn_feedback.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(FEEDBACK_WEB_URL)))
        tabs_layout.addWidget(self.btn_feedback)

        # 4. Carpeta de Salidas
        self.btn_open_outputs = QPushButton("")
        self.btn_open_outputs.setProperty("class", "tab-action-btn")
        self.btn_open_outputs.setIcon(qta.icon("fa5s.folder-open", color="#22C55E"))
        self.btn_open_outputs.setIconSize(QSize(16, 16))
        self.btn_open_outputs.setFixedHeight(32)
        self.btn_open_outputs.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_outputs.setToolTip(tr("header.btn_open_outputs_tooltip", "Abrir Carpeta de Salidas"))
        self.btn_open_outputs.setStyleSheet(tab_action_style)
        self.btn_open_outputs.clicked.connect(self.win._open_outputs_folder)
        tabs_layout.addWidget(self.btn_open_outputs)

        # 5. Configuración (Engranaje clásico fa5s.cog - UX06)
        self.btn_settings = QPushButton("")
        self.btn_settings.setProperty("class", "tab-action-btn")
        self.btn_settings.setIcon(qta.icon("fa5s.cog", color="#22C55E"))
        self.btn_settings.setIconSize(QSize(16, 16))
        self.btn_settings.setFixedHeight(32)
        self.btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_settings.setToolTip(tr("header.btn_settings_tooltip", "Ajustes y Preferencias del Sistema"))
        self.btn_settings.setStyleSheet(tab_action_style)
        self.btn_settings.clicked.connect(self.win.open_settings)
        tabs_layout.addWidget(self.btn_settings)

        bot_layout.addWidget(self.tabs_container, 0, Qt.AlignmentFlag.AlignBottom)

        root_layout.addWidget(self.bottom_row_widget)

    def _setup_quick_search(self):
        """Configura el autocompletado y salto rápido del buscador Ctrl+K."""
        self._search_items = [
            "Inicio — Panel de Control y Actividad Reciente",
            "Unir PDFs — Combinar documentos",
            "Dividir PDF — Extraer páginas o rangos",
            "Comprimir PDF — Reducir tamaño",
            "Seguridad — Cifrar y desbloquear AES-256",
            "Organizar — Rotar y eliminar páginas",
            "Conversiones — Word, Excel, PowerPoint e Imágenes a PDF",
            "Exportar PDF a PowerPoint (.pptx)",
            "Exportar PDF a Word (.docx)",
            "Exportar PDF a Excel (.xlsx)",
            "Editor Visual Interactivo — Anotar y firmar",
            "Historial y Auditoría Local",
            "Asistente IA — Agente NLU Multiformato",
            "Comparar Documentos — Auditoría visual y textual de diferencias",
            "Configuración y Preferencias — Rutas, márgenes y privacidad",
            "Cargar documento desde el equipo...",
        ]
        model = QStringListModel(self._search_items, self)
        completer = QCompleter(model, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.popup().setStyleSheet("""
            QListView {
                background-color: #18181B;
                border: 1px solid #22C55E;
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 9pt;
                padding: 4px;
            }
            QListView::item {
                padding: 6px 10px;
                border-radius: 4px;
            }
            QListView::item:selected {
                background-color: #143D2A;
                color: #22C55E;
            }
        """)
        completer.activated.connect(self._execute_search_query)
        self.search_input.setCompleter(completer)
        self.search_input.returnPressed.connect(lambda: self._execute_search_query(self.search_input.text()))

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del encabezado según el modo 'dark' o 'light'."""
        if mode == "light":
            self.setStyleSheet("""
                QWidget#antigravity_header {
                    background-color: #F8FAFC;
                    border-top-left-radius: 13px;
                    border-top-right-radius: 13px;
                    border-bottom: 1px solid #E2E8F0;
                }
            """)
            self.top_row_widget.setStyleSheet("""
                QWidget {
                    background-color: #F8FAFC;
                    border-top-left-radius: 13px;
                    border-top-right-radius: 13px;
                    border-bottom: 1px solid #E2E8F0;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                }
            """)
            if hasattr(self, "lbl_app_title"):
                self.lbl_app_title.setStyleSheet("border: none; border-bottom: none; outline: none; margin: 0px; padding: 0px 8px; background: transparent;")
                self.lbl_app_title.setText("<span style='font-weight:700; font-size:13px; color:#111827;'>Supra</span><span style='font-weight:700; font-size:13px; color:#15803D;'>PDF Studio</span>")
            elif hasattr(self, "lbl_supra"):
                self.lbl_supra.setStyleSheet(
                    "color: #0F172A; font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; "
                    "font-size: 10.5pt; font-weight: 800; background: transparent; border: none;"
                )
            self.bottom_row_widget.setStyleSheet("""
                QWidget {
                    background-color: #FFFFFF;
                    border-bottom: 1px solid #E2E8F0;
                }
            """)
            self.search_input.setStyleSheet("""
                QLineEdit {
                    background-color: #F1F5F9;
                    border: 1px solid #CBD5E1;
                    border-radius: 7px;
                    color: #0F172A;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    padding: 4px 12px;
                }
                QLineEdit:hover {
                    border-color: #94A3B8;
                }
                QLineEdit:focus {
                    border: 1.5px solid #22C55E;
                    background-color: #FFFFFF;
                }
            """)
            nav_light = """
                QToolButton, QPushButton {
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
                QToolButton:hover, QPushButton:hover {
                    background-color: #E2E8F0;
                    border-color: #22C55E;
                }
                QToolButton:disabled, QPushButton:disabled {
                    background-color: #F8FAFC;
                    border-color: #E2E8F0;
                }
            """
            self.btn_floating_icon.setStyleSheet(getattr(self, "floating_logo_style_light", nav_light))
            self.btn_toggle_sidebar.setStyleSheet(nav_light)
            self.btn_nav_back.setStyleSheet(nav_light)
            self.btn_nav_forward.setStyleSheet(nav_light)
            self.btn_nav_back.setIcon(qta.icon("fa5s.arrow-left", color="#334155"))
            self.btn_nav_forward.setIcon(qta.icon("fa5s.arrow-right", color="#334155"))

            menu_light = """
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 5px;
                    color: #475569;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 9pt;
                    font-weight: 500;
                    padding: 4px 10px;
                    min-height: 24px;
                }
                QPushButton:hover {
                    background-color: #E2E8F0;
                    color: #0F172A;
                }
                QPushButton::menu-indicator {
                    image: none;
                    width: 0px;
                }
            """
            for mb in (self.btn_archivo, self.btn_ver, self.btn_tools, self.btn_ayuda):
                mb.setStyleSheet(menu_light)

            ctrl_light = """
                QToolButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 4px;
                    padding: 4px;
                }
                QToolButton:hover {
                    background-color: #E2E8F0;
                }
            """
            self.btn_min.setStyleSheet(ctrl_light)
            self.btn_max.setStyleSheet(ctrl_light)
            self.btn_min.setIcon(qta.icon("fa5s.window-minimize", color="#334155"))
            self.btn_max.setIcon(qta.icon("fa5s.expand", color="#334155"))
            self.btn_close.setIcon(qta.icon("fa5s.times", color="#334155"))

            if hasattr(self, "btn_logo_home") and isinstance(self.btn_logo_home, QPushButton):
                self.btn_logo_home.setStyleSheet("""
                    QPushButton {
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        padding: 2px 6px;
                        min-height: 0px;
                        min-width: 0px;
                    }
                    QPushButton:hover {
                        background-color: #F1F5F9;
                        border-color: #22C55E;
                    }
                """)

            action_btn_light = """
                QPushButton.tab-action-btn, QPushButton[class~="tab-action-btn"] {
                    border-top: 1px solid #22C55E;
                    border-left: 1px solid #22C55E;
                    border-right: 1px solid #22C55E;
                    border-bottom: none;
                    border-top-left-radius: 6px;
                    border-top-right-radius: 6px;
                    border-bottom-left-radius: 0px;
                    border-bottom-right-radius: 0px;
                    background-color: #DCFCE7;
                    padding: 6px 12px;
                    min-width: 24px;
                    margin: 0px;
                    margin-bottom: 0px;
                }
                QPushButton.tab-action-btn:hover, QPushButton[class~="tab-action-btn"]:hover {
                    background-color: #BBF7D0;
                }
            """
            for btn in (getattr(self, "btn_website", None),
                        getattr(self, "btn_github", None),
                        getattr(self, "btn_feedback", None),
                        getattr(self, "btn_open_outputs", None),
                        getattr(self, "btn_settings", None)):
                if btn:
                    btn.setStyleSheet(action_btn_light)

            if hasattr(self, "search_input") and self.search_input.completer():
                self.search_input.completer().popup().setStyleSheet("""
                    QListView {
                        background-color: #FFFFFF;
                        border: 1px solid #CBD5E1;
                        border-radius: 6px;
                        color: #111827;
                        font-size: 9pt;
                        padding: 4px;
                    }
                    QListView::item {
                        padding: 6px 10px;
                        border-radius: 4px;
                    }
                    QListView::item:selected {
                        background-color: #DCFCE7;
                        color: #15803D;
                    }
                """)
        else:
            self.setStyleSheet("""
                QWidget#antigravity_header {
                    background-color: #121215;
                    border-top-left-radius: 13px;
                    border-top-right-radius: 13px;
                    border-bottom: 1px solid #27272A;
                }
            """)
            self.top_row_widget.setStyleSheet("""
                QWidget {
                    background-color: #121215;
                    border-top-left-radius: 13px;
                    border-top-right-radius: 13px;
                    border-bottom: 1px solid #27272A;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                }
            """)
            if hasattr(self, "lbl_app_title"):
                self.lbl_app_title.setStyleSheet("border: none; border-bottom: none; outline: none; margin: 0px; padding: 0px 8px; background: transparent;")
                self.lbl_app_title.setText("<span style='font-weight:700; font-size:13px; color:#F4F4F5;'>Supra</span><span style='font-weight:700; font-size:13px; color:#22C55E;'>PDF Studio</span>")
            elif hasattr(self, "lbl_supra"):
                self.lbl_supra.setStyleSheet(
                    "color: #FFFFFF; font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; "
                    "font-size: 10.5pt; font-weight: 800; background: transparent; border: none;"
                )
            self.bottom_row_widget.setStyleSheet("""
                QWidget {
                    background-color: #18181B;
                    border-bottom: 1px solid #27272A;
                }
            """)
            self.search_input.setStyleSheet("""
                QLineEdit {
                    background-color: #121215;
                    border: 1px solid #27272A;
                    border-radius: 7px;
                    color: #FFFFFF;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    padding: 4px 12px;
                }
                QLineEdit:hover {
                    border-color: #3F3F46;
                }
                QLineEdit:focus {
                    border: 1.5px solid #22C55E;
                    background-color: #161619;
                }
            """)
            nav_dark = """
                QToolButton, QPushButton {
                    background-color: #202023;
                    border: 1px solid #27272A;
                    border-radius: 6px;
                    padding: 0px;
                    margin: 0px;
                    min-width: 32px;
                    max-width: 32px;
                    min-height: 32px;
                    max-height: 32px;
                }
                QToolButton:hover, QPushButton:hover {
                    background-color: #27272A;
                    border-color: #22C55E;
                }
                QToolButton:disabled, QPushButton:disabled {
                    background-color: #141416;
                    border-color: #27272A;
                }
            """
            self.btn_floating_icon.setStyleSheet(getattr(self, "floating_logo_style_dark", nav_dark))
            self.btn_toggle_sidebar.setStyleSheet(nav_dark)
            self.btn_nav_back.setStyleSheet(nav_dark)
            self.btn_nav_forward.setStyleSheet(nav_dark)
            self.btn_nav_back.setIcon(qta.icon("fa5s.arrow-left", color="#94A3B8"))
            self.btn_nav_forward.setIcon(qta.icon("fa5s.arrow-right", color="#94A3B8"))

            menu_dark = """
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 5px;
                    color: #94A3B8;
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 9pt;
                    font-weight: 500;
                    padding: 4px 10px;
                    min-height: 24px;
                }
                QPushButton:hover {
                    background-color: #27272A;
                    color: #FFFFFF;
                }
                QPushButton::menu-indicator {
                    image: none;
                    width: 0px;
                }
            """
            for mb in (self.btn_archivo, self.btn_ver, self.btn_tools, self.btn_ayuda):
                mb.setStyleSheet(menu_dark)

            ctrl_dark = """
                QToolButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 4px;
                    padding: 4px;
                }
                QToolButton:hover {
                    background-color: #27272A;
                }
            """
            self.btn_min.setStyleSheet(ctrl_dark)
            self.btn_max.setStyleSheet(ctrl_dark)
            self.btn_min.setIcon(qta.icon("fa5s.window-minimize", color="#94A3B8"))
            self.btn_max.setIcon(qta.icon("fa5s.expand", color="#94A3B8"))
            self.btn_close.setIcon(qta.icon("fa5s.times", color="#94A3B8"))

            if hasattr(self, "btn_logo_home") and isinstance(self.btn_logo_home, QPushButton):
                self.btn_logo_home.setStyleSheet("""
                    QPushButton {
                        background-color: #141416;
                        border: 1px solid #222226;
                        border-radius: 6px;
                        padding: 2px 6px;
                        min-height: 0px;
                        min-width: 0px;
                    }
                    QPushButton:hover {
                        background-color: #1A1A1E;
                        border-color: #27272A;
                    }
                """)

            action_btn_dark = """
                QPushButton.tab-action-btn, QPushButton[class~="tab-action-btn"] {
                    border-top: 1px solid #22C55E;
                    border-left: 1px solid #22C55E;
                    border-right: 1px solid #22C55E;
                    border-bottom: none;
                    border-top-left-radius: 6px;
                    border-top-right-radius: 6px;
                    border-bottom-left-radius: 0px;
                    border-bottom-right-radius: 0px;
                    background-color: #064E3B;
                    padding: 6px 12px;
                    min-width: 24px;
                    margin: 0px;
                    margin-bottom: 0px;
                }
                QPushButton.tab-action-btn:hover, QPushButton[class~="tab-action-btn"]:hover {
                    background-color: #047857;
                }
            """
            for btn in (getattr(self, "btn_website", None),
                        getattr(self, "btn_github", None),
                        getattr(self, "btn_feedback", None),
                        getattr(self, "btn_open_outputs", None),
                        getattr(self, "btn_settings", None)):
                if btn:
                    btn.setStyleSheet(action_btn_dark)

            if hasattr(self, "search_input") and self.search_input.completer():
                self.search_input.completer().popup().setStyleSheet("""
                    QListView {
                        background-color: #18181B;
                        border: 1px solid #22C55E;
                        border-radius: 6px;
                        color: #FFFFFF;
                        font-size: 9pt;
                        padding: 4px;
                    }
                    QListView::item {
                        padding: 6px 10px;
                        border-radius: 4px;
                    }
                    QListView::item:selected {
                        background-color: #143D2A;
                        color: #22C55E;
                    }
                """)

        for menu_obj in (
            getattr(self, "menu_archivo", None),
            getattr(self, "menu_ver", None),
            getattr(self, "menu_tools", None),
            getattr(self, "menu_ayuda", None),
        ):
            if menu_obj is not None:
                configure_floating_menu(menu_obj)

    def _execute_search_query(self, text: str):
        q = text.strip().lower()
        if not q:
            return
        self.search_input.clear()

        if "inicio" in q or "home" in q or "dashboard" in q:
            self.win.navigate_to_tool("home")
        elif "ia" in q or "asistente" in q or "nlu" in q or "agente" in q:
            self.win.navigate_to_tool("ai_assistant")
        elif "visor" in q or "leer" in q or "visualiz" in q or "abrir" in q:
            self.win.navigate_to_tool("viewer")
        elif "unir" in q or "combinar" in q or "merge" in q:
            self.win.navigate_to_tool("merge")
        elif "dividir" in q or "extraer" in q or "split" in q:
            self.win.navigate_to_tool("split")
        elif "comprimir" in q or "peso" in q or "compress" in q:
            self.win.navigate_to_tool("compress")
        elif "seguridad" in q or "cifrar" in q or "clave" in q or "desbloquear" in q:
            self.win.navigate_to_tool("security")
        elif "reparar" in q or "repair" in q or "corrupt" in q or "reconstru" in q:
            self.win.navigate_to_tool("repair")
        elif "organizar" in q or "rotar" in q or "eliminar" in q:
            self.win.navigate_to_tool("organize")
        elif "powerpoint" in q or "pptx" in q:
            self.win.navigate_to_tool("convert")
            conv_panel = self.win.lazy_factory.get_or_create("convert")
            conv_panel._switch_flow(1)
            conv_panel.view_from_pdf.select_format("pptx")
        elif "word" in q or "docx" in q:
            self.win.navigate_to_tool("convert")
            conv_panel = self.win.lazy_factory.get_or_create("convert")
            conv_panel._switch_flow(1)
            conv_panel.view_from_pdf.select_format("docx")
        elif "excel" in q or "xlsx" in q:
            self.win.navigate_to_tool("convert")
            conv_panel = self.win.lazy_factory.get_or_create("convert")
            conv_panel._switch_flow(1)
            conv_panel.view_from_pdf.select_format("xlsx")
        elif "conver" in q or "exportar" in q:
            self.win.navigate_to_tool("convert")
        elif "editor" in q or "anotar" in q or "firmar" in q:
            self.win.navigate_to_tool("editor")
        elif "extraer" in q or "foto" in q or "imagen" in q:
            self.win.navigate_to_tool("image_extractor")
        elif "historial" in q or "auditor" in q:
            self.win.navigate_to_tool("history")
        elif "metadato" in q or "forense" in q or "xmp" in q or "sanitiz" in q:
            self.win.navigate_to_tool("metadata")
        elif "compar" in q or "diferencia" in q or "diff" in q:
            self.win.navigate_to_tool("compare")
        elif "ocr" in q or "reconoc" in q or "escan" in q:
            self.win.navigate_to_tool("ocr")
        elif "config" in q or "preferencia" in q or "ajuste" in q or "margen" in q:
            self.win.navigate_to_tool("settings")
        elif "cargar" in q or "abrir" in q or "documento" in q:
            self.win._quick_open_document()

    def update_nav_buttons(self, can_back: bool, can_forward: bool):
        self.btn_nav_back.setEnabled(can_back)
        self.btn_nav_forward.setEnabled(can_forward)
        self.btn_nav_back.setIcon(
            qta.icon("fa5s.arrow-left", color="#22C55E" if can_back else "#475569")
        )
        self.btn_nav_forward.setIcon(
            qta.icon("fa5s.arrow-right", color="#22C55E" if can_forward else "#475569")
        )

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del encabezado dual al cambiar el idioma."""
        self.btn_archivo.setText(tr("header.menu_file", "Archivo"))
        self.act_open.setText(tr("header.action_load_doc", "Cargar documento en módulo activo..."))
        self.act_out_dir.setText(tr("header.action_open_outputs", "Abrir carpeta de salidas"))
        self.act_exit.setText(tr("header.action_exit", f"Salir de {APP_NAME}", name=APP_NAME))

        self.btn_ver.setText(tr("header.menu_view", "Ver"))
        self.act_toggle_sb.setText(tr("header.action_toggle_sidebar", "Mostrar / Ocultar Barra Lateral"))
        self.act_max.setText(tr("header.action_toggle_maximize", "Alternar Maximizar / Restaurar"))
        self.act_hist.setText(tr("header.action_view_history", "Ver Historial de Operaciones"))

        self.btn_tools.setText(tr("header.menu_tools", "Herramientas"))
        for act, key, def_name in self.tool_actions:
            act.setText(tr(key, def_name))
        self.update_beta_visibility()

        self.btn_ayuda.setText(tr("header.menu_help", "Ayuda"))
        if hasattr(self, "act_website"):
            self.act_website.setText(tr("header.btn_website", "Sitio Web Oficial"))
        if hasattr(self, "act_feedback"):
            self.act_feedback.setText(tr("header.btn_feedback", "Feedback & Sugerencias"))
        self.act_repo.setText(tr("header.action_github_repo", "Repositorio Oficial en GitHub"))
        self.act_about.setText(tr("header.action_about", f"Acerca de {APP_NAME} v{APP_VERSION}", name=APP_NAME, version=APP_VERSION))

        self.btn_min.setToolTip(tr("header.tooltip_minimize", "Minimizar"))
        self.btn_max.setToolTip(tr("header.tooltip_maximize", "Maximizar / Restaurar"))
        self.btn_close.setToolTip(tr("header.tooltip_close", "Cerrar"))

        self.btn_toggle_sidebar.setToolTip(tr("header.tooltip_toggle_sidebar", "Ocultar / Mostrar Barra Lateral (Ctrl+B)"))
        self.btn_nav_back.setToolTip(tr("header.tooltip_back", "Navegar atrás (Alt+Izquierda)"))
        self.btn_nav_forward.setToolTip(tr("header.tooltip_forward", "Navegar adelante (Alt+Derecha)"))

        self.search_input.setPlaceholderText(tr("header.search_placeholder", "Buscar herramienta o documento... (Ctrl+K)"))
        if hasattr(self, "btn_website"):
            self.btn_website.setText("")
            self.btn_website.setToolTip(f"Sitio Web Oficial ({OFFICIAL_WEBSITE_URL})")
        if hasattr(self, "btn_github"):
            self.btn_github.setText("")
            self.btn_github.setToolTip(tr("header.btn_github_tooltip", "Código Fuente del Proyecto en GitHub"))
        if hasattr(self, "btn_feedback"):
            self.btn_feedback.setText("")
            self.btn_feedback.setToolTip(tr("header.btn_feedback_tooltip", "Enviar Comentarios o Sugerencias"))
        if hasattr(self, "btn_open_outputs"):
            self.btn_open_outputs.setText("")
            self.btn_open_outputs.setToolTip(tr("header.btn_open_outputs_tooltip", "Abrir Carpeta de Salidas"))
        if hasattr(self, "btn_settings"):
            self.btn_settings.setText("")
            self.btn_settings.setToolTip(tr("header.btn_settings_tooltip", "Ajustes y Preferencias del Sistema"))

    def update_beta_visibility(self):
        """Muestra u oculta herramientas experimentales en los menús según enable_beta_features."""
        from core.settings_manager import settings_manager
        enabled = bool(settings_manager.get("enable_beta_features", False))
        if hasattr(self, "action_ocr") and self.action_ocr is not None:
            self.action_ocr.setVisible(enabled)

    # ── Eventos de ratón para arrastre fluido de la ventana frameless ──
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            # Intentar movimiento nativo de ventana del sistema operativo (Windows 11 Snap soporte)
            wh = self.win.windowHandle()
            if wh is not None and hasattr(wh, "startSystemMove"):
                wh.startSystemMove()
                event.accept()
                return
            self._drag_pos = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            if self.win.isMaximized():
                self.win.showNormal()
            self.win.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_pos = None
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.win.toggle_maximize()
            event.accept()


class MainWindow(QMainWindow):
    """Ventana principal de SupraPDF Studio con encabezado dual Frameless estilo Antigravity."""

    TOOL_INDEX_MAP = {
        "home": 0,
        "inicio": 0,
        "ai_assistant": 1,
        "ai": 1,
        "chat": 1,
        "viewer": 2,
        "visor": 2,
        "reader": 2,
        "merge": 3,
        "split": 4,
        "compress": 5,
        "security": 6,
        "repair": 7,
        "reparar": 7,
        "reparacion": 7,
        "reconstruir": 7,
        "organize": 8,
        "convert": 9,
        "editor": 10,
        "image_extractor": 11,
        "extraer_imagenes": 11,
        "extractor": 11,
        "history": 12,
        "metadata": 13,
        "metadatos": 13,
        "compare": 14,
        "comparar": 14,
        "comparator": 14,
        "ocr": 15,
        "reconocimiento_ocr": 15,
        "settings": 16,
        "config": 16,
    }

    def __init__(self, initial_file: Optional[str] = None):
        super().__init__()
        self._initial_file = os.path.abspath(initial_file) if initial_file else None
        # Registro explícito del AppUserModelID en el proceso nativo de Windows
        if sys.platform == "win32":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
            except Exception:
                pass

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} {RELEASE_CODENAME} — 100% Offline")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
        )
        # PASO 1: Esquinas redondeadas Fluent mediante fondo translúcido
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Geometría adaptativa inteligente para portátiles y pantallas High-DPI
        self._init_adaptive_geometry()

        # Configurar icono de ventana oficial
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # Historial de navegación para flechas Atrás / Adelante
        self._nav_history: list[int] = [0]
        self._nav_pos: int = 0
        self._navigating_history: bool = False

        self._setup_ui()
        self._center_on_screen()
        self._setup_shortcuts()
        self._apply_win32_native_styles()

        # Conectar señal de continuidad entre herramientas
        pipeline_manager.file_transferred.connect(self._handle_pipeline_transfer)
        theme_manager.theme_changed.connect(self._on_theme_changed)
        self._on_theme_changed(get_resolved_theme())

        # Registrar JumpList nativo con tareas rápidas en Windows
        if sys.platform == "win32":
            try:
                from core.jumplist import init_jumplist
                init_jumplist(APP_USER_MODEL_ID)
            except Exception:
                pass

        # Procesar argumentos de línea de comandos para abrir herramientas específicas (--panel=<nombre>)
        self._handle_cli_args()

    def open_pdf_in_viewer(self, pdf_path: str):
        """Abre un archivo PDF directamente en el Visor PDF Nativo C++."""
        if not pdf_path or not os.path.exists(pdf_path):
            return
        abs_path = os.path.abspath(pdf_path)
        self.navigate_to_tool("viewer")
        viewer_idx = self.TOOL_INDEX_MAP.get("viewer", 2)
        panel = self.lazy_factory.get_or_create(viewer_idx)
        if hasattr(panel, "load_pdf"):
            panel.load_pdf(abs_path)
        elif hasattr(panel, "_load_file"):
            panel._load_file(abs_path)

    def _handle_cli_args(self):
        """Procesa argumentos de línea de comandos (ej: ruta a un PDF o --panel=<nombre>)."""
        from PySide6.QtWidgets import QApplication
        raw_args = QApplication.arguments() if QApplication.instance() else sys.argv
        all_args = list(raw_args) + [a for a in sys.argv if a not in raw_args]

        # 1. Prioridad: Archivo inicial PDF pasado por CLI / «Abrir con...»
        target_pdf = None
        if self._initial_file and os.path.exists(self._initial_file) and self._initial_file.lower().endswith(".pdf"):
            target_pdf = self._initial_file
        else:
            for arg in all_args[1:]:
                if not arg.startswith("-") and arg.lower().endswith(".pdf") and os.path.exists(arg):
                    target_pdf = os.path.abspath(arg)
                    self._initial_file = target_pdf
                    break

        if target_pdf:
            self.open_pdf_in_viewer(target_pdf)
            return

        # 2. Argumentos de panel: --panel=<nombre>
        panel_arg = None
        for i, arg in enumerate(all_args[1:], 1):
            if arg.startswith("--panel="):
                panel_arg = arg.split("=", 1)[1].strip().lower()
                break
            elif arg == "--panel" and i < len(all_args) - 1:
                panel_arg = all_args[i + 1].strip().lower()
                break

        if panel_arg and panel_arg in self.TOOL_INDEX_MAP:
            target_idx = self.TOOL_INDEX_MAP[panel_arg]
            self.navigate_to_tool(target_idx)

    def _apply_win32_native_styles(self):
        """Aplica estilos nativos Win32 (WS_THICKFRAME | WS_CAPTION...) para habilitar Aero Snap y DWM."""
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            hwnd = int(self.winId())
            style = user32.GetWindowLongW(hwnd, GWL_STYLE)
            new_style = style | WS_THICKFRAME | WS_CAPTION | WS_MAXIMIZEBOX | WS_MINIMIZEBOX | WS_SYSMENU
            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)
            user32.SetWindowPos(
                hwnd, 0, 0, 0, 0, 0,
                SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE
            )

            try:
                dwmapi = ctypes.windll.dwmapi
                class MARGINS(ctypes.Structure):
                    _fields_ = [
                        ("cxLeftWidth", ctypes.c_int),
                        ("cxRightWidth", ctypes.c_int),
                        ("cyTopHeight", ctypes.c_int),
                        ("cyBottomHeight", ctypes.c_int),
                    ]
                m = MARGINS(1, 1, 1, 1)
                dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(m))
            except Exception:
                pass
        except Exception:
            pass

    def _init_adaptive_geometry(self):
        """
        Calcula dimensiones responsivas y seguras basadas en el espacio util de la pantalla (availableGeometry).
        Previene desbordamientos verticales en portatiles (1366x768, 1080p a 125%/150% DPI)
        donde la altura disponible suele ser inferior a 720px.
        """
        from PySide6.QtWidgets import QApplication
        primary_screen = QApplication.primaryScreen()

        min_w = 860
        min_h = 540
        self.setMinimumSize(min_w, min_h)

        if primary_screen:
            avail = primary_screen.availableGeometry()
            avail_w = avail.width()
            avail_h = avail.height()

            if avail_h <= 740:
                # Pantallas compactas (ej: 1366x768, 1080p @ 150%)
                target_h = max(min_h, avail_h - 60)
                target_w = max(min_w, min(int(avail_w * 0.88), 1140))
            elif avail_h <= 900:
                # Pantallas intermedias (ej: 1080p @ 125%)
                target_h = min(740, int(avail_h * 0.86))
                target_w = min(1200, int(avail_w * 0.88))
            else:
                # Pantallas amplias (1080p @ 100%, 1440p, 4K)
                target_w = 1240
                target_h = 780

            # Garantizar que no sobrepase nunca el espacio disponible menos margen
            if target_w > avail_w - 20:
                target_w = max(min_w, avail_w - 20)
            if target_h > avail_h - 30:
                target_h = max(min_h, avail_h - 30)

            self.resize(target_w, target_h)
        else:
            self.resize(1140, 680)

    def _center_on_screen(self):
        """Centra la ventana en la pantalla principal garantizando que la barra de titulo nunca quede fuera del monitor."""
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            w = min(self.width(), geo.width())
            h = min(self.height(), geo.height())
            x = geo.x() + max(0, (geo.width() - w) // 2)
            y = geo.y() + max(0, (geo.height() - h) // 2)
            self.setGeometry(x, y, w, h)

    def _setup_ui(self):
        # Contenedor exterior transparente con margen de respiro para sombra y esquinas redondeadas
        outer_shell = QWidget()
        outer_shell.setObjectName("outer_shell")
        outer_shell.setStyleSheet("QWidget#outer_shell { background: transparent; border: none; }")
        self.setCentralWidget(outer_shell)

        self.outer_layout = QVBoxLayout(outer_shell)
        self.outer_layout.setContentsMargins(6, 6, 6, 6)
        self.outer_layout.setSpacing(0)

        # Contenedor raíz redondeado (#central_widget)
        self.central_container = QFrame()
        self.central_container.setObjectName("central_widget")
        self._apply_rounded_frame_style(maximized=False)
        self.outer_layout.addWidget(self.central_container)

        root_v = QVBoxLayout(self.central_container)
        root_v.setContentsMargins(2, 2, 2, 4)
        root_v.setSpacing(0)

        # === Barra de Título Dual Frameless (Estilo Antigravity) ===
        self.header = AntigravityDualHeader(self)
        self.lbl_app_title = self.header.lbl_app_title
        self.lbl_supra = self.header.lbl_supra
        self.lbl_pdfstudio = self.header.lbl_pdfstudio
        self.btn_logo_home = self.header.btn_logo_home
        self.brand_container = self.header.brand_container
        self.header.update_theme(get_resolved_theme())
        root_v.addWidget(self.header)

        # === Cuerpo central: Sidebar + Stack de Paneles ===
        body_widget = QWidget()
        body_widget.setObjectName("main_body_widget")
        body_widget.setStyleSheet("QWidget#main_body_widget { background: transparent; border: none; }")
        main_layout = QHBoxLayout(body_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.tool_changed.connect(self._on_sidebar_tool_changed)
        main_layout.addWidget(self.sidebar)

        # Referencias directas a botones inferiores (UX05)
        self.btn_website = self.header.btn_website
        self.btn_github = self.header.btn_github
        self.btn_feedback = self.header.btn_feedback
        self.btn_open_outputs = self.header.btn_open_outputs
        self.btn_settings = self.header.btn_settings

        self.stack = QStackedWidget()
        self.stack.setObjectName("main_stack")
        self.stack.setStyleSheet("QStackedWidget#main_stack { background-color: #18181B; border: none; }")

        self.lazy_factory = LazyPanelFactory(stack_widget=self.stack, main_window=self)
        self._register_lazy_panels()
        self.lazy_factory.setup_stack_placeholders(self.stack)

        # Instanciar únicamente HomePanel al inicio (DEC-013)
        self.home_panel = self.lazy_factory.get_or_create(0)
        self.panels = LazyPanelList(self.lazy_factory)
        i18n.language_changed.connect(self.retranslate_ui)

        main_layout.addWidget(self.stack, 1)
        root_v.addWidget(body_widget, 1)

        # Grip de redimensionado inferior derecho para ventana frameless
        grip_bar = QHBoxLayout()
        grip_bar.setContentsMargins(6, 0, 6, 2)
        grip_bar.addStretch()
        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(14, 14)
        self.size_grip.setStyleSheet("background: transparent;")
        grip_bar.addWidget(self.size_grip)
        root_v.addLayout(grip_bar)

        self._switch_panel(0, record_history=False)

    def _register_lazy_panels(self):
        """Registra las factorías perezosas para todos los paneles de SupraPDF Studio (DEC-013)."""
        self.lazy_factory.register_panel(
            "home",
            lambda: HomePanel(on_navigate=self.navigate_to_tool),
            index=0,
            aliases=["inicio"]
        )

        self.lazy_factory.register_panel("ai_assistant", AIChatPanel, index=1, aliases=["ai", "chat"])

        def _create_viewer():
            v = ViewerPanel()
            v.action_requested.connect(self._on_viewer_action_requested)
            return v

        self.lazy_factory.register_panel("viewer", _create_viewer, index=2, aliases=["visor", "reader"])
        self.lazy_factory.register_panel("merge", MergePanel, index=3)
        self.lazy_factory.register_panel("split", SplitPanel, index=4)
        self.lazy_factory.register_panel("compress", CompressPanel, index=5)
        self.lazy_factory.register_panel("security", SecurityPanel, index=6)
        self.lazy_factory.register_panel("repair", RepairPanel, index=7, aliases=["reparar", "reparacion", "reconstruir"])
        self.lazy_factory.register_panel("organize", OrganizePanel, index=8)
        self.lazy_factory.register_panel("convert", ConvertPanel, index=9)
        self.lazy_factory.register_panel("editor", EditorPanel, index=10)
        self.lazy_factory.register_panel(
            "image_extractor",
            ImageExtractorPanel,
            index=11,
            aliases=["extraer_imagenes", "extractor"]
        )
        self.lazy_factory.register_panel("history", HistoryPanel, index=12)
        self.lazy_factory.register_panel("metadata", MetadataPanel, index=13, aliases=["metadatos"])

        def _create_compare():
            p = ComparePanel()
            p.action_requested.connect(self._on_viewer_action_requested)
            return p

        self.lazy_factory.register_panel("compare", _create_compare, index=14, aliases=["comparar", "comparator"])

        def _create_ocr():
            p = OCRPanel()
            p.action_requested.connect(self._on_viewer_action_requested)
            return p

        self.lazy_factory.register_panel("ocr", _create_ocr, index=15, aliases=["reconocimiento_ocr"])

        def _create_settings():
            p = SettingsPanel()
            p.settings_saved.connect(self._on_settings_saved)
            return p

        self.lazy_factory.register_panel("settings", _create_settings, index=16, aliases=["config"])

    @property
    def settings_panel(self) -> SettingsPanel:
        """Acceso perezoso a SettingsPanel instanciándolo bajo demanda."""
        return self.lazy_factory.get_or_create("settings")

    def _apply_rounded_frame_style(self, maximized: bool = False):
        """Aplica el estilo Fluent de esquinas redondeadas (14px) o cuadrado al maximizar compensando el offset nativo."""
        mode = get_resolved_theme()
        bg_col = "#121215" if mode == "dark" else "#F1F5F9"
        border_col = "#27272A" if mode == "dark" else "#E2E8F0"
        if maximized:
            self.outer_layout.setContentsMargins(8, 8, 8, 8)
            self.central_container.setStyleSheet(f"""
                QFrame#central_widget {{
                    background-color: {bg_col};
                    border-radius: 0px;
                    border: none;
                }}
            """)
        else:
            self.outer_layout.setContentsMargins(6, 6, 6, 6)
            self.central_container.setStyleSheet(f"""
                QFrame#central_widget {{
                    background-color: {bg_col};
                    border-radius: 14px;
                    border: 1px solid {border_col};
                }}
            """)

    def _on_theme_changed(self, mode: str):
        """Actualiza el tema de la ventana principal y sus componentes dependientes."""
        self._apply_rounded_frame_style(self.isMaximized())
        if hasattr(self, "header") and hasattr(self.header, "update_theme"):
            self.header.update_theme(mode)
        if hasattr(self, "sidebar") and hasattr(self.sidebar, "update_theme"):
            self.sidebar.update_theme(mode)
        if hasattr(self, "stack"):
            bg_col = "#18181B" if mode == "dark" else "#F8FAFC"
            self.stack.setStyleSheet(f"QStackedWidget#main_stack {{ background-color: {bg_col}; border: none; }}")
        if hasattr(self, "panels"):
            for p in self.panels:
                if hasattr(p, "update_theme"):
                    p.update_theme(mode)

    update_theme = _on_theme_changed

    def _on_settings_saved(self, new_settings: dict):
        """Propaga los cambios de preferencias a los paneles activos cuando el usuario guarda en Configuración."""
        if self.lazy_factory.is_instantiated(5):
            comp_panel = self.panels[5]
            if hasattr(comp_panel, "apply_user_settings"):
                comp_panel.apply_user_settings()
        if hasattr(self, "home_panel") and hasattr(self.home_panel, "_update_greeting"):
            self.home_panel._update_greeting()
        if hasattr(self, "sidebar") and hasattr(self.sidebar, "update_beta_visibility"):
            self.sidebar.update_beta_visibility()
        if hasattr(self, "header") and hasattr(self.header, "update_beta_visibility"):
            self.header.update_beta_visibility()
        if self.lazy_factory.is_instantiated(2):
            viewer = self.panels[2]
            if hasattr(viewer, "update_beta_visibility"):
                viewer.update_beta_visibility()
        self.retranslate_ui()

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos de toda la interfaz en tiempo real al cambiar el idioma."""
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} {RELEASE_CODENAME}")
        if hasattr(self, "header") and hasattr(self.header, "retranslate_ui"):
            self.header.retranslate_ui()
        if hasattr(self, "sidebar") and hasattr(self.sidebar, "retranslate_ui"):
            self.sidebar.retranslate_ui()
        if self.lazy_factory.is_instantiated("settings"):
            sp = self.lazy_factory.get_or_create("settings")
            if hasattr(sp, "retranslate_ui"):
                sp.retranslate_ui()
        if hasattr(self, "panels"):
            for p in self.panels:
                if hasattr(p, "retranslate_ui"):
                    p.retranslate_ui()

    def _setup_shortcuts(self):
        """Atajos de teclado globales (Ctrl+K, Ctrl+B, Alt+Left, Alt+Right)."""
        sc_search = QShortcut(QKeySequence("Ctrl+K"), self)
        sc_search.activated.connect(self._focus_search)

        sc_sidebar = QShortcut(QKeySequence("Ctrl+B"), self)
        sc_sidebar.activated.connect(self.toggle_sidebar)

        sc_back = QShortcut(QKeySequence("Alt+Left"), self)
        sc_back.activated.connect(self.navigate_back)

        sc_fwd = QShortcut(QKeySequence("Alt+Right"), self)
        sc_fwd.activated.connect(self.navigate_forward)

    def _focus_search(self):
        self.header.search_input.setFocus()
        self.header.search_input.selectAll()

    def toggle_sidebar(self):
        vis = not self.sidebar.isVisible()
        self.sidebar.setVisible(vis)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self._apply_rounded_frame_style(maximized=False)
            self.header.btn_max.setIcon(qta.icon("fa5s.expand", color="#94A3B8"))
        else:
            self._apply_rounded_frame_style(maximized=True)
            self.showMaximized()
            self.header.btn_max.setIcon(qta.icon("fa5s.compress", color="#22C55E"))

    def open_settings(self):
        """Abre el panel de Configuración y sincroniza el estado de la UI (UX06)."""
        self.lazy_factory.get_or_create("settings")
        sett_idx = self.TOOL_INDEX_MAP.get("settings", 16)
        self._switch_panel(sett_idx, record_history=not self._navigating_history)
        if hasattr(self, "sidebar") and hasattr(self.sidebar, "_buttons"):
            for btn in self.sidebar._buttons:
                btn.set_active(False)

    def navigate_to_tool(self, target: int | str):
        """Navega programáticamente a una herramienta aceptando índice o ID textual."""
        if isinstance(target, str):
            idx = self.TOOL_INDEX_MAP.get(target.lower())
        else:
            idx = target
        if idx is not None:
            sett_idx = self.TOOL_INDEX_MAP.get("settings", 16)
            if idx == sett_idx or target in ("settings", "config"):
                self.open_settings()
            else:
                self.sidebar._select_tool(idx, emit_signal=True)

    def navigate_to_panel(self, panel_id: str):
        """Método de navegación de alto nivel para puentes entre herramientas."""
        self.navigate_to_tool(panel_id)

    def _on_viewer_action_requested(self, target_tool: str, file_path: str):
        """Maneja solicitudes de transferencia continua desde el Visor PDF hacia Editor o Metadatos."""
        self.navigate_to_tool(target_tool)
        idx = self.TOOL_INDEX_MAP.get(target_tool.lower())
        if idx is not None and 0 <= idx < len(self.panels):
            panel = self.panels[idx]
            if hasattr(panel, "_load_file"):
                panel._load_file([file_path])
            elif hasattr(panel, "_add_files"):
                panel._add_files([file_path])

    def _on_sidebar_tool_changed(self, index: int):
        self._switch_panel(index, record_history=not self._navigating_history)

    def _record_recent_tool(self, tool_id_or_index: int | str):
        """Registra el uso de una herramienta en la lista de recientes (máximo 5, FIFO únicos)."""
        if isinstance(tool_id_or_index, int):
            index_to_canonical = {
                1: "ai_assistant",
                2: "viewer",
                3: "merge",
                4: "split",
                5: "compress",
                6: "security",
                7: "repair",
                8: "organize",
                9: "convert",
                10: "editor",
                11: "image_extractor",
                12: "history",
                13: "metadata",
                14: "compare",
                15: "ocr",
            }
            canonical = index_to_canonical.get(tool_id_or_index)
        else:
            canonical_map = {
                "ai_assistant": "ai_assistant", "ai": "ai_assistant", "chat": "ai_assistant",
                "viewer": "viewer", "visor": "viewer", "reader": "viewer",
                "merge": "merge", "unir": "merge",
                "split": "split", "dividir": "split",
                "compress": "compress", "comprimir": "compress",
                "security": "security", "seguridad": "security",
                "repair": "repair", "reparar": "repair", "reparacion": "repair", "reconstruir": "repair",
                "organize": "organize", "organizar": "organize",
                "convert": "convert", "conversiones": "convert",
                "editor": "editor", "editor_visual": "editor",
                "image_extractor": "image_extractor", "extraer_imagenes": "image_extractor", "extractor": "image_extractor",
                "history": "history", "historial": "history",
                "metadata": "metadata", "metadatos": "metadata",
                "compare": "compare", "comparar": "compare", "comparator": "compare",
                "ocr": "ocr", "reconocimiento_ocr": "ocr",
            }
            canonical = canonical_map.get(str(tool_id_or_index).lower())

        if not canonical or canonical in ("home", "inicio", "settings", "config"):
            return

        from core.settings_manager import settings_manager
        current_recent = list(settings_manager.get("general/recent_tools", [
            "ai_assistant", "viewer", "compress", "image_extractor", "repair"
        ]))
        if canonical in current_recent:
            current_recent.remove(canonical)
        current_recent.insert(0, canonical)
        current_recent = current_recent[:5]
        settings_manager.set("general/recent_tools", current_recent, save_now=True)

    def _switch_panel(self, index: int, record_history: bool = True):
        """Cambia el panel visible y actualiza el historial de navegación."""
        if 0 <= index < len(self.panels):
            panel = self.lazy_factory.get_or_create(index)
            self.stack.setCurrentIndex(index)
            if hasattr(panel, "load_history"):
                panel.load_history()
            self._record_recent_tool(index)

            if record_history:
                if self._nav_pos < len(self._nav_history) - 1:
                    self._nav_history = self._nav_history[:self._nav_pos + 1]
                if not self._nav_history or self._nav_history[-1] != index:
                    self._nav_history.append(index)
                    self._nav_pos = len(self._nav_history) - 1

            self.header.update_nav_buttons(
                can_back=self._nav_pos > 0,
                can_forward=self._nav_pos < len(self._nav_history) - 1
            )

    def navigate_back(self):
        if self._nav_pos > 0:
            self._nav_pos -= 1
            target = self._nav_history[self._nav_pos]
            self._navigating_history = True
            self.sidebar._select_tool(target, emit_signal=True)
            self._navigating_history = False

    def navigate_forward(self):
        if self._nav_pos < len(self._nav_history) - 1:
            self._nav_pos += 1
            target = self._nav_history[self._nav_pos]
            self._navigating_history = True
            self.sidebar._select_tool(target, emit_signal=True)
            self._navigating_history = False

    def _quick_open_document(self):
        """Abre un diálogo de archivos y lo envía al panel activo."""
        from utils.helpers import get_default_open_dir, remember_last_open_dir
        initial_dir = get_default_open_dir()
        fp, _ = QFileDialog.getOpenFileName(
            self,
            "Cargar documento en herramienta activa",
            initial_dir,
            "Documentos e Imágenes (*.pdf *.docx *.doc *.xlsx *.xls *.pptx *.ppt *.png *.jpg *.jpeg);;Todos los archivos (*.*)"
        )
        if not fp:
            return
        remember_last_open_dir(fp)
        idx = self.stack.currentIndex()
        panel = self.panels[idx]
        if hasattr(panel, "view_to_pdf"):
            if fp.lower().endswith(".pdf"):
                panel._switch_flow(1)
                panel.view_from_pdf._load_file([fp])
            else:
                panel._switch_flow(0)
                panel.view_to_pdf._add_files([fp])
        elif hasattr(panel, "_load_file"):
            panel._load_file([fp])
        elif hasattr(panel, "_add_files"):
            panel._add_files([fp])

    def _open_outputs_folder(self):
        """Abre la carpeta configurada en SettingsManager o la del último archivo procesado."""
        active = pipeline_manager.active_file_path
        if active and os.path.exists(active):
            target = active if os.path.isdir(active) else os.path.dirname(active)
        else:
            target = settings_manager.output_directory or get_default_output_dir()

        norm = os.path.normpath(target)
        try:
            if os.name == "nt":
                os.startfile(norm)
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(norm))
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(norm))

    def _open_feedback_dialog(self):
        """Abre el canal oficial de Feedback & Sugerencias en el navegador del sistema (UX05)."""
        QDesktopServices.openUrl(QUrl(FEEDBACK_WEB_URL))

    def _show_about_dialog(self):
        """Abre el diálogo Acerca de SupraPDF Studio con visor de licencia y términos."""
        dlg = AboutDialog(self)
        dlg.exec()

    def _open_pdf_repair_flow(self, file_path: Optional[str] = None):
        """Navega al panel oficial de reparación de PDFs y opcionalmente carga un archivo."""
        self.navigate_to_tool("repair")
        if file_path:
            p = self.lazy_factory.get_or_create("repair")
            if hasattr(p, "_load_file"):
                p._load_file(file_path)

    def _handle_pipeline_transfer(self, target_tool_id: str, file_path: str):
        """
        Transfiere el archivo resultante al panel de destino y lo carga automáticamente,
        reseteando el estado previo para permitir encadenar N operaciones seguidas.
        """
        idx = self.TOOL_INDEX_MAP.get(target_tool_id)
        if idx is not None and 0 <= idx < len(self.panels):
            self.sidebar._select_tool(idx)
            if not file_path or not os.path.exists(file_path):
                return
            panel = self.panels[idx]

            # Resetear panel de progreso previo si existe para encadenado continuo
            if hasattr(panel, "progress_panel"):
                panel.progress_panel.reset()

            if target_tool_id == "convert" and hasattr(panel, "view_from_pdf"):
                if file_path.lower().endswith(".pdf"):
                    panel._switch_flow(1)
                    panel.view_from_pdf.progress_panel.reset()
                    panel.view_from_pdf._load_file([file_path])
                else:
                    panel._switch_flow(0)
                    panel.view_to_pdf.progress_panel.reset()
                    panel.view_to_pdf._add_files([file_path])
            elif hasattr(panel, "_load_file"):
                panel._load_file([file_path])
            elif hasattr(panel, "_add_files"):
                panel._add_files([file_path])

    def changeEvent(self, event):
        """Sincroniza el radio de esquinas Fluent y el icono de maximizar ante cambios de estado del OS (Snap, Win+Up, etc.)."""
        if event.type() == QEvent.Type.WindowStateChange:
            is_max = self.isMaximized()
            self._apply_rounded_frame_style(maximized=is_max)
            if hasattr(self, "header") and hasattr(self.header, "btn_max"):
                if is_max:
                    self.header.btn_max.setIcon(qta.icon("fa5s.compress", color="#22C55E"))
                else:
                    self.header.btn_max.setIcon(qta.icon("fa5s.expand", color="#94A3B8"))
        super().changeEvent(event)

    def showEvent(self, event):
        """Al mostrarse por primera vez, asegura el centrado seguro dentro del area visible y verifica primer inicio."""
        super().showEvent(event)
        if not getattr(self, "_first_show_completed", False):
            self._first_show_completed = True
            self._center_on_screen()
            if "pytest" not in sys.modules:
                QTimer.singleShot(150, self._check_first_run_wizard)

    def _check_first_run_wizard(self):
        """Verifica si es el primer arranque de la suite y lanza FirstRunDialog (F15)."""
        if getattr(self, "_initial_file", None):
            return
        from ui.dialogs.first_run_dialog import is_first_run, FirstRunDialog
        if is_first_run():
            dlg = FirstRunDialog(parent=self)
            dlg.exec()

    def resizeEvent(self, event):
        """Asegura márgenes dinámicos a 0px al maximizar para ocupar el 100% de la pantalla sin cortes."""
        is_max = self.isMaximized()
        self._apply_rounded_frame_style(maximized=is_max)
        super().resizeEvent(event)

    def nativeEvent(self, eventType, message):
        """
        Controlador nativo de Windows para gestionar WM_NCCALCSIZE y WM_NCHITTEST:
          - Suprime el marco estándar de Windows en WM_NCCALCSIZE preservando Aero Snap y sombras.
          - Zona perimetral de redimensionamiento nativo en bordes y esquinas adaptada a High-DPI.
          - Área del encabezado como HTCAPTION para dragging fluido, doble clic y Aero Snap.
          - Preserva botones (minimizar, maximizar, cerrar), menús, buscador y acciones como HTCLIENT.
        """
        if sys.platform == "win32" and eventType in ("windows_generic_MSG", "windows_dispatcher_MSG"):
            try:
                msg = wintypes.MSG.from_address(int(message))

                # 1. Suprimir el marco estándar manteniendo Aero Snap y sombras DWM
                if msg.message == WM_NCCALCSIZE:
                    if msg.wParam:
                        return (True, 0)

                # 2. Hit-testing para redimensionamiento, arrastre y Aero Snap
                if msg.message == WM_NCHITTEST:
                    gx = _get_x_lparam(msg.lParam)
                    gy = _get_y_lparam(msg.lParam)

                    hwnd = int(self.winId())
                    rect = wintypes.RECT()
                    if not ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                        return (False, 0)

                    pw = rect.right - rect.left
                    ph = rect.bottom - rect.top
                    if pw <= 0 or ph <= 0:
                        return (False, 0)

                    px = gx - rect.left
                    py = gy - rect.top

                    # Factor de escala DPI del monitor activo (Device Pixel Ratio)
                    dpr = self.devicePixelRatioF()
                    if dpr <= 0:
                        dpr = 1.0

                    # Coordenadas lógicas locales relativas a MainWindow para consultar widgets Qt
                    lx = px / dpr
                    ly = py / dpr
                    local_pt = QPoint(int(round(lx)), int(round(ly)))

                    is_max = self.isMaximized()
                    border = 0 if is_max else int(round(7 * dpr))

                    # 1. Área del encabezado dual (HTCAPTION vs HTCLIENT para controles interactivos)
                    if hasattr(self, "header") and self.header.isVisible():
                        header_pt = self.header.mapFrom(self, local_pt)
                        if self.header.rect().contains(header_pt):
                            child = self.header.childAt(header_pt)

                            # Recorrer la jerarquía para verificar si es un control interactivo
                            curr = child
                            is_interactive = False
                            while curr and curr is not self.header:
                                if isinstance(curr, (QAbstractButton, QLineEdit, QMenu, QMenuBar, QTabBar, QComboBox)) or curr is getattr(self.header, "lbl_app_title", None):
                                    is_interactive = True
                                    break
                                curr = curr.parentWidget()

                            if is_interactive:
                                return (True, HTCLIENT)

                            # Zona de redimensionamiento superior en el espacio libre del encabezado
                            if not is_max and border > 0:
                                if py < border:
                                    if px < border:
                                        return (True, HTTOPLEFT)
                                    if px >= pw - border:
                                        return (True, HTTOPRIGHT)
                                    return (True, HTTOP)

                            # Fondo / espacio libre del encabezado -> arrastre nativo y Aero Snap
                            return (True, HTCAPTION)

                    # 2. Zona perimetral de redimensionamiento nativo en bordes y esquinas (solo en estado normal)
                    if not is_max and border > 0:
                        # 4 Esquinas
                        if px < border and py < border:
                            return (True, HTTOPLEFT)
                        if px >= pw - border and py < border:
                            return (True, HTTOPRIGHT)
                        if px < border and py >= ph - border:
                            return (True, HTBOTTOMLEFT)
                        if px >= pw - border and py >= ph - border:
                            return (True, HTBOTTOMRIGHT)
                        # 4 Bordes
                        if px < border:
                            return (True, HTLEFT)
                        if px >= pw - border:
                            return (True, HTRIGHT)
                        if py < border:
                            return (True, HTTOP)
                        if py >= ph - border:
                            return (True, HTBOTTOM)

                    return (True, HTCLIENT)
            except Exception:
                pass

        return super().nativeEvent(eventType, message)

    def closeEvent(self, event):
        """Limpieza al cerrar la ventana."""
        for panel in self.panels:
            worker = getattr(panel, '_worker', None)
            if worker and worker.isRunning():
                worker.cancel()
                worker.wait(1000)
            close_doc = getattr(panel, 'close_document', None)
            if callable(close_doc):
                try:
                    close_doc()
                except Exception:
                    pass
        event.accept()
