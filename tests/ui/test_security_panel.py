"""
Pruebas de responsividad y scroll vertical para SecurityPanel (ui/panels/security_panel.py).
Certifica el cumplimiento de UX para ventanas reducidas (720p / 768p):
  - Márgenes laterales cómodos (24, 20, 24, 24).
  - QScrollArea fluido con scroll vertical bajo demanda y sin scroll horizontal indeseado.
  - Barra de nombre de salida elástica (Expanding) y botón de carpeta compacto con margen seguro.
"""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSizePolicy, QScrollArea
from ui.panels.security_panel import SecurityPanel


class TestSecurityPanelResponsiveness:
    """Verificación de responsividad, márgenes y scroll en SecurityPanel."""

    def test_scroll_area_configuration(self, qapp):
        """Valida que SecurityPanel esté contenido en un QScrollArea fluido con políticas correctas."""
        panel = SecurityPanel()
        try:
            assert hasattr(panel, "scroll")
            assert isinstance(panel.scroll, QScrollArea)
            assert panel.scroll.widgetResizable() is True
            assert panel.scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
            assert panel.scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded

            # Verificar widget contenedor
            assert hasattr(panel, "container")
            assert panel.scroll.widget() is panel.container
        finally:
            panel.close()

    def test_container_margins_and_breathing_room(self, qapp):
        """Valida que el contenedor tenga márgenes cómodos (24, 20, 24, 24)."""
        panel = SecurityPanel()
        try:
            margins = panel.container.layout().contentsMargins()
            assert margins.left() == 24
            assert margins.top() == 20
            assert margins.right() == 24
            assert margins.bottom() == 24
        finally:
            panel.close()

    def test_output_name_bar_elasticity_and_change_dir_button(self, qapp):
        """Valida que el input de ruta sea elástico (Expanding) y btn_change_dir compacto."""
        panel = SecurityPanel()
        try:
            out_bar = panel.output_name_bar
            assert out_bar.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding

            # Input interno elástico
            assert out_bar.name_input.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
            assert out_bar.name_input.minimumWidth() >= 80

            # Botón de carpeta / cambiar directorio compacto
            assert hasattr(out_bar, "btn_change_dir")
            assert out_bar.btn_change_dir is out_bar.btn_folder
            assert out_bar.btn_change_dir.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Fixed
        finally:
            panel.close()

    def test_tabs_and_action_buttons_height(self, qapp):
        """Valida que las pestañas tengan altura mínima para que los botones de acción nunca se aplasten."""
        panel = SecurityPanel()
        try:
            assert panel.tabs.minimumHeight() >= 300
            assert hasattr(panel, "btn_encrypt")
            assert hasattr(panel, "btn_decrypt")
            assert hasattr(panel, "btn_watermark")
            assert hasattr(panel, "card_watermark")
            assert hasattr(panel, "slider_wm_opacity")
            assert panel.tabs.count() == 3
            assert panel.btn_encrypt.minimumHeight() >= 40
        finally:
            panel.close()
