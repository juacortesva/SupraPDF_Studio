"""
Pruebas unitarias para el motor RAG Local BM25 con Citas Estrictas (core/rag/rag_engine.py).
Certifica el cumplimiento de DEC-006 (Alternativa B / ADR-013 / Requisito F20):
- Indexación probabilística Okapi BM25 sin dependencias pesadas de ML.
- Respuestas estrictas con número de página real verificable (cero alucinación).
- Detección determinista de consultas sin evidencia.
- Resumen extractivo estructurado por página y densidad informativa.
- Exposición de herramientas en el ToolRegistry central.
"""

import os
import tempfile
import pytest

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

from core.rag.rag_engine import DocumentIndex, query_document, summarize_document
from core.tools.registry import ToolRegistry


@pytest.fixture
def temp_rag_dir():
    with tempfile.TemporaryDirectory(prefix="test_rag_") as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_rag_pdf(temp_rag_dir):
    """Genera un PDF sintético multipágina con hechos controlados por página."""
    pdf_path = os.path.join(temp_rag_dir, "informe_financiero_auditoria.pdf")
    doc = fitz.open()

    # Página 1: Finanzas y presupuesto
    p1 = doc.new_page(width=612, height=792)
    p1.insert_text(
        fitz.Point(72, 100),
        "Informe Ejecutivo 2026. El presupuesto total asignado para la infraestructura es de $10,000 dolares.",
        fontsize=12
    )
    p1.insert_text(
        fitz.Point(72, 130),
        "Los costos operativos contemplan servidores locales y estaciones de trabajo seguras.",
        fontsize=11
    )

    # Página 2: Cronograma y plazos
    p2 = doc.new_page(width=612, height=792)
    p2.insert_text(
        fitz.Point(72, 100),
        "Cronograma y Plazos de Despliegue. La entrega final del sistema esta programada para Noviembre de 2026.",
        fontsize=12
    )
    p2.insert_text(
        fitz.Point(72, 130),
        "Se realizaran pruebas de aceptacion en fabrica durante las tres semanas previas al lanzamiento.",
        fontsize=11
    )

    # Página 3: Conclusiones y gobernanza
    p3 = doc.new_page(width=612, height=792)
    p3.insert_text(
        fitz.Point(72, 100),
        "Conclusiones de la Junta de Gobierno. Se ratifica el cumplimiento de estandares forenses y normativos.",
        fontsize=12
    )
    p3.insert_text(
        fitz.Point(72, 130),
        "El comite de seguridad no reporto incidencias criticas en el analisis de vulnerabilidades.",
        fontsize=11
    )

    doc.save(pdf_path)
    doc.close()
    return pdf_path


class TestRAGEngineBM25:
    """Pruebas funcionales del motor RAG Local determinista BM25."""

    def test_document_index_building(self, sample_rag_pdf):
        index = DocumentIndex.from_pdf(sample_rag_pdf)
        assert index.doc_count >= 3
        assert index.avg_doc_len > 0
        assert "presupuesto" in index.df
        assert "noviembre" in index.df

    def test_query_budget_strictly_cites_page_one(self, sample_rag_pdf):
        result = query_document(sample_rag_pdf, "¿Cual es el presupuesto asignado?")

        assert result["evidence_found"] is True
        assert len(result["citations"]) >= 1

        top_citation = result["citations"][0]
        # Verificación estricta: debe citar la página 1 donde está el presupuesto
        assert top_citation["page"] == 1
        assert "10,000" in top_citation["snippet"]
        assert top_citation["score"] > 0.0

        # Verificación de respuesta que no alucina
        assert "Según la página 1:" in result["answer_summary"]
        assert "presupuesto" in result["answer_summary"].lower()

    def test_query_timeline_strictly_cites_page_two(self, sample_rag_pdf):
        result = query_document(sample_rag_pdf, "entrega noviembre cronograma")

        assert result["evidence_found"] is True
        assert len(result["citations"]) >= 1

        top_citation = result["citations"][0]
        # Verificación estricta: debe citar la página 2
        assert top_citation["page"] == 2
        assert "Noviembre" in top_citation["snippet"]
        assert "Según la página 2:" in result["answer_summary"]

    def test_query_governance_strictly_cites_page_three(self, sample_rag_pdf):
        result = query_document(sample_rag_pdf, "comite de seguridad vulnerabilidades")

        assert result["evidence_found"] is True
        assert len(result["citations"]) >= 1

        top_citation = result["citations"][0]
        assert top_citation["page"] == 3
        assert "seguridad" in top_citation["snippet"].lower()

    def test_query_nonexistent_term_yields_no_hallucinations(self, sample_rag_pdf):
        result = query_document(sample_rag_pdf, "CriptografiaCuanticaInexistente999 y teleportacion")

        assert result["evidence_found"] is False
        assert len(result["citations"]) == 0
        assert "No se encontró información relevante" in result["answer_summary"]

    def test_query_empty_string(self, sample_rag_pdf):
        result = query_document(sample_rag_pdf, "   ")
        assert result["evidence_found"] is False
        assert len(result["citations"]) == 0

    def test_query_missing_file_raises_error(self):
        with pytest.raises(FileNotFoundError):
            query_document("ruta/inexistente/no_existe.pdf", "¿Existe este archivo?")


class TestDocumentSummarization:
    """Pruebas del generador de resúmenes estructurados."""

    def test_summarize_multipage_pdf(self, sample_rag_pdf):
        summary = summarize_document(sample_rag_pdf, max_points_per_page=2)

        assert summary["total_pages"] == 3
        assert len(summary["summary_by_page"]) == 3

        p1_summary = summary["summary_by_page"][0]
        assert p1_summary["page"] == 1
        assert len(p1_summary["key_points"]) >= 1

        p2_summary = summary["summary_by_page"][1]
        assert p2_summary["page"] == 2
        assert len(p2_summary["key_points"]) >= 1

        p3_summary = summary["summary_by_page"][2]
        assert p3_summary["page"] == 3
        assert len(p3_summary["key_points"]) >= 1

        assert "Documento de 3 páginas" in summary["overall_summary"]

    def test_summarize_missing_file_raises_error(self):
        with pytest.raises(FileNotFoundError):
            summarize_document("archivo_fantasma.pdf")


class TestToolRegistryRAGIntegration:
    """Pruebas de invocación a través del ToolRegistry central."""

    def test_query_pdf_tool_execution(self, sample_rag_pdf):
        registry = ToolRegistry.get_instance()
        assert registry.has_tool("query_pdf_content") is True

        tool_res = registry.execute(
            "query_pdf_content",
            pdf_path=sample_rag_pdf,
            query="presupuesto infraestructura",
            max_results=2
        )

        assert tool_res.success is True
        assert tool_res.data["evidence_found"] is True
        assert tool_res.data["citations"][0]["page"] == 1

    def test_summarize_pdf_tool_execution(self, sample_rag_pdf):
        registry = ToolRegistry.get_instance()
        assert registry.has_tool("summarize_pdf_document") is True

        tool_res = registry.execute(
            "summarize_pdf_document",
            pdf_path=sample_rag_pdf,
            max_points_per_page=1
        )

        assert tool_res.success is True
        assert tool_res.data["total_pages"] == 3
        assert len(tool_res.data["summary_by_page"]) == 3
