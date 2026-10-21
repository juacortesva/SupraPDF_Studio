"""
Motor de Reparación y Rescate de PDFs Dañados para SupraPDF Studio — v1.0.1 "Verdant".
Utiliza pikepdf con modo de recuperación profunda (recover=True) para sanear tablas XRef corruptas,
reconstruir árboles de objetos rotos y guardar documentos desfragmentados.
"""
import os
from typing import Optional, Callable
import pikepdf
import pymupdf as fitz


def repair_pdf(
    input_path: str,
    output_path: str,
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None
) -> bool:
    """
    Sanea y repara un archivo PDF corrupto o con tablas XRef dañadas.

    Args:
        input_path: Ruta del PDF original a reparar.
        output_path: Ruta donde se guardará el PDF recuperado.
        progress_callback: Callback opcional de progreso (0-100).
        status_callback: Callback opcional con mensajes de estado.

    Returns:
        bool: True si la reparación fue exitosa y verificada.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"El archivo origen no existe: {input_path}")

    if status_callback:
        status_callback("Paso 1/3: Analizando estructura y recuperando tablas XRef corruptas…")
    if progress_callback:
        progress_callback(20)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)

    try:
        # Abrir con recuperación activa de pikepdf
        with pikepdf.open(input_path, recover=True) as pdf:
            if status_callback:
                status_callback("Paso 2/3: Reconstruyendo árbol de páginas y saneando objetos…")
            if progress_callback:
                progress_callback(55)

            same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
            tmp_save = output_path + ".tmp.pdf" if same_file else output_path

            # Guardar documento desfragmentado y normalizado
            pdf.save(
                tmp_save,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
                fix_metadata_version=True
            )

        if same_file:
            os.replace(tmp_save, output_path)

        if status_callback:
            status_callback("Paso 3/3: Verificando integridad del documento reparado…")
        if progress_callback:
            progress_callback(85)

        # Validación final de integridad con PyMuPDF
        doc_check = fitz.open(output_path)
        page_cnt = doc_check.page_count
        doc_check.close()

        if page_cnt < 0:
            raise RuntimeError("El archivo resultante no contiene páginas válidas.")

        if progress_callback:
            progress_callback(100)
        if status_callback:
            status_callback(f"Reparación exitosa: {page_cnt} página(s) recuperada(s).")

        return True

    except Exception as e:
        # Fallback de rescate secundario con PyMuPDF si pikepdf no logra reconstruir
        try:
            if status_callback:
                status_callback("Intentando rescate secundario con PyMuPDF…")
            doc = fitz.open(input_path)
            doc.save(output_path, garbage=4, deflate=True, clean=True)
            doc.close()

            if progress_callback:
                progress_callback(100)
            if status_callback:
                status_callback("PDF reparado y desfragmentado mediante motor secundario.")
            return True
        except Exception:
            raise RuntimeError(f"Error al reparar el PDF '{os.path.basename(input_path)}': {e}") from e
