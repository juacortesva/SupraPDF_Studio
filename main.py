"""
SupraPDF Studio - Punto de entrada principal (v1.1.1 Onyx)
"""
import sys
import os
import ctypes

# Añadir directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QToolTip, QSplashScreen
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont, QPixmap, QPainter, QColor, QPen

from ui.main_window import MainWindow
from utils.theme import apply_dark_theme
from utils.wheel_guard import ComboBoxWheelGuard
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


def _create_splash_screen() -> QSplashScreen:
    """Crea una preventana de inicio ultraligera y sobria (<150 ms) con estética Onyx y esquinas redondeadas transparentes."""
    pix = QPixmap(420, 240)
    pix.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Tarjeta con fondo #121212, borde #27272A y esquinas redondeadas
    painter.setBrush(QColor("#121212"))
    pen = QPen(QColor("#27272A"), 1.5)
    painter.setPen(pen)
    painter.drawRoundedRect(1, 1, 418, 238, 14, 14)

    # Logotipo
    png_path = get_asset_path("icon.png")
    if os.path.exists(png_path):
        logo_pix = QPixmap(png_path).scaled(
            64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
        painter.drawPixmap(36, 88, logo_pix)

    # Textos de estado Onyx
    font_title = QFont("Segoe UI", 16, QFont.Weight.Bold)
    painter.setFont(font_title)
    painter.setPen(QColor("#FFFFFF"))
    painter.drawText(118, 112, "SupraPDF Onyx v1.1.1")

    font_sub = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
    painter.setFont(font_sub)
    painter.setPen(QColor("#22C55E"))
    painter.drawText(118, 134, "Suite Profesional 100% Offline")

    font_status = QFont("Segoe UI", 8)
    painter.setFont(font_status)
    painter.setPen(QColor("#94A3B8"))
    painter.drawText(118, 158, "Iniciando entorno seguro...")

    painter.end()

    splash = QSplashScreen(
        pix,
        Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint,
    )
    splash.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    return splash


def main():
    # Registrar AppUserModelID nativo en Windows antes de instanciar QApplication
    myappid = APP_USER_MODEL_ID
    if sys.platform != "win32":
        pass
    else:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception:
            pass

    app = QApplication(sys.argv)
    wheel_guard = ComboBoxWheelGuard(app)
    app.installEventFilter(wheel_guard)
    app.setApplicationName("SupraPDF Studio")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("SupraPDF Studio")
    app.setApplicationDisplayName("SupraPDF Studio")
    app.setDesktopFileName("SupraPDF Studio")

    # Startup Splash Screen ultraligero y sobrio (<150 ms)
    splash = _create_splash_screen()
    splash.show()
    app.processEvents()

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
    QToolTip.setFont(QFont("Segoe UI", 9))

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
    window.setWindowIcon(app_icon)
    window.show()

    # Cerrar splash screen fluidamente tras desplegar la ventana principal
    splash.finish(window)

    # Forzar icono nativo de ventana en Windows (barra de tareas en modo dev)
    _force_windows_taskbar_icon(window, ico_path)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
