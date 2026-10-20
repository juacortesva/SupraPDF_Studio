"""
PrivatePDF Pro - Punto de entrada principal
"""
import sys
import os

# Añadir directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtGui import QIcon, QFont

from ui.main_window import MainWindow
from utils.theme import apply_dark_theme
from core.config import APP_NAME, APP_VERSION


def main():
    # Atributos High-DPI antes de crear la app
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling if hasattr(Qt, 'AA_EnableHighDpiScaling') else Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("PrivatePDF")

    # Fuente moderna
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Aplicar tema oscuro estilo Windows 11
    apply_dark_theme(app)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
