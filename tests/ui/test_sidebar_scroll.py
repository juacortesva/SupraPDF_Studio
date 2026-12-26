"""
Pruebas de QScrollArea en Sidebar (ui/sidebar.py) para garantizar que las herramientas
no colapsen al redimensionar la ventana a alturas reducidas (ej. 400px).
"""
from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea

from ui.sidebar import Sidebar, SidebarButton


def test_sidebar_contains_qscrollarea_and_preserves_buttons_at_small_height(qapp):
    """
    Valida que Sidebar contiene una instancia de QScrollArea y que al redimensionar
    a una altura pequeña (400px), todos los botones siguen existiendo y accesibles
    en el árbol de widgets sin colapsar su altura fija.
    """
    sidebar = Sidebar()
    try:
        sidebar.show()

        scroll_areas = sidebar.findChildren(QScrollArea)
        assert len(scroll_areas) >= 1, "Sidebar debe contener un QScrollArea para la lista de herramientas."

        scroll = sidebar.scroll_area
        assert isinstance(scroll, QScrollArea)
        assert scroll.widgetResizable() is True
        assert scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        assert scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded

        # Redimensionar a una altura pequeña (400px)
        sidebar.resize(216, 400)
        qapp.processEvents()

        buttons = sidebar.findChildren(SidebarButton)
        assert len(buttons) == len(Sidebar.TOOLS)
        for btn in buttons:
            assert btn.parentWidget() is sidebar.tools_container
            assert btn.isEnabled()
            assert btn.height() >= 34

        # Verificar que el encabezado y el Brand Footer permanecen fuera del scroll_area
        assert sidebar.tools_label.parentWidget() is sidebar
        assert sidebar.brand_footer.parentWidget() is sidebar
    finally:
        sidebar.close()
        sidebar.deleteLater()
        qapp.processEvents()
