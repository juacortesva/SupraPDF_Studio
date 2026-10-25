"""
BasePanel: Clase base reactiva para todos los paneles de herramientas en SupraPDF Studio.
Implementa suscripción al Design System a través de ThemeManager y provee el hook
apply_theme(mode: str, tokens: ThemeTokens).
"""

from __future__ import annotations

from typing import Optional
from PySide6.QtWidgets import QWidget
from utils.theme import theme_manager, get_resolved_theme, get_theme_tokens, ThemeTokens


class BasePanel(QWidget):
    """
    Clase base para paneles de herramientas de SupraPDF Studio.
    Conecta automáticamente theme_changed y expone apply_theme(mode, tokens).
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._current_theme_mode = get_resolved_theme()
        theme_manager.theme_changed.connect(self._on_theme_changed_base)

    def _on_theme_changed_base(self, mode: str):
        self._current_theme_mode = mode
        tokens = get_theme_tokens(mode)
        self.apply_theme(mode, tokens)
        if hasattr(self, "update_theme"):
            try:
                self.update_theme(mode)
            except Exception:
                pass

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        """
        Hook reactivo para actualizar elementos visuales específicos
        (iconos, tarjetas, bordes) ante cambios de tema.
        Las subclases deben sobreescribir este método según sus necesidades.
        """
        pass
