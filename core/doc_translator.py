"""
Módulo puente de traducción documental para SupraPDF Studio.
Re-exporta los símbolos principales desde core/translation/doc_translator.py.
"""

from core.translation.doc_translator import (
    segment_text,
    DocumentTranslator,
    doc_translator,
    translate_pdf_document,
)

__all__ = ["segment_text", "DocumentTranslator", "doc_translator", "translate_pdf_document"]
