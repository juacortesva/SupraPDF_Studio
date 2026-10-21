"""
Pipeline Manager de continuidad entre herramientas para SupraPDF Studio (v1.0.0 "Verdant").
Permite transferir el archivo resultado de una herramienta hacia otra sin necesidad de guardarlo y buscarlo de nuevo.
"""

from typing import Optional
from PySide6.QtCore import QObject, Signal


class PipelineManager(QObject):
    """Gestor de continuidad de archivos entre módulos de la aplicación."""

    # Señal emitida al solicitar transferir un archivo a otra herramienta: (target_tool_id, file_path)
    file_transferred = Signal(str, str)

    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        super().__init__()
        self._active_file_path: Optional[str] = None
        self._initialized = True

    @property
    def active_file_path(self) -> Optional[str]:
        return self._active_file_path

    def set_active_file(self, path: Optional[str]):
        """Establece el archivo actualmente activo/generado."""
        self._active_file_path = path

    def transfer_to_tool(self, target_tool_id: str, file_path: Optional[str] = None):
        """
        Transfiere un archivo a la herramienta indicada.
        Si no se especifica file_path, se utiliza el active_file_path actual.
        """
        path = file_path or self._active_file_path
        if path:
            self._active_file_path = path
            self.file_transferred.emit(target_tool_id, path)


# Instancia compartida global
pipeline_manager = PipelineManager()
