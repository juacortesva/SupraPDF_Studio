"""
Configuración global y metadatos de la aplicación para PrivatePDF Pro.
Centraliza información de versión, nombre del proyecto, repositorio y activos del sistema.
"""
import os
import sys
from pathlib import Path

APP_NAME = "PrivatePDF Pro"
APP_VERSION = "0.5.0-dev"
APP_AUTHOR = "Juan David"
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
    """Retorna el directorio predeterminado de salidas del usuario."""
    docs = Path.home() / "Documents" / "PrivatePDF_Outputs"
    try:
        docs.mkdir(parents=True, exist_ok=True)
        return str(docs)
    except Exception:
        return str(Path.home())
