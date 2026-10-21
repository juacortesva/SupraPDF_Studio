"""
Utilidades generales para SupraPDF Studio (v1.0.0 "Verdant").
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
