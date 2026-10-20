"""
PrivatePDF Pro - Punto de entrada principal (v0.5.0-dev)
"""
import sys
import os
import ctypes

# Añadir directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtGui import QIcon, QFont

from ui.main_window import MainWindow
from utils.theme import apply_dark_theme
from core.config import APP_NAME, APP_VERSION, get_asset_path


def main():
    # PASO 1: Registrar AppUserModelID en Windows antes de instanciar QApplication
    myappid = 'juacortesva.privatepdfpro.suite.0.5'
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("PrivatePDF")

    # Asignar icono oficial en barra de tareas y ventanas
    icon_path = get_asset_path("icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Tipografía Sans-Serif corporativa limpia
    font = QFont("Segoe UI", 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)

    # Aplicar Design System oscuro con acento Verde Ejecutivo (#10B981)
    apply_dark_theme(app)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
