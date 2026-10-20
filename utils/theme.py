"""
Tema oscuro estilo Windows 11 para PrivatePDF Pro.
Paleta con acentos azul/morado y bordes redondeados.
"""
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt


# Paleta de colores principal
COLORS = {
    # Fondos
    "bg_primary":      "#1C1C1E",   # Fondo principal (gris casi negro)
    "bg_secondary":    "#2C2C2E",   # Fondo secundario (tarjetas, sidebar)
    "bg_tertiary":     "#3A3A3C",   # Hover / elevación 2
    "bg_input":        "#242426",   # Inputs

    # Acentos
    "accent_primary":  "#6E6AE8",   # Azul-morado principal
    "accent_hover":    "#8480F0",   # Hover del acento
    "accent_pressed":  "#5854C8",   # Pressed del acento
    "accent_secondary":"#4A90D9",   # Azul secundario

    # Texto
    "text_primary":    "#FFFFFF",
    "text_secondary":  "#ABABAB",
    "text_disabled":   "#555558",

    # Bordes
    "border":          "#3D3D3F",
    "border_focus":    "#6E6AE8",

    # Estados
    "success":         "#30D158",
    "warning":         "#FF9F0A",
    "error":           "#FF453A",

    "sidebar_bg":      "#111113",
    "sidebar_active":  "#6E6AE8",
    "sidebar_hover":   "#2C2C2E",
}


def get_icon(name: str, color: str = None, **kwargs):
    """Retorna un QIcon profesional usando qtawesome con colores del tema."""
    import qtawesome as qta
    if color is None:
        color = COLORS["text_secondary"]
    return qta.icon(name, color=color, **kwargs)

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
    background: #6E6AE8;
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
    background: #6E6AE8;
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
    border-color: #6E6AE8;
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
    background-color: #6E6AE8;
    border-color: #6E6AE8;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#btn_primary:hover {
    background-color: #8480F0;
    border-color: #8480F0;
}
QPushButton#btn_primary:pressed {
    background-color: #5854C8;
}
QPushButton#btn_primary:disabled {
    background-color: #3A3860;
    border-color: #3A3860;
    color: #777799;
}

QPushButton#btn_danger {
    background-color: transparent;
    border-color: #FF453A;
    color: #FF453A;
}
QPushButton#btn_danger:hover {
    background-color: #FF453A;
    color: #FFFFFF;
}

QPushButton#btn_success {
    background-color: #30D158;
    border-color: #30D158;
    color: #000000;
    font-weight: 600;
}
QPushButton#btn_success:hover {
    background-color: #40E168;
}

/* ===== INPUTS ===== */
QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox {
    background-color: #242426;
    color: #FFFFFF;
    border: 1px solid #3D3D3F;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 10pt;
    selection-background-color: #6E6AE8;
}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus {
    border-color: #6E6AE8;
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
    background-color: #6E6AE8;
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
    border-color: #6E6AE8;
}
QComboBox:focus {
    border-color: #6E6AE8;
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
    selection-background-color: #6E6AE8;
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
        stop:0 #6E6AE8, stop:1 #4A90D9);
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
    background-color: #4A47A0;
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
    background-color: #4A47A0;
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
    color: #6E6AE8;
    border-bottom: 2px solid #6E6AE8;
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
    background: #6E6AE8;
    width: 18px;
    height: 18px;
    border-radius: 9px;
    margin: -6px 0;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6E6AE8, stop:1 #4A90D9);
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
    border-color: #6E6AE8;
}
QCheckBox::indicator:checked {
    background-color: #6E6AE8;
    border-color: #6E6AE8;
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
    background-color: #6E6AE8;
    border-color: #6E6AE8;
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
    """Aplica el tema oscuro estilo Windows 11 a la aplicación."""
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
    palette.setColor(QPalette.ColorRole.Highlight,       QColor("#6E6AE8"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Link,            QColor("#6E6AE8"))
    palette.setColor(QPalette.ColorRole.LinkVisited,     QColor("#8480F0"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,       QColor("#555558"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#555558"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#555558"))

    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
