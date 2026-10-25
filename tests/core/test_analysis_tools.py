"""
Pruebas unitarias para las herramientas de análisis registradas en ToolRegistry
(core/tools/analysis_tools.py: compare_pdf_documents, inspect_pdf_metadata, sanitize_pdf_metadata).
Certifica la integración completa con el motor de despacho y validación de tipos del ToolRegistry.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from core.tools.registry import ToolRegistry


@pytest.fixture
def temp_tools_dir():
    with tempfile.TemporaryDirectory(prefix="test_analysis_tools_") as tmpdir:
        yield tmpdir


def _create_sample_pdf(filepath: str, text: str, title: str = "Test Doc", author: str = "QA Tester") -> str:
    """Helper para crear un PDF simple con texto y metadatos."""
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text(fitz.Point(72, 100), text, fontsize=12)
    doc.set_metadata({
        "title": title,
        "author": author,
        "creator": "SupraPDF Studio Test"
    })
    doc.save(filepath)
    doc.close()
    return filepath


class TestComparePDFDocumentsTool:
    """Pruebas para la herramienta compare_pdf_documents registrada en ToolRegistry."""

    def test_compare_tool_success_without_diff_pdf(self, temp_tools_dir):
        registry = ToolRegistry.get_instance()
        pdf_a = os.path.join(temp_tools_dir, "doc_a.pdf")
        pdf_b = os.path.join(temp_tools_dir, "doc_b.pdf")

        _create_sample_pdf(pdf_a, "Contenido versión preliminar A.")
        _create_sample_pdf(pdf_b, "Contenido versión final B con cambios sustanciales.")

        res = registry.execute(
            "compare_pdf_documents",
            pdf_path_a=pdf_a,
            pdf_path_b=pdf_b,
            generate_diff_pdf=False
        )

        assert res.success is True
        assert res.data["structural_match"] is True
        assert res.data["text_similarity_ratio"] < 1.0
        assert len(res.output_files) == 0

    def test_compare_tool_success_with_diff_pdf(self, temp_tools_dir):
        registry = ToolRegistry.get_instance()
        pdf_a = os.path.join(temp_tools_dir, "base_doc.pdf")
        pdf_b = os.path.join(temp_tools_dir, "mod_doc.pdf")

        _create_sample_pdf(pdf_a, "Texto original estándar.")
        _create_sample_pdf(pdf_b, "Texto alterado drásticamente.")

        res = registry.execute(
            "compare_pdf_documents",
            pdf_path_a=pdf_a,
            pdf_path_b=pdf_b,
            generate_diff_pdf=True
        )

        assert res.success is True
        assert len(res.output_files) == 1
        diff_file = res.output_files[0]
        assert os.path.exists(diff_file)
        assert res.data["output_diff_pdf"] == diff_file

    def test_compare_tool_missing_file_error(self):
        registry = ToolRegistry.get_instance()
        res = registry.execute(
            "compare_pdf_documents",
            pdf_path_a="inexistente_1.pdf",
            pdf_path_b="inexistente_2.pdf"
        )
        assert res.success is False
        assert "inexistente_1.pdf" in res.error_message


class TestInspectPDFMetadataTool:
    """Pruebas para la herramienta inspect_pdf_metadata registrada en ToolRegistry."""

    def test_inspect_tool_success(self, temp_tools_dir):
        registry = ToolRegistry.get_instance()
        pdf_path = os.path.join(temp_tools_dir, "inspect_target.pdf")
        _create_sample_pdf(
            pdf_path,
            text="Documento con metadatos para auditoría.",
            title="Especificación de Arquitectura 1.1.0",
            author="Lead Architect"
        )

        res = registry.execute(
            "inspect_pdf_metadata",
            pdf_path=pdf_path
        )

        assert res.success is True
        assert res.data["pages_count"] == 1
        assert res.data["info"]["Title"] == "Especificación de Arquitectura 1.1.0"
        assert res.data["info"]["Author"] == "Lead Architect"
        assert res.data["is_encrypted"] is False

    def test_inspect_tool_missing_file_error(self):
        registry = ToolRegistry.get_instance()
        res = registry.execute(
            "inspect_pdf_metadata",
            pdf_path="archivo_no_existente.pdf"
        )
        assert res.success is False
        assert "no encontrado" in res.error_message


class TestSanitizePDFMetadataTool:
    """Pruebas para la herramienta sanitize_pdf_metadata registrada en ToolRegistry."""

    def test_sanitize_tool_success(self, temp_tools_dir):
        registry = ToolRegistry.get_instance()
        in_pdf = os.path.join(temp_tools_dir, "sensible.pdf")
        out_pdf = os.path.join(temp_tools_dir, "sanitizado.pdf")

        _create_sample_pdf(
            in_pdf,
            text="Texto confidencial que debe preservarse.",
            title="Reporte Ultra Secreto",
            author="Agente 007"
        )

        res = registry.execute(
            "sanitize_pdf_metadata",
            input_pdf=in_pdf,
            output_pdf=out_pdf
        )

        assert res.success is True
        assert res.data["sanitized"] is True
        assert os.path.exists(out_pdf)
        assert res.output_files == [os.path.abspath(out_pdf)]

        # Verificar que la herramienta inspect confirme la eliminación
        inspect_res = registry.execute(
            "inspect_pdf_metadata",
            pdf_path=out_pdf
        )
        assert inspect_res.success is True
        clean_info = inspect_res.data["info"]
        assert "Title" not in clean_info or clean_info["Title"] == ""
        assert "Author" not in clean_info or clean_info["Author"] == ""

    def test_sanitize_tool_missing_file_error(self, temp_tools_dir):
        registry = ToolRegistry.get_instance()
        res = registry.execute(
            "sanitize_pdf_metadata",
            input_pdf="no_existe.pdf",
            output_pdf=os.path.join(temp_tools_dir, "out.pdf")
        )
        assert res.success is False
        assert "no encontrado" in res.error_message
