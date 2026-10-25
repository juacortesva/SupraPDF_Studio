"""
Herramientas tipadas de análisis documental RAG Local y resumen extractivo
para SupraPDF Studio (v1.1.0 Onyx).
Expuestas y registradas en el ToolRegistry central conforme a DEC-006 (Alternativa B).
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from core.rag.rag_engine import query_document, summarize_document
from core.tools.registry import ToolParameter, ToolResult, register_tool


@register_tool(
    name="query_pdf_content",
    description="Consulta el contenido de un documento PDF utilizando el motor RAG Local BM25, obteniendo extractos literales y citas verificables de página.",
    category="analysis",
    parameters={
        "pdf_path": ToolParameter(
            name="pdf_path",
            type=str,
            required=True,
            description="Ruta del archivo PDF a consultar."
        ),
        "query": ToolParameter(
            name="query",
            type=str,
            required=True,
            description="Pregunta o consulta textual a buscar en el documento."
        ),
        "max_results": ToolParameter(
            name="max_results",
            type=int,
            required=False,
            default=3,
            description="Número máximo de citas relevantes a recuperar."
        )
    },
    is_destructive=False,
    supports_batch=False
)
def tool_query_pdf_content(
    pdf_path: str,
    query: str,
    max_results: int = 3
) -> ToolResult:
    """Handler para ejecutar consultas documentales con citas estrictas."""
    try:
        res = query_document(pdf_path=pdf_path, query=query, top_k=max_results)
        return ToolResult(
            success=True,
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_query_pdf_content: {str(e)}"
        )


@register_tool(
    name="summarize_pdf_document",
    description="Genera un resumen estructurado extractivo de un documento PDF por página y puntos clave basados en densidad informativa.",
    category="analysis",
    parameters={
        "pdf_path": ToolParameter(
            name="pdf_path",
            type=str,
            required=True,
            description="Ruta del archivo PDF a resumir."
        ),
        "max_points_per_page": ToolParameter(
            name="max_points_per_page",
            type=int,
            required=False,
            default=2,
            description="Cantidad máxima de oraciones clave a extraer por página."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_summarize_pdf_document(
    pdf_path: str,
    max_points_per_page: int = 2
) -> ToolResult:
    """Handler para generar resumen extractivo de un PDF."""
    try:
        res = summarize_document(pdf_path=pdf_path, max_points_per_page=max_points_per_page)
        return ToolResult(
            success=True,
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_summarize_pdf_document: {str(e)}"
        )
