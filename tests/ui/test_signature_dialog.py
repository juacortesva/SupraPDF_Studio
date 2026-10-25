"""
Pruebas unitarias para el pad de firmas y extracción de tinta (ui/dialogs/signature_dialog.py).
Certifica el cumplimiento del Requisito F05 y DEC-010:
- Captura de trazos a mano alzada y curvatura suave.
- Algoritmo de transparencia para remoción de fondo blanco en imágenes importadas.
- Diálogo modal con selección de tinta y aviso legal de rúbrica gráfica.
"""

import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QColor, QPainter
from ui.dialogs.signature_dialog import (
    SignaturePadCanvas, SignatureDialog, remove_white_background
)


class TestSignaturePad:
    """Verificación de funcionalidad del lienzo y diálogo de firmas."""

    def test_canvas_initial_state(self, qapp):
        canvas = SignaturePadCanvas()
        assert canvas.is_empty() is True
        img = canvas.render_signature_image()
        assert img.isNull() is False

    def test_canvas_drawing_and_rendering(self, qapp):
        canvas = SignaturePadCanvas()
        canvas.set_ink_color(QColor("#1E40AF"))
        canvas.set_pen_width(4)

        # Simular trazo de ratón
        class MockMouseEvent:
            def __init__(self, pos, button=Qt.MouseButton.LeftButton, buttons=Qt.MouseButton.LeftButton):
                self._pos = QPointF(pos[0], pos[1])
                self._button = button
                self._buttons = buttons

            def position(self):
                return self._pos

            def button(self):
                return self._button

            def buttons(self):
                return self._buttons

        canvas.mousePressEvent(MockMouseEvent((50, 50)))
        canvas.mouseMoveEvent(MockMouseEvent((100, 70)))
        canvas.mouseMoveEvent(MockMouseEvent((150, 100)))
        canvas.mouseReleaseEvent(MockMouseEvent((200, 120)))

        assert canvas.is_empty() is False
        assert len(canvas._paths) == 1

        # Renderizar a imagen transparente
        sig_img = canvas.render_signature_image(auto_crop=True)
        assert sig_img.isNull() is False
        assert sig_img.format() == QImage.Format.Format_ARGB32
        assert sig_img.width() > 0
        assert sig_img.height() > 0

    def test_remove_white_background_algorithm(self, qapp):
        # Crear imagen sintética de 50x50: fondo blanco con un cuadro negro en el centro
        img = QImage(50, 50, QImage.Format.Format_ARGB32)
        img.fill(QColor("white"))

        painter = QPainter(img)
        painter.fillRect(20, 20, 10, 10, QColor("black"))
        painter.end()

        # Antes de procesar: el fondo es blanco opaco (alpha = 255)
        assert img.pixelColor(5, 5).alpha() == 255
        assert img.pixelColor(25, 25).alpha() == 255

        # Procesar con remove_white_background
        transparent_img = remove_white_background(img, threshold=220)

        # El pixel de fondo blanco ahora debe ser completamente transparente (alpha = 0)
        assert transparent_img.pixelColor(5, 5).alpha() == 0

        # El pixel del trazo negro debe seguir siendo opaco (alpha = 255)
        assert transparent_img.pixelColor(25, 25).alpha() == 255
        assert transparent_img.pixelColor(25, 25).red() == 0

    def test_signature_dialog_initialization(self, qapp):
        dlg = SignatureDialog()
        assert dlg.canvas is not None
        assert dlg.btn_clear is not None
        assert dlg.btn_apply is not None

        # Cambiar tintas
        dlg._set_color("#000000")
        assert dlg.canvas._pen_color == QColor("#000000")

        dlg._set_color("#1E40AF")
        assert dlg.canvas._pen_color == QColor("#1E40AF")

        dlg.close()
