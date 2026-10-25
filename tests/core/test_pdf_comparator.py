"""
Pruebas unitarias para el motor de comparación de documentos PDF (core/comparison/pdf_comparator.py).
Certifica la comparación estructural, textual y de píxeles mediante PyMuPDF y NumPy,
así como la generación del informe de diferencias visuales.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from core.comparison.pdf_comparator import compare_pdfs


@pytest.fixture
def temp_compare_dir():
    with tempfile.TemporaryDirectory(prefix="test_compare_") as tmpdir:
        yield tmpdir


def _create_simple_pdf(filepath: str, text: str, pages: int = 1, page_width: float = 612, page_height: float = 792) -> str:
    """Crea un PDF sintético para pruebas de comparación."""
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page(width=page_width, height=page_height)
        page.insert_text(fitz.Point(72, 100), f"Página {i + 1}: {text}", fontsize=12)
    doc.save(filepath)
    doc.close()
    return filepath


class TestPDFComparatorIdenticalAndDifferences:
    """Pruebas de verificación de identidad y detección de discrepancias."""

    def test_compare_identical_pdfs(self, temp_compare_dir):
        pdf_a = os.path.join(temp_compare_dir, "doc_original.pdf")
        _create_simple_pdf(pdf_a, "Contrato confidencial de servicios 2026.", pages=2)

        res = compare_pdfs(pdf_path_a=pdf_a, pdf_path_b=pdf_a)

        assert res["structural_match"] is True
        assert res["pages_doc_a"] == 2
        assert res["pages_doc_b"] == 2
        assert res["text_similarity_ratio"] == 1.0
        assert res["visual_difference_pct"] == 0.0

        for page_diff in res["page_differences"]:
            assert page_diff["text_differs"] is False
            assert page_diff["visual_diff_pct"] == 0.0
            assert "Páginas idénticas" in page_diff["diff_summary"]

    def test_compare_pdfs_with_text_differences(self, temp_compare_dir):
        pdf_a = os.path.join(temp_compare_dir, "doc_a.pdf")
        pdf_b = os.path.join(temp_compare_dir, "doc_b.pdf")

        _create_simple_pdf(pdf_a, "El precio pactado es de diez mil dólares ($10,000 USD).")
        _create_simple_pdf(pdf_b, "El precio pactado es de veinte mil dólares ($20,000 USD) más impuestos.")

        res = compare_pdfs(pdf_path_a=pdf_a, pdf_path_b=pdf_b)

        assert res["structural_match"] is True
        assert res["text_similarity_ratio"] < 1.0
        assert res["text_similarity_ratio"] > 0.5
        assert res["visual_difference_pct"] > 0.0

        page_1 = res["page_differences"][0]
        assert page_1["text_differs"] is True
        assert page_1["visual_diff_pct"] > 0.0
        assert "Diferencias" in page_1["diff_summary"]

    def test_compare_different_page_counts(self, temp_compare_dir):
        pdf_a = os.path.join(temp_compare_dir, "short.pdf")
        pdf_b = os.path.join(temp_compare_dir, "long.pdf")

        _create_simple_pdf(pdf_a, "Documento breve.", pages=1)
        _create_simple_pdf(pdf_b, "Documento extendido.", pages=2)

        res = compare_pdfs(pdf_path_a=pdf_a, pdf_path_b=pdf_b)

        assert res["structural_match"] is False
        assert res["pages_doc_a"] == 1
        assert res["pages_doc_b"] == 2
        assert len(res["page_differences"]) == 2
        assert "Página nueva agregada" in res["page_differences"][1]["diff_summary"]

    def test_generate_visual_diff_pdf(self, temp_compare_dir):
        pdf_a = os.path.join(temp_compare_dir, "version1.pdf")
        pdf_b = os.path.join(temp_compare_dir, "version2.pdf")
        out_diff = os.path.join(temp_compare_dir, "visual_diff.pdf")

        _create_simple_pdf(pdf_a, "Texto base sin alteraciones.")
        _create_simple_pdf(pdf_b, "Texto alterado radicalmente con cláusula de rescisión.")

        res = compare_pdfs(
            pdf_path_a=pdf_a,
            pdf_path_b=pdf_b,
            output_diff_pdf=out_diff,
            dpi=100
        )

        assert res["output_diff_pdf"] == os.path.abspath(out_diff)
        assert os.path.exists(out_diff)
        assert os.path.getsize(out_diff) > 0

        # Validar que el PDF resultante es legible por PyMuPDF
        doc = fitz.open(out_diff)
        try:
            assert len(doc) == 1
        finally:
            doc.close()

    def test_missing_files_raise_error(self, temp_compare_dir):
        real_pdf = os.path.join(temp_compare_dir, "real.pdf")
        _create_simple_pdf(real_pdf, "Existente.")

        with pytest.raises(FileNotFoundError, match="No se encontró el documento"):
            compare_pdfs(real_pdf, "archivo_no_existente.pdf")
