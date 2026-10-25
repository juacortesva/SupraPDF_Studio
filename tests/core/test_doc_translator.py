"""
Pruebas unitarias para el motor de traducción documental (core/translation/doc_translator.py).
Certifica la segmentación estructurada de texto, traducción fraseológica y léxica,
preservación de mayúsculas/minúsculas, métrica de cobertura y reporte transparente de omisiones.
"""

import pytest
from core.tools.registry import ToolRegistry
from core.translation.doc_translator import DocumentTranslator, doc_translator, segment_text


class TestTextSegmentation:
    """Pruebas para el segmentador de texto."""

    def test_segment_sentences(self):
        text = "El documento es confidencial. Contiene dos páginas! Por favor revisarlo?"
        segments = segment_text(text)
        assert len(segments) == 3
        assert "El documento es confidencial." in segments[0]

    def test_preserve_multiline_paragraphs(self):
        text = "Párrafo uno.\n\nPárrafo dos."
        segments = segment_text(text)
        assert len(segments) >= 2


class TestTranslationAccuracyAndMetrics:
    """Pruebas de traducción léxica, fraseológica y cálculo de métricas."""

    def test_phrasebook_multiword_translation(self):
        text = "Este es un informe ejecutivo muy importante."
        res = doc_translator.translate_document_text(text, src_lang="es", tgt_lang="en")

        translated = res["translated_text"]
        # "informe ejecutivo" debe traducirse como unidad "executive report"
        assert "executive report" in translated.lower()
        assert res["source_lang"] == "es"
        assert res["target_lang"] == "en"

    def test_case_preservation(self):
        text = "DOCUMENTO NUEVO. Archivo Rápido."
        res = doc_translator.translate_document_text(text, src_lang="es", tgt_lang="en")

        translated = res["translated_text"]
        # UPPERCASE debe mantenerse UPPERCASE
        assert "DOCUMENT" in translated
        assert "NEW" in translated
        # TitleCase debe mantenerse TitleCase
        assert "File" in translated
        assert "Fast" in translated

    def test_omission_reporting_and_coverage(self):
        """Verifica que palabras desconocidas no se pierdan, se reporten en omitted_words y reduzcan la cobertura."""
        text = "El documento contiene un ornitorrinco espacial."
        res = doc_translator.translate_document_text(text, src_lang="es", tgt_lang="en")

        omitted = res["omitted_words"]
        assert "ornitorrinco" in omitted or "espacial" in omitted
        assert res["coverage_pct"] < 100.0
        assert res["coverage_pct"] > 0.0
        # El texto debe conservar el término no traducido sin corromperse
        assert "ornitorrinco" in res["translated_text"]

    def test_multilingual_pairs(self):
        # Francés -> Español
        fr_text = "Bonjour, le document est rapide et sécurisé. Merci!"
        res_fr = doc_translator.translate_document_text(fr_text, src_lang="fr", tgt_lang="es")
        assert "documento" in res_fr["translated_text"].lower()

        # Chino -> Español
        zh_text = "你好，文件安全。"
        res_zh = doc_translator.translate_document_text(zh_text, src_lang="zh", tgt_lang="es")
        assert "documento" in res_zh["translated_text"] or "seguro" in res_zh["translated_text"]

    def test_same_language_identity(self):
        text = "Mismo texto sin cambios."
        res = doc_translator.translate_document_text(text, src_lang="es", tgt_lang="es")
        assert res["translated_text"] == text
        assert res["coverage_pct"] == 100.0
        assert len(res["omitted_words"]) == 0


class TestTranslationToolRegistryIntegration:
    """Pruebas de la herramienta translate_text_content en ToolRegistry."""

    def test_translate_tool_execution(self):
        registry = ToolRegistry.get_instance()
        assert registry.has_tool("translate_text_content")

        res = registry.execute(
            "translate_text_content",
            text="El nuevo sistema es rápido y seguro.",
            src_lang="es",
            tgt_lang="en"
        )
        assert res.success is True
        assert "The new system is fast and secure." in res.data["translated_text"]
        assert res.data["coverage_pct"] == 100.0
