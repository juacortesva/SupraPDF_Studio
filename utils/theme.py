"""
Tema oscuro estilo Windows 11 para PrivatePDF Pro (v1.2.0-dev).
Design System con Verde Ejecutivo (#10B981 Emerald) y paleta de colores semánticos por herramienta.
"""
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt


# Paleta de colores principal (Verde Ejecutivo #10B981 Emerald)
COLORS = {
    # Fondos
    "bg_primary":       "#1C1C1E",   # Fondo principal (gris casi negro)
    "bg_secondary":     "#2C2C2E",   # Fondo secundario (tarjetas, sidebar)
    "bg_tertiary":      "#3A3A3C",   # Hover / elevación 2
    "bg_input":         "#242426",   # Inputs

    # Acentos (Verde Ejecutivo Emerald)
    "accent_primary":   "#10B981",   # Verde Ejecutivo principal
    "accent_hover":     "#059669",   # Hover del acento (Verde Ejecutivo profundo)
    "accent_pressed":   "#047857",   # Pressed del acento
    "accent_secondary": "#06B6D4",   # Turquesa secundario

    # Texto
    "text_primary":     "#FFFFFF",
    "text_secondary":   "#ABABAB",
    "text_disabled":    "#555558",

    # Bordes
    "border":           "#3D3D3F",
    "border_focus":     "#10B981",

    # Estados
    "success":          "#10B981",
    "warning":          "#EAB308",
    "error":            "#EF4444",

    "sidebar_bg":       "#111113",
    "sidebar_active":   "#10B981",
    "sidebar_hover":    "#2C2C2E",
}

# Paleta de colores de acento por herramienta
TOOL_COLORS = {
    "merge":        "#3B82F6",  # Unir: Azul
    "split":        "#F97316",  # Dividir: Naranja
    "compress":     "#EF4444",  # Comprimir: Rojo
    "security":     "#EAB308",  # Seguridad: Ámbar
    "organize":     "#8B5CF6",  # Organizar: Violeta
    "convert":      "#10B981",  # Conversiones: Verde Ejecutivo
    "editor":       "#06B6D4",  # Editor: Turquesa
    "history":      "#64748B",  # Historial: Gris Slate
    "ai_assistant": "#34D399",  # Asistente IA: Menta Neon
    "ai":           "#34D399",  # Alias Asistente IA
}


def get_tool_color(tool_key: str) -> str:
    """Retorna el color hexadecimal asignado a una herramienta."""
    return TOOL_COLORS.get(tool_key, COLORS["accent_primary"])


def get_icon(name: str, color: str = None, **kwargs):
    """Retorna un QIcon profesional usando qtawesome con colores del tema."""
    import qtawesome as qta
    if color is None:
        color = COLORS["text_secondary"]
    return qta.icon(name, color=color, **kwargs)


def get_accent_button_style(color_hex: str) -> str:
    """Genera el estilo QSS para un botón de acción principal con el color de la herramienta."""
    return f"""
        QPushButton {{
            background-color: {color_hex};
            border: 1px solid {color_hex};
            border-radius: 8px;
            color: #FFFFFF;
            font-weight: 600;
            font-size: 10pt;
            padding: 8px 18px;
        }}
        QPushButton:hover {{
            background-color: {color_hex}DD;
            border-color: #FFFFFF;
        }}
        QPushButton:pressed {{
            background-color: {color_hex}AA;
        }}
        QPushButton:disabled {{
            background-color: #2A2A2C;
            border-color: #333335;
            color: #555558;
        }}
    """


STYLESHEET = """
/* ===== GLOBAL ===== */
QWidget {
    background-color: #1C1C1E;
    color: #FFFFFF;
    font-family: "Segoe UI", "SF Pro Display", sans-serif;
    font-size: 10pt;
    border: none;
    outline: none;
}

QMainWindow {
    background-color: #1C1C1E;
}

/* ===== SCROLLBARS ===== */
QScrollBar:vertical {
    background: #2C2C2E;
    width: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #555558;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #10B981;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #2C2C2E;
    height: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #555558;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::handle:horizontal:hover {
    background: #10B981;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ===== BOTONES ===== */
QPushButton {
    background-color: #3A3A3C;
    color: #FFFFFF;
    border: 1px solid #4A4A4C;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 10pt;
    font-weight: 500;
    min-height: 34px;
}
QPushButton:hover {
    background-color: #484848;
    border-color: #10B981;
}
QPushButton:pressed {
    background-color: #2C2C2E;
}
QPushButton:disabled {
    background-color: #2A2A2C;
    color: #555558;
    border-color: #333335;
}

QPushButton#btn_primary {
    background-color: #10B981;
    border: 1px solid #10B981;
    border-radius: 8px;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#btn_primary:hover {
    background-color: #059669;
    border-color: #059669;
}
QPushButton#btn_primary:pressed {
    background-color: #047857;
    border-color: #047857;
}
QPushButton#btn_primary:disabled {
    background-color: #1E3A34;
    border-color: #1E3A34;
    color: #6B8E85;
}

QPushButton#btn_danger {
    background-color: transparent;
    border-color: #EF4444;
    color: #EF4444;
}
QPushButton#btn_danger:hover {
    background-color: #EF4444;
    color: #FFFFFF;
}

QPushButton#btn_success {
    background-color: #10B981;
    border: 1px solid #10B981;
    border-radius: 8px;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#btn_success:hover {
    background-color: #059669;
    border-color: #059669;
}
QPushButton#btn_success:pressed {
    background-color: #047857;
    border-color: #047857;
}

/* ===== INPUTS ===== */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {
    background-color: #242426;
    color: #FFFFFF;
    border: 1px solid #3D3D3F;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 10pt;
    selection-background-color: #10B981;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1.5px solid #10B981;
    background-color: #2A2A2E;
}
QLineEdit::placeholder {
    color: #555558;
}
QSpinBox::up-button, QSpinBox::down-button {
    background-color: #3A3A3C;
    border: none;
    width: 18px;
    border-radius: 4px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background-color: #10B981;
}

/* ===== COMBOBOX ===== */
QComboBox {
    background-color: #242426;
    color: #FFFFFF;
    border: 1px solid #3D3D3F;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 10pt;
    min-height: 34px;
}
QComboBox:hover {
    border-color: #10B981;
}
QComboBox:focus {
    border: 1.5px solid #10B981;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox::down-arrow {
    width: 12px;
    height: 12px;
}
QComboBox QAbstractItemView {
    background-color: #2C2C2E;
    border: 1px solid #3D3D3F;
    border-radius: 8px;
    selection-background-color: #10B981;
    color: #FFFFFF;
    padding: 4px;
}
QComboBox QAbstractItemView::item {
    min-height: 32px;
    padding: 4px 8px;
    border-radius: 4px;
}

/* ===== LABELS ===== */
QLabel {
    background-color: transparent;
    color: #FFFFFF;
}
QLabel#label_secondary {
    color: #ABABAB;
    font-size: 9pt;
}
QLabel#label_title {
    font-size: 16pt;
    font-weight: 700;
    color: #FFFFFF;
}
QLabel#label_subtitle {
    font-size: 11pt;
    color: #ABABAB;
}
QLabel#module_title {
    font-size: 18pt;
    font-weight: 700;
    color: #10B981;
}
QLabel#badge_status_active {
    background-color: #064E3B;
    color: #10B981;
    border: 1px solid #10B981;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}
QLabel#badge_status_idle {
    background-color: #2C2C2E;
    color: #ABABAB;
    border: 1px solid #3D3D3F;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 8pt;
}

/* ===== PROGRESS BAR ===== */
QProgressBar {
    background-color: #2C2C2E;
    border: none;
    border-radius: 6px;
    height: 8px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #10B981, stop:1 #06B6D4);
    border-radius: 6px;
}

/* ===== LIST / TABLE ===== */
QListWidget {
    background-color: #2C2C2E;
    border: 1px solid #3D3D3F;
    border-radius: 10px;
    padding: 4px;
    outline: none;
}
QListWidget::item {
    background-color: transparent;
    color: #FFFFFF;
    padding: 10px 12px;
    border-radius: 6px;
    margin: 2px 0;
}
QListWidget::item:hover {
    background-color: #3A3A3C;
}
QListWidget::item:selected {
    background-color: #134E3A;
    color: #FFFFFF;
}

QTableWidget {
    background-color: #2C2C2E;
    border: 1px solid #3D3D3F;
    border-radius: 10px;
    gridline-color: #3A3A3C;
    outline: none;
}
QTableWidget::item {
    padding: 8px;
    border: none;
}
QTableWidget::item:selected {
    background-color: #134E3A;
}
QHeaderView::section {
    background-color: #1C1C1E;
    color: #ABABAB;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #3D3D3F;
    font-weight: 600;
    font-size: 9pt;
    text-transform: uppercase;
}

/* ===== TABS ===== */
QTabWidget::pane {
    border: none;
    background-color: #1C1C1E;
}
QTabBar::tab {
    background-color: transparent;
    color: #ABABAB;
    padding: 10px 20px;
    border: none;
    border-bottom: 2px solid transparent;
    font-size: 10pt;
}
QTabBar::tab:selected {
    color: #10B981;
    border-bottom: 2px solid #10B981;
}
QTabBar::tab:hover {
    color: #FFFFFF;
}

/* ===== SLIDERS ===== */
QSlider::groove:horizontal {
    background: #3A3A3C;
    height: 6px;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #10B981;
    width: 18px;
    height: 18px;
    border-radius: 9px;
    margin: -6px 0;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #10B981, stop:1 #06B6D4);
    border-radius: 3px;
}

/* ===== CHECKBOX / RADIO ===== */
QCheckBox {
    spacing: 8px;
    color: #FFFFFF;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 2px solid #555558;
    background-color: #242426;
}
QCheckBox::indicator:hover {
    border-color: #10B981;
}
QCheckBox::indicator:checked {
    background-color: #10B981;
    border-color: #10B981;
}

QRadioButton {
    spacing: 8px;
    color: #FFFFFF;
}
QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border-radius: 9px;
    border: 2px solid #555558;
    background-color: #242426;
}
QRadioButton::indicator:checked {
    background-color: #10B981;
    border-color: #10B981;
}

/* ===== GROUP BOX ===== */
QGroupBox {
    background-color: #2C2C2E;
    border: 1px solid #3D3D3F;
    border-radius: 12px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: -1px;
    color: #ABABAB;
    background-color: transparent;
    font-size: 9pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ===== TOOLTIP ===== */
QToolTip {
    background-color: #3A3A3C;
    color: #FFFFFF;
    border: 1px solid #555558;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 9pt;
}

/* ===== SPLITTER ===== */
QSplitter::handle {
    background-color: #3D3D3F;
    width: 1px;
    height: 1px;
}

/* ===== MESSAGE BOX ===== */
QMessageBox {
    background-color: #2C2C2E;
}
QMessageBox QLabel {
    color: #FFFFFF;
}

/* ===== FRAME ===== */
QFrame#separator {
    background-color: #3D3D3F;
    max-height: 1px;
    min-height: 1px;
}
"""


def apply_dark_theme(app: QApplication):
    """Aplica el tema oscuro estilo Windows 11 con acento Verde Ejecutivo a la aplicación."""
    app.setStyle("Fusion")

    # Paleta de colores Qt
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,          QColor("#1C1C1E"))
    palette.setColor(QPalette.ColorRole.WindowText,      QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Base,            QColor("#242426"))
    palette.setColor(QPalette.ColorRole.AlternateBase,   QColor("#2C2C2E"))
    palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor("#3A3A3C"))
    palette.setColor(QPalette.ColorRole.ToolTipText,     QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Text,            QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Button,          QColor("#3A3A3C"))
    palette.setColor(QPalette.ColorRole.ButtonText,      QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.BrightText,      QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Highlight,       QColor("#10B981"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Link,            QColor("#10B981"))
    palette.setColor(QPalette.ColorRole.LinkVisited,     QColor("#34D399"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,       QColor("#555558"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#555558"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#555558"))

    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
