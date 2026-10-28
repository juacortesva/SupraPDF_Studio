"""
Pruebas automatizadas del pipeline «Lector Bilingüe» y exportación multiformato (v1.1.0 Onyx).

Valida:
  - Extracción estructurada de un PDF de 2 páginas a Markdown con cabeceras `## Página X` y emisión de progreso.
  - Exportación directa a `.md`, `.txt`, `.docx` y `.pdf` maquetado limpio con márgenes de 2.5 cm.
"""

import os
import tempfile
import pytest
import pymupdf as fitz

from core.translation.doc_translator import (
    translate_pdf_to_markdown,
    export_to_md,
    export_to_txt,
    export_to_docx,
    export_to_layout_pdf,
)


@pytest.fixture
def two_page_pdf(tmp_path):
    """Genera un PDF sintético de 2 páginas con bloques de texto en inglés."""
    pdf_path = tmp_path / "bilingual_sample_2p.pdf"
    doc = fitz.open()

    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((72, 80), "Executive Summary", fontsize=14)
    p1.insert_text(
        (72, 120),
        "Hello world! This is a confidential document for the new project.",
        fontsize=11,
    )

    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((72, 80), "Terms and Conditions", fontsize=14)
    p2.insert_text(
        (72, 120),
        "All rights reserved. The system is fast and secure.",
        fontsize=11,
    )

    doc.save(str(pdf_path))
    doc.close()
    return str(pdf_path)


class TestBilingualReaderPipeline:
    """Valida el motor de extracción y traducción estructurada a Markdown y exportadores."""

    def test_two_page_pdf_produces_structured_markdown_and_progress(self, two_page_pdf):
        progress_events = []

        def on_progress(pct, msg=""):
            progress_events.append((pct, msg))

        md_output = translate_pdf_to_markdown(
            input_pdf=two_page_pdf,
            source_lang="en",
            target_lang="es",
            progress_callback=on_progress,
        )

        assert isinstance(md_output, str)
        assert len(md_output) > 0
        assert "## Página 1" in md_output
        assert "## Página 2" in md_output

        lower_md = md_output.lower()
        assert "hola mundo" in lower_md or "documento confidencial" in lower_md
        assert "todos los derechos reservados" in lower_md or "rápido" in lower_md

        # Verificar que se emitió progreso por cada página hasta 100%
        assert len(progress_events) == 2
        assert progress_events[-1][0] == 100
        assert "Traduciendo página 2/2" in progress_events[-1][1]

    def test_export_to_md_and_txt_on_disk(self, two_page_pdf, tmp_path):
        md_content = translate_pdf_to_markdown(
            input_pdf=two_page_pdf,
            source_lang="en",
            target_lang="es",
        )

        md_file = tmp_path / "salida_bilingue.md"
        txt_file = tmp_path / "salida_bilingue.txt"

        res_md = export_to_md(md_content, str(md_file))
        res_txt = export_to_txt(md_content, str(txt_file))

        assert os.path.exists(res_md)
        assert os.path.exists(res_txt)

        saved_md = md_file.read_text(encoding="utf-8")
        saved_txt = txt_file.read_text(encoding="utf-8")

        assert "## Página 1" in saved_md
        assert "## Página 2" in saved_md
        assert "hola mundo" in saved_md.lower() or "documento" in saved_md.lower()

        assert "Página 1" in saved_txt
        assert "Página 2" in saved_txt
        assert "hola mundo" in saved_txt.lower() or "documento" in saved_txt.lower()

    def test_export_to_docx_and_layout_pdf(self, two_page_pdf, tmp_path):
        md_content = translate_pdf_to_markdown(
            input_pdf=two_page_pdf,
            source_lang="en",
            target_lang="es",
        )

        docx_file = tmp_path / "salida_bilingue.docx"
        pdf_file = tmp_path / "salida_maquetada.pdf"

        res_docx = export_to_docx(md_content, str(docx_file))
        res_pdf = export_to_layout_pdf(md_content, str(pdf_file), margin_cm=2.5)

        assert os.path.exists(res_docx)
        assert os.path.getsize(res_docx) > 0

        assert os.path.exists(res_pdf)
        assert os.path.getsize(res_pdf) > 0

        out_doc = fitz.open(res_pdf)
        assert len(out_doc) >= 1
        extracted = out_doc[0].get_text().lower()
        out_doc.close()
        assert "página 1" in extracted or "documento" in extracted
