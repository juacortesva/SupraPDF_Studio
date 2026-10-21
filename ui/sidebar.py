"""
Sidebar de navegación lateral estilo Windows 11 Fluent UI / Antigravity (v1.0.0 "Verdant").
Iconos vectoriales profesionales usando qtawesome con acento Verde Verdant (#22C55E).
Soporte completo multi-idioma (i18n) en tiempo real.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta
from utils.theme import COLORS, TOOL_COLORS, get_resolved_theme, theme_manager
from core.config import APP_NAME, APP_VERSION, RELEASE_CODENAME
from core.i18n import tr, i18n


class SidebarButton(QPushButton):
    """Botón de navegación lateral con icono vectorial qtawesome, etiqueta y acento corporativo."""

    def __init__(self, icon_name: str, text: str, accent_color: str = "#22C55E", parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.label_text = text
        self.accent_color = accent_color
        self._active = False

        self.setCheckable(False)
        self.setFixedHeight(46)
        self.setFixedWidth(200)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()
        self._apply_style(False)

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 12, 0)
        layout.setSpacing(12)

        # Indicador activo (barra lateral izquierda)
        self.active_indicator = QFrame()
        self.active_indicator.setFixedSize(3, 24)
        self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")

        # Icono vectorial en QLabel
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(22, 22)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("background: transparent; border: none;")

        # Texto
        self.text_label = QLabel(self.label_text)
        self.text_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; font-size: 9.5pt;"
        )

        layout.addWidget(self.active_indicator)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)
        layout.addStretch()

    def set_text(self, text: str):
        """Actualiza el texto del botón dinámicamente."""
        self.label_text = text
        self.text_label.setText(text)

    def _apply_style(self, active: bool):
        mode = get_resolved_theme()
        if active:
            self.active_indicator.setStyleSheet(
                f"background: {self.accent_color}; border-radius: 2px;"
            )
            bg_col = "#E8F5E9" if mode == "light" else "#143D2A"
            txt_col = "#15803D" if mode == "light" else "#FFFFFF"
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_col};
                    border: 1px solid {self.accent_color};
                    border-radius: 8px;
                    text-align: left;
                }}
            """)
            self.text_label.setStyleSheet(
                f"background: transparent; border: none; "
                f"font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; "
                f"font-size: 9.5pt; color: {txt_col}; font-weight: 600;"
            )
            pix = qta.icon(self.icon_name, color=self.accent_color).pixmap(18, 18)
            self.icon_label.setPixmap(pix)
        else:
            self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")
            bg_hov = "#F1F5F9" if mode == "light" else "#27272A"
            bdr_hov = "#CBD5E1" if mode == "light" else "#3F3F46"
            txt_inact = "#475569" if mode == "light" else "#94A3B8"
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 8px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: {bg_hov};
                    border: 1px solid {bdr_hov};
                }}
            """)
            self.text_label.setStyleSheet(
                f"background: transparent; border: none; "
                f"font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; "
                f"font-size: 9.5pt; color: {txt_inact};"
            )
            pix = qta.icon(self.icon_name, color=txt_inact).pixmap(18, 18)
            self.icon_label.setPixmap(pix)

    def set_active(self, active: bool):
        self._active = active
        self._apply_style(active)

    def is_active(self) -> bool:
        return self._active


class Sidebar(QWidget):
    """Panel lateral de navegación con iconos vectoriales Fluent, colores corporativos y soporte i18n."""

    tool_changed = Signal(int)  # Índice de la herramienta seleccionada

    TOOLS = [
        ("fa5s.home",                "sidebar.home",         "Inicio",         TOOL_COLORS["home"]),
        ("fa5s.link",                "sidebar.merge",        "Unir PDFs",      TOOL_COLORS["merge"]),
        ("fa5s.cut",                 "sidebar.split",        "Dividir PDF",    TOOL_COLORS["split"]),
        ("fa5s.compress-arrows-alt", "sidebar.compress",     "Comprimir PDF",  TOOL_COLORS["compress"]),
        ("fa5s.lock",                "sidebar.security",     "Seguridad",      TOOL_COLORS["security"]),
        ("fa5s.th-large",            "sidebar.organize",     "Organizar",      TOOL_COLORS["organize"]),
        ("fa5s.exchange-alt",        "sidebar.convert",      "Conversiones",   TOOL_COLORS["convert"]),
        ("fa5s.edit",                "sidebar.editor",       "Editor Visual",  TOOL_COLORS["editor"]),
        ("fa5s.history",             "sidebar.history",      "Historial",      TOOL_COLORS["history"]),
        ("fa5s.robot",               "sidebar.ai_assistant", "Asistente IA",   TOOL_COLORS["ai_assistant"]),
        ("fa5s.sliders-h",           "sidebar.settings",     "Configuración",  TOOL_COLORS["settings"]),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(216)
        self.setObjectName("sidebar")
        self._buttons: list[SidebarButton] = []
        self._current_index = 0

        self.setStyleSheet("""
            QWidget#sidebar {
                background-color: #18181B;
                border-right: 1px solid #27272A;
            }
        """)

        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 10, 8, 14)
        main_layout.setSpacing(0)

        # === Herramientas ===
        self.tools_label = QLabel(tr("sidebar.section_tools", "MÓDULOS Y HERRAMIENTAS"))
        self.tools_label.setContentsMargins(14, 6, 0, 8)
        self.tools_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #71717A; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px;"
        )

        main_layout.addWidget(self.tools_label)
        main_layout.addSpacing(2)

        # Botones de herramientas operativas (0 a 9)
        for i, (icon_name, key, default_name, accent_color) in enumerate(self.TOOLS[:-1]):
            btn = SidebarButton(icon_name, tr(key, default_name), accent_color=accent_color)
            btn.clicked.connect(lambda checked, idx=i: self._select_tool(idx))
            self._buttons.append(btn)
            main_layout.addWidget(btn)
            main_layout.addSpacing(3)

        # Empujar Configuración hacia el fondo absoluto de la barra lateral
        main_layout.addStretch()

        # Separador sutil antes de Configuración
        self.sep_settings = QFrame()
        self.sep_settings.setFrameShape(QFrame.Shape.HLine)
        self.sep_settings.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        main_layout.addWidget(self.sep_settings)
        main_layout.addSpacing(6)

        # Botón de Configuración (índice 10)
        settings_idx = len(self.TOOLS) - 1
        icon_name, key, default_name, accent_color = self.TOOLS[settings_idx]
        self.btn_settings = SidebarButton(icon_name, tr(key, default_name), accent_color=accent_color)
        self.btn_settings.clicked.connect(lambda checked, idx=settings_idx: self._select_tool(idx))
        self._buttons.append(self.btn_settings)
        main_layout.addWidget(self.btn_settings)
        main_layout.addSpacing(8)

        # === Footer ===
        self.sep2 = QFrame()
        self.sep2.setFrameShape(QFrame.Shape.HLine)
        self.sep2.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        main_layout.addWidget(self.sep2)
        main_layout.addSpacing(10)

        self.version_label = QLabel(
            tr("app.version_format", f"{APP_NAME} v{APP_VERSION} \"{RELEASE_CODENAME}\" • 100% Offline",
               name=APP_NAME, version=APP_VERSION, codename=RELEASE_CODENAME)
        )
        self.version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.version_label.setWordWrap(True)
        self.version_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #71717A; font-size: 8pt; font-weight: 600;"
        )
        main_layout.addWidget(self.version_label)

        # Activar primer botón
        self._select_tool(0)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del sidebar cuando cambia el idioma."""
        self.tools_label.setText(tr("sidebar.section_tools", "MÓDULOS Y HERRAMIENTAS"))
        for i, (icon_name, key, default_name, accent_color) in enumerate(self.TOOLS):
            if i < len(self._buttons):
                self._buttons[i].set_text(tr(key, default_name))
        self.version_label.setText(
            tr("app.version_format", f"{APP_NAME} v{APP_VERSION} \"{RELEASE_CODENAME}\" • 100% Offline",
               name=APP_NAME, version=APP_VERSION, codename=RELEASE_CODENAME)
        )

    def _select_tool(self, index: int, emit_signal: bool = True):
        for i, btn in enumerate(self._buttons):
            btn.set_active(i == index)
        self._current_index = index
        if emit_signal:
            self.tool_changed.emit(index)

    def get_current_index(self) -> int:
        return self._current_index

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del sidebar dinámicamente."""
        if mode == "light":
            self.setStyleSheet("""
                QWidget#sidebar {
                    background-color: #FFFFFF;
                    border-right: 1px solid #CBD5E1;
                }
            """)
            if hasattr(self, "tools_label"):
                self.tools_label.setStyleSheet(
                    "background: transparent; border: none; "
                    "color: #475569; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px;"
                )
            if hasattr(self, "version_label"):
                self.version_label.setStyleSheet(
                    "background: transparent; border: none; "
                    "color: #475569; font-size: 8pt; font-weight: 600;"
                )
            if hasattr(self, "sep_settings"):
                self.sep_settings.setStyleSheet("background-color: #CBD5E1; max-height: 1px; border: none;")
            if hasattr(self, "sep2"):
                self.sep2.setStyleSheet("background-color: #CBD5E1; max-height: 1px; border: none;")
        else:
            self.setStyleSheet("""
                QWidget#sidebar {
                    background-color: #18181B;
                    border-right: 1px solid #27272A;
                }
            """)
            if hasattr(self, "tools_label"):
                self.tools_label.setStyleSheet(
                    "background: transparent; border: none; "
                    "color: #71717A; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px;"
                )
            if hasattr(self, "version_label"):
                self.version_label.setStyleSheet(
                    "background: transparent; border: none; "
                    "color: #71717A; font-size: 8pt; font-weight: 600;"
                )
            if hasattr(self, "sep_settings"):
                self.sep_settings.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
            if hasattr(self, "sep2"):
                self.sep2.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        for btn in self._buttons:
            btn._apply_style(btn.is_active())
