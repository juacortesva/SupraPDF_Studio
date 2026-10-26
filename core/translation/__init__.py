"""
Módulo de Traducción Documental para SupraPDF Studio.
"""

from core.translation.doc_translator import (
    segment_text,
    DocumentTranslator,
    doc_translator,
    translate_pdf_document,
)

__all__ = ["segment_text", "DocumentTranslator", "doc_translator", "translate_pdf_document"]
