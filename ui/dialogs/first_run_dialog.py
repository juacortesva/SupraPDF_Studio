"""
Diálogo de primer inicio para selección de tema visual en SupraPDF Studio Onyx (Sprint 10 - F15 / DEC-014).
Permite al usuario elegir entre Tema Oscuro (Onyx) y Tema Claro en el primer arranque de la suite.
"""
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSettings, QSize
import qtawesome as qta

from utils.theme import theme_manager, get_icon, TOOL_COLORS, get_resolved_theme

ACCENT = TOOL_COLORS.get("ai_assistant", "#22C55E")  # Verde Verdant / Onyx


class ThemeSelectionCard(QFrame):
    """Tarjeta interactiva seleccionable para una opción de tema visual."""

    clicked = Signal(str)

    def __init__(
        self,
        theme_key: str,
        title: str,
        description: str,
        icon_name: str,
        icon_color: str,
        recommended: bool = False,
        parent: Optional[QFrame] = None
    ):
        super().__init__(parent)
        self.theme_key = theme_key
        self._selected = False
        self._recommended = recommended
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        # Fila superior: Icono + Título + Badge Recomendado
        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(get_icon(icon_name, color=icon_color).pixmap(28, 28))
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        top_row.addWidget(self.icon_lbl)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 11pt; font-weight: 700; background: transparent; border: none;")
        title_box.addWidget(self.title_lbl)

        if recommended:
            self.badge = QLabel(" RECOMENDADO ")
            self.badge.setStyleSheet(f"""
                background-color: #122B24;
                border: 1px solid {ACCENT};
                border-radius: 4px;
                color: #86EFAC;
                font-size: 7.5pt;
                font-weight: 700;
                padding: 2px 6px;
            """)
            top_row.addLayout(title_box, 1)
            top_row.addWidget(self.badge)
        else:
            top_row.addLayout(title_box, 1)

        # Radio indicador circular a la derecha
        self.radio_icon = QLabel()
        self.radio_icon.setStyleSheet("background: transparent; border: none;")
        top_row.addWidget(self.radio_icon)

        layout.addLayout(top_row)

        # Descripción detallada
        self.desc_lbl = QLabel(description)
        self.desc_lbl.setWordWrap(True)
        self.desc_lbl.setStyleSheet("font-size: 9pt; color: #94A3B8; line-height: 1.4; background: transparent; border: none;")
        layout.addWidget(self.desc_lbl)

        self.update_style()

    def set_selected(self, selected: bool):
        self._selected = selected
        self.update_style()

    def is_selected(self) -> bool:
        return self._selected

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.theme_key)
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self.theme_key)
        else:
            super().keyPressEvent(event)

    def update_style(self):
        is_dark_active = get_resolved_theme() == "dark"
        if self._selected:
            bdr_color = ACCENT
            bg_color = "#122B24" if is_dark_active else "#ECFDF5"
            radio_color = ACCENT
            radio_icon_name = "fa5s.dot-circle"
            title_color = "#FFFFFF" if is_dark_active else "#065F46"
        else:
            bdr_color = "#374151" if is_dark_active else "#E5E7EB"
            bg_color = "#1F2937" if is_dark_active else "#F9FAFB"
            radio_color = "#9CA3AF" if is_dark_active else "#94A3B8"
            radio_icon_name = "fa5s.circle"
            title_color = "#F3F4F6" if is_dark_active else "#111827"

        self.setStyleSheet(f"""
            ThemeSelectionCard {{
                background-color: {bg_color};
                border: 2px solid {bdr_color};
                border-radius: 12px;
            }}
            ThemeSelectionCard:hover {{
                border-color: {ACCENT};
            }}
        """)
        self.title_lbl.setStyleSheet(f"color: {title_color}; font-size: 11pt; font-weight: 700; background: transparent; border: none;")
        self.radio_icon.setPixmap(get_icon(radio_icon_name, color=radio_color).pixmap(18, 18))


class FirstRunDialog(QDialog):
    """
    Diálogo modal de bienvenida y selector de tema visual inicial (DEC-014 / Requisito F15).
    Se dispara únicamente en el primer arranque de SupraPDF Studio Onyx.
    """

    def __init__(self, parent: Optional[QDialog] = None):
        super().__init__(parent)
        self.setWindowTitle("Bienvenido a SupraPDF Studio Onyx")
        self.setFixedSize(620, 520)
        self.setModal(True)
        self._selected_theme = "dark"  # Modo oscuro Onyx por defecto recomendado

        self._setup_ui()
        self._apply_current_selection()

    def _setup_ui(self):
        is_dark = get_resolved_theme() == "dark"
        dialog_bg = "#111827" if is_dark else "#FFFFFF"
        title_color = "#FFFFFF" if is_dark else "#111827"
        subtitle_color = "#9CA3AF" if is_dark else "#4B5563"

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {dialog_bg};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(20)

        # ── 1. Cabecera con Logotipo y Saludo ──
        header_layout = QVBoxLayout()
        header_layout.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(12)

        icon_brand = QLabel()
        icon_brand.setPixmap(get_icon("fa5s.gem", color=ACCENT).pixmap(30, 30))
        icon_brand.setStyleSheet("background: transparent; border: none;")
        title_row.addWidget(icon_brand)

        title_lbl = QLabel("Bienvenido a SupraPDF Studio Onyx")
        title_lbl.setStyleSheet(f"font-size: 16pt; font-weight: 800; color: {title_color}; background: transparent; border: none;")
        title_row.addWidget(title_lbl)
        title_row.addStretch()
        header_layout.addLayout(title_row)

        subtitle_lbl = QLabel("100% Offline, Rápido y Privado. Selecciona tu preferencia visual para comenzar:")
        subtitle_lbl.setWordWrap(True)
        subtitle_lbl.setStyleSheet(f"font-size: 10pt; color: {subtitle_color}; background: transparent; border: none;")
        header_layout.addWidget(subtitle_lbl)

        layout.addLayout(header_layout)

        # ── 2. Tarjetas de Selección de Tema ──
        cards_layout = QVBoxLayout()
        cards_layout.setSpacing(14)

        # Tarjeta Tema Oscuro (Onyx)
        self.card_dark = ThemeSelectionCard(
            theme_key="dark",
            title="Tema Oscuro (Recomendado)",
            description="Paleta profunda esmeralda de alto contraste (#111827 / #22C55E). Ideal para sesiones de trabajo prolongadas y mínima fatiga ocular.",
            icon_name="fa5s.moon",
            icon_color=ACCENT,
            recommended=True,
            parent=self
        )
        self.card_dark.clicked.connect(self._on_theme_card_clicked)
        cards_layout.addWidget(self.card_dark)

        # Tarjeta Tema Claro
        self.card_light = ThemeSelectionCard(
            theme_key="light",
            title="Tema Claro",
            description="Paleta luminosa y limpia de alta legibilidad (#FFFFFF / #16A34A). Óptima para entornos iluminados y lectura documental diurna.",
            icon_name="fa5s.sun",
            icon_color="#F59E0B",
            recommended=False,
            parent=self
        )
        self.card_light.clicked.connect(self._on_theme_card_clicked)
        cards_layout.addWidget(self.card_light)

        layout.addLayout(cards_layout)

        layout.addStretch()

        # ── 3. Botón de Acción Principal ──
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(0)

        self.btn_confirm = QPushButton("Comenzar a usar SupraPDF Studio")
        self.btn_confirm.setMinimumHeight(44)
        self.btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_confirm.setIcon(get_icon("fa5s.arrow-right", color="#FFFFFF"))
        self.btn_confirm.setIconSize(QSize(16, 16))
        self.btn_confirm.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: none;
                border-radius: 8px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 11pt;
                font-weight: 700;
                padding: 10px 24px;
            }}
            QPushButton:hover {{
                background-color: #16A34A;
            }}
            QPushButton:pressed {{
                background-color: #15803D;
            }}
        """)
        self.btn_confirm.clicked.connect(self._on_confirm_clicked)
        btn_layout.addWidget(self.btn_confirm)

        layout.addLayout(btn_layout)

    def _on_theme_card_clicked(self, theme_key: str):
        self._selected_theme = theme_key
        self._apply_current_selection()

    def _apply_current_selection(self):
        self.card_dark.set_selected(self._selected_theme == "dark")
        self.card_light.set_selected(self._selected_theme == "light")

    def _on_confirm_clicked(self):
        """Aplica el tema seleccionado, persiste first_run_completed y cierra."""
        # 1. Aplicar el tema seleccionado de inmediato
        theme_manager.set_theme(self._selected_theme)

        # 2. Persistir en QSettings
        settings = QSettings("SupraPDF", "SupraPDF_Studio")
        settings.setValue("general/first_run_completed", True)
        settings.setValue("general/theme", self._selected_theme)
        settings.setValue("theme", self._selected_theme)
        settings.sync()

        self.accept()

    def get_selected_theme(self) -> str:
        """Retorna el tema seleccionado actualmente ('dark' o 'light')."""
        return self._selected_theme

    def select_theme(self, theme_key: str):
        """Establece programáticamente la selección del tema."""
        if theme_key in ("dark", "light"):
            self._selected_theme = theme_key
            self._apply_current_selection()


def is_first_run() -> bool:
    """Consulta en QSettings si el primer inicio está pendiente."""
    settings = QSettings("SupraPDF", "SupraPDF_Studio")
    val = settings.value("general/first_run_completed", False)
    if isinstance(val, str):
        return val.lower() not in ("true", "1", "yes")
    return not bool(val)


def set_first_run_completed(completed: bool = True):
    """Marca en QSettings el estado de finalización del primer inicio."""
    settings = QSettings("SupraPDF", "SupraPDF_Studio")
    settings.setValue("general/first_run_completed", completed)
    settings.sync()
