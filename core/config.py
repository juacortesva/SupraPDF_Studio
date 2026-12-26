"""
Configuración global y metadatos de la aplicación para SupraPDF Studio (v1.1.2 Onyx).
Centraliza información de versión, nombre del proyecto, repositorio, AppUserModelID y activos del sistema.
"""
import os
import sys
import ctypes
from pathlib import Path

APP_NAME = "SupraPDF Studio"
VERSION = "1.1.2"
APP_VERSION = "1.1.2"
RELEASE_CODENAME = "Onyx"
APP_USER_MODEL_ID = "juacortesva.suprapdfstudio.desktop.v110"
APP_AUTHOR = "Juan Cortés"
APP_EMAIL = "juacortesva@unal.edu.co"
APP_SUPPORT_EMAIL = "juacortesva@unal.edu.co"
GITHUB_REPO_URL = "https://github.com/juacortesva/suprapdf-studio-releases"
GITHUB_ISSUES_URL = "https://github.com/juacortesva/suprapdf-studio-releases/issues"
OFFICIAL_WEBSITE_URL = "https://suprapdf.studio"
FEEDBACK_WEB_URL = "https://suprapdf.studio/feedback"
DEFAULT_ENABLE_BETA_FEATURES = False


def get_windows_display_name(first_names_only: bool = True) -> str:
    """
    Obtiene el nombre de pantalla configurado en la cuenta de Windows / Microsoft.
    Si first_names_only es True, filtra y devuelve únicamente los nombres de pila:
      - 4 palabras (ej. 'Juan David Cortés Vaca') -> 'Juan David' (dos primeros)
      - 3 palabras (ej. 'Juan Cortés Vaca') -> 'Juan' (primero)
      - 2 palabras (ej. 'Juan Cortés') -> 'Juan' (primero)
      - 1 palabra  (ej. 'Juan') -> 'Juan'
    """
    full_name = None
    if sys.platform == "win32":
        try:
            # NameDisplay = 3 (Secur32.dll)
            GetUserNameExW = ctypes.windll.secur32.GetUserNameExW
            size = ctypes.c_ulong(0)
            GetUserNameExW(3, None, ctypes.byref(size))
            if size.value > 0:
                buf = ctypes.create_unicode_buffer(size.value)
                if GetUserNameExW(3, buf, ctypes.byref(size)):
                    name = buf.value.strip()
                    if name:
                        full_name = name
        except Exception:
            pass

    if not full_name:
        # Fallback a variable de entorno o valor predeterminado
        full_name = os.environ.get("USERNAME", "Usuario").strip()

    if not first_names_only:
        return full_name

    parts = full_name.split()
    if len(parts) >= 4:
        return " ".join(parts[:2])
    elif len(parts) in (2, 3):
        return parts[0]
    elif len(parts) == 1:
        return parts[0]

    return full_name


def get_root_dir() -> str:
    """Retorna la ruta raíz del proyecto o directorio base de la aplicación."""
    return getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def get_asset_path(filename: str) -> str:
    """
    Retorna la ruta absoluta a un activo en el directorio 'assets/'.
    Soporta ejecución en desarrollo y compilación empaquetada con PyInstaller (_MEIPASS).
    """
    base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(base_dir, 'assets', filename)
    if os.path.exists(path):
        return path

    # Fallback al directorio de trabajo actual
    cwd_path = os.path.join(os.path.abspath('.'), 'assets', filename)
    if os.path.exists(cwd_path):
        return cwd_path

    return path


def get_locales_dir() -> str:
    """
    Retorna la ruta absoluta al directorio 'locales/'.
    Soporta ejecución en desarrollo y compilación empaquetada con PyInstaller (_MEIPASS).
    """
    base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(base_dir, 'locales')
    if os.path.isdir(path):
        return path

    cwd_path = os.path.join(os.path.abspath('.'), 'locales')
    if os.path.isdir(cwd_path):
        return cwd_path

    return path


def get_default_output_dir() -> str:
    """Retorna la carpeta predeterminada de descargas del usuario (Downloads)."""
    downloads = Path.home() / "Downloads"
    try:
        downloads.mkdir(parents=True, exist_ok=True)
        return str(downloads)
    except Exception:
        return str(Path.home())


def get_default_category_dirs() -> dict[str, str]:
    """Retorna las rutas predeterminadas por categoría bajo la carpeta Downloads."""
    dl = Path(get_default_output_dir())
    return {
        "pdf": str(dl / "PDFs"),
        "conversion": str(dl / "Conversiones"),
        "image": str(dl / "Imagenes"),
    }


def get_config_file_path() -> str:
    """
    Retorna la ruta hacia 'config/user_settings.json'.
    En modo desarrollo usa la carpeta 'config/' del proyecto; en modo compilado si no hay permisos
    usa '%APPDATA%/SupraPDF_Studio/config/user_settings.json'.
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_dir = Path(project_root) / "config"
    try:
        config_dir.mkdir(parents=True, exist_ok=True)
        target = config_dir / "user_settings.json"
        return str(target)
    except Exception:
        appdata = os.environ.get("APPDATA") or str(Path.home())
        fallback_dir = Path(appdata) / "SupraPDF_Studio" / "config"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        return str(fallback_dir / "user_settings.json")
