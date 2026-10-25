"""
Pruebas unitarias para el manipulador de contenido y redacción forense (core/pdf/content_manipulator.py).
Certifica la inserción de anotaciones ISO de resaltado, la redacción destructiva irreversible
(desaparición física del texto de los streams) y la manipulación guiada por POS tags.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from core.nlp.pos_tagger import POSTag
from core.pdf.content_manipulator import highlight_words, redact_words, manipulate_by_pos
from core.tools.registry import ToolRegistry


@pytest.fixture
def temp_pdf_dir():
    with tempfile.TemporaryDirectory(prefix="test_pdf_content_") as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_pdf(temp_pdf_dir):
    """Crea un documento PDF sintético con texto conocido para pruebas de contenido."""
    pdf_path = os.path.join(temp_pdf_dir, "sample_document.pdf")
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    text = "SupraPDF Studio es rápido y seguro. Contiene información confidencial del contrato."
    page.insert_text(fitz.Point(72, 100), text, fontsize=14)
    doc.save(pdf_path)
    doc.close()
    return pdf_path


class TestContentHighlighting:
    """Pruebas de resaltado mediante anotaciones estándar ISO."""

    def test_highlight_single_and_multiple_words(self, temp_pdf_dir, sample_pdf):
        out_pdf = os.path.join(temp_pdf_dir, "highlighted.pdf")
        res = highlight_words(
            input_pdf=sample_pdf,
            output_pdf=out_pdf,
            targets=["rápido", "seguro"],
            color="yellow"
        )

        assert res["matches_count"] == 2
        assert res["pages_affected"] == [1]
        assert os.path.exists(out_pdf)

        # Verificar anotaciones presentes con PyMuPDF
        doc = fitz.open(out_pdf)
        try:
            page = doc[0]
            annots = list(page.annots())
            assert len(annots) >= 2
            # Verificar tipo de anotación Highlight (tipo 8 en PDF)
            assert any(a.type[0] == 8 for a in annots)
            # El texto original NO debe ser destruido
            text = page.get_text()
            assert "rápido" in text
            assert "seguro" in text
        finally:
            doc.close()

    def test_highlight_no_matches(self, temp_pdf_dir, sample_pdf):
        out_pdf = os.path.join(temp_pdf_dir, "no_matches.pdf")
        res = highlight_words(
            input_pdf=sample_pdf,
            output_pdf=out_pdf,
            targets=["palabra_inexistente_xyz"]
        )
        assert res["matches_count"] == 0
        assert res["pages_affected"] == []


class TestContentRedactionForense:
    """Pruebas de redacción permanente destructiva con garantía forense."""

    def test_redact_words_purges_text_physically(self, temp_pdf_dir, sample_pdf):
        out_pdf = os.path.join(temp_pdf_dir, "redacted.pdf")
        targets = ["confidencial", "contrato"]

        res = redact_words(
            input_pdf=sample_pdf,
            output_pdf=out_pdf,
            targets=targets,
            fill_color="black"
        )

        assert res["redactions_count"] == 2
        assert res["pages_affected"] == [1]
        assert os.path.exists(out_pdf)

        # Verificación forense: el texto purgado NO debe existir en la extracción
        doc = fitz.open(out_pdf)
        try:
            page = doc[0]
            extracted_text = page.get_text()
            assert "confidencial" not in extracted_text
            assert "contrato" not in extracted_text
            # Lo que no fue redactado debe seguir intacto
            assert "SupraPDF" in extracted_text
            assert "seguro" in extracted_text
        finally:
            doc.close()


class TestManipulateByPOSTags:
    """Pruebas de manipulación basada en categorías gramaticales."""

    def test_highlight_verbs_by_pos(self, temp_pdf_dir, sample_pdf):
        out_pdf = os.path.join(temp_pdf_dir, "verbs_highlighted.pdf")
        res = manipulate_by_pos(
            input_pdf=sample_pdf,
            output_pdf=out_pdf,
            target_tags=[POSTag.VERB],
            action="highlight",
            lang="es"
        )

        assert res["action"] == "highlight"
        assert res["matches_count"] > 0
        assert os.path.exists(out_pdf)

        doc = fitz.open(out_pdf)
        try:
            annots = list(doc[0].annots())
            assert len(annots) >= 1
        finally:
            doc.close()


class TestDocumentToolsRegistryIntegration:
    """Pruebas de ejecución de las herramientas registradas en ToolRegistry."""

    def test_highlight_tool_execution(self, temp_pdf_dir, sample_pdf):
        registry = ToolRegistry.get_instance()
        out_pdf = os.path.join(temp_pdf_dir, "tool_highlight.pdf")

        res = registry.execute(
            "highlight_pdf_terms",
            input_pdf=sample_pdf,
            output_pdf=out_pdf,
            terms=["SupraPDF"],
            color="green"
        )
        assert res.success is True
        assert res.data["matches_count"] == 1
        assert os.path.exists(out_pdf)

    def test_redact_tool_execution(self, temp_pdf_dir, sample_pdf):
        registry = ToolRegistry.get_instance()
        out_pdf = os.path.join(temp_pdf_dir, "tool_redact.pdf")

        res = registry.execute(
            "redact_pdf_terms",
            input_pdf=sample_pdf,
            output_pdf=out_pdf,
            terms=["información"]
        )
        assert res.success is True
        assert res.data["redactions_count"] == 1

        doc = fitz.open(out_pdf)
        try:
            assert "información" not in doc[0].get_text()
        finally:
            doc.close()
