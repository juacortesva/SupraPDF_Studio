"""
Configuración global y metadatos de la aplicación para SupraPDF Studio (v1.0.0 "Verdant").
Centraliza información de versión, nombre del proyecto, repositorio, AppUserModelID y activos del sistema.
"""
import os
import sys
from pathlib import Path

APP_NAME = "SupraPDF Studio"
APP_VERSION = "1.0.0"
RELEASE_CODENAME = "Verdant"
APP_USER_MODEL_ID = "SupraPDFStudio.App.1.0"
APP_AUTHOR = "Juan Cortés"
GITHUB_REPO_URL = "https://github.com/juacortesva/pdf-suite.git"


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
