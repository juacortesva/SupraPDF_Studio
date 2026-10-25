"""
Pruebas unitarias para el clasificador morfosintáctico determinista (core/nlp/pos_tagger.py).
Certifica la tokenización y etiquetado POS en los 6 idiomas del ecosistema (es, en, fr, pt, ru, zh),
el reconocimiento numérico y de puntuación, y los filtros de categorías gramaticales.
"""

import pytest
from core.nlp.pos_tagger import POSTag, POSTagger, TaggedToken, pos_tagger


class TestPOSTaggerMultilingual:
    """Pruebas de clasificación lingüística a lo largo de los 6 idiomas."""

    def test_spanish_tagging(self):
        text = "El informe oficial de 2026 es rápido y seguro."
        tokens = pos_tagger.tag_text(text, lang="es")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["El"] == POSTag.DET
        assert tag_map["de"] == POSTag.PREP
        assert tag_map["2026"] == POSTag.NUM
        assert tag_map["es"] == POSTag.VERB
        assert tag_map["rápido"] == POSTag.ADJ
        assert tag_map["y"] == POSTag.CONJ
        assert tag_map["seguro"] == POSTag.ADJ
        assert tag_map["."] == POSTag.PUNCT

    def test_english_tagging(self):
        text = "The digital system can process 500 documents securely."
        tokens = pos_tagger.tag_text(text, lang="en")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["The"] == POSTag.DET
        assert tag_map["500"] == POSTag.NUM
        assert tag_map["can"] == POSTag.VERB
        assert tag_map["securely"] == POSTag.ADV
        assert tag_map["."] == POSTag.PUNCT

    def test_french_tagging(self):
        text = "Le rapport technique est très clair pour les utilisateurs."
        tokens = pos_tagger.tag_text(text, lang="fr")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["Le"] == POSTag.DET
        assert tag_map["est"] == POSTag.VERB
        assert tag_map["très"] == POSTag.ADV
        assert tag_map["pour"] == POSTag.PREP
        assert tag_map["les"] == POSTag.DET

    def test_portuguese_tagging(self):
        text = "O relatório oficial é rápido e seguro para todos."
        tokens = pos_tagger.tag_text(text, lang="pt")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["O"] == POSTag.DET
        assert tag_map["é"] == POSTag.VERB
        assert tag_map["e"] == POSTag.CONJ
        assert tag_map["para"] == POSTag.PREP
        assert tag_map["todos"] == POSTag.DET

    def test_russian_tagging(self):
        text = "Этот отчет очень важный для нас."
        tokens = pos_tagger.tag_text(text, lang="ru")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["Этот"] == POSTag.DET
        assert tag_map["очень"] == POSTag.ADV
        assert tag_map["для"] == POSTag.PREP
        assert tag_map["нас"] == POSTag.PRON

    def test_chinese_tagging(self):
        text = "这个文件非常安全和有用。"
        tokens = pos_tagger.tag_text(text, lang="zh")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["这个"] == POSTag.DET
        assert tag_map["非常"] == POSTag.ADV
        assert tag_map["和"] == POSTag.CONJ
        assert tag_map["。"] == POSTag.PUNCT


class TestPOSTaggerRulesAndNumerics:
    """Pruebas de reconocimiento de números, divisas, puntuación y filtrado."""

    def test_numeric_currency_and_percentages(self):
        text = "El costo es $1,250.50 con un 15% de descuento (Capítulo IV)."
        tokens = pos_tagger.tag_text(text, lang="es")

        tag_map = {t.text: t.tag for t in tokens}
        assert tag_map["$1,250.50"] == POSTag.NUM
        assert tag_map["15%"] == POSTag.NUM
        assert tag_map["IV"] == POSTag.NUM

    def test_punctuation_coverage(self):
        text = "¿Hola! «Documento»: 100% — prueba… final."
        tokens = pos_tagger.tag_text(text, lang="es")

        puncts = [t.text for t in tokens if t.tag == POSTag.PUNCT]
        assert "¿" in puncts
        assert "!" in puncts
        assert "«" in puncts
        assert "»" in puncts
        assert ":" in puncts
        assert "—" in puncts
        assert "…" in puncts
        assert "." in puncts

    def test_character_offsets_exactitude(self):
        """Certifica que start_char y end_char señalen exactamente al substring original."""
        text = "SupraPDF 1.1.0 es rápido."
        tokens = pos_tagger.tag_text(text, lang="es")

        for t in tokens:
            extracted = text[t.start_char:t.end_char]
            assert extracted == t.text

    def test_filter_tokens_by_tag(self):
        text = "El sistema traduce documentos rápidamente."
        tokens = pos_tagger.tag_text(text, lang="es")

        # Filtrar solo verbos y adverbios
        filtered = pos_tagger.filter_tokens_by_tag(tokens, [POSTag.VERB, POSTag.ADV])
        filtered_texts = [t.text for t in filtered]

        assert "traduce" in filtered_texts
        assert "rápidamente" in filtered_texts
        assert "El" not in filtered_texts
        assert "sistema" not in filtered_texts
