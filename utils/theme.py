"""
Tema oscuro corporativo para SupraPDF Studio (v1.0.0 "Verdant").
Design System con Verde Verdant (#22C55E, calibrado 1:1 con assets/icon.png), purga cromática de colores disonantes
y tipografía Sans-Serif limpia ('Segoe UI', 'Inter', system-ui, sans-serif).
"""
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt

COLOR_ACCENT = "#22C55E"
ACCENT_COLOR = "#22C55E"
RELEASE_CODENAME = "Verdant"

# Paleta de colores principal (Gris Slate / Zinc neutro corporativo y Verde Verdant #22C55E)
COLORS = {
    # Fondos (Paleta Slate / Zinc)
    "bg_root":          "#121215",   # Fondo raíz exterior
    "bg_primary":       "#18181B",   # Fondo principal de contenido y paneles
    "bg_secondary":     "#18181B",   # Fondo secundario de tarjetas
    "bg_tertiary":      "#27272A",   # Hover / elevación neutra
    "bg_input":         "#121215",   # Inputs y campos de edición

    # Acentos (Verde Verdant oficial calib. 1:1)
    "accent_primary":   "#22C55E",   # Verde Verdant principal
    "accent_hover":     "#16A34A",   # Hover del acento (Verde Verdant medio)
    "accent_pressed":   "#15803D",   # Pressed del acento (Verde Verdant profundo)
    "accent_secondary": "#06B6D4",   # Turquesa secundario

    # Texto
    "text_primary":     "#FFFFFF",
    "text_secondary":   "#94A3B8",
    "text_disabled":    "#71717A",

    # Bordes y divisores neutros
    "border":           "#27272A",
    "border_focus":     "#22C55E",
    "divider":          "#27272A",

    # Estados
    "success":          "#22C55E",
    "warning":          "#06B6D4",
    "error":            "#EF4444",

    "sidebar_bg":       "#18181B",
    "sidebar_active":   "#22C55E",
    "sidebar_hover":    "#27272A",
}

# Paleta corporativa unificada por herramienta (sin morados, amarillos, cafés ni verde lima)
TOOL_COLORS = {
    "home":         "#22C55E",  # Inicio / Home: Verde Verdant
    "merge":        "#22C55E",  # Unir: Verde Verdant
    "split":        "#22C55E",  # Dividir: Verde Verdant
    "compress":     "#22C55E",  # Comprimir: Verde Verdant
    "security":     "#22C55E",  # Seguridad: Verde Verdant
    "organize":     "#22C55E",  # Organizar: Verde Verdant
    "convert":      "#22C55E",  # Conversiones: Verde Verdant
    "editor":       "#06B6D4",  # Editor: Turquesa Ejecutivo
    "history":      "#64748B",  # Historial: Gris Slate
    "ai_assistant": "#22C55E",  # Asistente IA: Verde Verdant
    "ai":           "#22C55E",  # Alias Asistente IA
    "settings":     "#22C55E",  # Configuración: Verde Verdant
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


def get_accent_button_style(color_hex: str = "#22C55E") -> str:
    """Genera el estilo QSS para un botón de acción principal (Primary) con acabado Verde Verdant limpio."""
    hover_col = "#16A34A" if color_hex.upper() in ("#22C55E", "#10B981") else "#0891B2"
    pressed_col = "#15803D" if color_hex.upper() in ("#22C55E", "#10B981") else "#0E7490"
    return f"""
        QPushButton {{
            background-color: {color_hex};
            border: 1px solid {color_hex};
            border-radius: 6px;
            color: #FFFFFF;
            font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            font-weight: 600;
            font-size: 13px;
            padding: 6px 16px;
            min-height: 34px;
        }}
        QPushButton:hover {{
            background-color: {hover_col};
            border-color: {hover_col};
        }}
        QPushButton:pressed {{
            background-color: {pressed_col};
            border-color: {pressed_col};
        }}
        QPushButton:disabled {{
            background-color: #143D2A;
            border-color: #143D2A;
            color: #527A60;
        }}
    """


def get_secondary_button_style() -> str:
    """Genera el estilo QSS para un botón secundario o de contorno (Secondary/Outline)."""
    return """
        QPushButton {
            background-color: #18181B;
            border: 1px solid #27272A;
            border-radius: 6px;
            color: #FFFFFF;
            font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            font-weight: 500;
            font-size: 13px;
            padding: 6px 16px;
            min-height: 34px;
        }
        QPushButton:hover {
            background-color: #27272A;
            border-color: #3F3F46;
            color: #FFFFFF;
        }
        QPushButton:pressed {
            background-color: #121215;
            border-color: #27272A;
        }
        QPushButton:disabled {
            background-color: #141416;
            border-color: #27272A;
            color: #52525B;
        }
    """


def get_ghost_button_style() -> str:
    """Genera el estilo QSS para un botón plano/icono (Ghost/Icon)."""
    return """
        QPushButton {
            background-color: transparent;
            border: none;
            border-radius: 6px;
            color: #94A3B8;
            font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            font-weight: 500;
            font-size: 13px;
            padding: 6px 12px;
            min-height: 34px;
        }
        QPushButton:hover {
            background-color: #27272A;
            color: #FFFFFF;
        }
        QPushButton:pressed {
            background-color: #121215;
            color: #FFFFFF;
        }
        QPushButton:disabled {
            color: #52525B;
        }
    """


STYLESHEET = """
/* ===== GLOBAL ===== */
QWidget {
    background-color: #18181B;
    color: #FFFFFF;
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 10pt;
    border: none;
    outline: none;
}

QMainWindow {
    background-color: #18181B;
}

/* ===== SEPARADORES HORIZONTALES Y VERTICALES ===== */
QFrame[frameShape="4"], QFrame[frameShape="5"], QFrame#separator {
    background-color: #27272A;
    color: #27272A;
    border: none;
    max-height: 1px;
    min-height: 1px;
}

/* ===== SCROLLBARS ===== */
QScrollBar:vertical {
    background: #121215;
    width: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #3F3F46;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #22C55E;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #121215;
    height: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #3F3F46;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::handle:horizontal:hover {
    background: #22C55E;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ===== BOTONES ===== */
QPushButton {
    background-color: #18181B;
    color: #FFFFFF;
    border: 1px solid #27272A;
    border-radius: 6px;
    padding: 6px 16px;
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 13px;
    font-weight: 500;
    min-height: 34px;
}
QPushButton:hover {
    background-color: #27272A;
    border-color: #22C55E;
}
QPushButton:pressed {
    background-color: #121215;
}
QPushButton:disabled {
    background-color: #141416;
    color: #52525B;
    border-color: #27272A;
}

/* Variante Primaria (Verde Verdant #22C55E) */
QPushButton#btn_primary, QPushButton.btn-primary, QPushButton[btnStyle="primary"] {
    background-color: #22C55E;
    border: 1px solid #22C55E;
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 13px;
    padding: 6px 16px;
    min-height: 34px;
}
QPushButton#btn_primary:hover, QPushButton.btn-primary:hover, QPushButton[btnStyle="primary"]:hover {
    background-color: #16A34A;
    border-color: #16A34A;
}
QPushButton#btn_primary:pressed, QPushButton.btn-primary:pressed, QPushButton[btnStyle="primary"]:pressed {
    background-color: #15803D;
    border-color: #15803D;
}
QPushButton#btn_primary:disabled, QPushButton.btn-primary:disabled, QPushButton[btnStyle="primary"]:disabled {
    background-color: #143D2A;
    border-color: #143D2A;
    color: #527A60;
}

/* Variante Secundaria / Contorno (Secondary / Outline) */
QPushButton#btn_secondary, QPushButton.btn-secondary, QPushButton[btnStyle="secondary"], QPushButton.btn-outline {
    background-color: #18181B;
    border: 1px solid #27272A;
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 500;
    font-size: 13px;
    padding: 6px 16px;
    min-height: 34px;
}
QPushButton#btn_secondary:hover, QPushButton.btn-secondary:hover, QPushButton[btnStyle="secondary"]:hover, QPushButton.btn-outline:hover {
    background-color: #27272A;
    border-color: #3F3F46;
    color: #FFFFFF;
}
QPushButton#btn_secondary:pressed, QPushButton.btn-secondary:pressed, QPushButton[btnStyle="secondary"]:pressed, QPushButton.btn-outline:pressed {
    background-color: #121215;
    border-color: #27272A;
}
QPushButton#btn_secondary:disabled, QPushButton.btn-secondary:disabled, QPushButton[btnStyle="secondary"]:disabled, QPushButton.btn-outline:disabled {
    background-color: #141416;
    border-color: #27272A;
    color: #52525B;
}

/* Variante Fantasma / Icono (Ghost / Icon) */
QPushButton#btn_ghost, QPushButton.btn-ghost, QPushButton[btnStyle="ghost"] {
    background-color: transparent;
    border: none;
    border-radius: 6px;
    color: #94A3B8;
    font-weight: 500;
    font-size: 13px;
    padding: 6px 12px;
    min-height: 34px;
}
QPushButton#btn_ghost:hover, QPushButton.btn-ghost:hover, QPushButton[btnStyle="ghost"]:hover {
    background-color: #27272A;
    color: #FFFFFF;
}
QPushButton#btn_ghost:pressed, QPushButton.btn-ghost:pressed, QPushButton[btnStyle="ghost"]:pressed {
    background-color: #121215;
    color: #FFFFFF;
}
QPushButton#btn_ghost:disabled, QPushButton.btn-ghost:disabled, QPushButton[btnStyle="ghost"]:disabled {
    color: #52525B;
}

/* Variante Peligro / Destructiva (Danger) */
QPushButton#btn_danger, QPushButton.btn-danger, QPushButton[btnStyle="danger"] {
    background-color: transparent;
    border: 1px solid #EF4444;
    border-radius: 6px;
    color: #EF4444;
    font-size: 13px;
    padding: 6px 16px;
    min-height: 34px;
}
QPushButton#btn_danger:hover, QPushButton.btn-danger:hover, QPushButton[btnStyle="danger"]:hover {
    background-color: #EF4444;
    color: #FFFFFF;
}
QPushButton#btn_danger:pressed, QPushButton.btn-danger:pressed, QPushButton[btnStyle="danger"]:pressed {
    background-color: #DC2626;
    border-color: #DC2626;
}

QPushButton#btn_success {
    background-color: #22C55E;
    border: 1px solid #22C55E;
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 13px;
    padding: 6px 16px;
    min-height: 34px;
}
QPushButton#btn_success:hover {
    background-color: #16A34A;
    border-color: #16A34A;
}
QPushButton#btn_success:pressed {
    background-color: #15803D;
    border-color: #15803D;
}

/* ===== INPUTS ===== */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {
    background-color: #121215;
    color: #FFFFFF;
    border: 1px solid #27272A;
    border-radius: 8px;
    padding: 8px 12px;
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 10pt;
    selection-background-color: #22C55E;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1.5px solid #22C55E;
    background-color: #161619;
}
QLineEdit::placeholder {
    color: #71717A;
}
QSpinBox::up-button, QSpinBox::down-button {
    background-color: #27272A;
    border: none;
    width: 18px;
    border-radius: 4px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background-color: #22C55E;
}

/* ===== COMBOBOX ===== */
QComboBox {
    background-color: #121215;
    color: #FFFFFF;
    border: 1px solid #27272A;
    border-radius: 8px;
    padding: 8px 12px;
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 10pt;
    min-height: 34px;
}
QComboBox:hover {
    border-color: #22C55E;
}
QComboBox:focus {
    border: 1.5px solid #22C55E;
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
    background-color: #18181B;
    border: 1px solid #27272A;
    border-radius: 8px;
    selection-background-color: #143D2A;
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
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
}
QLabel#label_secondary {
    color: #94A3B8;
    font-size: 9pt;
}
QLabel#label_title {
    font-size: 16pt;
    font-weight: 700;
    color: #FFFFFF;
}
QLabel#label_subtitle {
    font-size: 11pt;
    color: #94A3B8;
}
QLabel#module_title {
    font-size: 18pt;
    font-weight: 700;
    color: #22C55E;
}
QLabel#badge_status_active {
    background-color: #143D2A;
    color: #22C55E;
    border: 1px solid #22C55E;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}
QLabel#badge_status_idle {
    background-color: #18181B;
    color: #94A3B8;
    border: 1px solid #27272A;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 8pt;
}

/* ===== PROGRESS BAR ===== */
QProgressBar {
    background-color: #18181B;
    border: 1px solid #27272A;
    border-radius: 6px;
    height: 8px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #22C55E, stop:1 #16A34A);
    border-radius: 6px;
}

/* ===== LIST / TABLE ===== */
QListWidget {
    background-color: #18181B;
    border: 1px solid #27272A;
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
    background-color: #27272A;
}
QListWidget::item:selected {
    background-color: #143D2A;
    color: #FFFFFF;
}

QTableWidget {
    background-color: #18181B;
    border: 1px solid #27272A;
    border-radius: 10px;
    gridline-color: #27272A;
    outline: none;
}
QTableWidget::item {
    padding: 8px;
    border: none;
}
QTableWidget::item:selected {
    background-color: #143D2A;
}
QHeaderView::section {
    background-color: #18181B;
    color: #94A3B8;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #27272A;
    font-weight: 600;
    font-size: 9pt;
    text-transform: uppercase;
}

/* ===== TABS ===== */
QTabWidget::pane {
    border: none;
    background-color: #18181B;
}
QTabBar::tab {
    background-color: transparent;
    color: #94A3B8;
    padding: 10px 20px;
    border: none;
    border-bottom: 2px solid transparent;
    font-size: 10pt;
}
QTabBar::tab:selected {
    color: #22C55E;
    border-bottom: 2px solid #22C55E;
}
QTabBar::tab:hover {
    color: #FFFFFF;
}

/* ===== SLIDERS ===== */
QSlider::groove:horizontal {
    background: #27272A;
    height: 6px;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #22C55E;
    width: 18px;
    height: 18px;
    border-radius: 9px;
    margin: -6px 0;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #22C55E, stop:1 #16A34A);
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
    border: 2px solid #3F3F46;
    background-color: #121215;
}
QCheckBox::indicator:hover {
    border-color: #22C55E;
}
QCheckBox::indicator:checked {
    background-color: #22C55E;
    border-color: #22C55E;
}

QRadioButton {
    spacing: 8px;
    color: #FFFFFF;
}
QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border-radius: 9px;
    border: 2px solid #3F3F46;
    background-color: #121215;
}
QRadioButton::indicator:hover {
    border-color: #22C55E;
}
QRadioButton::indicator:checked {
    background-color: #22C55E;
    border-color: #22C55E;
}

/* ===== GROUP BOX ===== */
QGroupBox {
    background-color: #18181B;
    border: 1px solid #27272A;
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
    color: #22C55E;
    background-color: transparent;
    font-size: 9pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* ===== TOOLTIP ===== */
QToolTip {
    background-color: #18181B;
    color: #FFFFFF;
    border: 1px solid #27272A;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 9pt;
}

/* ===== SPLITTER ===== */
QSplitter::handle {
    background-color: #27272A;
    width: 1px;
    height: 1px;
}

/* ===== MESSAGE BOX ===== */
QMessageBox {
    background-color: #18181B;
}
QMessageBox QLabel {
    color: #FFFFFF;
}
"""


def apply_dark_theme(app: QApplication):
    """Aplica el tema oscuro estilo Windows 11 Fluent con paleta Gris Slate y acento Verde Verdant."""
    app.setStyle("Fusion")

    # Paleta de colores Qt
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,          QColor("#18181B"))
    palette.setColor(QPalette.ColorRole.WindowText,      QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Base,            QColor("#121215"))
    palette.setColor(QPalette.ColorRole.AlternateBase,   QColor("#18181B"))
    palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor("#18181B"))
    palette.setColor(QPalette.ColorRole.ToolTipText,     QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Text,            QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Button,          QColor("#18181B"))
    palette.setColor(QPalette.ColorRole.ButtonText,      QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.BrightText,      QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Highlight,       QColor("#22C55E"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Link,            QColor("#22C55E"))
    palette.setColor(QPalette.ColorRole.LinkVisited,     QColor("#16A34A"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,       QColor("#71717A"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#71717A"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#71717A"))

    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
