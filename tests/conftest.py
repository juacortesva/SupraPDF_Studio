"""
Configuración global de fixtures para la suite de pruebas de SupraPDF Studio.
Proporciona el fixture de QApplication para pruebas de UI con PySide6.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qapp():
    """Garantiza la existencia de una única instancia de QApplication para pruebas de UI."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv[:1])
    yield app
