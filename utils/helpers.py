"""
Utilidades generales para SupraPDF Studio (v1.0.2 Verdant).
"""
import os
import re
from pathlib import Path


def format_file_size(size_bytes: int) -> str:
    """Formatea bytes a unidad legible."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def get_pdf_page_count(filepath: str) -> int:
    """Obtiene el número de páginas de un PDF sin abrir todo el archivo."""
    try:
        import pymupdf as fitz
        doc = fitz.open(filepath)
        count = doc.page_count
        doc.close()
        return count
    except Exception:
        return 0


def sanitize_filename(name: str) -> str:
    """Elimina caracteres inválidos de un nombre de archivo."""
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    return name.strip()


def ensure_pdf_extension(filepath: str) -> str:
    """Asegura que el archivo tenga extensión .pdf"""
    if not filepath.lower().endswith('.pdf'):
        filepath += '.pdf'
    return filepath


def get_output_path(input_path: str, suffix: str, output_dir: str = None) -> str:
    """Genera ruta de salida basada en la entrada."""
    p = Path(input_path)
    stem = p.stem
    parent = Path(output_dir) if output_dir else p.parent
    output_name = f"{stem}_{suffix}.pdf"
    return str(parent / output_name)


def get_unique_output_path(path: str | Path) -> str:
    """
    Evita sobrescribir archivos existentes devolviendo una ruta única.
    - Si `path` no existe, la devuelve tal cual (como str).
    - Si ya existe, añade ` (1)`, ` (2)`, ... antes de la extensión (`stem (1).ext`).
    """
    p = Path(path)
    if not p.exists():
        return str(path)

    parent = p.parent
    stem = p.stem
    suffix = p.suffix
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return str(candidate)
        counter += 1


def parse_page_ranges(text: str, max_pages: int) -> list[int]:
    """
    Parsea un string de rangos de páginas (ej: '1-3, 5, 7-9') y
    retorna lista de índices (0-based).
    """
    pages = set()
    text = text.strip()
    if not text:
        return list(range(max_pages))

    parts = text.split(',')
    for part in parts:
        part = part.strip()
        if '-' in part:
            try:
                start, end = part.split('-', 1)
                start = int(start.strip())
                end = int(end.strip())
                for i in range(start, end + 1):
                    if 1 <= i <= max_pages:
                        pages.add(i - 1)  # 0-based
            except ValueError:
                pass
        else:
            try:
                page = int(part)
                if 1 <= page <= max_pages:
                    pages.add(page - 1)
            except ValueError:
                pass

    return sorted(list(pages))


def validate_pdf_file(filepath: str) -> tuple[bool, str]:
    """Valida que el archivo sea un PDF válido."""
    if not os.path.exists(filepath):
        return False, "El archivo no existe."
    if not filepath.lower().endswith('.pdf'):
        return False, "El archivo no tiene extensión .pdf"
    if os.path.getsize(filepath) == 0:
        return False, "El archivo está vacío."
    try:
        with open(filepath, 'rb') as f:
            header = f.read(4)
            if header != b'%PDF':
                return False, "El archivo seleccionado no tiene una cabecera PDF válida o está corrupto."
    except Exception as e:
        return False, f"Error al acceder al archivo: {e}"

    # Verificación de integridad con PyMuPDF
    try:
        import pymupdf as fitz
        doc = fitz.open(filepath)
        if doc.is_encrypted or doc.needs_pass:
            doc.close()
            # El archivo es un PDF válido pero está cifrado
            return True, "ENCRYPTED"
        doc.close()
    except Exception as e:
        return False, f"El archivo PDF está dañado o no se puede leer: {e}"

    return True, ""


# ──────────────────────────────────────────────────────────────────────────────
# GESTIÓN CENTRALIZADA DE CARPETAS DE ENTRADA (BUG 2)
# ──────────────────────────────────────────────────────────────────────────────

_last_open_dir: str | None = None


def get_default_open_dir() -> str:
    """
    Retorna la carpeta inicial predeterminada para diálogos de apertura/selección de archivos.
    Orden de prioridad:
      1. `_last_open_dir` en memoria (última carpeta usada válidamente durante la sesión activa).
      2. `settings_manager.input_directory` (si está configurada y existe en disco).
      3. Fallback de `QStandardPaths` (DownloadLocation -> DocumentsLocation -> HomeLocation).
    Garantiza que la carpeta inicial nunca sea AppData ni el directorio de trabajo (os.getcwd).
    """
    global _last_open_dir
    if _last_open_dir and os.path.isdir(_last_open_dir):
        return _last_open_dir

    try:
        from core.settings_manager import settings_manager

        configured_input_dir = settings_manager.input_directory
        if configured_input_dir and os.path.isdir(configured_input_dir):
            return str(Path(configured_input_dir).resolve())
    except Exception:
        pass

    try:
        from PySide6.QtCore import QStandardPaths

        # 1. Intentar carpeta Descargas (DownloadLocation)
        dl = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        if dl and os.path.isdir(dl):
            return str(Path(dl).resolve())

        # 2. Fallback a Documentos (DocumentsLocation)
        docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        if docs and os.path.isdir(docs):
            return str(Path(docs).resolve())

        # 3. Fallback a Home de usuario (HomeLocation)
        home = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.HomeLocation)
        if home and os.path.isdir(home):
            return str(Path(home).resolve())
    except Exception:
        pass

    # Fallback seguro a home mediante os.path / Path.home()
    user_home = Path.home()
    dl_fallback = user_home / "Downloads"
    if dl_fallback.is_dir():
        return str(dl_fallback.resolve())
    docs_fallback = user_home / "Documents"
    if docs_fallback.is_dir():
        return str(docs_fallback.resolve())
    return str(user_home.resolve())


def remember_last_open_dir(filepath_or_dir: str | None) -> None:
    """Registra en memoria la última carpeta abierta válidamente durante la sesión activa."""
    global _last_open_dir
    if not filepath_or_dir:
        return
    try:
        p = Path(filepath_or_dir)
        target = p if p.is_dir() else p.parent
        if target.is_dir():
            _last_open_dir = str(target.resolve())
    except Exception:
        pass


def reset_last_open_dir() -> None:
    """Limpia la carpeta en memoria de sesión para que prevalezca `input_directory` o el fallback."""
    global _last_open_dir
    _last_open_dir = None
