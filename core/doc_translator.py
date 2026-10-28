"""
Módulo puente de traducción documental y Lector Bilingüe para SupraPDF Studio.
Re-exporta los símbolos principales desde core/translation/doc_translator.py.
"""

from core.translation.doc_translator import (
    segment_text,
    DocumentTranslator,
    doc_translator,
    translate_pdf_document,
    translate_pdf_to_markdown,
    extract_and_translate_pdf,
    export_to_md,
    export_to_txt,
    export_to_docx,
    export_to_layout_pdf,
    export_markdown_to_md,
    export_markdown_to_txt,
    export_markdown_to_docx,
    export_markdown_to_pdf,
    generate_layout_pdf,
)

__all__ = [
    "segment_text",
    "DocumentTranslator",
    "doc_translator",
    "translate_pdf_document",
    "translate_pdf_to_markdown",
    "extract_and_translate_pdf",
    "export_to_md",
    "export_to_txt",
    "export_to_docx",
    "export_to_layout_pdf",
    "export_markdown_to_md",
    "export_markdown_to_txt",
    "export_markdown_to_docx",
    "export_markdown_to_pdf",
    "generate_layout_pdf",
]
