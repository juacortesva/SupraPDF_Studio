"""
Pruebas unitarias para el módulo transversal de geometría de página (core/geometry.py).
Certifica conversiones métricas, dimensiones estándar, orientación y áreas imprimibles.
"""

import pytest
from core.geometry import (
    PageSize,
    PageOrientation,
    Margins,
    PageGeometryConfig,
    STANDARD_PAGE_SIZES_PT,
    mm_to_pt,
    pt_to_mm,
    in_to_pt,
    pt_to_in
)

try:
    import pymupdf as fitz
except ImportError:
    fitz = None


class TestUnitConversions:
    """Pruebas de precisión matemática para conversiones tipográficas."""

    def test_mm_and_pt_roundtrip(self):
        """Verifica que la conversión mm -> pt -> mm sea biyectiva y sin pérdidas."""
        original_mm = 210.0  # Ancho estándar A4
        points = mm_to_pt(original_mm)
        assert abs(points - 595.27559) < 0.01

        recovered_mm = pt_to_mm(points)
        assert abs(recovered_mm - original_mm) < 0.0001

    def test_in_and_pt_roundtrip(self):
        """Verifica conversión de pulgadas a puntos tipográficos."""
        inches = 8.5  # Ancho Carta
        points = in_to_pt(inches)
        assert points == 612.0
        assert pt_to_in(points) == 8.5


class TestMargins:
    """Pruebas del objeto de valor Margins."""

    def test_default_margins(self):
        margins = Margins()
        assert margins.top == 0.0
        assert margins.bottom == 0.0
        assert margins.left == 0.0
        assert margins.right == 0.0
        assert margins.to_pt_tuple() == (0.0, 0.0, 0.0, 0.0)

    def test_margins_from_mm(self):
        margins = Margins.from_mm(top=10.0, bottom=15.0, left=20.0, right=25.0)
        assert abs(margins.top - mm_to_pt(10.0)) < 0.001
        assert abs(margins.bottom - mm_to_pt(15.0)) < 0.001
        assert abs(margins.left - mm_to_pt(20.0)) < 0.001
        assert abs(margins.right - mm_to_pt(25.0)) < 0.001

    def test_uniform_margins(self):
        m_pt = Margins.uniform(36.0)
        assert m_pt.top == 36.0 and m_pt.bottom == 36.0 and m_pt.left == 36.0 and m_pt.right == 36.0

        m_mm = Margins.uniform_mm(10.0)
        assert abs(m_mm.top - mm_to_pt(10.0)) < 0.001

    def test_to_dicts(self):
        m = Margins(top=10.0, bottom=20.0, left=30.0, right=40.0)
        d_pt = m.to_dict_pt()
        assert d_pt == {"top": 10.0, "bottom": 20.0, "left": 30.0, "right": 40.0}

        d_mm = m.to_dict_mm()
        assert abs(d_mm["top"] - pt_to_mm(10.0)) < 0.001


class TestPageGeometryConfig:
    """Pruebas de la configuración transversal de geometría."""

    def test_standard_a4_portrait(self):
        cfg = PageGeometryConfig(size=PageSize.A4, orientation=PageOrientation.PORTRAIT)
        w, h = cfg.get_dimensions_pt()
        assert abs(w - 595.275) < 0.01
        assert abs(h - 841.889) < 0.01
        assert w < h

    def test_standard_a4_landscape(self):
        cfg = PageGeometryConfig(size=PageSize.A4, orientation=PageOrientation.LANDSCAPE)
        w, h = cfg.get_dimensions_pt()
        assert abs(w - 841.889) < 0.01
        assert abs(h - 595.275) < 0.01
        assert w > h

    def test_standard_letter(self):
        cfg = PageGeometryConfig(size=PageSize.LETTER, orientation=PageOrientation.PORTRAIT)
        w, h = cfg.get_dimensions_pt()
        assert w == 612.0
        assert h == 792.0

    def test_standard_legal(self):
        cfg = PageGeometryConfig(size=PageSize.LEGAL, orientation=PageOrientation.PORTRAIT)
        w, h = cfg.get_dimensions_pt()
        assert w == 612.0
        assert h == 1008.0

    def test_custom_dimensions(self):
        cfg = PageGeometryConfig(
            size=PageSize.CUSTOM,
            orientation=PageOrientation.PORTRAIT,
            custom_width_pt=500.0,
            custom_height_pt=700.0
        )
        w, h = cfg.get_dimensions_pt()
        assert w == 500.0
        assert h == 700.0

    def test_original_dimensions(self):
        cfg = PageGeometryConfig(size=PageSize.ORIGINAL, orientation=PageOrientation.PORTRAIT)
        w, h = cfg.get_dimensions_pt(original_width=400.0, original_height=600.0)
        assert w == 400.0
        assert h == 600.0

    def test_auto_orientation(self):
        cfg = PageGeometryConfig(size=PageSize.A4, orientation=PageOrientation.AUTO)
        # Con original apaisado (ancho > alto), debe generar LANDSCAPE
        w1, h1 = cfg.get_dimensions_pt(original_width=800.0, original_height=600.0)
        assert w1 > h1

        # Con original vertical (alto > ancho), debe generar PORTRAIT
        w2, h2 = cfg.get_dimensions_pt(original_width=600.0, original_height=800.0)
        assert w2 < h2

    def test_printable_rect_and_dimensions(self):
        margins = Margins(top=30.0, bottom=40.0, left=50.0, right=60.0)
        cfg = PageGeometryConfig(
            size=PageSize.LETTER,
            orientation=PageOrientation.PORTRAIT,
            margins=margins
        )
        x0, y0, x1, y1 = cfg.get_printable_rect_pt()
        assert x0 == 50.0
        assert y0 == 30.0
        assert x1 == 612.0 - 60.0
        assert y1 == 792.0 - 40.0

        useful_w, useful_h = cfg.get_printable_dimensions_pt()
        assert useful_w == (612.0 - 50.0 - 60.0)
        assert useful_h == (792.0 - 30.0 - 40.0)

    def test_excessive_margins_raise_value_error(self):
        """Verifica que márgenes que sobrepasen la página lancen ValueError."""
        excessive_margins = Margins(top=500.0, bottom=500.0, left=400.0, right=400.0)
        cfg = PageGeometryConfig(size=PageSize.A4, margins=excessive_margins)
        with pytest.raises(ValueError, match="Márgenes inválidos"):
            cfg.get_printable_rect_pt()

    def test_fitz_rect_generation(self):
        cfg = PageGeometryConfig(size=PageSize.LETTER, orientation=PageOrientation.PORTRAIT)
        rect = cfg.to_fitz_rect()
        assert rect.x0 == 0.0
        assert rect.y0 == 0.0
        assert rect.x1 == 612.0
        assert rect.y1 == 792.0

    def test_from_page_detection(self):
        # 1. Tupla que simula A4 portrait
        a4_w, a4_h = STANDARD_PAGE_SIZES_PT[PageSize.A4]
        cfg1 = PageGeometryConfig.from_page((a4_w, a4_h))
        assert cfg1.size == PageSize.A4
        assert cfg1.orientation == PageOrientation.PORTRAIT

        # 2. Tupla que simula Letter landscape
        cfg2 = PageGeometryConfig.from_page((792.0, 612.0))
        assert cfg2.size == PageSize.LETTER
        assert cfg2.orientation == PageOrientation.LANDSCAPE

        # 3. Dimensiones desconocidas se clasifican como CUSTOM
        cfg3 = PageGeometryConfig.from_page((333.0, 444.0))
        assert cfg3.size == PageSize.CUSTOM
        assert cfg3.custom_width_pt == 333.0
        assert cfg3.custom_height_pt == 444.0

    def test_img2pdf_layout_builder(self):
        cfg = PageGeometryConfig(
            size=PageSize.A4,
            orientation=PageOrientation.PORTRAIT,
            margins=Margins.uniform(10.0)
        )
        layout_fun = cfg.to_img2pdf_layout()
        assert callable(layout_fun)
