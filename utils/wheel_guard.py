"""
Event filter global para evitar cambios accidentales por rueda del ratón en QComboBox cerrados.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QComboBox


class ComboBoxWheelGuard(QObject):
    """
    Ignora eventos QEvent.Type.Wheel sobre QComboBox cuando su menú desplegable
    no está visible, evitando cambios accidentales al hacer scroll en paneles.
    """

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if event is not None and event.type() == QEvent.Type.Wheel and isinstance(obj, QComboBox):
            view = obj.view()
            if view is None or not view.isVisible():
                event.ignore()
                return True
        return super().eventFilter(obj, event)
