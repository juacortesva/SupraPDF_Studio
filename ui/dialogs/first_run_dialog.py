"""
Diálogo de primer inicio para selección de idioma y tema visual en SupraPDF Studio Onyx (Sprint 10 - F15 / DEC-014).
Permite al usuario configurar su idioma (6 idiomas) y elegir entre Tema Oscuro (Onyx) y Tema Claro
en el primer arranque de la suite, con reactividad en tiempo real y paleta Onyx estricta.
"""
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSizePolicy, QComboBox, QWidget
)
from PySide6.QtCore import Qt, Signal, QSettings, QSize
import qtawesome as qta

from utils.theme import theme_manager, get_icon, TOOL_COLORS, get_resolved_theme
from core.i18n import tr, i18n
from core.settings_manager import settings_manager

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
        self._icon_name = icon_name
        self._icon_color = icon_color
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(125)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(8)

        # Fila superior: Icono + Título + Badge Recomendado
        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(get_icon(icon_name, color=icon_color).pixmap(26, 26))
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        top_row.addWidget(self.icon_lbl)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 11pt; font-weight: 700; background: transparent; border: none;")
        title_box.addWidget(self.title_lbl)

        if recommended:
            self.badge = QLabel(tr("first_run.badge_recommended", " RECOMENDADO "))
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
        self.desc_lbl.setStyleSheet("font-size: 9pt; color: #A1A1AA; line-height: 1.4; background: transparent; border: none;")
        layout.addWidget(self.desc_lbl)

        self.update_style()

    def set_texts(self, title: str, description: str, badge_text: Optional[str] = None):
        """Actualiza dinámicamente los textos de la tarjeta para i18n."""
        self.title_lbl.setText(title)
        self.desc_lbl.setText(description)
        if self._recommended and hasattr(self, "badge") and badge_text:
            self.badge.setText(badge_text)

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
            desc_color = "#D1D5DB" if is_dark_active else "#047857"
        else:
            bdr_color = "#27272A" if is_dark_active else "#E5E7EB"
            bg_color = "#18181B" if is_dark_active else "#F9FAFB"
            radio_color = "#71717A" if is_dark_active else "#9CA3AF"
            radio_icon_name = "fa5s.circle"
            title_color = "#F4F4F5" if is_dark_active else "#18181B"
            desc_color = "#A1A1AA" if is_dark_active else "#52525B"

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
        self.desc_lbl.setStyleSheet(f"color: {desc_color}; font-size: 9pt; line-height: 1.4; background: transparent; border: none;")
        self.radio_icon.setPixmap(get_icon(radio_icon_name, color=radio_color).pixmap(18, 18))


class FirstRunDialog(QDialog):
    """
    Diálogo modal de bienvenida, configuración de idioma y selector de tema visual (DEC-014 / Requisito F15).
    Se dispara únicamente en el primer arranque de SupraPDF Studio Onyx.
    """

    SUPPORTED_LANGUAGES = [
        ("es", "Español"),
        ("en", "English"),
        ("fr", "Français"),
        ("pt", "Português"),
        ("ru", "Русский"),
        ("zh", "简体中文"),
    ]

    def __init__(self, parent: Optional[QDialog] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("first_run.dialog_title", "Bienvenido a SupraPDF Studio Onyx"))
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFixedSize(620, 580)
        self.setModal(True)
        self._drag_pos = None
        self._selected_theme = "dark"  # Modo oscuro Onyx por defecto recomendado

        self._setup_ui()
        self._apply_current_selection()
        i18n.language_changed.connect(self.retranslate_ui)

    def _setup_ui(self):
        is_dark = get_resolved_theme() == "dark"
        dialog_bg = "#121212" if is_dark else "#FFFFFF"
        title_color = "#FFFFFF" if is_dark else "#18181B"
        subtitle_color = "#A1A1AA" if is_dark else "#52525B"
        card_border = "#27272A" if is_dark else "#E5E7EB"
        ctrl_bg = "#18181B" if is_dark else "#F9FAFB"

        self.setStyleSheet(f"""
            FirstRunDialog {{
                background-color: {dialog_bg};
                border: 1px solid {card_border};
            }}
        """)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── Barra de título personalizada Frameless (38px) ──
        self.title_bar = QFrame(self)
        self.title_bar.setFixedHeight(38)
        self.title_bar.setStyleSheet(f"""
            QFrame {{
                background-color: {dialog_bg};
                border: none;
                border-bottom: 1px solid {card_border};
            }}
        """)
        tb_layout = QHBoxLayout(self.title_bar)
        tb_layout.setContentsMargins(14, 0, 8, 0)
        tb_layout.setSpacing(8)

        self.icon_title = QLabel()
        self.icon_title.setPixmap(get_icon("fa5s.gem", color=ACCENT).pixmap(16, 16))
        self.icon_title.setStyleSheet("background: transparent; border: none;")
        tb_layout.addWidget(self.icon_title)

        self.lbl_window_title = QLabel(tr("first_run.dialog_title", "Bienvenido a SupraPDF Studio Onyx"))
        self.lbl_window_title.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #A1A1AA; background: transparent; border: none;")
        tb_layout.addWidget(self.lbl_window_title)

        tb_layout.addStretch()

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.setIcon(get_icon("fa5s.times", color="#A1A1AA"))
        self.btn_close.setIconSize(QSize(13, 13))
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip(tr("common.close", "Cerrar"))
        self.btn_close.setStyleSheet("""
            QPushButton {{
                background: transparent;
                border: none;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: #EF4444;
            }}
        """)
        self.btn_close.clicked.connect(self.reject)
        tb_layout.addWidget(self.btn_close)

        root_layout.addWidget(self.title_bar)

        # ── Contenedor principal de contenidos ──
        content_widget = QWidget(self)
        content_widget.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(32, 20, 32, 24)
        layout.setSpacing(14)

        # ── 1. Cabecera con Logotipo y Saludo ──
        header_layout = QVBoxLayout()
        header_layout.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(12)

        icon_brand = QLabel()
        icon_brand.setPixmap(get_icon("fa5s.gem", color=ACCENT).pixmap(30, 30))
        icon_brand.setStyleSheet("background: transparent; border: none;")
        title_row.addWidget(icon_brand)

        self.title_lbl = QLabel(tr("first_run.title", "Bienvenido a SupraPDF Studio Onyx"))
        self.title_lbl.setStyleSheet(f"font-size: 15pt; font-weight: 800; color: {title_color}; background: transparent; border: none;")
        title_row.addWidget(self.title_lbl)
        title_row.addStretch()
        header_layout.addLayout(title_row)

        self.subtitle_lbl = QLabel(tr("first_run.subtitle", "100% Offline, Rápido y Privado. Configura tu idioma y preferencia visual para comenzar:"))
        self.subtitle_lbl.setWordWrap(True)
        self.subtitle_lbl.setStyleSheet(f"font-size: 9.5pt; color: {subtitle_color}; background: transparent; border: none;")
        header_layout.addWidget(self.subtitle_lbl)

        layout.addLayout(header_layout)

        # ── 2. Selector de Idioma (6 idiomas oficiales) ──
        lang_card = QFrame()
        lang_card.setStyleSheet(f"""
            QFrame {{
                background-color: {ctrl_bg};
                border: 1px solid {card_border};
                border-radius: 10px;
            }}
        """)
        lang_layout = QHBoxLayout(lang_card)
        lang_layout.setContentsMargins(16, 10, 16, 10)
        lang_layout.setSpacing(12)

        icon_lang = QLabel()
        icon_lang.setPixmap(get_icon("fa5s.globe", color=ACCENT).pixmap(20, 20))
        icon_lang.setStyleSheet("background: transparent; border: none;")
        lang_layout.addWidget(icon_lang)

        self.lbl_lang = QLabel(tr("first_run.language_label", "Idioma del Sistema:"))
        self.lbl_lang.setStyleSheet(f"font-size: 9.5pt; font-weight: 600; color: {title_color}; background: transparent; border: none;")
        lang_layout.addWidget(self.lbl_lang)

        lang_layout.addStretch()

        self.combo_lang = QComboBox()
        self.combo_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        for code, name in self.SUPPORTED_LANGUAGES:
            self.combo_lang.addItem(name, code)

        current_lang = i18n.get_current_language()
        for idx, (code, _) in enumerate(self.SUPPORTED_LANGUAGES):
            if code == current_lang:
                self.combo_lang.setCurrentIndex(idx)
                break

        self.combo_lang.currentIndexChanged.connect(self._on_language_changed)
        self._update_combo_style()
        lang_layout.addWidget(self.combo_lang)

        layout.addWidget(lang_card)

        # ── 3. Sección de Tema Visual ──
        self.lbl_theme_section = QLabel(tr("first_run.theme_label", "Tema Visual:"))
        self.lbl_theme_section.setStyleSheet(f"font-size: 9.5pt; font-weight: 700; color: {title_color}; background: transparent; border: none;")
        layout.addWidget(self.lbl_theme_section)

        cards_layout = QVBoxLayout()
        cards_layout.setSpacing(10)

        # Tarjeta Tema Oscuro (Onyx)
        self.card_dark = ThemeSelectionCard(
            theme_key="dark",
            title=tr("first_run.theme_dark_title", "Tema Oscuro (Recomendado)"),
            description=tr(
                "first_run.theme_dark_desc",
                "Paleta oscura de alto contraste optimizada para reducir la fatiga visual en sesiones prolongadas."
            ),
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
            title=tr("first_run.theme_light_title", "Tema Claro"),
            description=tr(
                "first_run.theme_light_desc",
                "Paleta clara y luminosa óptima para entornos iluminados y lectura documental extendida."
            ),
            icon_name="fa5s.sun",
            icon_color="#A1A1AA",
            recommended=False,
            parent=self
        )
        self.card_light.clicked.connect(self._on_theme_card_clicked)
        cards_layout.addWidget(self.card_light)

        layout.addLayout(cards_layout)

        layout.addStretch()

        # ── 4. Botón de Acción Principal ──
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(0)

        self.btn_confirm = QPushButton(tr("first_run.btn_confirm", "Comenzar a usar SupraPDF Studio"))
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
        root_layout.addWidget(content_widget)

    def _update_combo_style(self):
        is_dark = get_resolved_theme() == "dark"
        bg_col = "#18181B" if is_dark else "#FFFFFF"
        bdr_col = "#27272A" if is_dark else "#D1D5DB"
        txt_col = "#FFFFFF" if is_dark else "#18181B"
        self.combo_lang.setStyleSheet(f"""
            QComboBox {{
                background-color: {bg_col};
                border: 1px solid {bdr_col};
                border-radius: 6px;
                color: {txt_col};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9.5pt;
                font-weight: 600;
                padding: 5px 12px;
                min-width: 140px;
            }}
            QComboBox:hover {{
                border-color: {ACCENT};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 20px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {bg_col};
                border: 1px solid {bdr_col};
                color: {txt_col};
                selection-background-color: {ACCENT};
                selection-color: #FFFFFF;
                padding: 4px;
            }}
        """)

    def _on_language_changed(self, index: int):
        """Aplica reactivamente el cambio de idioma a toda la ventana."""
        lang_code = self.combo_lang.itemData(index)
        if lang_code and lang_code != i18n.get_current_language():
            i18n.set_language(lang_code)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            wh = self.windowHandle()
            if wh is not None and hasattr(wh, "startSystemMove"):
                wh.startSystemMove()
                event.accept()
                return
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if hasattr(self, "_drag_pos") and self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def retranslate_ui(self, lang_code: Optional[str] = None):
        """Actualiza dinámicamente los textos de la interfaz al cambiar de idioma."""
        self.setWindowTitle(tr("first_run.dialog_title", "Bienvenido a SupraPDF Studio Onyx"))
        if hasattr(self, "lbl_window_title"):
            self.lbl_window_title.setText(tr("first_run.dialog_title", "Bienvenido a SupraPDF Studio Onyx"))
        if hasattr(self, "btn_close"):
            self.btn_close.setToolTip(tr("common.close", "Cerrar"))
        self.title_lbl.setText(tr("first_run.title", "Bienvenido a SupraPDF Studio Onyx"))
        self.subtitle_lbl.setText(tr("first_run.subtitle", "100% Offline, Rápido y Privado. Configura tu idioma y preferencia visual para comenzar:"))
        self.lbl_lang.setText(tr("first_run.language_label", "Idioma del Sistema:"))
        self.lbl_theme_section.setText(tr("first_run.theme_label", "Tema Visual:"))

        self.card_dark.set_texts(
            title=tr("first_run.theme_dark_title", "Tema Oscuro (Recomendado)"),
            description=tr(
                "first_run.theme_dark_desc",
                "Paleta oscura de alto contraste optimizada para reducir la fatiga visual en sesiones prolongadas."
            ),
            badge_text=tr("first_run.badge_recommended", " RECOMENDADO ")
        )
        self.card_light.set_texts(
            title=tr("first_run.theme_light_title", "Tema Claro"),
            description=tr(
                "first_run.theme_light_desc",
                "Paleta clara y luminosa óptima para entornos iluminados y lectura documental extendida."
            )
        )
        self.btn_confirm.setText(tr("first_run.btn_confirm", "Comenzar a usar SupraPDF Studio"))

    def _on_theme_card_clicked(self, theme_key: str):
        self._selected_theme = theme_key
        self._apply_current_selection()

    def _apply_current_selection(self):
        self.card_dark.set_selected(self._selected_theme == "dark")
        self.card_light.set_selected(self._selected_theme == "light")

    def _on_confirm_clicked(self):
        """Aplica el tema seleccionado, persiste first_run_completed, idioma y cierra."""
        # 1. Aplicar el tema seleccionado de inmediato
        theme_manager.set_theme(self._selected_theme)

        # 2. Persistir idioma seleccionado
        selected_lang = self.combo_lang.currentData() or i18n.get_current_language()
        settings_manager.set("language", selected_lang)
        settings_manager.set("theme", self._selected_theme)
        settings_manager.save()

        # 3. Persistir en QSettings
        settings = QSettings("SupraPDF", "SupraPDF_Studio")
        settings.setValue("general/first_run_completed", True)
        settings.setValue("general/theme", self._selected_theme)
        settings.setValue("theme", self._selected_theme)
        settings.setValue("general/language", selected_lang)
        settings.setValue("language", selected_lang)
        settings.sync()

        self.accept()

    def get_selected_theme(self) -> str:
        """Retorna el tema seleccionado actualmente ('dark' o 'light')."""
        return self._selected_theme

    def get_selected_language(self) -> str:
        """Retorna el código de idioma seleccionado actualmente en el combo."""
        return self.combo_lang.currentData() or i18n.get_current_language()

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
