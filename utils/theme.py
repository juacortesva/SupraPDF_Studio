"""
Motor de Temas Multi-Paleta para SupraPDF Studio (v1.0.2 Verdant).
Soporte completo para temas:
  - Dark (Predeterminado - Verdant Slate)
  - Light (Limpio - Light Clean con acento Verde Verdant #22C55E)
  - System (Detección dinámica de Windows mediante registro/QStyle)
"""
import os
import sys
import weakref
from pathlib import Path
from dataclasses import dataclass
from PySide6.QtWidgets import (
    QApplication, QToolTip, QComboBox, QFrame,
    QStyledItemDelegate, QStyleOptionViewItem, QStyle,
)
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt, QObject, Signal, QEvent

COLOR_ACCENT = "#22C55E"
ACCENT_COLOR = "#22C55E"
RELEASE_CODENAME = "Onyx"


@dataclass(frozen=True)
class ThemeTokens:
    bg_app: str          # #121215 (Dark) / #F8FAFC (Light)
    bg_card: str         # #18181B (Dark) / #FFFFFF (Light)
    bg_input: str        # #18181B (Dark) / #FFFFFF (Light)
    bg_table: str        # #18181B (Dark) / #FFFFFF (Light)
    bg_table_alt: str    # #1E1E22 (Dark) / #F1F5F9 (Light)
    bg_table_header: str # #27272A (Dark) / #E2E8F0 (Light)
    text_primary: str    # #F8FAFC (Dark) / #0F172A (Light)
    text_secondary: str  # #94A3B8 (Dark) / #475569 (Light)
    text_muted: str      # #64748B (Dark) / #94A3B8 (Light)
    border_subtle: str   # #27272A (Dark) / #E2E8F0 (Light)
    accent: str          # #22C55E (Dark) / #16A34A (Light)


DARK_TOKENS = ThemeTokens(
    bg_app="#121215",
    bg_card="#18181B",
    bg_input="#18181B",
    bg_table="#18181B",
    bg_table_alt="#1E1E22",
    bg_table_header="#27272A",
    text_primary="#F8FAFC",
    text_secondary="#94A3B8",
    text_muted="#64748B",
    border_subtle="#27272A",
    accent="#22C55E",
)

LIGHT_TOKENS = ThemeTokens(
    bg_app="#F8FAFC",
    bg_card="#FFFFFF",
    bg_input="#FFFFFF",
    bg_table="#FFFFFF",
    bg_table_alt="#F1F5F9",
    bg_table_header="#E2E8F0",
    text_primary="#0F172A",
    text_secondary="#475569",
    text_muted="#94A3B8",
    border_subtle="#E2E8F0",
    accent="#16A34A",
)


def get_tooltip_colors(mode: str = None) -> tuple[str, str, str]:
    """
    Retorna (fondo, texto, borde) del tooltip para el modo indicado.
    Fuente única compartida por el QSS global, la QPalette y el tooltip propio (utils/tooltip.py).
    """
    resolved = get_resolved_theme() if mode is None else resolve_theme(mode)
    if resolved == "light":
        return "#FFFFFF", "#0F172A", "#CBD5E1"
    return "#18181B", "#F8FAFC", "#27272A"


def get_theme_tokens(mode: str = None) -> ThemeTokens:
    """Retorna los tokens semánticos correspondientes al modo especificado ('dark' o 'light')."""
    if mode is None:
        resolved = get_resolved_theme()
    else:
        resolved = resolve_theme(mode)
    return DARK_TOKENS if resolved == "dark" else LIGHT_TOKENS

# Paleta Oscura (Verdant Slate)
DARK_PALETTE = {
    "bg_root":          "#121215",
    "bg_primary":       "#18181B",
    "bg_secondary":     "#1E1E22",
    "bg_tertiary":      "#27272A",
    "bg_input":         "#121215",
    "bg_hover":         "#27272A",

    "surface_bg":       "#18181B",
    "card_bg":          "#1E1E22",
    "card_border":      "#27272A",
    "menu_bg":          "#1E1E22",
    "menu_border":      "#27272A",
    "menu_item_selected_bg":   "#143D2A",
    "menu_item_selected_text": "#22C55E",

    "accent_primary":   "#22C55E",
    "accent_hover":     "#16A34A",
    "accent_pressed":   "#15803D",
    "accent_secondary": "#10B981",

    "text_primary":     "#FFFFFF",
    "text_secondary":   "#94A3B8",
    "text_disabled":    "#71717A",

    "border":           "#27272A",
    "border_focus":     "#22C55E",
    "divider":          "#27272A",

    "success":          "#22C55E",
    "warning":          "#F59E0B",
    "error":            "#EF4444",

    "sidebar_bg":       "#18181B",
    "sidebar_active":   "#22C55E",
    "sidebar_hover":    "#27272A",
    "header_top_bg":    "#121215",
    "header_bot_bg":    "#18181B",
}

# Paleta Clara (Light Clean)
LIGHT_PALETTE = {
    "bg_root":          "#F1F5F9",
    "bg_primary":       "#F8FAFC",
    "bg_secondary":     "#FFFFFF",
    "bg_tertiary":      "#F1F5F9",
    "bg_input":         "#FFFFFF",
    "bg_hover":         "#E2E8F0",

    "surface_bg":       "#FFFFFF",
    "card_bg":          "#FFFFFF",
    "card_border":      "#CBD5E1",
    "menu_bg":          "#FFFFFF",
    "menu_border":      "#CBD5E1",
    "menu_item_selected_bg":   "#DCFCE7",
    "menu_item_selected_text": "#15803D",

    "accent_primary":   "#22C55E",
    "accent_hover":     "#16A34A",
    "accent_pressed":   "#15803D",
    "accent_secondary": "#0891B2",

    "text_primary":     "#111827",
    "text_secondary":   "#4B5563",
    "text_disabled":    "#9CA3AF",

    "border":           "#D1D5DB",
    "border_focus":     "#22C55E",
    "divider":          "#D1D5DB",

    "success":          "#22C55E",
    "warning":          "#0284C7",
    "error":            "#EF4444",

    "sidebar_bg":       "#FFFFFF",
    "sidebar_active":   "#22C55E",
    "sidebar_hover":    "#F1F5F9",
    "header_top_bg":    "#F8FAFC",
    "header_bot_bg":    "#FFFFFF",
}

THEMES = {
    "dark": DARK_PALETTE,
    "light": LIGHT_PALETTE,
}

# Diccionario mutable COLORS que refleja el tema actual
COLORS = dict(DARK_PALETTE)

# Paleta corporativa unificada por herramienta
TOOL_COLORS = {
    "home":         "#22C55E",
    "viewer":       "#22C55E",
    "visor":        "#22C55E",
    "merge":        "#22C55E",
    "split":        "#22C55E",
    "compress":     "#22C55E",
    "security":     "#22C55E",
    "repair":       "#22C55E",
    "reparar":      "#22C55E",
    "organize":     "#22C55E",
    "convert":      "#22C55E",
    "editor":           "#22C55E",
    "image_extractor":  "#22C55E",
    "ocr":              "#22C55E",
    "traductor":    "#22C55E",
    "history":      "#64748B",
    "ai_assistant": "#22C55E",
    "ai":           "#22C55E",
    "metadata":     "#22C55E",
    "metadatos":    "#22C55E",
    "compare":      "#8B5CF6",
    "comparar":     "#8B5CF6",
    "settings":     "#22C55E",
}


class ThemeManager(QObject):
    """Gestor reactivo de señales de tema."""
    theme_changed = Signal(str)  # Emite el modo resuelto ('dark' o 'light')

    @property
    def current_palette(self) -> dict:
        return DARK_PALETTE if get_resolved_theme() == "dark" else LIGHT_PALETTE

    @property
    def is_dark(self) -> bool:
        return get_resolved_theme() == "dark"

    @property
    def tokens(self) -> ThemeTokens:
        return get_theme_tokens(get_resolved_theme())

    def set_theme(self, mode: str, app=None):
        """Establece y aplica el tema activo ('dark', 'light' o 'system')."""
        set_current_theme(mode, app)


theme_manager = ThemeManager()
_CURRENT_THEME_SETTING = "dark"
_CURRENT_RESOLVED_THEME = "dark"
_STYLESHEET_CACHE: dict[str, str] = {}
_ICON_CACHE: dict[tuple, object] = {}
_COMBO_POPUP_FILTER: object = None


def detect_system_theme() -> str:
    """Detecta si Windows está en modo oscuro o claro consultando el registro del sistema."""
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            )
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            winreg.CloseKey(key)
            return "light" if val == 1 else "dark"
        except Exception:
            pass
    return "dark"


def resolve_theme(mode: str) -> str:
    """Resuelve el modo de tema ('system' -> 'dark' o 'light')."""
    if mode == "system":
        return detect_system_theme()
    return mode if mode in ("dark", "light") else "dark"


def get_current_theme() -> str:
    """Retorna la configuración actual del tema ('dark', 'light' o 'system')."""
    return _CURRENT_THEME_SETTING


def get_resolved_theme() -> str:
    """Retorna el tema resuelto ('dark' o 'light')."""
    return _CURRENT_RESOLVED_THEME


def get_tool_color(tool_key: str) -> str:
    """Retorna el color hexadecimal asignado a una herramienta."""
    return TOOL_COLORS.get(tool_key, COLORS["accent_primary"])


def get_icon(name: str, color: str = None, **kwargs):
    """Retorna un QIcon profesional usando qtawesome con caché en memoria por tema/color."""
    import qtawesome as qta
    if color is None:
        color = COLORS["text_secondary"]
    cache_key = None
    if QApplication.instance() is not None:
        try:
            cache_key = (name, color, tuple(sorted(kwargs.items())))
            cached = _ICON_CACHE.get(cache_key)
            if cached is not None:
                return cached
        except TypeError:
            cache_key = None
    icon = qta.icon(name, color=color, **kwargs)
    if cache_key is not None:
        if len(_ICON_CACHE) > 512:
            _ICON_CACHE.clear()
        _ICON_CACHE[cache_key] = icon
    return icon


class _NoFocusComboItemDelegate(QStyledItemDelegate):
    """Elimina el rectángulo de foco residual (PE_FrameFocusRect) en desplegables QComboBox."""

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        opt.state &= ~QStyle.StateFlag.State_HasFocus
        super().paint(painter, opt, index)


def configure_combobox_popup(target) -> None:
    """
    Configura un QComboBox para integrarse con el popup flotante vectorial OnyxComboPopup:
      - Preserva _NoFocusComboItemDelegate (sin rectángulo de foco punteado).
      - Enlaza `hidePopup()` y `setPopupVisible(bool)` con OnyxComboPopup sin ciclos de referencia.
      - Garantiza que el filtro global de popups esté activo (idempotente).
    Seguro tanto en Windows nativo como en modo offscreen (pytest).
    """
    if target is None or not isinstance(target, QComboBox):
        return

    combo = target
    view = combo.view()
    if view is not None:
        if isinstance(view, QFrame):
            view.setFrameShape(QFrame.Shape.NoFrame)
        current_delegate = view.itemDelegate()
        if not isinstance(current_delegate, _NoFocusComboItemDelegate):
            cls_name = current_delegate.metaObject().className() if current_delegate is not None else ""
            if current_delegate is None or cls_name in (
                "QStyledItemDelegate",
                "QItemDelegate",
                "QComboBoxDelegate",
                "QComboMenuDelegate",
            ):
                view.setItemDelegate(_NoFocusComboItemDelegate(view))

    if not getattr(combo, "_onyx_popup_patched", False):
        combo_ref = weakref.ref(combo)

        def _hide_popup_wrapper() -> None:
            c = combo_ref()
            if c is None:
                return
            from ui.widgets.onyx_combo_popup import close_combobox_popup
            close_combobox_popup(c)
            QComboBox.hidePopup(c)

        def _set_popup_visible_wrapper(visible: bool) -> None:
            c = combo_ref()
            if c is None:
                return
            from ui.widgets.onyx_combo_popup import close_combobox_popup, open_combobox_popup
            if visible:
                if c.isEnabled() and not c.isEditable():
                    QComboBox.hidePopup(c)
                    open_combobox_popup(c)
                else:
                    QComboBox.showPopup(c)
            else:
                close_combobox_popup(c)
                QComboBox.hidePopup(c)

        combo.hidePopup = _hide_popup_wrapper
        combo.setPopupVisible = _set_popup_visible_wrapper
        combo._onyx_popup_patched = True

    combo.setProperty("_supra_popup_configured", True)

    app = QApplication.instance()
    if app is not None and _COMBO_POPUP_FILTER is None:
        install_combobox_popup_filter(app)


class ComboBoxPopupFilter(QObject):
    """Event filter global que conecta todos los QComboBox no editables al popup flotante OnyxComboPopup."""

    _WATCHED_EVENTS = (
        QEvent.Type.Polish,
        QEvent.Type.MouseButtonPress,
        QEvent.Type.MouseButtonDblClick,
        QEvent.Type.KeyPress,
        QEvent.Type.Hide,
        QEvent.Type.EnabledChange,
    )

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if event is None or obj is None:
            return False
        et = event.type()
        if et not in self._WATCHED_EVENTS:
            return False
        if isinstance(obj, QComboBox):
            if et == QEvent.Type.Polish or not obj.property("_supra_popup_configured"):
                configure_combobox_popup(obj)
            if et != QEvent.Type.Polish:
                from ui.widgets.onyx_combo_popup import handle_combobox_popup_event
                if handle_combobox_popup_event(obj, event):
                    return True
        return False


def install_combobox_popup_filter(app: QApplication = None):
    """Instala idempotentemente el filtro global de popups QComboBox sobre QApplication."""
    global _COMBO_POPUP_FILTER
    app = app or QApplication.instance()
    if app is None:
        return None
    try:
        import shiboken6
        if _COMBO_POPUP_FILTER is not None and shiboken6.isValid(_COMBO_POPUP_FILTER) and _COMBO_POPUP_FILTER.parent() is app:
            return _COMBO_POPUP_FILTER
    except Exception:
        pass
    _COMBO_POPUP_FILTER = ComboBoxPopupFilter(app)
    app.installEventFilter(_COMBO_POPUP_FILTER)
    return _COMBO_POPUP_FILTER


def configure_floating_menu(menu) -> None:
    """
    Configura un QMenu como ventana flotante translúcida y sin bordes Win32,
    eliminando el artefacto rectangular en las esquinas bajo el border-radius: 8px.
    """
    if menu is None:
        return
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    menu.setWindowFlags(
        menu.windowFlags()
        | Qt.WindowType.FramelessWindowHint
        | Qt.WindowType.NoDropShadowWindowHint
    )
    is_dark = get_resolved_theme() == "dark"
    bg_col = "#18181B" if is_dark else "#FFFFFF"
    bdr_col = "#27272A" if is_dark else "#CBD5E1"
    txt_col = "#FFFFFF" if is_dark else "#111827"
    sel_bg = "#143D2A" if is_dark else "#DCFCE7"
    sel_txt = "#22C55E" if is_dark else "#15803D"
    sep_col = "#27272A" if is_dark else "#CBD5E1"
    menu.setStyleSheet(f"""
        QMenu {{
            background-color: {bg_col};
            border: 1px solid {bdr_col};
            border-radius: 8px;
            padding: 6px;
            margin: 0px;
        }}
        QMenu::item {{
            background-color: transparent;
            color: {txt_col};
            padding: 6px 20px 6px 12px;
            border-radius: 6px;
            margin: 1px 2px;
            font-size: 9pt;
            font-weight: 500;
        }}
        QMenu::item:selected {{
            background-color: {sel_bg};
            color: {sel_txt};
        }}
        QMenu::separator {{
            height: 1px;
            background: {sep_col};
            margin: 4px 6px;
        }}
    """)


def get_accent_button_style(color_hex: str = "#22C55E") -> str:
    """Genera el estilo QSS para un botón de acción principal (Primary)."""
    hover_col = "#16A34A" if color_hex.upper() in ("#22C55E", "#10B981") else "#0891B2"
    pressed_col = "#15803D" if color_hex.upper() in ("#22C55E", "#10B981") else "#0E7490"
    is_dark = get_resolved_theme() == "dark"
    disabled_bg = "#143D2A" if is_dark else "#E2E8F0"
    disabled_border = "#143D2A" if is_dark else "#CBD5E1"
    disabled_col = "#527A60" if is_dark else "#94A3B8"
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
            background-color: {disabled_bg};
            border-color: {disabled_border};
            color: {disabled_col};
        }}
    """


def get_secondary_button_style() -> str:
    """Genera el estilo QSS para un botón secundario o de contorno (Secondary/Outline)."""
    return f"""
        QPushButton {{
            background-color: {COLORS['bg_secondary']};
            border: 1px solid {COLORS['border']};
            border-radius: 6px;
            color: {COLORS['text_primary']};
            font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            font-weight: 500;
            font-size: 13px;
            padding: 6px 16px;
            min-height: 34px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['bg_hover']};
            border-color: {COLORS['border_focus']};
            color: {COLORS['text_primary']};
        }}
        QPushButton:pressed {{
            background-color: {COLORS['bg_root']};
            border-color: {COLORS['border']};
        }}
        QPushButton:disabled {{
            background-color: {COLORS['bg_primary']};
            border-color: {COLORS['border']};
            color: {COLORS['text_disabled']};
        }}
    """


def get_tab_action_button_style(is_dark: bool = True) -> str:
    """Genera el estilo QSS para los botones/pestañas inferiores emergentes sin borde inferior (UX05)."""
    bg_col = "#064E3B" if is_dark else "#DCFCE7"
    bg_hover = "#047857" if is_dark else "#BBF7D0"
    bg_pressed = "#065F46" if is_dark else "#86EFAC"
    txt_col = "#FFFFFF" if is_dark else "#15803D"
    return f"""
        QPushButton.tab-action-btn, QPushButton[class~="tab-action-btn"] {{
            border-top: 1px solid #22C55E;
            border-left: 1px solid #22C55E;
            border-right: 1px solid #22C55E;
            border-bottom: none; /* Elimina la línea inferior para fusionar con la base */
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            border-bottom-left-radius: 0px;
            border-bottom-right-radius: 0px;
            background-color: {bg_col};
            color: {txt_col};
            padding: 6px 12px;
            min-width: 24px;
        }}
        QPushButton.tab-action-btn:hover, QPushButton[class~="tab-action-btn"]:hover {{
            background-color: {bg_hover};
            color: #FFFFFF;
        }}
        QPushButton.tab-action-btn:pressed, QPushButton[class~="tab-action-btn"]:pressed {{
            background-color: {bg_pressed};
        }}
    """


def get_ghost_button_style() -> str:
    """Genera el estilo QSS para un botón plano/icono (Ghost/Icon)."""
    return f"""
        QPushButton {{
            background-color: transparent;
            border: none;
            border-radius: 6px;
            color: {COLORS['text_secondary']};
            font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            font-weight: 500;
            font-size: 13px;
            padding: 6px 12px;
            min-height: 34px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['bg_hover']};
            color: {COLORS['text_primary']};
        }}
        QPushButton:pressed {{
            background-color: {COLORS['bg_root']};
            color: {COLORS['text_primary']};
        }}
        QPushButton:disabled {{
            color: {COLORS['text_disabled']};
        }}
    """


def get_theme_stylesheet(mode: str = "dark") -> str:
    """Genera y retorna la hoja de estilos QSS global parametrizada (con caché por tema resuelto)."""
    resolved = resolve_theme(mode)
    cached = _STYLESHEET_CACHE.get(resolved)
    if cached is not None:
        return cached
    p = DARK_PALETTE if resolved == "dark" else LIGHT_PALETTE
    qss = generate_stylesheet(p, mode=resolved)
    _STYLESHEET_CACHE[resolved] = qss
    return qss


def generate_stylesheet(p: dict, mode: str = None) -> str:
    """Genera la hoja de estilos QSS global parametrizada con una paleta concreta y tokens semánticos."""
    if mode is None:
        mode = "dark" if p.get("text_primary", "").upper() == "#FFFFFF" else "light"
    is_dark = mode == "dark"
    tokens = DARK_TOKENS if is_dark else LIGHT_TOKENS

    tooltip_bg, tooltip_text, tooltip_border = get_tooltip_colors(mode)

    from core.config import get_asset_path
    arrow_suffix = "dark" if is_dark else "light"
    chevron_up_url = Path(get_asset_path(f"icons/chevron_up_{arrow_suffix}.png")).as_posix()
    chevron_down_url = Path(get_asset_path(f"icons/chevron_down_{arrow_suffix}.png")).as_posix()
    spin_btn_bg = p["bg_secondary"]
    spin_btn_hover = p["bg_hover"]
    spin_btn_bdr = tokens.border_subtle

    return f"""/* ===== TOOLTIP ===== */
QToolTip {{
    background-color: {tooltip_bg} !important;
    color: {tooltip_text} !important;
    border: 1px solid {tooltip_border} !important;
    border-radius: 6px !important;
    padding: 5px 9px !important;
    font-size: 11px !important;
    font-weight: 500 !important;
}}

/* ===== GLOBAL ===== */
QWidget {{
    background-color: {p['bg_primary']};
    color: {p['text_primary']};
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 10pt;
    border: none;
    outline: none;
}}

QMainWindow {{
    background-color: {p['bg_primary']};
}}

QFrame#central_widget {{
    background-color: {p['bg_root']};
    border-radius: 14px;
    border: 1px solid {'#27272A' if is_dark else '#E2E8F0'};
}}
QFrame#central_widget[maximized="true"] {{
    background-color: {p['bg_root']};
    border-radius: 0px;
    border: none;
}}
QStackedWidget#main_stack {{
    background-color: {p['bg_primary']};
    border: none;
}}

/* ===== SEPARADORES HORIZONTALES Y VERTICALES ===== */
QFrame[frameShape="4"], QFrame[frameShape="5"], QFrame#separator {{
    background-color: {p['border']};
    color: {p['border']};
    border: none;
    max-height: 1px;
    min-height: 1px;
}}

/* ===== SCROLL AREA ===== */
QScrollArea {{
    background-color: transparent;
    border: none;
}}

/* ===== SCROLLBARS ===== */
QScrollBar:vertical {{
    background: {tokens.bg_app};
    width: 8px;
    border-radius: 4px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {p['bg_hover']};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {tokens.accent};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: {tokens.bg_app};
    height: 8px;
    border-radius: 4px;
    margin: 0;
}}
QScrollBar::handle:horizontal {{
    background: {p['bg_hover']};
    border-radius: 4px;
    min-width: 24px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {tokens.accent};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* ===== BOTONES ===== */
QPushButton {{
    background-color: {p['bg_secondary']};
    color: {p['text_primary']};
    border: 1px solid {p['border']};
    border-radius: 6px;
    padding: 4px 10px;
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 13px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {p['bg_hover']};
    border-color: {p['accent_primary']};
}}
QPushButton:pressed {{
    background-color: {p['bg_root']};
}}
QPushButton:disabled {{
    background-color: {p['bg_primary']};
    color: {p['text_disabled']};
    border-color: {p['border']};
}}

/* ===== BOTONES PESTAÑA INFERIOR / TAB ACTION (UX05) ===== */
QPushButton.tab-action-btn, QPushButton[class~="tab-action-btn"] {{
    border-top: 1px solid #22C55E;
    border-left: 1px solid #22C55E;
    border-right: 1px solid #22C55E;
    border-bottom: none; /* Elimina la línea inferior para fusionar con la base */
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    border-bottom-left-radius: 0px;
    border-bottom-right-radius: 0px;
    background-color: #064E3B;
    padding: 6px 12px;
    min-width: 24px;
}}
QPushButton.tab-action-btn:hover, QPushButton[class~="tab-action-btn"]:hover {{
    background-color: #047857;
}}

/* ===== INPUTS Y CAMPOS DE TEXTO ===== */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {tokens.bg_input};
    color: {tokens.text_primary};
    border: 1px solid {tokens.border_subtle};
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 10pt;
    selection-background-color: {tokens.accent};
    selection-color: #FFFFFF;
}}
QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
    border-color: {tokens.accent};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1.5px solid {tokens.accent};
    background-color: {tokens.bg_input};
}}
QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {{
    background-color: {tokens.bg_app};
    color: {tokens.text_muted};
    border-color: {tokens.border_subtle};
}}

/* ===== SPINBOX ARROWS ===== */
QSpinBox, QDoubleSpinBox {{
    padding-right: 22px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 18px;
    border-left: 1px solid {spin_btn_bdr};
    border-bottom: 1px solid {spin_btn_bdr};
    border-top-right-radius: 5px;
    background-color: {spin_btn_bg};
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 18px;
    border-left: 1px solid {spin_btn_bdr};
    border-bottom-right-radius: 5px;
    background-color: {spin_btn_bg};
}}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: {spin_btn_hover};
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url("{chevron_up_url}");
    width: 10px;
    height: 10px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url("{chevron_down_url}");
    width: 10px;
    height: 10px;
}}

/* ===== COMBOBOX ===== */
QComboBox {{
    background-color: {p['bg_input']};
    color: {p['text_primary']};
    border: 1px solid {p['border']};
    border-radius: 6px;
    padding: 6px 32px 6px 12px;
    font-size: 10pt;
    min-height: 24px;
}}
QComboBox:hover {{
    border-color: {p['accent_primary']};
}}
QComboBox:focus, QComboBox:on {{
    border: 1.5px solid {p['accent_primary']};
}}
QComboBox:disabled {{
    background-color: {tokens.bg_app};
    color: {p['text_disabled']};
    border: 1px solid {p['border']};
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 28px;
    border: none;
    border-left: none;
    background-color: transparent;
    margin-right: 2px;
}}
QComboBox::drop-down:hover,
QComboBox::drop-down:focus,
QComboBox::drop-down:on,
QComboBox::drop-down:disabled {{
    background-color: transparent;
    border: none;
    border-left: none;
}}
QComboBox::down-arrow {{
    image: url("{chevron_down_url}");
    width: 12px;
    height: 12px;
}}
QComboBox QAbstractItemView {{
    background-color: {p.get('menu_bg', p['bg_secondary'])};
    color: {p['text_primary']};
    border: 1px solid {p.get('menu_border', p['border'])};
    border-radius: 8px;
    selection-background-color: {p.get('menu_item_selected_bg', '#143D2A')};
    selection-color: {p.get('menu_item_selected_text', p['accent_primary'])};
    outline: 0px;
    padding: 4px;
}}
QComboBox QAbstractItemView::item {{
    background-color: transparent;
    border: none;
    outline: 0px;
    border-radius: 5px;
    padding: 5px 10px;
    min-height: 22px;
}}
QComboBox QAbstractItemView::item:selected {{
    background-color: {p.get('menu_item_selected_bg', '#143D2A')};
    color: {p.get('menu_item_selected_text', p['accent_primary'])};
    border: none;
    outline: 0px;
}}
QComboBox QAbstractItemView::item:focus {{
    border: none;
    outline: 0px;
}}

/* ===== CHECKBOX ===== */
QCheckBox {{
    background-color: transparent;
    border: none;
    spacing: 8px;
    color: {p['text_primary']};
    font-size: 10pt;
    padding: 2px 4px 2px 0px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {p['border']};
    border-radius: 4px;
    background-color: {p['bg_input']};
}}
QCheckBox::indicator:hover {{
    border-color: {p['accent_primary']};
}}
QCheckBox::indicator:checked {{
    background-color: {p['accent_primary']};
    border-color: {p['accent_primary']};
}}

/* ===== RADIO BUTTON ===== */
QRadioButton {{
    background-color: transparent;
    border: none;
    spacing: 8px;
    color: {p['text_primary']};
}}
QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 9px;
    border: 2px solid {p['border']};
    background-color: {p['bg_input']};
}}
QRadioButton::indicator:hover {{
    border-color: {p['accent_primary']};
}}
QRadioButton::indicator:checked {{
    background-color: {p['accent_primary']};
    border-color: {p['accent_primary']};
}}

/* ===== GROUP BOX ===== */
QGroupBox {{
    background-color: {p['bg_secondary']};
    border: 1px solid {p['border']};
    border-radius: 10px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: -1px;
    color: {p['accent_primary']};
    background-color: transparent;
    font-size: 9pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

/* ===== TABLA / LISTA ===== */
QTableWidget, QTableView, QListWidget, QListView, QTreeWidget, QTreeView {{
    background-color: {tokens.bg_table};
    alternate-background-color: {tokens.bg_table_alt};
    color: {tokens.text_primary};
    border: 1px solid {tokens.border_subtle};
    border-radius: 8px;
    gridline-color: {tokens.border_subtle};
    selection-background-color: {p.get('menu_item_selected_bg', '#143D2A' if is_dark else '#DCFCE7')};
    selection-color: {p.get('menu_item_selected_text', tokens.accent)};
}}
QHeaderView::section {{
    background-color: {tokens.bg_table_header};
    color: {tokens.text_secondary};
    padding: 6px 12px;
    border: none;
    border-bottom: 1px solid {tokens.border_subtle};
    font-weight: 600;
}}

/* ===== PROGRESS BAR ===== */
QProgressBar {{
    background-color: {p['bg_input']};
    border: 1px solid {p['border']};
    border-radius: 6px;
    height: 14px;
    text-align: center;
    color: {p['text_primary']};
    font-size: 8.5pt;
    font-weight: 600;
}}
QProgressBar::chunk {{
    background-color: {p['accent_primary']};
    border-radius: 5px;
}}

/* ===== SLIDER ===== */
QSlider::groove:horizontal {{
    height: 6px;
    background: {p['bg_hover']};
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: {p['accent_primary']};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: #FFFFFF;
    border: 2px solid {p['accent_primary']};
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}}

/* ===== MENÚS DESPLEGABLES ===== */
QMenu {{
    background-color: {p.get('menu_bg', p['bg_secondary'])};
    border: 1px solid {p.get('menu_border', p['border'])};
    border-radius: 8px;
    padding: 6px;
}}
QMenu::item {{
    background-color: transparent;
    color: {p['text_primary']};
    padding: 6px 20px 6px 12px;
    border-radius: 6px;
    margin: 1px 2px;
}}
QMenu::item:selected {{
    background-color: {p.get('menu_item_selected_bg', '#143D2A')};
    color: {p.get('menu_item_selected_text', p['accent_primary'])};
}}
QMenu::separator {{
    height: 1px;
    background: {p['border']};
    margin: 4px 6px;
}}


/* ===== SPLITTER ===== */
QSplitter::handle {{
    background-color: {p['border']};
    width: 1px;
    height: 1px;
}}

/* ===== MESSAGE BOX ===== */
QMessageBox {{
    background-color: {p['bg_secondary']};
    color: {p['text_primary']};
}}
QMessageBox QLabel {{
    background-color: transparent;
    color: {p['text_primary']};
}}
QMessageBox QPushButton {{
    background-color: {p['bg_tertiary'] if is_dark else p['bg_primary']};
    color: {p['text_primary']};
    border: 1px solid {p['border']};
    border-radius: 6px;
    padding: 6px 18px;
    min-width: 72px;
    min-height: 28px;
    font-weight: 600;
}}
QMessageBox QPushButton:hover {{
    background-color: {p['bg_hover']};
    border-color: {p['accent_primary']};
}}
QMessageBox QPushButton:pressed {{
    background-color: {p['bg_root']};
}}
"""


def apply_theme(app: QApplication = None, mode: str = "dark"):
    """
    Aplica el tema visual (Fusion + QPalette + QSS) sobre la aplicación QApplication.
    mode puede ser 'dark' o 'light'.
    """
    global _CURRENT_RESOLVED_THEME
    if app is None:
        app = QApplication.instance()
    if app is None:
        return

    resolved = resolve_theme(mode)
    _CURRENT_RESOLVED_THEME = resolved

    p = DARK_PALETTE if resolved == "dark" else LIGHT_PALETTE
    COLORS.update(p)

    # Evitar destruir y recrear el QStyle Fusion en cada cambio de tema (~3.5s):
    # con QSS activo app.style() es un QStyleSheetStyle con objectName() == "",
    # por eso rastreamos la aplicación inicial en una propiedad de QApplication.
    if not app.property("_supra_fusion_applied"):
        app.setStyle("Fusion")
        app.setProperty("_supra_fusion_applied", True)

    tooltip_bg, tooltip_text, _tooltip_border = get_tooltip_colors(resolved)

    palette = app.palette()
    if resolved == "dark":
        palette.setColor(QPalette.ColorRole.Window,          QColor("#18181B"))
        palette.setColor(QPalette.ColorRole.WindowText,      QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Base,            QColor("#121215"))
        palette.setColor(QPalette.ColorRole.AlternateBase,   QColor("#18181B"))
        palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor(tooltip_bg))
        palette.setColor(QPalette.ColorRole.ToolTipText,     QColor(tooltip_text))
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
    else:
        palette.setColor(QPalette.ColorRole.Window,          QColor("#F8FAFC"))
        palette.setColor(QPalette.ColorRole.WindowText,      QColor("#0F172A"))
        palette.setColor(QPalette.ColorRole.Base,            QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.AlternateBase,   QColor("#F1F5F9"))
        palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor(tooltip_bg))
        palette.setColor(QPalette.ColorRole.ToolTipText,     QColor(tooltip_text))
        palette.setColor(QPalette.ColorRole.Text,            QColor("#0F172A"))
        palette.setColor(QPalette.ColorRole.Button,          QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.ButtonText,      QColor("#0F172A"))
        palette.setColor(QPalette.ColorRole.BrightText,      QColor("#22C55E"))
        palette.setColor(QPalette.ColorRole.Highlight,       QColor("#22C55E"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.Link,            QColor("#22C55E"))
        palette.setColor(QPalette.ColorRole.LinkVisited,     QColor("#16A34A"))
        palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,       QColor("#94A3B8"))
        palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#94A3B8"))
        palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#94A3B8"))

    # Paleta de tooltip forzada explícitamente (Windows ignora QSS si la paleta no acompaña)
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(tooltip_bg))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(tooltip_text))
    app.setPalette(palette)
    QToolTip.setPalette(palette)

    target_qss = get_theme_stylesheet(resolved)
    if app.styleSheet() != target_qss:
        # Suspender temporalmente event filters Python en QApplication durante el polish masivo
        suspended_filters = []
        try:
            from utils.tooltip import get_tooltip_manager
            tip_mgr = get_tooltip_manager()
            if tip_mgr is not None:
                app.removeEventFilter(tip_mgr)
                suspended_filters.append(tip_mgr)
        except Exception:
            pass
        if _COMBO_POPUP_FILTER is not None:
            try:
                app.removeEventFilter(_COMBO_POPUP_FILTER)
                suspended_filters.append(_COMBO_POPUP_FILTER)
            except Exception:
                pass
        try:
            from utils.wheel_guard import get_active_wheel_guards
            for wg in get_active_wheel_guards():
                try:
                    if wg.parent() is app:
                        app.removeEventFilter(wg)
                        suspended_filters.append(wg)
                except RuntimeError:
                    pass
        except Exception:
            pass
        try:
            app.setStyleSheet(target_qss)
        finally:
            for flt in suspended_filters:
                try:
                    app.installEventFilter(flt)
                except Exception:
                    pass

    # Tooltip propio y filtro global de popups QComboBox (idempotentes)
    try:
        from utils.tooltip import install_tooltip_manager
        install_tooltip_manager(app)
    except Exception:
        pass
    try:
        install_combobox_popup_filter(app)
    except Exception:
        pass


def apply_dark_theme(app: QApplication):
    """Compatibilidad hacia atrás con el tema oscuro por defecto."""
    apply_theme(app, "dark")


def set_current_theme(mode: str, app: QApplication = None):
    """
    Establece y aplica el tema activo ('dark', 'light' o 'system') en tiempo real,
    congelando repintados intermedios de ventanas visibles durante el swap.
    """
    global _CURRENT_THEME_SETTING
    _CURRENT_THEME_SETTING = mode
    resolved = resolve_theme(mode)
    target_app = app or QApplication.instance()

    frozen_windows = []
    if target_app is not None:
        for win in target_app.topLevelWidgets():
            try:
                if win.isVisible() and win.updatesEnabled():
                    win.setUpdatesEnabled(False)
                    frozen_windows.append(win)
            except RuntimeError:
                pass
    try:
        apply_theme(target_app, resolved)
        theme_manager.theme_changed.emit(resolved)
    finally:
        for win in frozen_windows:
            try:
                win.setUpdatesEnabled(True)
                win.update()
            except RuntimeError:
                pass


# Generar STYLESHEET oscuro por defecto para compatibilidad
STYLESHEET = generate_stylesheet(DARK_PALETTE)
