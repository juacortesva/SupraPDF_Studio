"""
Pruebas de integración de MainWindow con LazyPanelFactory (Sprint 5 y 6).
Certifica que al iniciar MainWindow solo se cree HomePanel y que la navegación
despierte paneles perezosamente.
"""

from ui.main_window import MainWindow
from ui.panels.home_panel import HomePanel
from ui.panels.viewer_panel import ViewerPanel
from ui.panels.metadata_panel import MetadataPanel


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
            assert win.lazy_factory.is_instantiated("settings") is False
            assert win.lazy_factory.is_instantiated("merge") is False

            # 2. Navegar a Viewer (índice 1)
            win.navigate_to_tool("viewer")

            assert win.lazy_factory.is_instantiated(1) is True
            assert win.lazy_factory.is_instantiated("viewer") is True
            viewer_panel = win.panels[1]
            assert isinstance(viewer_panel, ViewerPanel)
            assert win.stack.currentWidget() is viewer_panel

            # 3. Navegar a Metadata (índice 11)
            win.navigate_to_panel("metadata")

            assert win.lazy_factory.is_instantiated(11) is True
            assert win.lazy_factory.is_instantiated("metadata") is True
            meta_panel = win.panels[11]
            assert isinstance(meta_panel, MetadataPanel)
            assert win.stack.currentWidget() is meta_panel

            # Los demás paneles deben seguir sin instanciar
            assert win.lazy_factory.is_instantiated("merge") is False
            assert win.lazy_factory.is_instantiated("split") is False
        finally:
            win.close()
