"""
Pruebas unitarias para la factoría perezosa de paneles (ui/lazy_panel_factory.py).
Certifica el cumplimiento de DEC-013 (Alternativa A: LazyPanelFactory) garantizando
que ningún panel se instancie prematuramente y que la caché en memoria mantenga identidad única.
"""

import pytest
from PySide6.QtWidgets import QWidget, QLabel, QStackedWidget

from ui.lazy_panel_factory import LazyPanelFactory, LazyPanelList


class DummyPanel(QWidget):
    """Widget sintético para pruebas de factoría."""
    def __init__(self, name: str, parent=None):
        super().__init__(parent)
        self.name = name


class TestLazyPanelFactory:
    """Verificación del comportamiento de carga diferida y gestión de caché."""

    def test_lazy_instantiation_on_demand(self, qapp):
        factory = LazyPanelFactory()
        calls_a = 0
        calls_b = 0

        def create_a():
            nonlocal calls_a
            calls_a += 1
            return DummyPanel("Panel A")

        def create_b():
            nonlocal calls_b
            calls_b += 1
            return DummyPanel("Panel B")

        factory.register_panel("panel_a", create_a, index=0)
        factory.register_panel("panel_b", create_b, index=1)

        # 1. Al registrarse, NINGÚN panel debe haber sido instanciado
        assert calls_a == 0
        assert calls_b == 0
        assert factory.is_instantiated("panel_a") is False
        assert factory.is_instantiated("panel_b") is False
        assert len(factory.get_instantiated_panels()) == 0

        # 2. Solicitar Panel A: solo debe instanciarse Panel A
        widget_a = factory.get_or_create("panel_a")
        assert isinstance(widget_a, DummyPanel)
        assert widget_a.name == "Panel A"
        assert calls_a == 1
        assert calls_b == 0
        assert factory.is_instantiated("panel_a") is True
        assert factory.is_instantiated("panel_b") is False

        # 3. Solicitar Panel B
        widget_b = factory.get_or_create("panel_b")
        assert isinstance(widget_b, DummyPanel)
        assert widget_b.name == "Panel B"
        assert calls_a == 1
        assert calls_b == 1
        assert factory.is_instantiated("panel_b") is True

    def test_singleton_caching_and_identity(self, qapp):
        factory = LazyPanelFactory()
        creation_count = 0

        def create_panel():
            nonlocal creation_count
            creation_count += 1
            return DummyPanel("Cached")

        factory.register_panel("cached_panel", create_panel)

        w1 = factory.get_or_create("cached_panel")
        w2 = factory.get_or_create("cached_panel")
        w3 = factory.get_or_create("cached_panel")

        assert creation_count == 1
        assert w1 is w2
        assert w2 is w3

    def test_numeric_index_and_aliases_resolution(self, qapp):
        factory = LazyPanelFactory()
        factory.register_panel(
            "metadata",
            lambda: DummyPanel("MetadataPanel"),
            index=10,
            aliases=["metadatos", "forense"]
        )

        w_by_id = factory.get_or_create("metadata")
        w_by_idx = factory.get_or_create(10)
        w_by_alias1 = factory.get_or_create("metadatos")
        w_by_alias2 = factory.get_or_create("forense")

        assert w_by_id is w_by_idx
        assert w_by_id is w_by_alias1
        assert w_by_id is w_by_alias2

    def test_stacked_widget_integration_and_placeholders(self, qapp):
        stack = QStackedWidget()
        factory = LazyPanelFactory(stack_widget=stack)

        factory.register_panel("panel_0", lambda: DummyPanel("P0"), index=0)
        factory.register_panel("panel_1", lambda: DummyPanel("P1"), index=1)
        factory.register_panel("panel_2", lambda: DummyPanel("P2"), index=2)

        factory.setup_stack_placeholders(stack)
        assert stack.count() == 3

        # Los tres son placeholders inicialmente
        assert factory.is_instantiated(0) is False
        assert factory.is_instantiated(1) is False
        assert factory.is_instantiated(2) is False

        # Instanciar el índice 2
        p2 = factory.get_or_create(2)
        assert stack.widget(2) is p2
        assert factory.is_instantiated(2) is True
        assert factory.is_instantiated(0) is False
        assert factory.is_instantiated(1) is False

    def test_lazy_panel_list_proxy(self, qapp):
        factory = LazyPanelFactory()
        factory.register_panel("p0", lambda: DummyPanel("Zero"), index=0)
        factory.register_panel("p1", lambda: DummyPanel("One"), index=1)
        factory.register_panel("p2", lambda: DummyPanel("Two"), index=2)

        panel_list = LazyPanelList(factory)
        assert len(panel_list) == 3

        # Inicialmente iterar sobre panel_list da lista vacía (cero paneles en memoria)
        assert list(iter(panel_list)) == []

        # Acceder a panel_list[1] despierta solo ese panel
        w1 = panel_list[1]
        assert isinstance(w1, DummyPanel)
        assert w1.name == "One"

        # Ahora iterar sobre panel_list tiene solo w1
        active = list(iter(panel_list))
        assert len(active) == 1
        assert active[0] is w1
        assert w1 in panel_list
