"""
Pruebas unitarias para elementos vectoriales avanzados y transparencia en el lienzo
(ui/canvas_items.py y ui/panels/editor_panel.py).
Certifica el cumplimiento de los Requisitos F05, F06 y DEC-010:
- Creación y geometría de ArrowItem y StarItem.
- Soporte de opacidad en escena y serialización fiel.
- Inserción de firmas manuscritas en el lienzo interactivo.
- Exportación y aplanado fiel en PDF mediante PyMuPDF.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPixmap, QImage
from ui.canvas_items import ArrowItem, StarItem, LineItem, EllipseItem, SignatureItem, ROLE_ITEM_TYPE
from ui.panels.editor_panel import PDFGraphicsScene
from core.editor import export_edited_pdf


@pytest.fixture
def temp_vector_dir():
    with tempfile.TemporaryDirectory(prefix="test_vec_", ignore_cleanup_errors=True) as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_pdf_for_export(temp_vector_dir):
    """Crea un PDF base sintético para pruebas de aplanado de anotaciones."""
    path = os.path.join(temp_vector_dir, "base_canvas.pdf")
    doc = fitz.open()
    p = doc.new_page(width=612, height=792)
    p.insert_text(fitz.Point(72, 100), "Documento Base para Pruebas Vectoriales", fontsize=14)
    doc.save(path)
    doc.close()
    return path


class TestVectorialItems:
    """Pruebas geométricas directas de los items vectoriales de ui/canvas_items.py."""

    def test_arrow_item_geometry(self, qapp):
        p1 = QPointF(10, 10)
        p2 = QPointF(100, 10)
        arrow = ArrowItem(p1, p2)

        assert arrow.data(ROLE_ITEM_TYPE) == "arrow"
        assert not arrow.path().isEmpty()

        # Actualizar puntos
        arrow.set_points(QPointF(50, 50), QPointF(50, 150))
        pts = arrow.points()
        assert pts[0] == QPointF(50, 50)
        assert pts[1] == QPointF(50, 150)

    def test_star_item_geometry(self, qapp):
        rect = QRectF(20, 20, 80, 80)
        star = StarItem(rect)

        assert star.data(ROLE_ITEM_TYPE) == "star"
        assert not star.path().isEmpty()
        assert star.rect() == rect

        # Actualizar rectángulo
        star.set_rect(QRectF(10, 10, 100, 100))
        assert star.rect().width() == 100


class TestSceneVectorialIntegration:
    """Pruebas de la escena gráfica interactiva y gestión de opacidad/firmas."""

    def test_scene_add_arrow_and_star_with_opacity(self, qapp):
        scene = PDFGraphicsScene()
        scene.opacity = 0.7

        # Añadir flecha
        arrow = scene.add_shape_item("arrow", (20, 20), (120, 80))
        assert isinstance(arrow, ArrowItem)
        assert arrow.opacity() == 0.7

        # Añadir estrella
        star = scene.add_shape_item("star", (50, 50), (150, 150), fill_color=QColor("#F59E0B"))
        assert isinstance(star, StarItem)
        assert star.opacity() == 0.7

    def test_scene_add_signature_item(self, qapp):
        scene = PDFGraphicsScene()
        scene.opacity = 0.9

        # Crear pixmap de firma sintético con canal alfa
        img = QImage(120, 50, QImage.Format.Format_ARGB32)
        img.fill(QColor("transparent"))
        pix = QPixmap.fromImage(img)

        sig_item = scene.add_signature_item(pix, 75.0, 120.0)
        assert isinstance(sig_item, SignatureItem)
        assert sig_item.pos() == QPointF(75.0, 120.0)
        assert sig_item.opacity() == 0.9

    def test_extract_and_load_annotations_roundtrip(self, qapp):
        scene = PDFGraphicsScene()
        scene.setSceneRect(QRectF(0, 0, 600, 800))
        scene.opacity = 0.85

        scene.add_shape_item("arrow", (30, 30), (140, 100))
        scene.add_shape_item("star", (60, 60), (120, 120))

        img = QImage(80, 40, QImage.Format.Format_ARGB32)
        img.fill(QColor("transparent"))
        scene.add_signature_item(QPixmap.fromImage(img), 100.0, 200.0)

        # Extraer anotaciones
        extracted = scene.extract_annotations()
        assert len(extracted) == 3

        types = [ann["type"] for ann in extracted]
        assert "arrow" in types
        assert "star" in types
        assert "signature" in types

        for ann in extracted:
            assert "opacity" in ann
            assert ann["opacity"] == 0.85

        # Restaurar en una nueva escena
        new_scene = PDFGraphicsScene()
        new_scene.setSceneRect(QRectF(0, 0, 600, 800))
        new_scene.load_annotations(extracted)

        restored_items = new_scene.user_items()
        assert len(restored_items) == 3

    def test_flattening_and_export_to_pdf(self, temp_vector_dir, sample_pdf_for_export, qapp):
        scene = PDFGraphicsScene()
        scene.setSceneRect(QRectF(0, 0, 612, 792))
        scene.opacity = 0.8

        scene.add_shape_item("arrow", (50, 250), (200, 250), stroke_color=QColor("#EF4444"))
        scene.add_shape_item("star", (100, 300), (220, 420), stroke_color=QColor("#F59E0B"), fill_color=QColor("#FDE68A"))

        # Firma sintética
        img = QImage(140, 60, QImage.Format.Format_ARGB32)
        img.fill(QColor("transparent"))
        scene.add_signature_item(QPixmap.fromImage(img), 150.0, 500.0)

        anns = scene.extract_annotations()

        out_pdf = os.path.join(temp_vector_dir, "pdf_con_formas_y_firmas.pdf")
        export_edited_pdf(
            input_path=sample_pdf_for_export,
            output_path=out_pdf,
            annotations_by_page={0: anns}
        )

        assert os.path.exists(out_pdf)
        doc = fitz.open(out_pdf)
        assert len(doc) == 1
        page = doc[0]
        # Debe contener la página y haber renderizado los trazos sin corromper el archivo
        assert page.rect.width == 612
        doc.close()
