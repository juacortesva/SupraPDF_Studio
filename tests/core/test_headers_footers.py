"""
Pruebas unitarias para el generador de encabezados, pies de página y numeración
(core/pdf/headers_footers.py).
Certifica el cumplimiento del Requisito F04 y DEC-010:
- Sustitución dinámica de variables {page} y {total}.
- Inserción en posiciones LEFT, CENTER, RIGHT.
- Filtrado por rango de páginas.
- Invocación a través de ToolRegistry.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from core.pdf.headers_footers import apply_headers_footers, parse_page_range
from core.tools.registry import ToolRegistry


@pytest.fixture
def temp_hf_dir():
    with tempfile.TemporaryDirectory(prefix="test_hf_", ignore_cleanup_errors=True) as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_multipage_pdf(temp_hf_dir):
    """Crea un PDF sintético de 3 páginas para pruebas de encabezados y numeración."""
    pdf_path = os.path.join(temp_hf_dir, "base_doc.pdf")
    doc = fitz.open()

    for i in range(3):
        p = doc.new_page(width=612, height=792)
        p.insert_text(fitz.Point(72, 200), f"Contenido central de la pagina {i + 1}", fontsize=12)

    doc.save(pdf_path)
    doc.close()
    return pdf_path


class TestHeadersFooters:
    """Verificación funcional de la numeración y encabezados."""

    def test_parse_page_range(self):
        assert parse_page_range("", 5) == [0, 1, 2, 3, 4]
        assert parse_page_range("1,3,5", 5) == [0, 2, 4]
        assert parse_page_range("2-4", 5) == [1, 2, 3]
        assert parse_page_range("1-2, 4", 5) == [0, 1, 3]

    def test_apply_headers_and_footers_all_pages(self, temp_hf_dir, sample_multipage_pdf):
        out_pdf = os.path.join(temp_hf_dir, "output_hf_all.pdf")

        res_path = apply_headers_footers(
            input_pdf=sample_multipage_pdf,
            output_pdf=out_pdf,
            header_text="CONFIDENCIAL - PROYECTO ONYX",
            footer_text="Página {page} de {total}",
            position="CENTER",
            font_size=10.0,
            start_page_num=1
        )

        assert os.path.exists(res_path)

        doc = fitz.open(res_path)
        try:
            assert len(doc) == 3

            # Página 1
            txt_p1 = doc[0].get_text()
            assert "CONFIDENCIAL - PROYECTO ONYX" in txt_p1
            assert "Página 1 de 3" in txt_p1

            # Página 2
            txt_p2 = doc[1].get_text()
            assert "CONFIDENCIAL - PROYECTO ONYX" in txt_p2
            assert "Página 2 de 3" in txt_p2

            # Página 3
            txt_p3 = doc[2].get_text()
            assert "CONFIDENCIAL - PROYECTO ONYX" in txt_p3
            assert "Página 3 de 3" in txt_p3
        finally:
            doc.close()

    def test_apply_headers_with_page_range(self, temp_hf_dir, sample_multipage_pdf):
        out_pdf = os.path.join(temp_hf_dir, "output_hf_range.pdf")

        # Aplicar solo en páginas 1 y 3
        apply_headers_footers(
            input_pdf=sample_multipage_pdf,
            output_pdf=out_pdf,
            header_text="Encabezado Selectivo",
            footer_text="Pie Pág. {page}",
            page_range="1, 3"
        )

        doc = fitz.open(out_pdf)
        try:
            # Página 1 tiene encabezado
            assert "Encabezado Selectivo" in doc[0].get_text()
            assert "Pie Pág. 1" in doc[0].get_text()

            # Página 2 NO debe tener encabezado
            assert "Encabezado Selectivo" not in doc[1].get_text()
            assert "Pie Pág. 2" not in doc[1].get_text()

            # Página 3 tiene encabezado
            assert "Encabezado Selectivo" in doc[2].get_text()
            assert "Pie Pág. 3" in doc[2].get_text()
        finally:
            doc.close()

    def test_apply_alignments(self, temp_hf_dir, sample_multipage_pdf):
        for pos in ("LEFT", "RIGHT", "CENTER"):
            out_pdf = os.path.join(temp_hf_dir, f"output_hf_{pos}.pdf")
            apply_headers_footers(
                input_pdf=sample_multipage_pdf,
                output_pdf=out_pdf,
                header_text=f"Alineación {pos}",
                position=pos
            )
            doc = fitz.open(out_pdf)
            assert f"Alineación {pos}" in doc[0].get_text()
            doc.close()

    def test_missing_input_raises_error(self, temp_hf_dir):
        with pytest.raises(FileNotFoundError):
            apply_headers_footers(
                input_pdf="inexistente.pdf",
                output_pdf=os.path.join(temp_hf_dir, "err.pdf")
            )

    def test_tool_registry_headers_footers_execution(self, temp_hf_dir, sample_multipage_pdf):
        registry = ToolRegistry.get_instance()
        assert registry.has_tool("add_page_numbers_headers") is True

        out_pdf = os.path.join(temp_hf_dir, "tool_hf_output.pdf")
        tool_res = registry.execute(
            "add_page_numbers_headers",
            input_pdf=sample_multipage_pdf,
            output_pdf=out_pdf,
            footer_text="Folio {page}/{total}",
            position="RIGHT"
        )

        assert tool_res.success is True
        assert os.path.exists(out_pdf)

        doc = fitz.open(out_pdf)
        assert "Folio 1/3" in doc[0].get_text()
        doc.close()
