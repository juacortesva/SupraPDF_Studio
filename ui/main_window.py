"""
Ventana principal de PrivatePDF Pro (v1.2.0-dev).
Integra el sidebar de navegación con los paneles de herramientas responsivos y el pipeline de continuidad.
"""
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout,
    QStackedWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from ui.sidebar import Sidebar
from ui.panels.merge_panel import MergePanel
from ui.panels.split_panel import SplitPanel
from ui.panels.compress_panel import CompressPanel
from ui.panels.security_panel import SecurityPanel
from ui.panels.organize_panel import OrganizePanel
from ui.panels.convert_panel import ConvertPanel
from ui.panels.editor_panel import EditorPanel
from ui.panels.history_panel import HistoryPanel
from ui.panels.ai_chat_panel import AIChatPanel
from core.pipeline_manager import pipeline_manager
from core.config import APP_NAME, APP_VERSION, get_asset_path


class MainWindow(QMainWindow):
    """Ventana principal de PrivatePDF Pro."""

    TOOL_INDEX_MAP = {
        "merge": 0,
        "split": 1,
        "compress": 2,
        "security": 3,
        "organize": 4,
        "convert": 5,
        "editor": 6,
        "history": 7,
        "ai_assistant": 8,
        "ai": 8,
    }

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}  —  100% Offline")
        self.setMinimumSize(800, 600)
        self.resize(1200, 780)

        # Configurar icono de ventana oficial
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._center_on_screen()
        self._setup_ui()

        # Conectar señal de continuidad entre herramientas
        pipeline_manager.file_transferred.connect(self._handle_pipeline_transfer)

    def _center_on_screen(self):
        """Centra la ventana en la pantalla principal."""
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = (geo.width() - self.width()) // 2 + geo.x()
            y = (geo.height() - self.height()) // 2 + geo.y()
            self.move(x, y)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # === Sidebar ===
        self.sidebar = Sidebar()
        self.sidebar.tool_changed.connect(self._switch_panel)
        main_layout.addWidget(self.sidebar)

        # === Stack de paneles (cada panel cuenta con su propio QScrollArea invisible) ===
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: #1C1C1E; border: none;")

        self.panels = [
            MergePanel(),       # 0 — Unir PDFs (#3B82F6)
            SplitPanel(),       # 1 — Dividir PDF (#F97316)
            CompressPanel(),    # 2 — Comprimir PDF (#EF4444)
            SecurityPanel(),    # 3 — Seguridad (#EAB308)
            OrganizePanel(),    # 4 — Organizar (#8B5CF6)
            ConvertPanel(),     # 5 — Conversiones (#10B981)
            EditorPanel(),      # 6 — Editor Visual (#06B6D4)
            HistoryPanel(),     # 7 — Historial (#64748B)
            AIChatPanel(),      # 8 — Asistente IA (#34D399)
        ]

        for panel in self.panels:
            self.stack.addWidget(panel)

        main_layout.addWidget(self.stack, 1)

        self._switch_panel(0)

    def _switch_panel(self, index: int):
        """Cambia el panel visible."""
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
            panel = self.panels[index]
            if hasattr(panel, "load_history"):
                panel.load_history()

    def _handle_pipeline_transfer(self, target_tool_id: str, file_path: str):
        """Transfiere el archivo resultante al panel de destino y lo carga automáticamente."""
        idx = self.TOOL_INDEX_MAP.get(target_tool_id)
        if idx is not None and 0 <= idx < len(self.panels):
            self.sidebar._select_tool(idx)
            if not file_path or not os.path.exists(file_path):
                return
            panel = self.panels[idx]

            # Carga automática del archivo en el panel destino
            if hasattr(panel, "_load_file"):
                panel._load_file([file_path])
            elif hasattr(panel, "_add_files"):
                panel._add_files([file_path])
            elif target_tool_id == "convert" and hasattr(panel, "view_from_pdf"):
                # En conversiones, cambiar al flujo 'PDF a Cualquier Formato' y cargar
                panel._switch_flow(1)
                panel.view_from_pdf._load_file([file_path])

    def closeEvent(self, event):
        """Limpieza al cerrar la ventana."""
        for panel in self.panels:
            worker = getattr(panel, '_worker', None)
            if worker and worker.isRunning():
                worker.cancel()
                worker.wait(1000)
        event.accept()
