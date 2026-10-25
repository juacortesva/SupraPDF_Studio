"""
Pruebas unitarias para el motor de inspección forense, actualización y sanitización de metadatos PDF
(core/metadata/metadata_inspector.py).
Certifica el cumplimiento de DEC-011 (Alternativa A: pikepdf nativo QPDF + PyMuPDF).
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

import pikepdf

from core.metadata.metadata_inspector import (
    inspect_metadata,
    update_metadata,
    sanitize_metadata
)


@pytest.fixture
def temp_meta_dir():
    with tempfile.TemporaryDirectory(prefix="test_meta_") as tmpdir:
        yield tmpdir


def _create_pdf_with_metadata(
    filepath: str,
    title: str = "Documento Confidencial",
    author: str = "Auditor Forense",
    subject: str = "Auditoría de Seguridad",
    keywords: str = "forense, pdf, test, seguridad"
) -> str:
    """Genera un archivo PDF con metadatos estructurados en /Info y texto plano."""
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text(fitz.Point(72, 100), "Contenido protegido para verificación forense.", fontsize=12)
    doc.set_metadata({
        "title": title,
        "author": author,
        "subject": subject,
        "keywords": keywords,
        "creator": "SupraPDF Studio Onyx",
        "producer": "PyMuPDF Test Suite"
    })
    doc.save(filepath)
    doc.close()
    return filepath


class TestMetadataInspector:
    """Verificación de la inspección forense de metadatos."""

    def test_inspect_metadata_full(self, temp_meta_dir):
        pdf_path = os.path.join(temp_meta_dir, "sample_meta.pdf")
        _create_pdf_with_metadata(
            pdf_path,
            title="Informe de Prueba Forense",
            author="Especialista QA",
            subject="Seguridad PDF",
            keywords="qa, onyx, 1.1.0"
        )

        meta = inspect_metadata(pdf_path)

        assert meta["file_path"] == os.path.abspath(pdf_path)
        assert meta["file_size_bytes"] > 0
        assert meta["pages_count"] == 1
        assert isinstance(meta["pdf_version"], str)
        assert meta["is_encrypted"] is False
        assert "can_print" in meta["permissions"]
        assert "can_copy" in meta["permissions"]

        info = meta["info"]
        assert info.get("Title") == "Informe de Prueba Forense"
        assert info.get("Author") == "Especialista QA"
        assert info.get("Subject") == "Seguridad PDF"
        assert info.get("Keywords") == "qa, onyx, 1.1.0"

        # Cajas de página y fuentes
        assert len(meta["page_boxes"]) == 1
        assert meta["page_boxes"][0]["width"] == 612.0
        assert meta["page_boxes"][0]["height"] == 792.0
        assert meta["fonts_count"] >= 1

    def test_inspect_missing_file_raises_error(self):
        with pytest.raises(FileNotFoundError):
            inspect_metadata("ruta_inexistente_al_documento.pdf")


class TestMetadataUpdater:
    """Verificación de la modificación de metadatos."""

    def test_update_metadata_persists_changes(self, temp_meta_dir):
        base_pdf = os.path.join(temp_meta_dir, "base_doc.pdf")
        updated_pdf = os.path.join(temp_meta_dir, "updated_doc.pdf")

        _create_pdf_with_metadata(base_pdf, title="Título Antiguo", author="Autor Antiguo")

        new_data = {
            "Title": "Título Renovado 2026",
            "Author": "Nuevo Autor Principal",
            "Subject": "Revisión Contractual",
            "CustomTag": "Tag-Onyx-Verificado"
        }

        out_path = update_metadata(
            pdf_path=base_pdf,
            output_pdf=updated_pdf,
            new_metadata=new_data
        )

        assert os.path.exists(out_path)
        assert out_path == os.path.abspath(updated_pdf)

        # Inspeccionar archivo resultante
        meta_updated = inspect_metadata(updated_pdf)
        info = meta_updated["info"]
        assert info.get("Title") == "Título Renovado 2026"
        assert info.get("Author") == "Nuevo Autor Principal"
        assert info.get("Subject") == "Revisión Contractual"
        assert info.get("CustomTag") == "Tag-Onyx-Verificado"

    def test_update_missing_file_raises_error(self, temp_meta_dir):
        out_pdf = os.path.join(temp_meta_dir, "out.pdf")
        with pytest.raises(FileNotFoundError):
            update_metadata("inexistente.pdf", out_pdf, {"Title": "Test"})


class TestMetadataSanitizer:
    """Verificación de la purga forense destructiva de metadatos."""

    def test_sanitize_metadata_purges_all_identifiers(self, temp_meta_dir):
        base_pdf = os.path.join(temp_meta_dir, "sensitive_doc.pdf")
        sanitized_pdf = os.path.join(temp_meta_dir, "sanitized_doc.pdf")

        _create_pdf_with_metadata(
            base_pdf,
            title="Secreto Corporativo",
            author="CEO Ejecutivo",
            subject="Fusión Empresarial",
            keywords="secreto, confidencial, merge"
        )

        result = sanitize_metadata(pdf_path=base_pdf, output_pdf=sanitized_pdf)

        assert result["sanitized"] is True
        assert os.path.exists(sanitized_pdf)
        assert "Title" in result["removed_fields"]
        assert "Author" in result["removed_fields"]

        # Inspeccionar el archivo sanitizado
        meta_clean = inspect_metadata(sanitized_pdf)
        clean_info = meta_clean["info"]

        # Ningún identificador sensible debe persistir
        assert "Title" not in clean_info or clean_info["Title"] == ""
        assert "Author" not in clean_info or clean_info["Author"] == ""
        assert "Subject" not in clean_info or clean_info["Subject"] == ""
        assert "Keywords" not in clean_info or clean_info["Keywords"] == ""
        assert "Creator" not in clean_info or clean_info["Creator"] == ""

        # Verificar integridad del documento: la página y el texto deben seguir intactos
        assert meta_clean["pages_count"] == 1
        doc = fitz.open(sanitized_pdf)
        text_content = doc[0].get_text()
        doc.close()
        assert "Contenido protegido para verificación forense." in text_content

    def test_sanitize_missing_file_raises_error(self, temp_meta_dir):
        out_pdf = os.path.join(temp_meta_dir, "out.pdf")
        with pytest.raises(FileNotFoundError):
            sanitize_metadata("inexistente.pdf", out_pdf)
