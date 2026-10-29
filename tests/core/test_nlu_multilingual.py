"""
Test suite de NLU Multilingüe y Corrección de NameError en QUERY_CONTENT.
Verifica clasificación en español, inglés, francés y portugués, normalización léxica,
tolerancia a signos/diacríticos y ejecución segura de QUERY_CONTENT sobre documentos reales.
"""

import json
import os
import tempfile
import pytest
import pymupdf as fitz

from core.nlu_engine import NLUEngine, LocalNLUEngine, execute_nlu_action, NLUResult
from core.rag.rag_engine import query_document


@pytest.fixture
def nlu_engine():
    return NLUEngine()


@pytest.fixture
def sample_pdf_with_dates_and_figures(tmp_path):
    pdf_file = tmp_path / "financial_audit.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 100),
        "Informe Ejecutivo 2024.\n"
        "Durante el ejercicio fiscal se alcanzaron ingresos brutos por $1,250,000 con un margen operativo del 18.5%.\n"
        "La fecha de cierre definitivo de auditoría es el 15/12/2024 y la junta directiva sesionará en 2025."
    )
    doc.save(str(pdf_file))
    doc.close()
    return str(pdf_file)


class TestNLUMultilingualClassification:
    """Valida la clasificación multilingüe de intenciones en NLUEngine."""

    def test_english_commands_classification(self, nlu_engine):
        cases = [
            ("convert the file to word", "CONVERT_WORD"),
            ("pass to word", "CONVERT_WORD"),
            ("export to docx", "CONVERT_WORD"),
            ("compress this document", "COMPRESS"),
            ("make smaller", "COMPRESS"),
            ("reduce size", "COMPRESS"),
            ("extract images", "EXTRACT_IMAGES"),
            ("get pictures", "EXTRACT_IMAGES"),
            ("merge files", "MERGE_ALL"),
            ("split document", "SPLIT_PAGES"),
            ("dates and figures", "QUERY_CONTENT"),
            ("key numbers", "QUERY_CONTENT"),
            ("summarize key points", "SUMMARIZE_DOCUMENT"),
            ("audit metadata and risks", "INSPECT_METADATA"),
        ]
        for query, expected_intent in cases:
            res = nlu_engine.parse(query)
            assert res.intent == expected_intent, f"Query '{query}' expected {expected_intent}, got {res.intent}"

    def test_spanish_commands_classification(self, nlu_engine):
        cases = [
            ("¿Cuáles son las fechas y cifras más importantes?", "QUERY_CONTENT"),
            ("fechas y cifras", "QUERY_CONTENT"),
            ("estadísticas del archivo", "QUERY_CONTENT"),
            ("extraer imágenes", "EXTRACT_IMAGES"),
            ("sacar fotos", "EXTRACT_IMAGES"),
            ("comprimir documento", "COMPRESS"),
            ("bajar peso", "COMPRESS"),
            ("unir documentos", "MERGE_ALL"),
            ("dividir pdf", "SPLIT_PAGES"),
            ("convertir a word", "CONVERT_WORD"),
            ("exportar a docx", "CONVERT_WORD"),
            ("auditar metadatos", "INSPECT_METADATA"),
            ("resumen del documento", "SUMMARIZE_DOCUMENT"),
        ]
        for query, expected_intent in cases:
            res = nlu_engine.parse(query)
            assert res.intent == expected_intent, f"Query '{query}' expected {expected_intent}, got {res.intent}"

    def test_french_and_portuguese_commands_classification(self, nlu_engine):
        cases = [
            ("extraire les images", "EXTRACT_IMAGES"),
            ("extrair imagens", "EXTRACT_IMAGES"),
            ("compresser le fichier", "COMPRESS"),
            ("reduzir tamanho", "COMPRESS"),
            ("fusionner les documents", "MERGE_ALL"),
            ("juntar arquivos", "MERGE_ALL"),
            ("diviser les pages", "SPLIT_PAGES"),
            ("separar paginas", "SPLIT_PAGES"),
            ("auditer les métadonnées", "INSPECT_METADATA"),
            ("auditar metadados", "INSPECT_METADATA"),
        ]
        for query, expected_intent in cases:
            res = nlu_engine.parse(query)
            assert res.intent == expected_intent, f"Query '{query}' expected {expected_intent}, got {res.intent}"

    def test_lexical_normalization_and_punctuation_stripping(self, nlu_engine):
        queries = [
            ("¡¡¡extraer imagenes!!!", "EXTRACT_IMAGES"),
            ("¿¿¿fechas y cifras???", "QUERY_CONTENT"),
            ("[convert to word]", "CONVERT_WORD"),
            ("<<comprimir>>", "COMPRESS"),
            ("«dividir pdf»", "SPLIT_PAGES"),
        ]
        for query, expected_intent in queries:
            res = nlu_engine.parse(query)
            assert res.intent == expected_intent, f"Query '{query}' failed normalization"


class TestQueryContentExecution:
    """Verifica la ejecución de QUERY_CONTENT sin NameError y con extracción real de evidencia."""

    def test_query_content_no_name_error(self, nlu_engine, sample_pdf_with_dates_and_figures):
        query = "¿Cuáles son las fechas y cifras más importantes?"
        res = nlu_engine.parse(query)
        assert res.intent == "QUERY_CONTENT"

        # Debe ejecutarse sin lanzar NameError (previamente crasheaba por variable instruction no definida)
        output_json = execute_nlu_action(result=res, input_path=sample_pdf_with_dates_and_figures)
        assert output_json is not None

        data = json.loads(output_json)
        assert data["type"] == "query"
        assert data["pdf_path"] == sample_pdf_with_dates_and_figures

        rag_data = data["data"]
        assert rag_data["evidence_found"] is True
        assert len(rag_data["citations"]) >= 1
        assert "1,250,000" in rag_data["citations"][0]["snippet"]
        assert "15/12/2024" in rag_data["citations"][0]["snippet"]
        assert "2024" in rag_data["citations"][0]["snippet"]

    def test_query_document_fallback_extracts_numerical_patterns(self, sample_pdf_with_dates_and_figures):
        res = query_document(pdf_path=sample_pdf_with_dates_and_figures, query="fechas y cifras")
        assert res["evidence_found"] is True
        assert len(res["citations"]) > 0
        snippet = res["citations"][0]["snippet"]
        assert "$1,250,000" in snippet or "18.5%" in snippet
