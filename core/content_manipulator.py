"""
Módulo de compatibilidad y re-exportación para core/pdf/content_manipulator.py.
"""

from core.pdf.content_manipulator import (
    highlight_words,
    redact_words,
    manipulate_by_pos,
    highlight_by_pattern,
    highlight_numbers,
    NAMED_COLORS,
)

__all__ = [
    "highlight_words",
    "redact_words",
    "manipulate_by_pos",
    "highlight_by_pattern",
    "highlight_numbers",
    "NAMED_COLORS",
]
