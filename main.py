"""
SupraPDF Studio - Punto de entrada principal (v1.0.3 Verdant)
"""
import sys
import os
import ctypes

# Añadir directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QToolTip
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont, QPixmap

from ui.main_window import MainWindow
from utils.theme import apply_dark_theme
from core.config import APP_NAME, APP_VERSION, RELEASE_CODENAME, APP_USER_MODEL_ID, get_asset_path


def _force_windows_taskbar_icon(window: MainWindow, ico_path: str):
    """
    Fuerza la actualización del icono en la barra de tareas de Windows en modo desarrollo
    enviando WM_SETICON (ICON_SMALL / ICON_BIG) y SetClassLongPtrW al HWND nativo.
    """
    if sys.platform != "win32" or not os.path.exists(ico_path):
        return
    try:
        hwnd = int(window.winId())
        user32 = ctypes.windll.user32

        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x00000010
        LR_DEFAULTSIZE = 0x00000040
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        GCLP_HICON = -14
        GCLP_HICONSM = -34

        hicon_big = user32.LoadImageW(
            None, ico_path, IMAGE_ICON, 256, 256, LR_LOADFROMFILE | LR_DEFAULTSIZE
        )
        hicon_small = user32.LoadImageW(
            None, ico_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE
        )

        if hicon_big:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
            if hasattr(user32, "SetClassLongPtrW"):
                user32.SetClassLongPtrW(hwnd, GCLP_HICON, hicon_big)
        if hicon_small:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
            if hasattr(user32, "SetClassLongPtrW"):
                user32.SetClassLongPtrW(hwnd, GCLP_HICONSM, hicon_small)
    except Exception:
        pass


def main():
    # Registrar AppUserModelID nativo en Windows antes de instanciar QApplication
    myappid = APP_USER_MODEL_ID
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("SupraPDF Studio")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("SupraPDF Studio")
    app.setApplicationDisplayName("SupraPDF Studio")
    app.setDesktopFileName("SupraPDF Studio")

    # Construir QIcon multicapa desde icon.png e icon.ico
    png_path = get_asset_path("icon.png")
    ico_path = get_asset_path("icon.ico")
    app_icon = QIcon(png_path) if os.path.exists(png_path) else QIcon()
    if os.path.exists(png_path):
        base_pix = QPixmap(png_path)
        for sz in (16, 24, 32, 48, 64, 128, 256):
            app_icon.addPixmap(
                base_pix.scaled(
                    QSize(sz, sz),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
    if os.path.exists(ico_path):
        app_icon.addFile(ico_path)

    # Aplicar icono a la instancia global QApplication
    app.setWindowIcon(app_icon)

    # Tipografía Sans-Serif corporativa limpia
    font = QFont("Segoe UI", 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)
    # Tooltips: tipografía consistente (el estilo/paleta los aplica utils.theme + utils.tooltip)
    QToolTip.setFont(QFont("Segoe UI", 9))

    # Aplicar Design System oscuro con acento Verde Verdant (#22C55E)
    # Aplicar motor de temas (Dark / Light / System) persistente
    from core.settings_manager import settings_manager
    from utils.theme import set_current_theme
    saved_theme = settings_manager.get("theme", "dark")
    set_current_theme(saved_theme, app)

    # Detectar archivo PDF pasado como argumento de línea de comandos («Abrir con...» o CLI)
    initial_pdf = None
    for arg in sys.argv[1:]:
        if not arg.startswith("-") and arg.lower().endswith(".pdf") and os.path.exists(arg):
            initial_pdf = os.path.abspath(arg)
            break

    window = MainWindow(initial_file=initial_pdf)
    # Aplicar icono explícitamente a la ventana principal
    window.setWindowIcon(app_icon)
    window.show()

    # Forzar icono nativo de ventana en Windows (barra de tareas en modo dev)
    _force_windows_taskbar_icon(window, ico_path)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
