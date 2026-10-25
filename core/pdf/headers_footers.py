"""
Generador de Encabezados, Pies de Página y Numeración Dinámica para SupraPDF Studio (v1.1.0 Onyx).
Implementa Requisito F04 y DEC-010:
- Inserción de encabezados y pies con variables dinámicas {page} y {total}.
- Alineación precisa (IZQUIERDA, CENTRO, DERECHA).
- Control de márgenes, tamaño de fuente, color y rango de páginas.
"""

from __future__ import annotations

import os
import re
from typing import Optional, Sequence, Tuple, Union

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None


def parse_page_range(range_str: str, max_pages: int) -> list[int]:
    """
    Parsea una cadena de rango de páginas (ej. '1-3, 5, 7-9') a una lista de índices (0-based).
    Si la cadena está vacía o es None, retorna todos los índices de 0 a max_pages - 1.
    """
    if not range_str or not range_str.strip():
        return list(range(max_pages))

    pages = set()
    parts = [p.strip() for p in range_str.split(",") if p.strip()]

    for part in parts:
        if "-" in part:
            sub = [s.strip() for s in part.split("-") if s.strip()]
            if len(sub) == 2 and sub[0].isdigit() and sub[1].isdigit():
                start = max(1, int(sub[0]))
                end = min(max_pages, int(sub[1]))
                if start <= end:
                    for p in range(start, end + 1):
                        pages.add(p - 1)
        elif part.isdigit():
            p = int(part)
            if 1 <= p <= max_pages:
                pages.add(p - 1)

    return sorted(list(pages)) if pages else list(range(max_pages))


def apply_headers_footers(
    input_pdf: str,
    output_pdf: str,
    header_text: str = "",
    footer_text: str = "",
    position: str = "CENTER",
    font_size: float = 10.0,
    margin_pt: float = 36.0,
    page_range: str = "",
    start_page_num: int = 1,
    font_color: tuple[float, float, float] = (0.2, 0.2, 0.2)
) -> str:
    """
    Inserta encabezados y pies de página en un documento PDF.

    Parámetros:
      - input_pdf: Ruta del archivo PDF original.
      - output_pdf: Ruta donde se guardará el PDF resultante.
      - header_text: Texto del encabezado. Soporta `{page}` y `{total}`.
      - footer_text: Texto del pie de página. Soporta `{page}` y `{total}`.
      - position: 'LEFT', 'CENTER' o 'RIGHT'.
      - font_size: Tamaño de la tipografía en puntos (predeterminado 10.0).
      - margin_pt: Margen superior/inferior/lateral en puntos (predeterminado 36.0 pt = 0.5 pulgada).
      - page_range: Rango de páginas (ej. '1-5', '1,3,5') o vacío para todas.
      - start_page_num: Número de inicio para la variable `{page}` (predeterminado 1).
      - font_color: Tupla RGB (0.0 a 1.0).

    Retorna la ruta absoluta del archivo generado.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")

    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"No se encontró el archivo de entrada: '{input_pdf}'")

    doc = fitz.open(input_pdf)
    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError("El documento PDF no contiene páginas.")

        target_indices = parse_page_range(page_range, total_pages)
        pos_upper = position.upper()
        if pos_upper == "LEFT":
            align_val = fitz.TEXT_ALIGN_LEFT
        elif pos_upper == "RIGHT":
            align_val = fitz.TEXT_ALIGN_RIGHT
        else:
            align_val = fitz.TEXT_ALIGN_CENTER

        for idx in target_indices:
            page = doc[idx]
            pw = page.rect.width
            ph = page.rect.height

            curr_num = start_page_num + idx
            vars_dict = {
                "page": str(curr_num),
                "total": str(total_pages)
            }

            # 1. Encabezado
            if header_text and header_text.strip():
                h_formatted = header_text.format(**vars_dict) if "{" in header_text else header_text
                # Rectángulo superior
                h_rect = fitz.Rect(margin_pt, margin_pt, pw - margin_pt, margin_pt + (font_size * 2.5))
                page.insert_textbox(
                    h_rect,
                    h_formatted,
                    fontsize=font_size,
                    fontname="helv",
                    color=font_color,
                    align=align_val,
                    overlay=True
                )

            # 2. Pie de página
            if footer_text and footer_text.strip():
                f_formatted = footer_text.format(**vars_dict) if "{" in footer_text else footer_text
                # Rectángulo inferior
                f_rect = fitz.Rect(margin_pt, ph - margin_pt - (font_size * 2.0), pw - margin_pt, ph - margin_pt + 5.0)
                page.insert_textbox(
                    f_rect,
                    f_formatted,
                    fontsize=font_size,
                    fontname="helv",
                    color=font_color,
                    align=align_val,
                    overlay=True
                )

        out_dir = os.path.dirname(os.path.abspath(output_pdf))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        doc.save(output_pdf, garbage=4, deflate=True)
        return os.path.abspath(output_pdf)

    finally:
        doc.close()
