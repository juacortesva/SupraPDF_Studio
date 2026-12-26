"""
Event filter global para QComboBox:
  - Evita cambios accidentales por rueda del ratón cuando el desplegable está cerrado.
  - Conecta los QComboBox no editables al popup flotante vectorial OnyxComboPopup.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QComboBox


_ACTIVE_WHEEL_GUARDS: list[QObject] = []


def get_active_wheel_guards() -> list[QObject]:
    return list(_ACTIVE_WHEEL_GUARDS)


class ComboBoxWheelGuard(QObject):
    """
    Event filter global para QComboBox:
      - Ignora eventos QEvent.Type.Wheel cuando su menú desplegable está cerrado.
      - Redirige la apertura de QComboBox no editables a OnyxComboPopup.
    """

    _WATCHED_EVENTS = (
        QEvent.Type.Wheel,
        QEvent.Type.Polish,
        QEvent.Type.MouseButtonPress,
        QEvent.Type.MouseButtonDblClick,
        QEvent.Type.KeyPress,
        QEvent.Type.Hide,
        QEvent.Type.EnabledChange,
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        _ACTIVE_WHEEL_GUARDS.append(self)
        self.destroyed.connect(
            lambda _obj=None, ref=self: _ACTIVE_WHEEL_GUARDS.remove(ref)
            if ref in _ACTIVE_WHEEL_GUARDS else None
        )

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if event is None:
            return False
        et = event.type()
        if et not in self._WATCHED_EVENTS:
            return False
        if isinstance(obj, QComboBox):
            if et == QEvent.Type.Wheel:
                from ui.widgets.onyx_combo_popup import is_combobox_popup_visible

                if is_combobox_popup_visible(obj):
                    return False
                view = obj.view()
                if view is None or not view.isVisible():
                    event.ignore()
                    return True
                return False

            if not obj.property("_supra_popup_configured"):
                from utils.theme import configure_combobox_popup
                configure_combobox_popup(obj)

            if et != QEvent.Type.Polish:
                from ui.widgets.onyx_combo_popup import handle_combobox_popup_event
                if handle_combobox_popup_event(obj, event):
                    return True
        return False
