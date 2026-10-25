"""
Herramientas tipadas de comparación de documentos PDF, inspección forense y sanitización
para SupraPDF Studio (v1.1.0 Onyx).
Expuestas y registradas en el ToolRegistry central.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from core.comparison.pdf_comparator import compare_pdfs
from core.metadata.metadata_inspector import inspect_metadata, sanitize_metadata, update_metadata
from core.tools.registry import ToolParameter, ToolResult, register_tool


@register_tool(
    name="compare_pdf_documents",
    description="Compara dos documentos PDF a nivel estructural, textual y visual de píxeles, generando opcionalmente un PDF con diferencias resaltadas.",
    category="analysis",
    parameters={
        "pdf_path_a": ToolParameter(
            name="pdf_path_a",
            type=str,
            required=True,
            description="Ruta del primer archivo PDF (documento original/base)."
        ),
        "pdf_path_b": ToolParameter(
            name="pdf_path_b",
            type=str,
            required=True,
            description="Ruta del segundo archivo PDF (documento modificado/revisado)."
        ),
        "generate_diff_pdf": ToolParameter(
            name="generate_diff_pdf",
            type=bool,
            required=False,
            default=False,
            description="Si es True, genera un archivo PDF con el mapa de calor visual de discrepancias."
        )
    },
    is_destructive=False,
    supports_batch=False
)
def tool_compare_pdf_documents(
    pdf_path_a: str,
    pdf_path_b: str,
    generate_diff_pdf: bool = False
) -> ToolResult:
    """Handler para ejecutar comparación integral entre dos PDFs."""
    try:
        out_diff = None
        if generate_diff_pdf:
            base_dir = os.path.dirname(os.path.abspath(pdf_path_a))
            name_a = os.path.splitext(os.path.basename(pdf_path_a))[0]
            name_b = os.path.splitext(os.path.basename(pdf_path_b))[0]
            out_diff = os.path.join(base_dir, f"diff_{name_a}_vs_{name_b}.pdf")

        res = compare_pdfs(
            pdf_path_a=pdf_path_a,
            pdf_path_b=pdf_path_b,
            output_diff_pdf=out_diff
        )

        output_files = [res["output_diff_pdf"]] if res.get("output_diff_pdf") else []

        return ToolResult(
            success=True,
            output_files=output_files,
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_compare_pdf_documents: {str(e)}"
        )


@register_tool(
    name="inspect_pdf_metadata",
    description="Inspecciona exhaustivamente el diccionario /Info, flujos XML XMP, versión, cifrado, permisos y fuentes de un PDF.",
    category="analysis",
    parameters={
        "pdf_path": ToolParameter(
            name="pdf_path",
            type=str,
            required=True,
            description="Ruta del archivo PDF a auditar."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_inspect_pdf_metadata(
    pdf_path: str
) -> ToolResult:
    """Handler para auditar metadatos de un PDF."""
    try:
        res = inspect_metadata(pdf_path=pdf_path)
        return ToolResult(
            success=True,
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_inspect_pdf_metadata: {str(e)}"
        )


@register_tool(
    name="sanitize_pdf_metadata",
    description="Sanitiza y purga de forma 100% destructiva el diccionario /Info, XMP, miniaturas y metadatos privados de un PDF.",
    category="analysis",
    parameters={
        "input_pdf": ToolParameter(
            name="input_pdf",
            type=str,
            required=True,
            description="Ruta del archivo PDF a sanitizar."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta de destino del archivo PDF libre de metadatos."
        )
    },
    is_destructive=True,
    supports_batch=True
)
def tool_sanitize_pdf_metadata(
    input_pdf: str,
    output_pdf: str
) -> ToolResult:
    """Handler para purgar y sanitizar metadatos de un PDF."""
    try:
        res = sanitize_metadata(
            pdf_path=input_pdf,
            output_pdf=output_pdf
        )
        return ToolResult(
            success=True,
            output_files=[res["output_pdf"]],
            data=res
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_sanitize_pdf_metadata: {str(e)}"
        )
