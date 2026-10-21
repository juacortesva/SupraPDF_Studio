"""
Motor de Estampado de Marcas de Agua para SupraPDF Studio — v1.0.1 "Verdant".
Utiliza PyMuPDF (fitz) para sobreimprimir texto rotado con transparencia (ExtGState ca/CA)
centrado de forma óptima en cada página de un documento PDF.
"""
import os
from typing import Optional, Callable
import pymupdf as fitz


def apply_text_watermark(
    input_path: str,
    output_path: str,
    text: str,
    opacity: float = 0.25,
    rotation: float = 45.0,
    color: tuple[float, float, float] = (0.5, 0.5, 0.5),
    font_size: int = 40,
    font_name: str = "helv",
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None
) -> str:
    """
    Aplica una marca de agua de texto rotada con opacidad transparente en cada página del PDF.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta de destino del PDF con marca de agua.
        text: Texto de la marca de agua (ej. "CONFIDENCIAL", "BORRADOR").
        opacity: Nivel de opacidad entre 0.0 (transparente) y 1.0 (opaco). Default 0.25.
        rotation: Grados de rotación respecto al horizonte (ej. 45.0).
        color: Tupla RGB con componentes entre 0.0 y 1.0.
        font_size: Tamaño de la tipografía en puntos.
        font_name: Nombre de la fuente ("helv", "times", "couri").
        progress_callback: Callback opcional de progreso.
        status_callback: Callback opcional de mensajes de estado.

    Returns:
        str: Ruta absoluta del PDF generado con marca de agua.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"El archivo origen no existe: {input_path}")

    text = (text or "").strip()
    if not text:
        text = "CONFIDENCIAL"

    # Acotar opacidad
    clamped_opacity = max(0.05, min(float(opacity), 1.0))

    if status_callback:
        status_callback("Abriendo PDF para estampar marca de agua…")
    if progress_callback:
        progress_callback(10)

    doc = fitz.open(input_path)
    total_pages = doc.page_count
    if total_pages == 0:
        doc.close()
        raise ValueError("El documento PDF no contiene páginas.")

    t_len = fitz.get_text_length(text, fontname=font_name, fontsize=font_size)

    for i, page in enumerate(doc):
        p_rect = page.rect
        cx = p_rect.width / 2.0
        cy = p_rect.height / 2.0

        # Punto base de inserción antes de rotar
        pt = fitz.Point(cx - t_len / 2.0, cy + font_size / 3.0)

        # Rotar centrado mediante morph matrix
        morph_tuple = (fitz.Point(cx, cy), fitz.Matrix(rotation))

        page.insert_text(
            pt,
            text,
            fontsize=font_size,
            fontname=font_name,
            color=color,
            morph=morph_tuple,
            fill_opacity=clamped_opacity,
            stroke_opacity=clamped_opacity,
            overlay=True
        )

        if progress_callback:
            progress_callback(10 + int((i + 1) / total_pages * 80))

    if status_callback:
        status_callback("Guardando documento con marca de agua estampada…")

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
        status_callback(f"Marca de agua '{text}' aplicada exitosamente en {total_pages} página(s).")

    return output_path
