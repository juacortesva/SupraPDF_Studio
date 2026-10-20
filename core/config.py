"""
Configuración global y metadatos de la aplicación para PrivatePDF Pro.
Centraliza información de versión, nombre del proyecto, repositorio y activos del sistema.
"""
import os
import sys

APP_NAME = "PrivatePDF Pro"
APP_VERSION = "0.4.0-dev"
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
