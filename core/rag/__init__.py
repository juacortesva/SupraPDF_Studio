"""
Módulo de Recuperación Aumentada por Generación (RAG) Local y Análisis Documental.
Implementa DEC-006 (Alternativa B / ADR-013 / Requisito F20).
"""

from core.rag.rag_engine import (
    DocumentBlock,
    DocumentIndex,
    query_document,
    summarize_document
)

__all__ = [
    "DocumentBlock",
    "DocumentIndex",
    "query_document",
    "summarize_document"
]
