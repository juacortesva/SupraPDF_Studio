"""
Módulo puente de compatibilidad para TranslatorPanel -> BilingualReaderPanel (v1.1.0 Onyx).
Redirige todas las importaciones al nuevo Lector Bilingüe (`ui/panels/bilingual_reader_panel.py`).
"""

from ui.panels.bilingual_reader_panel import (
    BilingualReaderPanel,
    TranslatorPanel,
    SOURCE_LANGUAGES as LANGUAGES,
    TARGET_LANGUAGES,
    ACCENT,
)

__all__ = [
    "BilingualReaderPanel",
    "TranslatorPanel",
    "LANGUAGES",
    "TARGET_LANGUAGES",
    "ACCENT",
]
