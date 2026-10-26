"""
Manipulador de Contenido y Redacción Forense de PDF para SupraPDF Studio (v1.1.0).
Implementa DEC-009 (Alternativa A: Anotaciones ISO 32000 y Redacciones Físicas con PyMuPDF).
Garantiza que el resaltado sea visual e interactivo y que las eliminaciones purguen
físicamente los glifos de texto de los content streams.
"""

from __future__ import annotations

import os
import re
import string
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

from core.nlp.pos_tagger import POSTag, pos_tagger


NAMED_COLORS: Dict[str, Tuple[float, float, float]] = {
    "yellow": (1.0, 0.9, 0.2),
    "green": (0.3, 0.85, 0.3),
    "cyan": (0.3, 0.8, 1.0),
    "magenta": (1.0, 0.4, 0.8),
    "red": (1.0, 0.3, 0.3),
    "orange": (1.0, 0.6, 0.2),
    "blue": (0.3, 0.5, 0.9),
    "black": (0.0, 0.0, 0.0),
    "white": (1.0, 1.0, 1.0)
}


def _resolve_color(color: Union[str, Tuple[float, float, float]]) -> Tuple[float, float, float]:
    """Normaliza un color especificado como nombre o tupla RGB (0.0 - 1.0)."""
    if isinstance(color, str):
        c_clean = color.strip().lower()
        return NAMED_COLORS.get(c_clean, NAMED_COLORS["yellow"])
    if isinstance(color, (tuple, list)) and len(color) >= 3:
        # Si vienen en escala 0-255, normalizar a 0.0-1.0
        r, g, b = float(color[0]), float(color[1]), float(color[2])
        if r > 1.0 or g > 1.0 or b > 1.0:
            return (r / 255.0, g / 255.0, b / 255.0)
        return (r, g, b)
    return NAMED_COLORS["yellow"]


def _resolve_page_indices(total_pages: int, page_range: Optional[List[int]]) -> List[int]:
    """Resuelve índices 0-based válidos a partir de page_range opcional."""
    if page_range is None:
        return list(range(total_pages))
    # Detección 1-based (si todos son >= 1 y no contiene 0)
    if all(p >= 1 for p in page_range) and 0 not in page_range:
        return [p - 1 for p in page_range if 1 <= p <= total_pages]
    return [p for p in page_range if 0 <= p < total_pages]


def highlight_words(
    input_pdf: str,
    output_pdf: str,
    targets: List[str],
    color: Union[str, Tuple[float, float, float]] = (1.0, 0.9, 0.2),
    page_range: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Busca términos específicos en el documento e inserta anotaciones de resaltado
    conforme al estándar ISO 32000.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")
    if not targets:
        raise ValueError("La lista de términos a resaltar no puede estar vacía.")

    rgb_color = _resolve_color(color)
    doc = fitz.open(input_pdf)
    matches_count = 0
    pages_affected: List[int] = []

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError(f"El documento PDF '{input_pdf}' no tiene páginas.")

        indices = _resolve_page_indices(total_pages, page_range)

        for p_idx in indices:
            page = doc.load_page(p_idx)
            page_matched = False

            for term in targets:
                clean_term = term.strip()
                if not clean_term:
                    continue

                rects = page.search_for(clean_term)
                for rect in rects:
                    annot = page.add_highlight_annot(rect)
                    annot.set_colors(stroke=rgb_color)
                    annot.update()
                    matches_count += 1
                    page_matched = True

            if page_matched:
                pages_affected.append(p_idx + 1)

        out_dir = os.path.dirname(os.path.abspath(output_pdf))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        doc.save(output_pdf)

        return {
            "matches_count": matches_count,
            "pages_affected": pages_affected,
            "terms": targets,
            "output_pdf": os.path.abspath(output_pdf)
        }

    finally:
        doc.close()


def redact_words(
    input_pdf: str,
    output_pdf: str,
    targets: List[str],
    fill_color: Union[str, Tuple[float, float, float]] = (0.0, 0.0, 0.0),
    page_range: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Aplica redacción destructiva permanente sobre términos objetivo mediante PyMuPDF.
    Elimina físicamente el texto y glifos del content stream (garantía forense).
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")
    if not targets:
        raise ValueError("La lista de términos a redactar no puede estar vacía.")

    rgb_fill = _resolve_color(fill_color)
    doc = fitz.open(input_pdf)
    redactions_count = 0
    pages_affected: List[int] = []

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError(f"El documento PDF '{input_pdf}' no tiene páginas.")

        indices = _resolve_page_indices(total_pages, page_range)

        for p_idx in indices:
            page = doc.load_page(p_idx)
            page_redacted = False

            for term in targets:
                clean_term = term.strip()
                if not clean_term:
                    continue

                rects = page.search_for(clean_term)
                for rect in rects:
                    page.add_redact_annot(rect, fill=rgb_fill)
                    redactions_count += 1
                    page_redacted = True

            if page_redacted:
                # Aplicar redacción permanentemente purgando el stream
                page.apply_redactions()
                pages_affected.append(p_idx + 1)

        out_dir = os.path.dirname(os.path.abspath(output_pdf))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        # Guardar purgando objetos no referenciados
        doc.save(output_pdf, garbage=4, deflate=True)

        return {
            "redactions_count": redactions_count,
            "pages_affected": pages_affected,
            "targets": targets,
            "output_pdf": os.path.abspath(output_pdf)
        }

    finally:
        doc.close()


def manipulate_by_pos(
    input_pdf: str,
    output_pdf: str,
    target_tags: List[Union[POSTag, str]],
    action: str = "highlight",
    lang: str = "es",
    color: Union[str, Tuple[float, float, float]] = "yellow",
    page_range: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Analiza morfosintácticamente las palabras de un PDF con pos_tagger y ejecuta
    resaltado ('highlight') o redacción destructiva ('redact') sobre los tokens coincidentes.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")

    valid_actions = {"highlight", "redact"}
    action_clean = action.strip().lower()
    if action_clean not in valid_actions:
        raise ValueError(f"Acción '{action}' inválida. Acciones soportadas: {', '.join(valid_actions)}.")

    # Normalizar target_tags a POSTag enums
    enum_tags: Set[POSTag] = set()
    for t in target_tags:
        if isinstance(t, POSTag):
            enum_tags.add(t)
        elif isinstance(t, str):
            try:
                enum_tags.add(POSTag(t.strip().upper()))
            except ValueError:
                pass

    if not enum_tags:
        raise ValueError("No se especificaron categorías morfosintácticas válidas para filtrar.")

    rgb_color = _resolve_color(color)
    doc = fitz.open(input_pdf)
    processed_count = 0
    pages_affected: List[int] = []

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError(f"El documento PDF '{input_pdf}' no tiene páginas.")

        indices = _resolve_page_indices(total_pages, page_range)

        for p_idx in indices:
            page = doc.load_page(p_idx)
            words_info = page.get_text("words")  # (x0, y0, x1, y1, word, block_no, line_no, word_no)
            page_touched = False

            for word_tuple in words_info:
                x0, y0, x1, y1, word = word_tuple[0], word_tuple[1], word_tuple[2], word_tuple[3], word_tuple[4]
                clean_w = word.strip(string.punctuation + " \t\n\r")
                if not clean_w:
                    continue

                tagged_tokens = pos_tagger.tag_text(clean_w, lang=lang)
                if any(tok.tag in enum_tags for tok in tagged_tokens):
                    rect = fitz.Rect(x0, y0, x1, y1)
                    if action_clean == "highlight":
                        annot = page.add_highlight_annot(rect)
                        annot.set_colors(stroke=rgb_color)
                        annot.update()
                    else:  # redact
                        page.add_redact_annot(rect, fill=(0, 0, 0))

                    processed_count += 1
                    page_touched = True

            if page_touched:
                if action_clean == "redact":
                    page.apply_redactions()
                pages_affected.append(p_idx + 1)

        out_dir = os.path.dirname(os.path.abspath(output_pdf))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        if action_clean == "redact":
            doc.save(output_pdf, garbage=4, deflate=True)
        else:
            doc.save(output_pdf)

        return {
            "action": action_clean,
            "target_tags": [t.value for t in enum_tags],
            "matches_count": processed_count,
            "pages_affected": pages_affected,
            "output_pdf": os.path.abspath(output_pdf)
        }

    finally:
        doc.close()


def highlight_by_pattern(
    input_pdf: str,
    output_pdf: str,
    pattern: Union[str, re.Pattern],
    color: Union[str, Tuple[float, float, float]] = (0.13, 0.77, 0.37),
    page_range: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Busca coincidencias basadas en una expresión regular en el PDF
    e inserta anotaciones de resaltado ISO 32000.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")
    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")

    if isinstance(pattern, str):
        pat = re.compile(pattern)
    else:
        pat = pattern

    rgb_color = _resolve_color(color)
    doc = fitz.open(input_pdf)
    matches_count = 0
    pages_affected: List[int] = []

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError(f"El documento PDF '{input_pdf}' no tiene páginas.")

        indices = _resolve_page_indices(total_pages, page_range)

        for p_idx in indices:
            page = doc.load_page(p_idx)
            page_text = page.get_text("text")
            page_matched = False
            matched_rects: List[fitz.Rect] = []

            for match in pat.finditer(page_text):
                match_str = match.group(0).strip()
                if not match_str:
                    continue
                found_rects = page.search_for(match_str)
                for r in found_rects:
                    if not any(abs(r.x0 - mr.x0) < 1.0 and abs(r.y0 - mr.y0) < 1.0 for mr in matched_rects):
                        matched_rects.append(r)

            for rect in matched_rects:
                if rect.is_empty or rect.is_infinite:
                    continue
                annot = page.add_highlight_annot(rect)
                annot.set_colors(stroke=rgb_color)
                annot.update()
                matches_count += 1
                page_matched = True

            if page_matched:
                pages_affected.append(p_idx + 1)

        out_dir = os.path.dirname(os.path.abspath(output_pdf))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        doc.save(output_pdf)

        return {
            "pattern": pat.pattern,
            "matches_count": matches_count,
            "pages_affected": pages_affected,
            "output_pdf": os.path.abspath(output_pdf)
        }
    finally:
        doc.close()


def highlight_numbers(
    input_pdf: str,
    output_pdf: str,
    color: Union[str, Tuple[float, float, float]] = (0.13, 0.77, 0.37),
    page_range: Optional[List[int]] = None
) -> Dict[str, Any]:
    """
    Resalta todos los números (enteros, decimales con punto o coma) en el PDF.
    Color por defecto: Verde Esmeralda Onyx (#22C55E / 0.13, 0.77, 0.37).
    """
    number_pattern = re.compile(r"\b\d+(?:[.,]\d+)?\b")
    res = highlight_by_pattern(
        input_pdf=input_pdf,
        output_pdf=output_pdf,
        pattern=number_pattern,
        color=color,
        page_range=page_range
    )
    res["target"] = "numbers"
    return res
