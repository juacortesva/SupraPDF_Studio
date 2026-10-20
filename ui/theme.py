"""
Re-exportación del Design System centralizado desde utils.theme para compatibilidad modular.
"""
from utils.theme import (
    COLORS,
    TOOL_COLORS,
    STYLESHEET,
    get_tool_color,
    get_icon,
    get_accent_button_style,
    apply_dark_theme,
)

__all__ = [
    "COLORS",
    "TOOL_COLORS",
    "STYLESHEET",
    "get_tool_color",
    "get_icon",
    "get_accent_button_style",
    "apply_dark_theme",
]
