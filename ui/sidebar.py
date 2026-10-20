"""
Sidebar de navegación lateral estilo Windows 11 Fluent UI.
Iconos vectoriales profesionales usando qtawesome sin emojis.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta


class SidebarButton(QPushButton):
    """Botón de navegación lateral con icono vectorial qtawesome y etiqueta."""

    def __init__(self, icon_name: str, text: str, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.label_text = text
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
            self.active_indicator.setStyleSheet("background: #6E6AE8; border-radius: 2px;")
            self.setStyleSheet("""
                QPushButton {
                    background-color: #282650;
                    border: 1px solid #4D48A5;
                    border-radius: 8px;
                    text-align: left;
                }
            """)
            self.text_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10pt; color: #FFFFFF; font-weight: 600;"
            )
            pix = qta.icon(self.icon_name, color="#8480F0").pixmap(18, 18)
            self.icon_label.setPixmap(pix)
        else:
            self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")
            self.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 8px;
                    text-align: left;
                }
                QPushButton:hover {
                    background-color: #262628;
                    border: 1px solid #38383B;
                }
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
    """Panel lateral de navegación con iconos vectoriales Fluent."""

    tool_changed = Signal(int)  # Índice de la herramienta seleccionada

    TOOLS = [
        ("fa5s.link", "Unir PDFs"),
        ("fa5s.cut", "Dividir PDF"),
        ("fa5s.compress-arrows-alt", "Comprimir PDF"),
        ("fa5s.lock", "Seguridad"),
        ("fa5s.th-large", "Organizar"),
        ("fa5s.exchange-alt", "Conversiones"),
        ("fa5s.edit", "Editor Visual"),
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
        logo_icon.setPixmap(qta.icon("fa5s.shield-alt", color="#6E6AE8").pixmap(24, 24))
        logo_icon.setStyleSheet("background: transparent; border: none;")

        logo_text = QLabel("PrivatePDF Pro")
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

        # Botones de herramientas con iconos vectoriales
        for i, (icon_name, name) in enumerate(self.TOOLS):
            btn = SidebarButton(icon_name, name)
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

        version_label = QLabel("v1.1.0-dev • 100% Offline")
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
