"""
Motor de división de PDFs usando PyMuPDF (fitz).
Soporta división por rango y extracción de páginas individuales.
"""
import pymupdf as fitz
import os
from pathlib import Path


def split_by_ranges(
    input_path: str,
    ranges: list[tuple[int, int]],
    output_dir: str,
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Divide un PDF en múltiples archivos según rangos de páginas.

    Args:
        input_path: Ruta del PDF original.
        ranges: Lista de tuplas (inicio, fin) en índice 0-based.
        output_dir: Directorio donde guardar los archivos resultantes.
        progress_callback: Callback de progreso.
        status_callback: Callback de estado.

    Returns:
        Mensaje de éxito con rutas generadas.
    """
    if status_callback:
        status_callback("Abriendo PDF...")

    src_doc = fitz.open(input_path)
    base_name = Path(input_path).stem
    output_files = []
    total = len(ranges)

    for i, (start, end) in enumerate(ranges):
        part_doc = fitz.open()
        part_doc.insert_pdf(src_doc, from_page=start, to_page=end)

        out_name = f"{base_name}_parte_{i+1:03d}.pdf"
        out_path = os.path.join(output_dir, out_name)
        part_doc.save(out_path, garbage=4, deflate=True)
        part_doc.close()
        output_files.append(out_path)

        if status_callback:
            status_callback(f"Guardando parte {i+1} (pgs {start+1}-{end+1})...")
        if progress_callback:
            progress_callback(int((i + 1) / total * 95))

    src_doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ {len(output_files)} archivo(s) generado(s) en {output_dir}")

    return f"Generados {len(output_files)} archivos en:\n{output_dir}"


def split_every_page(
    input_path: str,
    output_dir: str,
    progress_callback=None,
    status_callback=None
) -> str:
    """Extrae cada página como PDF individual."""
    src_doc = fitz.open(input_path)
    base_name = Path(input_path).stem
    total = src_doc.page_count

    if status_callback:
        status_callback(f"Extrayendo {total} páginas...")

    for i in range(total):
        page_doc = fitz.open()
        page_doc.insert_pdf(src_doc, from_page=i, to_page=i)
        out_path = os.path.join(output_dir, f"{base_name}_pagina_{i+1:04d}.pdf")
        page_doc.save(out_path, garbage=4, deflate=True)
        page_doc.close()

        if progress_callback:
            progress_callback(int((i + 1) / total * 95))

    src_doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ {total} páginas extraídas en {output_dir}")

    return f"Generadas {total} páginas individuales en:\n{output_dir}"


def extract_pages(
    input_path: str,
    page_indices: list[int],
    output_path: str,
    progress_callback=None,
    status_callback=None
) -> str:
    """Extrae páginas específicas en un nuevo PDF."""
    if status_callback:
        status_callback("Extrayendo páginas seleccionadas...")

    src_doc = fitz.open(input_path)
    out_doc = fitz.open()
    total = len(page_indices)

    for i, idx in enumerate(page_indices):
        out_doc.insert_pdf(src_doc, from_page=idx, to_page=idx)
        if progress_callback:
            progress_callback(int((i + 1) / total * 90))

    out_doc.save(output_path, garbage=4, deflate=True)
    out_doc.close()
    src_doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ Páginas extraídas: {os.path.basename(output_path)}")

    return output_path
