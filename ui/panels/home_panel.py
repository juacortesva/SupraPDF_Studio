from __future__ import annotations
"""
Panel de Inicio (Home Dashboard) para SupraPDF Studio (v1.1.0 Onyx).
Ofrece saludo dinámico por hora del día, splash quotes estilo Minecraft,
herramientas recientes (últimas 5 utilizadas) interactivas, actividad reciente con acceso de 1 clic
e indicador de seguridad y privacidad 100% local.
"""
import os
import random
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QDesktopServices, QColor
from PySide6.QtCore import QUrl
import qtawesome as qta

from ui.panels.base_panel import BasePanel
from utils.theme import COLORS, TOOL_COLORS, theme_manager, get_resolved_theme, get_theme_tokens, ThemeTokens
from core.i18n import tr, tr_list, i18n
from core.history_repository import history_repo
from core.config import APP_NAME, APP_AUTHOR, get_windows_display_name
from core.settings_manager import settings_manager


def _get_display_user_name() -> str:
    """Obtiene el nombre o apodo del usuario formateado con máxima prioridad para user_nickname y fallback al nombre de Windows."""
    try:
        nick = settings_manager.user_nickname
        if nick:
            return nick
    except Exception:
        pass
    return get_windows_display_name()


# Metadatos canónicos de las herramientas disponibles
TOOL_METADATA = {
    "ai_assistant": {
        "icon": "fa5s.robot",
        "title_key": "sidebar.ai_assistant",
        "default_title": "Asistente IA",
        "desc_key": "home.recent_tool_descs.ai_assistant",
        "default_desc": "Comandos inteligentes y consultas offline",
        "accent": TOOL_COLORS.get("ai_assistant", "#22C55E"),
        "index": 1,
    },
    "viewer": {
        "icon": "fa5s.book-open",
        "title_key": "sidebar.viewer",
        "default_title": "Visor PDF",
        "desc_key": "home.recent_tool_descs.viewer",
        "default_desc": "Lectura fluida y búsqueda de alta precisión",
        "accent": TOOL_COLORS.get("viewer", "#22C55E"),
        "index": 2,
    },
    "merge": {
        "icon": "fa5s.link",
        "title_key": "sidebar.merge",
        "default_title": "Unir PDFs",
        "desc_key": "home.recent_tool_descs.merge",
        "default_desc": "Combina múltiples PDFs en un solo archivo",
        "accent": TOOL_COLORS.get("merge", "#22C55E"),
        "index": 3,
    },
    "split": {
        "icon": "fa5s.cut",
        "title_key": "sidebar.split",
        "default_title": "Dividir PDF",
        "desc_key": "home.recent_tool_descs.split",
        "default_desc": "Separa páginas o extrae rangos específicos",
        "accent": TOOL_COLORS.get("split", "#22C55E"),
        "index": 4,
    },
    "compress": {
        "icon": "fa5s.compress-arrows-alt",
        "title_key": "sidebar.compress",
        "default_title": "Comprimir PDF",
        "desc_key": "home.recent_tool_descs.compress",
        "default_desc": "Reduce tamaño conservando calidad visual",
        "accent": TOOL_COLORS.get("compress", "#22C55E"),
        "index": 5,
    },
    "security": {
        "icon": "fa5s.lock",
        "title_key": "sidebar.security",
        "default_title": "Seguridad AES",
        "desc_key": "home.recent_tool_descs.security",
        "default_desc": "Cifra, descifra y protege con contraseñas",
        "accent": TOOL_COLORS.get("security", "#22C55E"),
        "index": 6,
    },
    "repair": {
        "icon": "fa5s.wrench",
        "title_key": "sidebar.repair",
        "default_title": "Reparar PDF",
        "desc_key": "home.recent_tool_descs.repair",
        "default_desc": "Reconstruye tablas xref y sanea flujos",
        "accent": TOOL_COLORS.get("repair", "#22C55E"),
        "index": 7,
    },
    "organize": {
        "icon": "fa5s.th-large",
        "title_key": "sidebar.organize",
        "default_title": "Organizar Páginas",
        "desc_key": "home.recent_tool_descs.organize",
        "default_desc": "Reordena, rota o elimina páginas visualmente",
        "accent": TOOL_COLORS.get("organize", "#22C55E"),
        "index": 8,
    },
    "convert": {
        "icon": "fa5s.exchange-alt",
        "title_key": "sidebar.convert",
        "default_title": "Conversiones",
        "desc_key": "home.recent_tool_descs.convert",
        "default_desc": "A Office, imágenes, markdown o viceversa",
        "accent": TOOL_COLORS.get("convert", "#22C55E"),
        "index": 9,
    },
    "editor": {
        "icon": "fa5s.edit",
        "title_key": "sidebar.editor",
        "default_title": "Editor Visual",
        "desc_key": "home.recent_tool_descs.editor",
        "default_desc": "Anota, dibuja, resalta y firma documentos",
        "accent": TOOL_COLORS.get("editor", "#06B6D4"),
        "index": 10,
    },
    "image_extractor": {
        "icon": "fa5s.images",
        "title_key": "sidebar.image_extractor",
        "default_title": "Extraer Imágenes",
        "desc_key": "home.recent_tool_descs.image_extractor",
        "default_desc": "Extrae imágenes incrustadas en calidad original",
        "accent": TOOL_COLORS.get("image_extractor", "#22C55E"),
        "index": 11,
    },
    "history": {
        "icon": "fa5s.history",
        "title_key": "sidebar.history",
        "default_title": "Historial",
        "desc_key": "home.recent_tool_descs.history",
        "default_desc": "Registro y auditoría local de operaciones",
        "accent": TOOL_COLORS.get("history", "#64748B"),
        "index": 12,
    },
    "metadata": {
        "icon": "fa5s.fingerprint",
        "title_key": "sidebar.metadata",
        "default_title": "Metadatos",
        "desc_key": "home.recent_tool_descs.metadata",
        "default_desc": "Inspecciona y sanitiza metadatos forenses",
        "accent": TOOL_COLORS.get("metadata", "#22C55E"),
        "index": 13,
    },
    "compare": {
        "icon": "fa5s.columns",
        "title_key": "sidebar.compare",
        "default_title": "Comparar",
        "desc_key": "home.recent_tool_descs.compare",
        "default_desc": "Comparador visual y textual con mapa de diferencias",
        "accent": TOOL_COLORS.get("compare", "#8B5CF6"),
        "index": 14,
    },
    "ocr": {
        "icon": "fa5s.eye",
        "title_key": "sidebar.ocr",
        "default_title": "Reconocimiento OCR",
        "desc_key": "home.recent_tool_descs.ocr",
        "default_desc": "Reconocimiento óptico de caracteres en escaneos",
        "accent": TOOL_COLORS.get("ocr", "#22C55E"),
        "index": 15,
    },
}


class RecentToolCard(QFrame):
    """Tarjeta interactiva para una herramienta reciente."""

    clicked = Signal()

    def __init__(self, tool_id: str, icon_name: str, title_key: str, default_title: str,
                 desc_key: str, default_desc: str, accent_color: str = "#22C55E", parent=None):
        super().__init__(parent)
        self.tool_id = tool_id
        self.icon_name = icon_name
        self.title_key = title_key
        self.default_title = default_title
        self.desc_key = desc_key
        self.default_desc = default_desc
        self.accent_color = accent_color

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(100)

        self._apply_style(hover=False)
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # Contenedor de icono redondeado
        self.icon_box = QFrame()
        self.icon_box.setFixedSize(50, 50)
        ib_init_bg = "#121215" if get_resolved_theme() == "dark" else "#F1F5F9"
        self.icon_box.setStyleSheet(f"""
            QFrame {{
                background-color: {ib_init_bg};
                border: none;
                border-radius: 10px;
            }}
        """)
        ib_layout = QVBoxLayout(self.icon_box)
        ib_layout.setContentsMargins(0, 0, 0, 0)
        ib_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon_label = QLabel()
        self.icon_label.setPixmap(qta.icon(self.icon_name, color=self.accent_color).pixmap(24, 24))
        ib_layout.addWidget(self.icon_label)
        layout.addWidget(self.icon_box)

        # Textos (Título + Descripción breve)
        text_v = QVBoxLayout()
        text_v.setContentsMargins(0, 0, 0, 0)
        text_v.setSpacing(4)

        txt_init_col = "#FFFFFF" if get_resolved_theme() == "dark" else "#111827"
        self.lbl_title = QLabel(tr(self.title_key, self.default_title))
        self.lbl_title.setStyleSheet(f"""
            QLabel {{
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 11pt;
                font-weight: 700;
                color: {txt_init_col};
                background: transparent;
                border: none;
            }}
        """)

        self.lbl_desc = QLabel(tr(self.desc_key, self.default_desc))
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 8.5pt;
                color: #94A3B8;
                background: transparent;
                border: none;
            }
        """)

        text_v.addWidget(self.lbl_title)
        text_v.addWidget(self.lbl_desc)
        layout.addLayout(text_v, 1)

        # Flecha de navegación a la derecha
        self.arrow_lbl = QLabel()
        self.arrow_lbl.setPixmap(qta.icon("fa5s.chevron-right", color="#3F3F46").pixmap(14, 14))
        self.arrow_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.arrow_lbl)

    def retranslate_ui(self):
        self.lbl_title.setText(tr(self.title_key, self.default_title))
        self.lbl_desc.setText(tr(self.desc_key, self.default_desc))

    def _apply_style(self, hover: bool):
        is_dark = get_resolved_theme() == "dark"
        if hover:
            bg_col = "#1E1E22" if is_dark else "#F1F5F9"
            self.setStyleSheet(f"""
                RecentToolCard {{
                    background-color: {bg_col};
                    border: 1.5px solid {self.accent_color};
                    border-radius: 12px;
                }}
            """)
            if hasattr(self, "arrow_lbl"):
                self.arrow_lbl.setPixmap(qta.icon("fa5s.chevron-right", color=self.accent_color).pixmap(14, 14))
        else:
            bg_col = "#18181B" if is_dark else "#FFFFFF"
            bdr_col = "#27272A" if is_dark else "#CBD5E1"
            self.setStyleSheet(f"""
                RecentToolCard {{
                    background-color: {bg_col};
                    border: 1px solid {bdr_col};
                    border-radius: 12px;
                }}
            """)
            if hasattr(self, "arrow_lbl"):
                arrow_col = "#3F3F46" if is_dark else "#94A3B8"
                self.arrow_lbl.setPixmap(qta.icon("fa5s.chevron-right", color=arrow_col).pixmap(14, 14))

    def enterEvent(self, event):
        self._apply_style(hover=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._apply_style(hover=False)
        super().leaveEvent(event)

    def update_theme(self, mode: str):
        txt_col = "#111827" if mode == "light" else "#FFFFFF"
        desc_col = "#4B5563" if mode == "light" else "#94A3B8"
        ib_bg = "#F1F5F9" if mode == "light" else "#121215"
        self.lbl_title.setStyleSheet(f"""
            QLabel {{
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 11pt;
                font-weight: 700;
                color: {txt_col};
                background: transparent;
                border: none;
            }}
        """)
        self.lbl_desc.setStyleSheet(f"""
            QLabel {{
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 8.5pt;
                color: {desc_col};
                background: transparent;
                border: none;
            }}
        """)
        self.icon_box.setStyleSheet(f"""
            QFrame {{
                background-color: {ib_bg};
                border: none;
                border-radius: 10px;
            }}
        """)
        self._apply_style(False)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
        else:
            super().mousePressEvent(event)


# Alias de compatibilidad hacia atrás
QuickActionCard = RecentToolCard


class RecentActivityItem(QFrame):
    """Fila interactiva que representa un archivo procesado recientemente."""

    def __init__(self, record: dict, parent=None):
        super().__init__(parent)
        self.record = record
        self.action_buttons = []
        self.btn_open_file = None
        self.btn_open_folder = None
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(52)
        self._setup_ui()
        self.update_theme(get_resolved_theme())

    def update_theme(self, mode: str = None):
        is_dark = get_resolved_theme() == "dark"
        bg_col = "#141417" if is_dark else "#FFFFFF"
        bdr_col = "#222226" if is_dark else "#CBD5E1"
        bg_hov = "#1A1A1E" if is_dark else "#F1F5F9"
        bdr_hov = "#27272A" if is_dark else "#94A3B8"
        self.setStyleSheet(f"""
            RecentActivityItem {{
                background-color: {bg_col};
                border: 1px solid {bdr_col};
                border-radius: 8px;
            }}
            RecentActivityItem:hover {{
                background-color: {bg_hov};
                border-color: {bdr_hov};
            }}
        """)
        if hasattr(self, "name_lbl"):
            txt_col = "#FFFFFF" if is_dark else "#111827"
            self.name_lbl.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 9pt;
                    font-weight: 600;
                    color: {txt_col};
                    background: transparent;
                    border: none;
                }}
            """)
        if hasattr(self, "ts_lbl"):
            ts_col = "#71717A" if is_dark else "#4B5563"
            self.ts_lbl.setStyleSheet(f"""
                QLabel {{
                    font-size: 8pt;
                    color: {ts_col};
                    background: transparent;
                    border: none;
                }}
            """)
        if hasattr(self, "status_lbl"):
            status = str(self.record.get("status", "SUCCESS")).upper()
            is_success = "SUCCESS" in status or "COMPLET" in status
            if is_dark:
                scolor = "#22C55E" if is_success else "#EF4444"
                sbg = "#143D2A" if is_success else "#3A1414"
            else:
                scolor = "#15803D" if is_success else "#DC2626"
                sbg = "#DCFCE7" if is_success else "#FEE2E2"
            self.status_lbl.setStyleSheet(f"""
                QLabel {{
                    font-size: 7.5pt;
                    font-weight: 700;
                    color: {scolor};
                    background-color: {sbg};
                    border-radius: 4px;
                    padding: 2px 6px;
                }}
            """)
        if hasattr(self, "action_buttons"):
            btn_bg = "#202024" if is_dark else "#F1F5F9"
            btn_bdr = "#27272A" if is_dark else "#CBD5E1"
            btn_hov = "#27272A" if is_dark else "#E2E8F0"
            for b in self.action_buttons:
                b.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {btn_bg};
                        border: 1px solid {btn_bdr};
                        border-radius: 6px;
                        padding: 0px;
                        margin: 0px;
                        min-width: 32px;
                        max-width: 32px;
                        min-height: 32px;
                        max-height: 32px;
                    }}
                    QPushButton:hover {{
                        background-color: {btn_hov};
                        border-color: #22C55E;
                    }}
                """)
        if getattr(self, "btn_open_folder", None) is not None:
            self.btn_open_folder.setIcon(qta.icon("fa5s.folder-open", color="#94A3B8" if is_dark else "#64748B"))

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # 1. Icono de documento / operación
        op = str(self.record.get("operation", "pdf")).lower()
        if "compress" in op:
            icon_name, icon_col = "fa5s.compress-arrows-alt", TOOL_COLORS.get("compress", "#22C55E")
        elif "merge" in op:
            icon_name, icon_col = "fa5s.link", TOOL_COLORS.get("merge", "#22C55E")
        elif "split" in op:
            icon_name, icon_col = "fa5s.cut", TOOL_COLORS.get("split", "#22C55E")
        elif "security" in op or "encrypt" in op:
            icon_name, icon_col = "fa5s.lock", TOOL_COLORS.get("security", "#22C55E")
        elif "convert" in op:
            icon_name, icon_col = "fa5s.exchange-alt", TOOL_COLORS.get("convert", "#22C55E")
        elif "extract" in op:
            icon_name, icon_col = "fa5s.images", TOOL_COLORS.get("image_extractor", "#22C55E")
        elif "repair" in op:
            icon_name, icon_col = "fa5s.wrench", TOOL_COLORS.get("repair", "#22C55E")
        elif "ai" in op or "assistant" in op:
            icon_name, icon_col = "fa5s.robot", TOOL_COLORS.get("ai_assistant", "#22C55E")
        else:
            icon_name, icon_col = "fa5s.file-pdf", "#EF4444"

        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon(icon_name, color=icon_col).pixmap(18, 18))
        icon_lbl.setFixedSize(24, 24)
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(icon_lbl)

        # 2. Información del archivo: Nombre y timestamp
        info_v = QVBoxLayout()
        info_v.setContentsMargins(0, 0, 0, 0)
        info_v.setSpacing(2)

        target_path = self.record.get("target_path", "")
        file_name = os.path.basename(target_path) if target_path else self.record.get("operation", "Documento")

        self.name_lbl = QLabel(file_name)
        self.name_lbl.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9pt;
                font-weight: 600;
                color: #FFFFFF;
                background: transparent;
                border: none;
            }
        """)
        info_v.addWidget(self.name_lbl)

        raw_ts = self.record.get("timestamp", "")
        display_ts = raw_ts
        if raw_ts:
            try:
                dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                display_ts = dt.strftime("%d/%m/%Y  %H:%M")
            except Exception:
                display_ts = raw_ts[:16]

        self.ts_lbl = QLabel(display_ts)
        self.ts_lbl.setStyleSheet("""
            QLabel {
                font-size: 8pt;
                color: #71717A;
                background: transparent;
                border: none;
            }
        """)
        info_v.addWidget(self.ts_lbl)
        layout.addLayout(info_v, 1)

        # 3. Badge de estado
        status = str(self.record.get("status", "SUCCESS")).upper()
        is_success = "SUCCESS" in status or "COMPLET" in status
        status_txt = "Éxito" if is_success else "Error"
        scolor = "#22C55E" if is_success else "#EF4444"
        sbg = "#143D2A" if is_success else "#3A1414"

        self.status_lbl = QLabel(status_txt)
        self.status_lbl.setStyleSheet(f"""
            QLabel {{
                font-size: 7.5pt;
                font-weight: 700;
                color: {scolor};
                background-color: {sbg};
                border-radius: 4px;
                padding: 2px 6px;
            }}
        """)
        layout.addWidget(self.status_lbl)

        if target_path and os.path.exists(target_path):
            btn_open = QPushButton()
            btn_open.setIcon(qta.icon("fa5s.external-link-alt", color="#22C55E"))
            btn_open.setIconSize(QSize(16, 16))
            btn_open.setToolTip(tr("buttons.open_file", "Abrir archivo"))
            btn_open.setFixedSize(32, 32)
            btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_open.clicked.connect(lambda: self._open_file(target_path))
            layout.addWidget(btn_open, 0, Qt.AlignmentFlag.AlignVCenter)
            self.btn_open_file = btn_open
            self.action_buttons.append(btn_open)

            btn_folder = QPushButton()
            btn_folder.setIcon(qta.icon("fa5s.folder-open", color="#94A3B8"))
            btn_folder.setIconSize(QSize(16, 16))
            btn_folder.setToolTip(tr("buttons.open_folder", "Abrir carpeta"))
            btn_folder.setFixedSize(32, 32)
            btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_folder.clicked.connect(lambda: self._open_folder(target_path))
            layout.addWidget(btn_folder, 0, Qt.AlignmentFlag.AlignVCenter)
            self.btn_open_folder = btn_folder
            self.action_buttons.append(btn_folder)

    def _open_file(self, path: str):
        try:
            if os.name == "nt":
                os.startfile(os.path.normpath(path))
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.normpath(path)))
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.normpath(path)))

    def _open_folder(self, path: str):
        folder = os.path.dirname(os.path.normpath(path))
        if os.path.exists(folder):
            try:
                if os.name == "nt":
                    os.startfile(folder)
                else:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
            except Exception:
                QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


class HomePanel(BasePanel):
    """
    Panel de Inicio (Dashboard) principal de SupraPDF Studio.
    Index 0 del StackWidget.
    Muestra saludo, splash quotes, sección de Herramientas Recientes y Actividad Reciente.
    """

    navigate_requested = Signal(object)

    def __init__(self, on_navigate=None, parent=None):
        super().__init__(parent)
        self.on_navigate = on_navigate
        if on_navigate:
            self.navigate_requested.connect(on_navigate)

        self._cards: list[RecentToolCard] = []
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ScrollArea responsivo para adaptarse a cualquier tamaño de pantalla
        self.scroll = QScrollArea()
        scroll = self.scroll
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._apply_scroll_style(get_resolved_theme())

        self.container = QWidget()
        container = self.container
        init_bg = "#121215" if get_resolved_theme() == "dark" else "#F8FAFC"
        container.setStyleSheet(f"background-color: {init_bg};")
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(36, 30, 36, 36)
        c_layout.setSpacing(24)

        # ══════════════════════════════════════════════════════════════════════
        # 1. ENCABEZADO: SALUDO DINÁMICO + SPLASH QUOTE MINECRAFT
        # ══════════════════════════════════════════════════════════════════════
        welcome_box = QWidget()
        welcome_box.setStyleSheet("background: transparent;")
        wb_layout = QVBoxLayout(welcome_box)
        wb_layout.setContentsMargins(0, 0, 0, 0)
        wb_layout.setSpacing(8)

        # Fila superior de saludo
        top_greeting_row = QHBoxLayout()
        top_greeting_row.setSpacing(12)

        self.lbl_greeting = QLabel()
        self.lbl_greeting.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 20pt;
                font-weight: 800;
                color: #FFFFFF;
            }
        """)
        top_greeting_row.addWidget(self.lbl_greeting)
        top_greeting_row.addStretch()

        wb_layout.addLayout(top_greeting_row)

        # Frase Splash aleatoria tipo Minecraft
        splash_row = QHBoxLayout()
        splash_row.setSpacing(8)

        self.splash_icon = QLabel()
        self.splash_icon.setPixmap(qta.icon("fa5s.bolt", color="#FCD34D").pixmap(14, 14))
        self.splash_icon.setStyleSheet("background: transparent; border: none;")

        self.lbl_splash = QPushButton()
        self.lbl_splash.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_splash.setToolTip(tr("home.tooltip_quote", "Haz clic para otra frase divertida"))
        self.lbl_splash.setStyleSheet("""
            QPushButton {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9.5pt;
                font-style: italic;
                font-weight: 600;
                color: #FCD34D;
                background: transparent;
                border: none;
                text-align: left;
                padding: 0px;
            }
            QPushButton:hover {
                color: #FDE68A;
            }
        """)
        self.lbl_splash.clicked.connect(self._rotate_splash_quote)

        splash_row.addWidget(self.splash_icon)
        splash_row.addWidget(self.lbl_splash)
        splash_row.addStretch()

        wb_layout.addLayout(splash_row)
        c_layout.addWidget(welcome_box)

        # Separador tenue
        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        c_layout.addWidget(self.sep)

        # ══════════════════════════════════════════════════════════════════════
        # 2. SECCIÓN DE HERRAMIENTAS RECIENTES (ÚLTIMAS 5 UTILIZADAS)
        # ══════════════════════════════════════════════════════════════════════
        self.lbl_recent_tools = QLabel(tr("home.recent_tools_title", "Herramientas recientes"))
        self.lbl_qa_section = self.lbl_recent_tools  # Alias de compatibilidad hacia atrás
        self.lbl_recent_tools.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13pt;
                font-weight: 700;
                color: #FFFFFF;
                background: transparent;
            }
        """)
        c_layout.addWidget(self.lbl_recent_tools)

        self.recent_tools_container = QWidget()
        self.recent_tools_container.setStyleSheet("background: transparent;")
        self.recent_tools_layout = QGridLayout(self.recent_tools_container)
        self.recent_tools_layout.setContentsMargins(0, 0, 0, 0)
        self.recent_tools_layout.setSpacing(14)
        c_layout.addWidget(self.recent_tools_container)

        # ══════════════════════════════════════════════════════════════════════
        # 3. SECCIÓN DE ACTIVIDAD RECIENTE
        # ══════════════════════════════════════════════════════════════════════
        recent_header_h = QHBoxLayout()
        recent_header_h.setSpacing(10)

        self.lbl_recent_section = QLabel(tr("home.recent_activity_title", "Actividad Reciente"))
        self.lbl_recent_section.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13pt;
                font-weight: 700;
                color: #FFFFFF;
            }
        """)
        recent_header_h.addWidget(self.lbl_recent_section)
        recent_header_h.addStretch()

        self.btn_view_all = QPushButton(tr("home.view_all_history", "Ver historial completo →"))
        self.btn_view_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_view_all.setStyleSheet("""
            QPushButton {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 8.5pt;
                color: #22C55E;
                font-weight: 600;
                background: transparent;
                border: none;
                padding: 4px 8px;
            }
            QPushButton:hover {
                color: #4ADE80;
                text-decoration: underline;
            }
        """)
        self.btn_view_all.clicked.connect(lambda: self.navigate_requested.emit(12))
        recent_header_h.addWidget(self.btn_view_all)

        c_layout.addLayout(recent_header_h)

        # Contenedor de lista de actividad reciente
        self.recent_list_container = QWidget()
        self.recent_list_container.setStyleSheet("background: transparent;")
        self.recent_list_layout = QVBoxLayout(self.recent_list_container)
        self.recent_list_layout.setContentsMargins(0, 0, 0, 0)
        self.recent_list_layout.setSpacing(6)

        c_layout.addWidget(self.recent_list_container)

        c_layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        self._update_greeting()
        self._rotate_splash_quote()
        self.refresh_recent_tools()
        self.refresh_recent_activity()

    def _apply_scroll_style(self, mode: str):
        is_dark = mode == "dark"
        bg = "#121215" if is_dark else "#F8FAFC"
        track_bg = "#18181B" if is_dark else "#F1F5F9"
        thumb_bg = "#27272A" if is_dark else "#CBD5E1"
        thumb_hov = "#3F3F46" if is_dark else "#94A3B8"

        self.scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {bg};
                border: none;
            }}
            QScrollBar:vertical {{
                background: {track_bg};
                width: 7px;
                border-radius: 3px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {thumb_bg};
                border-radius: 3px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {thumb_hov};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
        """)

    def _update_greeting(self):
        """Actualiza el saludo dinámico según la hora del día y el nombre del usuario."""
        hour = datetime.now().hour
        name = _get_display_user_name()

        if 5 <= hour < 12:
            template = tr("home.greeting_morning", "¡Buenos días, {user}!")
        elif 12 <= hour < 19:
            template = tr("home.greeting_afternoon", "¡Buenas tardes, {user}!")
        else:
            template = tr("home.greeting_evening", "¡Buenas noches, {user}!")

        greeting = template.replace("{user}", name)
        self.lbl_greeting.setText(greeting)

    def _rotate_splash_quote(self):
        """Rota aleatoriamente la frase splash motivacional/divertida."""
        quotes = tr_list("home.splash_quotes")
        if not quotes:
            quotes = [
                "100% Offline • Cero telemetría • Privacidad total por diseño",
                "Ingeniería documental nativa de alta velocidad",
                "Tus archivos nunca salen de tu ordenador",
                "Diseñado para profesionales exigentes"
            ]
        quote = random.choice(quotes)
        self.lbl_splash.setText(quote)

    def refresh_recent_tools(self):
        """Construye dinámicamente las tarjetas de las últimas 5 herramientas utilizadas."""
        # Limpiar tarjetas previas
        while self.recent_tools_layout.count():
            child = self.recent_tools_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self._cards.clear()

        # Obtener lista de herramientas recientes
        raw_tools = settings_manager.get("general/recent_tools", [
            "ai_assistant", "viewer", "compress", "image_extractor", "repair"
        ])
        if not isinstance(raw_tools, list) or not raw_tools:
            raw_tools = ["ai_assistant", "viewer", "compress", "image_extractor", "repair"]

        # Filtrar herramientas válidas
        valid_tools = []
        for tid in raw_tools:
            tid_clean = str(tid).lower().strip()
            if tid_clean in TOOL_METADATA and tid_clean not in ("home", "inicio", "settings", "config"):
                if tid_clean not in valid_tools:
                    valid_tools.append(tid_clean)

        # Si hay menos de 5, completar con fallback estándar
        fallback_order = ["ai_assistant", "viewer", "compress", "image_extractor", "repair", "organize", "convert"]
        for fb in fallback_order:
            if len(valid_tools) >= 5:
                break
            if fb not in valid_tools and fb in TOOL_METADATA:
                valid_tools.append(fb)

        valid_tools = valid_tools[:5]

        # Renderizar en cuadrícula (fila 0: cols 0 y 1, fila 1: cols 0 y 1, fila 2: col 0 span 2 o 1)
        # O en layout responsivo: 2 columnas
        for idx, tid in enumerate(valid_tools):
            meta = TOOL_METADATA[tid]
            card = RecentToolCard(
                tool_id=tid,
                icon_name=meta["icon"],
                title_key=meta["title_key"],
                default_title=meta["default_title"],
                desc_key=meta["desc_key"],
                default_desc=meta["default_desc"],
                accent_color=meta["accent"],
            )
            target_idx = meta["index"]
            card.clicked.connect(lambda t=target_idx: self.navigate_requested.emit(t))
            
            row = idx // 2
            col = idx % 2
            if idx == 4:
                # La 5ta tarjeta ocupa 2 columnas completas centrada o expandida
                self.recent_tools_layout.addWidget(card, row, col, 1, 2 if col == 0 else 1)
            else:
                self.recent_tools_layout.addWidget(card, row, col)
            self._cards.append(card)

    def refresh_recent_activity(self):
        """Carga y actualiza los últimos registros de actividad reciente."""
        while self.recent_list_layout.count():
            child = self.recent_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        try:
            records = history_repo.get_history(limit=5)
        except Exception:
            records = []

        if not records:
            empty_frame = QFrame()
            is_dark = get_resolved_theme() == "dark"
            ef_bg = "#141417" if is_dark else "#FFFFFF"
            ef_bdr = "#222226" if is_dark else "#CBD5E1"
            ef_txt = "#71717A" if is_dark else "#64748B"

            empty_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {ef_bg};
                    border: 1px dashed {ef_bdr};
                    border-radius: 8px;
                    padding: 16px;
                }}
            """)
            ef_layout = QVBoxLayout(empty_frame)
            ef_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ef_layout.setSpacing(6)

            inbox_icon = QLabel()
            inbox_icon.setPixmap(qta.icon("fa5s.inbox", color=ef_txt).pixmap(32, 32))
            inbox_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ef_layout.addWidget(inbox_icon)

            lbl_empty = QLabel(tr("home.no_recent_activity", "No hay documentos procesados recientemente."))
            lbl_empty.setStyleSheet(f"font-size: 9pt; color: {ef_txt}; font-weight: 500;")
            lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ef_layout.addWidget(lbl_empty)

            self.recent_list_layout.addWidget(empty_frame)
        else:
            for rec in records:
                item = RecentActivityItem(rec)
                self.recent_list_layout.addWidget(item)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza todos los textos del panel de inicio dinámicamente."""
        self._update_greeting()
        self.lbl_recent_tools.setText(tr("home.recent_tools_title", "Herramientas recientes"))
        self.lbl_recent_section.setText(tr("home.recent_activity_title", "Actividad Reciente"))
        self.btn_view_all.setText(tr("home.view_all_history", "Ver historial completo →"))
        for card in self._cards:
            card.retranslate_ui()
        self._rotate_splash_quote()
        self.refresh_recent_activity()

    def showEvent(self, event):
        """Refresca herramientas recientes, actividad reciente y frase splash cada vez que se navega al panel."""
        super().showEvent(event)
        self._update_greeting()
        self.refresh_recent_tools()
        self.refresh_recent_activity()

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self.update_theme(mode)

    def update_theme(self, mode: str):
        """Actualiza el esquema cromático del panel de inicio según el tema."""
        is_dark = mode == "dark"
        bg_col = "#121215" if is_dark else "#F8FAFC"
        txt_col = "#FFFFFF" if is_dark else "#111827"
        sep_col = "#27272A" if is_dark else "#CBD5E1"

        if hasattr(self, "scroll"):
            self._apply_scroll_style(mode)
        if hasattr(self, "container"):
            self.container.setStyleSheet(f"background-color: {bg_col};")
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        if hasattr(self, "lbl_greeting"):
            self.lbl_greeting.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 20pt;
                    font-weight: 800;
                    color: {txt_col};
                }}
            """)
        if hasattr(self, "lbl_recent_tools"):
            self.lbl_recent_tools.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13pt;
                    font-weight: 700;
                    color: {txt_col};
                    background: transparent;
                }}
            """)
        if hasattr(self, "lbl_recent_section"):
            self.lbl_recent_section.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13pt;
                    font-weight: 700;
                    color: {txt_col};
                    background: transparent;
                }}
            """)
        for card in self._cards:
            card.update_theme(mode)
        self.refresh_recent_activity()
