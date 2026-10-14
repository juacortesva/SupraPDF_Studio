"""
Sidebar de navegación lateral estilo Windows 11.
Botones con iconos emoji para alternar entre herramientas.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QScrollArea
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QColor


class SidebarButton(QPushButton):
    """Botón de navegación lateral con ícono y etiqueta."""

    def __init__(self, icon: str, text: str, parent=None):
        super().__init__(parent)
        self.icon_text = icon
        self.label_text = text
        self._active = False

        self.setCheckable(False)
        self.setFixedHeight(52)
        self.setFixedWidth(200)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()
        self._apply_style(False)

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 12, 0)
        layout.setSpacing(12)

        # Indicador activo (barra izquierda)
        self.active_indicator = QFrame()
        self.active_indicator.setFixedSize(3, 28)
        self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")

        # Icono
        self.icon_label = QLabel(self.icon_text)
        font = QFont("Segoe UI Emoji", 18)
        self.icon_label.setFont(font)
        self.icon_label.setFixedWidth(30)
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
                "background: #6E6AE8; border-radius: 2px;"
            )
            self.setStyleSheet("""
                QPushButton {
                    background-color: #2A2860;
                    border: none;
                    border-radius: 10px;
                    text-align: left;
                }
            """)
            self.text_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10pt; color: #FFFFFF; font-weight: 600;"
            )
            self.icon_label.setStyleSheet("background: transparent; border: none;")
        else:
            self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")
            self.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 10px;
                    text-align: left;
                }
                QPushButton:hover {
                    background-color: #2C2C2E;
                }
            """)
            self.text_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10pt; color: #ABABAB;"
            )

    def set_active(self, active: bool):
        self._active = active
        self._apply_style(active)

    def is_active(self) -> bool:
        return self._active


class Sidebar(QWidget):
    """Panel lateral de navegación."""

    tool_changed = Signal(int)  # Índice de la herramienta seleccionada

    TOOLS = [
        ("🔗", "Unir PDFs"),
        ("✂️", "Dividir PDF"),
        ("🗜️", "Comprimir PDF"),
        ("🔐", "Seguridad"),
        ("🔧", "Organizar"),
        ("🔄", "Conversiones"),
        ("✏️", "Editor Visual"),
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
                border-right: 1px solid #2A2A2C;
            }
        """)

        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 0, 8, 16)
        main_layout.setSpacing(0)

        # === Logo / Header ===
        header = QWidget()
        header.setFixedHeight(72)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 0, 16, 0)

        logo_icon = QLabel("🛡️")
        logo_icon.setFont(QFont("Segoe UI Emoji", 22))
        logo_icon.setStyleSheet("background: transparent; border: none;")

        logo_text = QLabel("PrivatePDF Pro")
        logo_text.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 13pt; font-weight: 700; color: #FFFFFF;"
        )

        header_layout.addWidget(logo_icon)
        header_layout.addWidget(logo_text)
        header_layout.addStretch()

        # Separador
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #2A2A2C; max-height: 1px;")

        # === Herramientas ===
        tools_label = QLabel("HERRAMIENTAS")
        tools_label.setContentsMargins(20, 16, 0, 8)
        tools_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #555558; font-size: 8pt; font-weight: 700; letter-spacing: 1px;"
        )

        main_layout.addWidget(header)
        main_layout.addWidget(separator)
        main_layout.addWidget(tools_label)
        main_layout.addSpacing(4)

        # Botones de herramientas
        for i, (icon, name) in enumerate(self.TOOLS):
            btn = SidebarButton(icon, name)
            btn.clicked.connect(lambda checked, idx=i: self._select_tool(idx))
            self._buttons.append(btn)
            main_layout.addWidget(btn)
            main_layout.addSpacing(2)

        main_layout.addStretch()

        # === Footer ===
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("background-color: #2A2A2C; max-height: 1px;")
        main_layout.addWidget(sep2)
        main_layout.addSpacing(8)

        version_label = QLabel("v1.1.0-dev • 100% Offline")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #444446; font-size: 8pt;"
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
