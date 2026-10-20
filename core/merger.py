"""
Motor de unión de PDFs usando PyMuPDF (fitz).
Soporta reordenamiento, unión de múltiples archivos y limpieza opcional de metadatos desde SettingsManager.
"""
import pymupdf as fitz
import os
from core.settings_manager import settings_manager


def merge_pdfs(
    input_files: list[str],
    output_path: str,
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Une múltiples PDFs en uno solo.

    Args:
        input_files: Lista de rutas de PDFs a unir (en orden).
        output_path: Ruta del PDF resultante.
        progress_callback: Función para reportar progreso (0-100).
        status_callback: Función para reportar estado textual.

    Returns:
        Ruta del archivo generado o None si falló.
    """
    if not input_files:
        raise ValueError("No hay archivos para unir.")

    if status_callback:
        status_callback("Iniciando unión de PDFs...")

    result_doc = fitz.open()
    total = len(input_files)

    for i, filepath in enumerate(input_files):
        if status_callback:
            status_callback(f"Procesando: {os.path.basename(filepath)}")

        src_doc = fitz.open(filepath)
        result_doc.insert_pdf(src_doc)
        src_doc.close()

        if progress_callback:
            progress_callback(int((i + 1) / total * 95))

    # Guardar resultado
    if status_callback:
        status_callback("Guardando archivo unido...")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    result_doc.save(output_path, garbage=4, deflate=True)
    result_doc.close()

    settings_manager.scrub_metadata_if_enabled(output_path)

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ PDF unido guardado: {os.path.basename(output_path)}")

    return output_path
