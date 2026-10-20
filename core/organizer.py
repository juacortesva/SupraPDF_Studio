"""
Motor de organización de PDFs: rotar páginas y eliminar páginas.
Usa PyMuPDF (fitz) para máxima velocidad.
"""
import pymupdf as fitz
import os


def rotate_pages(
    input_path: str,
    output_path: str,
    rotation: int,
    page_indices: list[int] = None,
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Rota páginas de un PDF.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta del PDF resultante.
        rotation: Grados de rotación (90, 180, 270, -90).
        page_indices: Lista de índices 0-based. Si None, rota todas.

    Returns:
        Ruta del archivo resultante.
    """
    if status_callback:
        status_callback(f"Rotando páginas {rotation}°...")

    doc = fitz.open(input_path)
    total = doc.page_count

    if page_indices is None:
        page_indices = list(range(total))

    for i, idx in enumerate(page_indices):
        if 0 <= idx < total:
            page = doc[idx]
            current_rotation = page.rotation
            new_rotation = (current_rotation + rotation) % 360
            page.set_rotation(new_rotation)

        if progress_callback:
            progress_callback(int((i + 1) / len(page_indices) * 85))

    if status_callback:
        status_callback("Guardando PDF rotado...")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
    save_target = output_path + ".tmp.pdf" if same_file else output_path
    doc.save(save_target, garbage=3, deflate=True)
    doc.close()
    if same_file:
        os.replace(save_target, output_path)

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"✓ PDF rotado guardado: {os.path.basename(output_path)}")

    return output_path


def delete_pages(
    input_path: str,
    output_path: str,
    page_indices: list[int],
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Elimina páginas específicas de un PDF.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta del PDF resultante.
        page_indices: Lista de índices 0-based a eliminar.

    Returns:
        Ruta del archivo resultante.
    """
    if status_callback:
        status_callback("Eliminando páginas seleccionadas...")

    if progress_callback:
        progress_callback(20)

    doc = fitz.open(input_path)
    total = doc.page_count

    if not page_indices:
        doc.close()
        raise ValueError("No se especificaron páginas para eliminar.")

    # Validar que no se eliminen todas las páginas
    valid_indices = [i for i in page_indices if 0 <= i < total]
    if len(valid_indices) >= total:
        doc.close()
        raise ValueError("No se pueden eliminar todas las páginas del documento.")

    if status_callback:
        status_callback(f"Eliminando {len(valid_indices)} página(s) de {total}...")

    # PyMuPDF: delete_page acepta lista
    doc.delete_pages(valid_indices)

    if progress_callback:
        progress_callback(80)
    if status_callback:
        status_callback("Guardando PDF resultante...")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
    save_target = output_path + ".tmp.pdf" if same_file else output_path
    doc.save(save_target, garbage=4, deflate=True)
    doc.close()
    if same_file:
        os.replace(save_target, output_path)

    if progress_callback:
        progress_callback(100)
    if status_callback:
        remaining = total - len(valid_indices)
        status_callback(
            f"✓ Listo. {len(valid_indices)} página(s) eliminada(s). "
            f"Quedan {remaining} página(s)."
        )

    return output_path
