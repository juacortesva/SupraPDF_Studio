"""
Herramientas tipadas de manipulación de contenido PDF, redacción forense,
clasificación lingüística y traducción para SupraPDF Studio (v1.1.0).
Expuestas y registradas en el ToolRegistry central.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from core.nlp.pos_tagger import POSTag
from core.pdf.content_manipulator import highlight_words, redact_words, manipulate_by_pos
from core.pdf.headers_footers import apply_headers_footers
from core.tools.registry import ToolParameter, ToolResult, register_tool
from core.translation.doc_translator import doc_translator


@register_tool(
    name="highlight_pdf_terms",
    description="Resalta visualmente palabras o frases específicas en un PDF mediante anotaciones estándar ISO.",
    category="pdf_content",
    parameters={
        "input_pdf": ToolParameter(
            name="input_pdf",
            type=str,
            required=True,
            description="Ruta del archivo PDF original a resaltar."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta de destino del PDF con las anotaciones de resaltado."
        ),
        "terms": ToolParameter(
            name="terms",
            type=list,
            required=True,
            description="Lista de cadenas o palabras clave a buscar y resaltar."
        ),
        "color": ToolParameter(
            name="color",
            type=str,
            required=False,
            default="yellow",
            description="Color del resaltado: yellow, green, cyan, magenta, red, orange o blue."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_highlight_pdf_terms(
    input_pdf: str,
    output_pdf: str,
    terms: List[str],
    color: str = "yellow"
) -> ToolResult:
    """Handler para resaltar términos en un documento PDF."""
    try:
        res = highlight_words(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            targets=terms,
            color=color
        )
        return ToolResult(
            success=True,
            output_files=[res["output_pdf"]],
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_highlight_pdf_terms: {str(e)}"
        )


@register_tool(
    name="redact_pdf_terms",
    description="Elimina y purga permanentemente palabras o frases de un PDF mediante redacción criptográfica/forense.",
    category="pdf_content",
    parameters={
        "input_pdf": ToolParameter(
            name="input_pdf",
            type=str,
            required=True,
            description="Ruta del archivo PDF original."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta de destino del PDF con el contenido purgado físicamente."
        ),
        "terms": ToolParameter(
            name="terms",
            type=list,
            required=True,
            description="Lista de palabras o cadenas sensibles a eliminar de forma permanente."
        )
    },
    is_destructive=True,
    supports_batch=True
)
def tool_redact_pdf_terms(
    input_pdf: str,
    output_pdf: str,
    terms: List[str]
) -> ToolResult:
    """Handler para redacción permanente de términos en PDF."""
    try:
        res = redact_words(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            targets=terms
        )
        return ToolResult(
            success=True,
            output_files=[res["output_pdf"]],
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_redact_pdf_terms: {str(e)}"
        )


@register_tool(
    name="highlight_pdf_pos_categories",
    description="Identifica y resalta en un PDF todas las palabras pertenecientes a categorías gramaticales específicas (VERB, NOUN, ADJ, etc.).",
    category="nlp",
    parameters={
        "input_pdf": ToolParameter(
            name="input_pdf",
            type=str,
            required=True,
            description="Ruta del archivo PDF a analizar."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta del PDF resultante."
        ),
        "categories": ToolParameter(
            name="categories",
            type=list,
            required=True,
            description="Lista de categorías POS: NOUN, VERB, ADJ, ADV, NUM, etc."
        ),
        "lang": ToolParameter(
            name="lang",
            type=str,
            required=False,
            default="es",
            description="Código de idioma del documento (es, en, fr, pt, ru, zh)."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_highlight_pdf_pos_categories(
    input_pdf: str,
    output_pdf: str,
    categories: List[str],
    lang: str = "es"
) -> ToolResult:
    """Handler para resaltar palabras por categoría morfosintáctica."""
    try:
        res = manipulate_by_pos(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            target_tags=categories,
            action="highlight",
            lang=lang
        )
        return ToolResult(
            success=True,
            output_files=[res["output_pdf"]],
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_highlight_pdf_pos_categories: {str(e)}"
        )


@register_tool(
    name="translate_text_content",
    description="Traduce contenido textual entre idiomas soportados con reporte estructurado de omisiones y métrica de cobertura.",
    category="translation",
    parameters={
        "text": ToolParameter(
            name="text",
            type=str,
            required=True,
            description="Texto de origen a traducir."
        ),
        "src_lang": ToolParameter(
            name="src_lang",
            type=str,
            required=True,
            description="Código de idioma de origen (ej. es, en, fr, pt, ru, zh)."
        ),
        "tgt_lang": ToolParameter(
            name="tgt_lang",
            type=str,
            required=True,
            description="Código de idioma de destino (ej. es, en, fr, pt, ru, zh)."
        )
    },
    is_destructive=False,
    supports_batch=False
)
def tool_translate_text_content(
    text: str,
    src_lang: str,
    tgt_lang: str
) -> ToolResult:
    """Handler para traducción documental de texto."""
    try:
        res = doc_translator.translate_document_text(
            text=text,
            src_lang=src_lang,
            tgt_lang=tgt_lang
        )
        return ToolResult(
            success=True,
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_translate_text_content: {str(e)}"
        )


@register_tool(
    name="add_page_numbers_headers",
    description="Inserta encabezados, pies de página y numeración dinámica {page}/{total} con alineación personalizable en un PDF.",
    category="pdf_content",
    parameters={
        "input_pdf": ToolParameter(
            name="input_pdf",
            type=str,
            required=True,
            description="Ruta del archivo PDF original."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta de destino del PDF con encabezados y pies aplicados."
        ),
        "header_text": ToolParameter(
            name="header_text",
            type=str,
            required=False,
            default="",
            description="Texto del encabezado (soporta {page} y {total})."
        ),
        "footer_text": ToolParameter(
            name="footer_text",
            type=str,
            required=False,
            default="",
            description="Texto del pie de página (soporta {page} y {total})."
        ),
        "position": ToolParameter(
            name="position",
            type=str,
            required=False,
            default="CENTER",
            description="Alineación: LEFT, CENTER o RIGHT."
        ),
        "font_size": ToolParameter(
            name="font_size",
            type=float,
            required=False,
            default=10.0,
            description="Tamaño de tipografía en puntos."
        ),
        "margin_pt": ToolParameter(
            name="margin_pt",
            type=float,
            required=False,
            default=36.0,
            description="Margen en puntos."
        ),
        "page_range": ToolParameter(
            name="page_range",
            type=str,
            required=False,
            default="",
            description="Rango de páginas (ej. '1-3, 5') o vacío para todas."
        ),
        "start_page_num": ToolParameter(
            name="start_page_num",
            type=int,
            required=False,
            default=1,
            description="Número inicial para la variable {page}."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_add_page_numbers_headers(
    input_pdf: str,
    output_pdf: str,
    header_text: str = "",
    footer_text: str = "",
    position: str = "CENTER",
    font_size: float = 10.0,
    margin_pt: float = 36.0,
    page_range: str = "",
    start_page_num: int = 1
) -> ToolResult:
    """Handler para insertar encabezados, pies y numeración en un PDF."""
    try:
        res_path = apply_headers_footers(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            header_text=header_text,
            footer_text=footer_text,
            position=position,
            font_size=font_size,
            margin_pt=margin_pt,
            page_range=page_range,
            start_page_num=start_page_num
        )
        return ToolResult(
            success=True,
            output_files=[res_path],
            data={"output_pdf": res_path}
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_add_page_numbers_headers: {str(e)}"
        )
