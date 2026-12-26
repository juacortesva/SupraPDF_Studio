"""
Herramientas tipadas de conversión de imágenes, rasterización y OCR para SupraPDF Studio (v1.1.0).
Expuestas y registradas en el ToolRegistry central para el Asistente IA y flujos de trabajo.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from core.converters.image_converter import images_to_pdf, pdf_to_images
from core.geometry import PageGeometryConfig, PageOrientation, PageSize
from core.ocr.ocr_engine import ocr_engine
from core.tools.registry import ToolParameter, ToolResult, register_tool


@register_tool(
    name="convert_images_to_pdf",
    description="Convierte una lista de imágenes en un documento PDF consolidado con geometría configurable.",
    category="converters",
    parameters={
        "image_paths": ToolParameter(
            name="image_paths",
            type=list,
            required=True,
            description="Lista de rutas absolutas de las imágenes a compilar."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta de destino del archivo PDF resultante."
        ),
        "page_size": ToolParameter(
            name="page_size",
            type=str,
            required=False,
            default="A4",
            description="Tamaño estándar de página: A4, LETTER, LEGAL, A3, A5, ORIGINAL o CUSTOM."
        ),
        "orientation": ToolParameter(
            name="orientation",
            type=str,
            required=False,
            default="PORTRAIT",
            description="Orientación de la página: PORTRAIT, LANDSCAPE o AUTO."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_convert_images_to_pdf(
    image_paths: List[str],
    output_pdf: str,
    page_size: str = "A4",
    orientation: str = "PORTRAIT"
) -> ToolResult:
    """Handler para convertir secuencia de imágenes a PDF."""
    try:
        try:
            size_enum = PageSize(page_size.upper())
        except ValueError:
            size_enum = PageSize.A4

        try:
            orient_enum = PageOrientation(orientation.upper())
        except ValueError:
            orient_enum = PageOrientation.PORTRAIT

        geom = PageGeometryConfig(size=size_enum, orientation=orient_enum)
        final_pdf = images_to_pdf(image_paths=image_paths, output_pdf=output_pdf, geometry=geom)

        return ToolResult(
            success=True,
            output_files=[final_pdf],
            data={"page_count": len(image_paths), "output_path": final_pdf}
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_convert_images_to_pdf: {str(e)}"
        )


@register_tool(
    name="extract_pdf_pages_to_images",
    description="Renderiza y extrae páginas de un documento PDF como archivos de imagen independientes.",
    category="converters",
    parameters={
        "pdf_path": ToolParameter(
            name="pdf_path",
            type=str,
            required=True,
            description="Ruta del archivo PDF a procesar."
        ),
        "output_dir": ToolParameter(
            name="output_dir",
            type=str,
            required=True,
            description="Directorio de destino para las imágenes extraídas."
        ),
        "dpi": ToolParameter(
            name="dpi",
            type=int,
            required=False,
            default=150,
            description="Resolución de rasterizado en DPI (puntos por pulgada)."
        ),
        "image_format": ToolParameter(
            name="image_format",
            type=str,
            required=False,
            default="png",
            description="Formato de las imágenes resultantes: png, jpg o webp."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_extract_pdf_pages_to_images(
    pdf_path: str,
    output_dir: str,
    dpi: int = 150,
    image_format: str = "png"
) -> ToolResult:
    """Handler para exportar páginas PDF a imágenes."""
    try:
        images = pdf_to_images(
            pdf_path=pdf_path,
            output_dir=output_dir,
            dpi=dpi,
            image_format=image_format
        )
        return ToolResult(
            success=True,
            output_files=images,
            data={"image_count": len(images), "output_dir": output_dir}
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_extract_pdf_pages_to_images: {str(e)}"
        )


@register_tool(
    name="ocr_pdf_document",
    description="Aplica OCR offline con el motor nativo de Windows (WinRT) para generar un documento PDF con capa de texto buscable.",
    category="ocr",
    parameters={
        "input_pdf": ToolParameter(
            name="input_pdf",
            type=str,
            required=True,
            description="Ruta del documento PDF escaneado o imagen de entrada."
        ),
        "output_pdf": ToolParameter(
            name="output_pdf",
            type=str,
            required=True,
            description="Ruta de destino del PDF generado con texto buscable."
        ),
        "lang": ToolParameter(
            name="lang",
            type=str,
            required=False,
            default="spa+eng",
            description="Idiomas de reconocimiento OCR (ej. spa, eng, spa+eng)."
        ),
        "dpi": ToolParameter(
            name="dpi",
            type=int,
            required=False,
            default=200,
            description="Resolución de rasterizado DPI para procesamiento OCR."
        )
    },
    is_destructive=False,
    supports_batch=True
)
def tool_ocr_pdf_document(
    input_pdf: str,
    output_pdf: str,
    lang: str = "spa+eng",
    dpi: int = 200
) -> ToolResult:
    """Handler para ejecutar OCR sobre un documento."""
    try:
        final_pdf = ocr_engine.create_searchable_pdf(
            input_path=input_pdf,
            output_pdf=output_pdf,
            lang=lang,
            dpi=dpi
        )
        return ToolResult(
            success=True,
            output_files=[final_pdf],
            data={"searchable": True, "output_path": final_pdf}
        )
    except Exception as e:
        return ToolResult(
            success=False,
            error_message=f"Fallo en tool_ocr_pdf_document: {str(e)}"
        )
