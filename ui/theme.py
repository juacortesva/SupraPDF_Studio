"""
Re-exportación del Design System centralizado desde utils.theme para compatibilidad modular.
"""
from utils.theme import (
    COLOR_ACCENT,
    ACCENT_COLOR,
    COLORS,
    TOOL_COLORS,
    STYLESHEET,
    get_tool_color,
    get_icon,
    get_accent_button_style,
    apply_dark_theme,
    apply_theme,
    set_current_theme,
    get_current_theme,
    detect_system_theme,
    theme_manager,
)

__all__ = [
    "COLOR_ACCENT",
    "ACCENT_COLOR",
    "COLORS",
    "TOOL_COLORS",
    "STYLESHEET",
    "get_tool_color",
    "get_icon",
    "get_accent_button_style",
    "apply_dark_theme",
    "apply_theme",
    "set_current_theme",
    "get_current_theme",
    "detect_system_theme",
    "theme_manager",
]
