"""
Factoría perezosa (Lazy Loading) de paneles para SupraPDF Studio (v1.1.0 Onyx).
Implementa DEC-013 (Alternativa A) para arranque instantáneo (< 1.0s) instanciando
únicamente HomePanel al inicio y los paneles restantes bajo demanda en QStackedWidget.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union
from PySide6.QtWidgets import QWidget, QStackedWidget


class LazyPanelFactory:
    """
    Gestor y factoría de paneles con instanciación diferida y caché en memoria.
    Soporta resolución por ID alfanumérico (ej: 'home', 'metadata') o índice numérico.
    """

    def __init__(
        self,
        stack_widget: Optional[QStackedWidget] = None,
        main_window: Optional[Any] = None
    ):
        self.stack_widget = stack_widget
        self.main_window = main_window

        # Mapeo de panel_id -> Callable[[], QWidget]
        self._factories: Dict[str, Callable[[], QWidget]] = {}
        # Mapeo de índice numérico -> panel_id
        self._index_to_id: Dict[int, str] = {}
        # Mapeo inverso de panel_id -> índice numérico
        self._id_to_index: Dict[str, int] = {}
        # Alias sinónimos: ej. 'inicio' -> 'home', 'chat' -> 'ai_assistant'
        self._aliases: Dict[str, str] = {}
        # Caché de instancias creadas: panel_id -> QWidget
        self._cache: Dict[str, QWidget] = {}
        # Placeholders en QStackedWidget indexados por posición
        self._placeholders: Dict[int, QWidget] = {}

    def register_panel(
        self,
        panel_id: str,
        factory: Callable[[], QWidget],
        index: Optional[int] = None,
        aliases: Optional[List[str]] = None
    ) -> None:
        """Registra una fábrica de panel asociada a un ID y opcionalmente a un índice."""
        canon_id = panel_id.lower().strip()
        self._factories[canon_id] = factory

        if index is not None:
            self._index_to_id[index] = canon_id
            self._id_to_index[canon_id] = index

        if aliases:
            for alias in aliases:
                self._aliases[alias.lower().strip()] = canon_id

    def setup_stack_placeholders(self, stack_widget: Optional[QStackedWidget] = None) -> None:
        """
        Inicializa los slots en el QStackedWidget con widgets marcadores (placeholders),
        garantizando que las posiciones coincidan con los índices del Sidebar.
        """
        target_stack = stack_widget or self.stack_widget
        if not target_stack:
            return

        self.stack_widget = target_stack

        # Ordenar por índice ascendente
        for idx in sorted(self._index_to_id.keys()):
            if idx in self._placeholders or idx in self._cache:
                continue
            placeholder = QWidget()
            self._placeholders[idx] = placeholder
            target_stack.addWidget(placeholder)

    def resolve_panel_id(self, key: Union[str, int]) -> str:
        """Resuelve un índice o alias a su identificador canónico."""
        if isinstance(key, int):
            if key in self._index_to_id:
                return self._index_to_id[key]
            raise KeyError(f"Índice de panel no registrado: {key}")

        clean_str = str(key).lower().strip()
        if clean_str in self._aliases:
            return self._aliases[clean_str]
        if clean_str in self._factories:
            return clean_str
        if clean_str.isdigit():
            idx = int(clean_str)
            if idx in self._index_to_id:
                return self._index_to_id[idx]

        raise KeyError(f"Identificador de panel no reconocido: '{key}'")

    def get_or_create(self, panel_id: Union[str, int], *args, **kwargs) -> QWidget:
        """
        Obtiene el widget del panel desde la caché o lo instancia por primera vez
        agregándolo o reemplazándolo en el QStackedWidget.
        """
        canon_id = self.resolve_panel_id(panel_id)

        # 1. Si ya está en caché, retornarlo
        if canon_id in self._cache:
            return self._cache[canon_id]

        # 2. Instanciar mediante la factoría registrada
        factory_fn = self._factories.get(canon_id)
        if not factory_fn:
            raise ValueError(f"No existe factoría registrada para el panel: '{canon_id}'")

        try:
            widget = factory_fn(*args, **kwargs)
        except TypeError:
            widget = factory_fn()

        self._cache[canon_id] = widget

        # 3. Integración con QStackedWidget
        if self.stack_widget is not None:
            idx = self._id_to_index.get(canon_id)
            if idx is not None and idx in self._placeholders:
                placeholder = self._placeholders.pop(idx)
                # Reemplazar placeholder en esa posición exacta
                self.stack_widget.removeWidget(placeholder)
                self.stack_widget.insertWidget(idx, widget)
                placeholder.deleteLater()
            else:
                if self.stack_widget.indexOf(widget) == -1:
                    self.stack_widget.addWidget(widget)

        return widget

    def is_instantiated(self, panel_id: Union[str, int]) -> bool:
        """Indica si el panel ya fue creado y reside en caché."""
        try:
            canon_id = self.resolve_panel_id(panel_id)
            return canon_id in self._cache
        except KeyError:
            return False

    def get_instantiated_panels(self) -> List[QWidget]:
        """Retorna la lista de paneles actualmente cargados en memoria."""
        return list(self._cache.values())

    def get_instantiated_ids(self) -> List[str]:
        """Retorna la lista de identificadores canónicos instanciados."""
        return list(self._cache.keys())

    def __len__(self) -> int:
        """Cantidad total de paneles registrados."""
        return len(self._factories)


class LazyPanelList:
    """
    Proxy de lista compatible con el atributo `MainWindow.panels`.
    Permite acceso transparente por índice (`panels[i]`) resolviendo la carga perezosa
    y solo itera sobre paneles instanciados para no forzar la creación de todos.
    """

    def __init__(self, factory: LazyPanelFactory):
        self._factory = factory

    def __getitem__(self, idx: int) -> QWidget:
        return self._factory.get_or_create(idx)

    def __len__(self) -> int:
        return len(self._factory._index_to_id) if self._factory._index_to_id else len(self._factory)

    def __iter__(self):
        # Itera únicamente sobre paneles ya instanciados
        return iter(self._factory.get_instantiated_panels())

    def __contains__(self, item: Any) -> bool:
        return item in self._factory.get_instantiated_panels()
