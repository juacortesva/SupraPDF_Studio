"""
Módulo de Manipulación de Contenido PDF para SupraPDF Studio.
"""

from core.pdf.content_manipulator import (
    highlight_words,
    redact_words,
    manipulate_by_pos,
    highlight_by_pattern,
    highlight_numbers,
)
from core.pdf.headers_footers import apply_headers_footers, parse_page_range

__all__ = [
    "highlight_words",
    "redact_words",
    "manipulate_by_pos",
    "highlight_by_pattern",
    "highlight_numbers",
    "apply_headers_footers",
    "parse_page_range"
]
