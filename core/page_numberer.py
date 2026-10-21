"""
Motor de Foliado y Numeración de Páginas para SupraPDF Studio — v1.0.1 "Verdant".
Utiliza PyMuPDF (fitz) para calcular posiciones tipográficas y estampar números de página
personalizados en cuadrantes superiores o inferiores con formato dinámico ({page}, {total}).
"""
import os
from typing import Optional, Callable
import pymupdf as fitz


def add_page_numbers(
    input_path: str,
    output_path: str,
    format_str: str = "Página {page} de {total}",
    position: str = "bottom-right",
    font_size: int = 10,
    margin: float = 36.0,
    color: tuple[float, float, float] = (0.2, 0.2, 0.2),
    font_name: str = "helv",
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None
) -> str:
    """
    Agrega numeración / foliado tipográfico a cada página de un archivo PDF.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta donde se guardará el PDF foliado.
        format_str: Plantilla de formato (ej. "Página {page} de {total}" o "{page} / {total}").
        position: Posición en la página ("bottom-right", "bottom-center", "bottom-left",
                  "top-right", "top-center", "top-left").
        font_size: Tamaño de la tipografía en puntos.
        margin: Margen respecto a los bordes de la página en puntos (default 36 pt = 0.5 pulgada).
        color: Tupla RGB (0.0 a 1.0).
        font_name: Nombre de fuente base ("helv", "times", "couri").
        progress_callback: Callback opcional de progreso.
        status_callback: Callback opcional de mensajes de estado.

    Returns:
        str: Ruta absoluta del archivo generado.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"El archivo origen no existe: {input_path}")

    if status_callback:
        status_callback("Abriendo documento para aplicar foliado y numeración…")
    if progress_callback:
        progress_callback(10)

    doc = fitz.open(input_path)
    total_pages = doc.page_count
    if total_pages == 0:
        doc.close()
        raise ValueError("El documento PDF no contiene páginas.")

    norm_pos = position.lower().strip().replace(" ", "-").replace("_", "-")

    for i, page in enumerate(doc):
        page_num = i + 1
        page_text = format_str.format(page=page_num, n=page_num, total=total_pages)

        # Dimensiones de la página
        p_rect = page.rect
        w = p_rect.width
        h = p_rect.height

        text_len = fitz.get_text_length(page_text, fontname=font_name, fontsize=font_size)

        # Calcular coordenadas (x, y) según la posición solicitada
        if "bottom" in norm_pos:
            y = h - margin
        else:  # top
            y = margin + font_size

        if "right" in norm_pos:
            x = w - margin - text_len
        elif "center" in norm_pos or "centre" in norm_pos or "medio" in norm_pos:
            x = (w - text_len) / 2.0
        else:  # left
            x = margin

        # Asegurar límites dentro de la página
        x = max(10.0, min(x, w - text_len - 10.0))
        y = max(font_size + 4.0, min(y, h - 6.0))

        # Insertar texto en la página
        page.insert_text(
            fitz.Point(x, y),
            page_text,
            fontsize=font_size,
            fontname=font_name,
            color=color,
            overlay=True
        )

        if progress_callback:
            progress_callback(10 + int((i + 1) / total_pages * 80))

    if status_callback:
        status_callback("Guardando documento con foliado aplicado…")

    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
    same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
    tmp_out = output_path + ".tmp.pdf" if same_file else output_path

    doc.save(tmp_out, garbage=4, deflate=True)
    doc.close()

    if same_file:
        os.replace(tmp_out, output_path)

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Foliado completado con éxito en {total_pages} página(s).")

    return output_path
