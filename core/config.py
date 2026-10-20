"""
Configuración global y metadatos de la aplicación para PrivatePDF Pro.
Centraliza información de versión, nombre del proyecto, repositorio y activos del sistema.
"""
import os
import sys
from pathlib import Path

APP_NAME = "PrivatePDF Pro"
APP_VERSION = "0.9.0-dev"
APP_AUTHOR = "Juan Cortés"
GITHUB_REPO_URL = "https://github.com/juacortesva/pdf-suite.git"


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
    usa '%APPDATA%/PrivatePDF_Pro/config/user_settings.json'.
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_dir = Path(project_root) / "config"
    try:
        config_dir.mkdir(parents=True, exist_ok=True)
        target = config_dir / "user_settings.json"
        return str(target)
    except Exception:
        appdata = os.environ.get("APPDATA") or str(Path.home())
        fallback_dir = Path(appdata) / "PrivatePDF_Pro" / "config"
        fallback_dir.mkdir(parents=True, exist_ok=True)
        return str(fallback_dir / "user_settings.json")
