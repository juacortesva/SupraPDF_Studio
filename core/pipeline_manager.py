"""
Pipeline Manager de continuidad entre herramientas para SupraPDF Studio (v1.0.0 "Verdant").
Permite transferir el archivo resultado de una herramienta hacia otra sin necesidad de guardarlo y buscarlo de nuevo.
Soporta conversión al vuelo de archivos multiformato (incluyendo Markdown .md) cuando el módulo destino requiere PDF.
"""

import os
import tempfile
from pathlib import Path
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
        self._active_files: list[str] = []
        self._initialized = True

    @property
    def active_file_path(self) -> Optional[str]:
        return self._active_file_path

    @property
    def active_files(self) -> list[str]:
        """Retorna la lista de archivos activos generados en el pipeline."""
        if hasattr(self, "_active_files") and self._active_files:
            return list(self._active_files)
        return [self._active_file_path] if self._active_file_path else []

    def set_active_file(self, path: Optional[str]):
        """Establece el archivo actualmente activo/generado."""
        self._active_file_path = path
        self._active_files = [path] if path else []

    def set_active_files(self, paths: list[str]):
        """Establece múltiples archivos activos generados en el pipeline (hasta 10)."""
        valid_paths = [str(p) for p in paths if p and os.path.exists(str(p))]
        self._active_files = valid_paths[:10]
        self._active_file_path = valid_paths[0] if valid_paths else None

    def ensure_pdf_for_pipeline(self, file_path: str) -> str:
        """
        Si el archivo es Markdown (.md/.markdown) u otro formato soportado no-PDF,
        lo convierte al vuelo a un PDF temporal para que pueda ser procesado en el pipeline.
        """
        if not file_path or not os.path.isfile(file_path):
            return file_path
        ext = Path(file_path).suffix.lower()
        if ext == ".pdf":
            return file_path
        try:
            from core.converter import convert_any_to_pdf
            tmp_dir = tempfile.mkdtemp(prefix="ppdf_pipe_")
            out_pdf = os.path.join(tmp_dir, f"{Path(file_path).stem}.pdf")
            return convert_any_to_pdf(file_path, out_pdf)
        except Exception:
            return file_path

    def transfer_to_tool(self, target_tool_id: str, file_path: Optional[str] = None):
        """
        Transfiere un archivo a la herramienta indicada.
        Si no se especifica file_path, se utiliza el active_file_path actual.
        Si el archivo es .md y se envía a una herramienta de edición/compresión/seguridad/organización,
        se convierte al vuelo a PDF.
        """
        path = file_path or self._active_file_path
        if path:
            if target_tool_id not in ("convert", "ai_assistant") and Path(path).suffix.lower() in (".md", ".markdown"):
                path = self.ensure_pdf_for_pipeline(path)
            self._active_file_path = path
            self.file_transferred.emit(target_tool_id, path)


# Instancia compartida global
pipeline_manager = PipelineManager()
