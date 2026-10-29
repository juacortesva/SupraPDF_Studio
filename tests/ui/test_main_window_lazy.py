"""
Pruebas de integración de MainWindow con LazyPanelFactory (Sprint 5, 6 y 7).
Certifica que al iniciar MainWindow solo se cree HomePanel y que la navegación
despierte paneles perezosamente.
"""

from ui.main_window import MainWindow
from ui.panels.home_panel import HomePanel
from ui.panels.viewer_panel import ViewerPanel
from ui.panels.repair_panel import RepairPanel
from ui.panels.metadata_panel import MetadataPanel
from ui.panels.compare_panel import ComparePanel
from ui.panels.settings_panel import SettingsPanel


class TestMainWindowLazyIntegration:
    """Verificación de Lazy Loading y navegación en MainWindow."""

    def test_main_window_initial_state_only_creates_home_panel(self, qapp):
        win = MainWindow()
        try:
            # 1. Al iniciar, solo HomePanel (índice 0) debe estar instanciado
            instantiated_ids = win.lazy_factory.get_instantiated_ids()
            assert len(instantiated_ids) == 1
            assert "home" in instantiated_ids

            assert isinstance(win.home_panel, HomePanel)
            assert win.lazy_factory.is_instantiated(0) is True
            assert win.lazy_factory.is_instantiated("viewer") is False
            assert win.lazy_factory.is_instantiated("metadata") is False
            assert win.lazy_factory.is_instantiated("compare") is False
            assert win.lazy_factory.is_instantiated("settings") is False
            assert win.lazy_factory.is_instantiated("merge") is False

            # 2. Navegar a Asistente IA (índice 1)
            win.navigate_to_tool("ai_assistant")
            assert win.lazy_factory.is_instantiated(1) is True
            assert win.lazy_factory.is_instantiated("ai_assistant") is True

            # 2b. Navegar a Viewer (índice 2)
            win.navigate_to_tool("viewer")

            assert win.lazy_factory.is_instantiated(2) is True
            assert win.lazy_factory.is_instantiated("viewer") is True
            viewer_panel = win.panels[2]
            assert isinstance(viewer_panel, ViewerPanel)
            assert win.stack.currentWidget() is viewer_panel

            # 2c. Navegar a Repair (índice 7)
            win.navigate_to_panel("repair")
            assert win.lazy_factory.is_instantiated(7) is True
            assert win.lazy_factory.is_instantiated("repair") is True
            repair_panel = win.panels[7]
            assert isinstance(repair_panel, RepairPanel)
            assert win.stack.currentWidget() is repair_panel

            # 3. Navegar a Image Extractor (índice 11)
            win.navigate_to_panel("image_extractor")
            assert win.lazy_factory.is_instantiated(11) is True
            assert win.lazy_factory.is_instantiated("image_extractor") is True

            # 4. Navegar a Metadata (índice 13)
            win.navigate_to_panel("metadata")

            assert win.lazy_factory.is_instantiated(13) is True
            assert win.lazy_factory.is_instantiated("metadata") is True
            meta_panel = win.panels[13]
            assert isinstance(meta_panel, MetadataPanel)
            assert win.stack.currentWidget() is meta_panel

            # 5. Navegar a Compare (índice 14)
            win.navigate_to_panel("compare")

            assert win.lazy_factory.is_instantiated(14) is True
            assert win.lazy_factory.is_instantiated("compare") is True
            comp_panel = win.panels[14]
            assert isinstance(comp_panel, ComparePanel)
            assert win.stack.currentWidget() is comp_panel

            # 6. Navegar a OCR (índice 15)
            win.navigate_to_panel("ocr")
            assert win.lazy_factory.is_instantiated(15) is True
            assert win.lazy_factory.is_instantiated("ocr") is True

            # 7. Navegar a Settings (índice 16)
            win.navigate_to_tool("settings")

            assert win.lazy_factory.is_instantiated(16) is True
            assert win.lazy_factory.is_instantiated("settings") is True
            sett_panel = win.panels[16]
            assert isinstance(sett_panel, SettingsPanel)
            assert win.stack.currentWidget() is sett_panel

            # Los demás paneles deben seguir sin instanciar
            assert win.lazy_factory.is_instantiated("merge") is False
            assert win.lazy_factory.is_instantiated("split") is False
        finally:
            win.close()
