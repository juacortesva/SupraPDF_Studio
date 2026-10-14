"""
Ventana principal de PrivatePDF Pro.
Integra el sidebar de navegación con los paneles de herramientas.
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout,
    QStackedWidget, QScrollArea
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon

from ui.sidebar import Sidebar
from ui.panels.merge_panel import MergePanel
from ui.panels.split_panel import SplitPanel
from ui.panels.compress_panel import CompressPanel
from ui.panels.security_panel import SecurityPanel
from ui.panels.organize_panel import OrganizePanel
from ui.panels.convert_panel import ConvertPanel
from ui.panels.editor_panel import EditorPanel


class MainWindow(QMainWindow):
    """Ventana principal de PrivatePDF Pro."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PrivatePDF Pro  —  100% Offline")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 780)

        # Centrar en pantalla
        self._center_on_screen()

        self._setup_ui()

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
        # Widget central
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # === Sidebar ===
        self.sidebar = Sidebar()
        self.sidebar.tool_changed.connect(self._switch_panel)
        main_layout.addWidget(self.sidebar)

        # === Área de contenido con scroll ===
        self.content_scroll = QScrollArea()
        self.content_scroll.setWidgetResizable(True)
        self.content_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.content_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content_scroll.setStyleSheet("background-color: #1C1C1E;")

        # Stack de paneles (orden idéntico al sidebar TOOLS)
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: #1C1C1E;")

        self.panels = [
            MergePanel(),       # 0 — Unir PDFs
            SplitPanel(),       # 1 — Dividir PDF
            CompressPanel(),    # 2 — Comprimir PDF
            SecurityPanel(),    # 3 — Seguridad
            OrganizePanel(),    # 4 — Organizar
            ConvertPanel(),     # 5 — Conversiones
            EditorPanel(),      # 6 — Editor Visual
        ]

        for panel in self.panels:
            self.stack.addWidget(panel)

        self.content_scroll.setWidget(self.stack)
        main_layout.addWidget(self.content_scroll)

        # Mostrar primer panel
        self._switch_panel(0)

    def _switch_panel(self, index: int):
        """Cambia el panel visible."""
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)

    def closeEvent(self, event):
        """Limpieza al cerrar la ventana."""
        for panel in self.panels:
            worker = getattr(panel, '_worker', None)
            if worker and worker.isRunning():
                worker.cancel()
                worker.wait(1000)
        event.accept()
