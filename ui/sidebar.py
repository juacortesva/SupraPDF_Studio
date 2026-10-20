"""
Sidebar de navegación lateral estilo Windows 11 Fluent UI (v1.2.0-dev).
Iconos vectoriales profesionales usando qtawesome con paleta cromática por herramienta.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
import os
import qtawesome as qta
from utils.theme import COLORS, TOOL_COLORS
from core.config import APP_NAME, APP_VERSION, get_asset_path


class SidebarButton(QPushButton):
    """Botón de navegación lateral con icono vectorial qtawesome, etiqueta y acento propio."""

    def __init__(self, icon_name: str, text: str, accent_color: str = "#10B981", parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.label_text = text
        self.accent_color = accent_color
        self._active = False

        self.setCheckable(False)
        self.setFixedHeight(50)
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
        self.active_indicator.setFixedSize(3, 26)
        self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")

        # Icono vectorial en QLabel
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(22, 22)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("background: transparent; border: none;")

        # Texto
        self.text_label = QLabel(self.label_text)
        self.text_label.setStyleSheet("background: transparent; border: none; font-size: 10pt;")

        layout.addWidget(self.active_indicator)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)
        layout.addStretch()

    def _apply_style(self, active: bool):
        if active:
            self.active_indicator.setStyleSheet(
                f"background: {self.accent_color}; border-radius: 2px;"
            )
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: #242628;
                    border: 1px solid {self.accent_color};
                    border-radius: 8px;
                    text-align: left;
                }}
            """)
            self.text_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10pt; color: #FFFFFF; font-weight: 600;"
            )
            pix = qta.icon(self.icon_name, color=self.accent_color).pixmap(18, 18)
            self.icon_label.setPixmap(pix)
        else:
            self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 8px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: #262628;
                    border: 1px solid {self.accent_color}88;
                }}
            """)
            self.text_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10pt; color: #ABABAB;"
            )
            pix = qta.icon(self.icon_name, color="#8E8E93").pixmap(18, 18)
            self.icon_label.setPixmap(pix)

    def set_active(self, active: bool):
        self._active = active
        self._apply_style(active)

    def is_active(self) -> bool:
        return self._active


class Sidebar(QWidget):
    """Panel lateral de navegación con iconos vectoriales Fluent y colores por herramienta."""

    tool_changed = Signal(int)  # Índice de la herramienta seleccionada

    TOOLS = [
        ("fa5s.link",                "Unir PDFs",      TOOL_COLORS["merge"]),
        ("fa5s.cut",                 "Dividir PDF",    TOOL_COLORS["split"]),
        ("fa5s.compress-arrows-alt", "Comprimir PDF",  TOOL_COLORS["compress"]),
        ("fa5s.lock",                "Seguridad",      TOOL_COLORS["security"]),
        ("fa5s.th-large",            "Organizar",      TOOL_COLORS["organize"]),
        ("fa5s.exchange-alt",        "Conversiones",   TOOL_COLORS["convert"]),
        ("fa5s.edit",                "Editor Visual",  TOOL_COLORS["editor"]),
        ("fa5s.history",             "Historial",      TOOL_COLORS["history"]),
        ("fa5s.robot",               "Asistente IA",   TOOL_COLORS["ai_assistant"]),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(216)
        self.setObjectName("sidebar")
        self._buttons: list[SidebarButton] = []
        self._current_index = 0

        self.setStyleSheet("""
            QWidget#sidebar {
                background-color: #111113;
                border-right: 1px solid #28282B;
            }
        """)

        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 0, 8, 16)
        main_layout.setSpacing(0)

        # === Logo / Header ===
        header = QWidget()
        header.setFixedHeight(68)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 0, 14, 0)
        header_layout.setSpacing(10)

        logo_icon = QLabel()
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            logo_icon.setPixmap(
                QPixmap(icon_path).scaled(26, 26, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
        else:
            logo_icon.setPixmap(qta.icon("fa5s.shield-alt", color=COLORS["accent_primary"]).pixmap(24, 24))
        logo_icon.setStyleSheet("background: transparent; border: none;")

        logo_text = QLabel(APP_NAME)
        logo_text.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 12.5pt; font-weight: 700; color: #FFFFFF;"
        )

        header_layout.addWidget(logo_icon)
        header_layout.addWidget(logo_text)
        header_layout.addStretch()

        # Separador
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #28282B; max-height: 1px;")

        # === Herramientas ===
        tools_label = QLabel("HERRAMIENTAS")
        tools_label.setContentsMargins(16, 14, 0, 6)
        tools_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #636366; font-size: 8pt; font-weight: 700; letter-spacing: 1px;"
        )

        main_layout.addWidget(header)
        main_layout.addWidget(separator)
        main_layout.addWidget(tools_label)
        main_layout.addSpacing(2)

        # Botones de herramientas con iconos vectoriales y color semántico
        for i, (icon_name, name, accent_color) in enumerate(self.TOOLS):
            btn = SidebarButton(icon_name, name, accent_color=accent_color)
            btn.clicked.connect(lambda checked, idx=i: self._select_tool(idx))
            self._buttons.append(btn)
            main_layout.addWidget(btn)
            main_layout.addSpacing(3)

        main_layout.addStretch()

        # === Footer ===
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("background-color: #28282B; max-height: 1px;")
        main_layout.addWidget(sep2)
        main_layout.addSpacing(10)

        version_label = QLabel(f"v{APP_VERSION} • 100% Offline")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #555558; font-size: 8pt;"
        )
        main_layout.addWidget(version_label)

        # Activar primer botón
        self._select_tool(0)

    def _select_tool(self, index: int):
        for i, btn in enumerate(self._buttons):
            btn.set_active(i == index)
        self._current_index = index
        self.tool_changed.emit(index)

    def get_current_index(self) -> int:
        return self._current_index
