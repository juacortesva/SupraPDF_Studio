"""
Espejo de pruebas de `BilingualReaderPanel` en `tests/core/test_bilingual_reader_panel.py`
para garantizar compatibilidad directa con la invocación CLI:
`pytest tests/core/test_bilingual_reader.py tests/core/test_bilingual_reader_panel.py -v`
"""

from tests.ui.test_bilingual_reader_panel import (
    qapp,
    sample_pdf,
    TestBilingualReaderPanelUI,
)

__all__ = ["qapp", "sample_pdf", "TestBilingualReaderPanelUI"]
