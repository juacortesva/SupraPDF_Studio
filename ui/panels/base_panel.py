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
    Conecta automáticamente theme_changed, despacha una única actualización
    (sin invocar duplicadamente apply_theme y update_theme) y difiere el
    repintado de paneles ocultos montados en un contenedor hasta su showEvent.
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._current_theme_mode: str = get_resolved_theme()
        self._applied_theme_mode: Optional[str] = self._current_theme_mode
        self._theme_dirty: bool = False
        self._pending_theme_mode: Optional[str] = None
        theme_manager.theme_changed.connect(self._on_theme_changed_base)

    def _on_theme_changed_base(self, mode: str):
        self._current_theme_mode = mode
        # Diferir repintado en paneles ocultos dentro de un contenedor (p. ej. QStackedWidget)
        # manteniendo aplicación inmediata en paneles visibles o widgets raíz usados en pruebas.
        if self.parentWidget() is not None and not self.isVisible():
            self._theme_dirty = True
            self._pending_theme_mode = mode
            return
        self._apply_theme_now(mode)

    def _apply_theme_now(self, mode: str):
        self._theme_dirty = False
        self._pending_theme_mode = None
        self._applied_theme_mode = mode
        tokens = get_theme_tokens(mode)
        if type(self).apply_theme is not BasePanel.apply_theme:
            try:
                self.apply_theme(mode, tokens)
            except Exception:
                pass
        elif hasattr(self, "update_theme"):
            try:
                self.update_theme(mode)
            except Exception:
                pass

    def ensure_theme_synced(self):
        """Aplica el tema pendiente si el panel quedó marcado como dirty mientras estaba oculto."""
        resolved = self._pending_theme_mode or get_resolved_theme()
        if self._theme_dirty or self._applied_theme_mode != resolved:
            self._apply_theme_now(resolved)

    def showEvent(self, event):
        super().showEvent(event)
        self.ensure_theme_synced()

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        """
        Hook reactivo para actualizar elementos visuales específicos
        (iconos, tarjetas, bordes) ante cambios de tema.
        Las subclases deben sobreescribir este método según sus necesidades.
        """
        pass
