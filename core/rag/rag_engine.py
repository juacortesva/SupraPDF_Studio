"""
Motor RAG Local BM25 con Citas Estrictas para SupraPDF Studio (v1.1.0 Onyx).
Implementa DEC-006 (Alternativa B / ADR-013 / Requisito F20):
- Motor de indexación documental en Python puro, liviano y 100% offline.
- Segmentación determinista de bloques y párrafos preservando página real (1-based) y bbox.
- Modelo probabilístico Okapi BM25 sin alucinaciones (las citas son extractos literales directos).
- Resumen extractivo estructurado por página y densidad informativa.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None


# Palabras funcionales comunes en español e inglés para filtrado suave en consultas
STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "a", "al",
    "en", "para", "por", "con", "sin", "sobre", "entre", "tras", "durante", "mediante",
    "y", "e", "ni", "o", "u", "pero", "mas", "sino", "que", "cual", "quien", "cuyo",
    "como", "cuando", "donde", "porque", "pues", "ya", "si", "no", "es", "son", "fue",
    "era", "ser", "estar", "haber", "este", "esta", "estos", "estas", "ese", "esa",
    "esos", "esas", "aquel", "aquella", "aquello", "aquellos", "aquellas", "su", "sus",
    "mi", "mis", "tu", "tus", "nuestro", "nuestra", "nuestros", "nuestras",
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "up", "about", "into", "over", "after", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did", "this", "that",
    "these", "those", "what", "which", "who", "whom", "whose", "where", "when", "why", "how"
}


def tokenize(text: str) -> List[str]:
    """Tokeniza texto extrayendo palabras alfanuméricas en minúsculas."""
    if not text:
        return []
    # Soporta caracteres latinos, tildes, números y letras
    return [t.lower() for t in re.findall(r"\b[\w\dáéíóúüñÁÉÍÓÚÜÑ]+\b", text, flags=re.UNICODE) if len(t) >= 1]


@dataclass
class DocumentBlock:
    """Bloque de contenido indexado con metadatos de ubicación exacta."""
    page: int
    text: str
    bbox: Tuple[float, float, float, float]
    word_count: int
    tokens: List[str] = field(default_factory=list)


class DocumentIndex:
    """Índice probabilístico Okapi BM25 para documentos PDF."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.blocks: List[DocumentBlock] = []
        self.doc_count: int = 0
        self.avg_doc_len: float = 0.0
        self.df: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}

    @classmethod
    def from_pdf(cls, pdf_path: str, k1: float = 1.5, b: float = 0.75) -> DocumentIndex:
        """Construye e indexa todos los bloques de texto de un archivo PDF."""
        index = cls(k1=k1, b=b)
        index.index_pdf(pdf_path)
        return index

    def index_pdf(self, pdf_path: str) -> None:
        """Extrae bloques de texto y calcula estadísticas del corpus para BM25."""
        if fitz is None:
            raise RuntimeError("PyMuPDF no está disponible en el entorno.")

        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"Archivo no encontrado: '{pdf_path}'")

        doc = fitz.open(pdf_path)
        try:
            total_tokens = 0
            self.blocks.clear()
            self.df.clear()
            self.idf.clear()

            for page_idx in range(len(doc)):
                page = doc[page_idx]
                page_num = page_idx + 1

                # Extraer bloques de texto con get_text('blocks')
                raw_blocks = page.get_text("blocks")
                for b in raw_blocks:
                    # b: (x0, y0, x1, y1, text, block_no, block_type)
                    if len(b) >= 5:
                        raw_text = str(b[4]).strip()
                        if not raw_text:
                            continue

                        # Limpiar saltos de línea innecesarios dentro de oraciones
                        clean_text = " ".join(raw_text.split())
                        tokens = tokenize(clean_text)
                        if not tokens:
                            continue

                        bbox = (float(b[0]), float(b[1]), float(b[2]), float(b[3]))
                        block = DocumentBlock(
                            page=page_num,
                            text=clean_text,
                            bbox=bbox,
                            word_count=len(tokens),
                            tokens=tokens
                        )
                        self.blocks.append(block)
                        total_tokens += len(tokens)

                        # Actualizar Document Frequency (DF)
                        unique_tokens = set(tokens)
                        for t in unique_tokens:
                            self.df[t] = self.df.get(t, 0) + 1

            self.doc_count = len(self.blocks)
            if self.doc_count > 0:
                self.avg_doc_len = total_tokens / float(self.doc_count)

                # Calcular IDF Okapi estándar con suavizado:
                # IDF(q) = ln(1 + (N - df(q) + 0.5) / (df(q) + 0.5))
                for term, doc_freq in self.df.items():
                    idf_val = math.log(1.0 + (self.doc_count - doc_freq + 0.5) / (doc_freq + 0.5))
                    self.idf[term] = max(0.05, idf_val)
            else:
                self.avg_doc_len = 0.0

        finally:
            doc.close()

    def search(self, query: str, top_k: int = 3, min_score: float = 0.2) -> List[Dict[str, Any]]:
        """
        Ejecuta consulta probabilística BM25 sobre los bloques indexados.
        Retorna las mejores citas ordenadas por score de relevancia.
        """
        if self.doc_count == 0 or not query.strip():
            return []

        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        # Filtrar stopwords para la ponderación solo si quedan términos significativos
        content_tokens = [t for t in q_tokens if t not in STOPWORDS]
        active_tokens = content_tokens if content_tokens else q_tokens

        query_phrase = " ".join(q_tokens)
        results: List[Tuple[float, DocumentBlock]] = []

        for block in self.blocks:
            score = 0.0
            block_len = block.word_count
            token_counts: Dict[str, int] = {}
            for t in block.tokens:
                token_counts[t] = token_counts.get(t, 0) + 1

            matched_terms = 0
            for qt in active_tokens:
                if qt in token_counts:
                    matched_terms += 1
                    tf = token_counts[qt]
                    term_idf = self.idf.get(qt, 0.5)

                    # Ponderación Okapi BM25:
                    numerator = tf * (self.k1 + 1.0)
                    denominator = tf + self.k1 * (1.0 - self.b + self.b * (block_len / max(1.0, self.avg_doc_len)))
                    score += term_idf * (numerator / denominator)

            # Bonus por coincidencia literal de frase completa o cobertura amplia
            if matched_terms > 0:
                block_text_lower = block.text.lower()
                if len(active_tokens) > 1 and query_phrase in block_text_lower:
                    score += 2.0 * math.log(len(active_tokens) + 1)
                elif len(active_tokens) > 1:
                    # Bonus por cobertura relativa de términos de búsqueda
                    coverage_ratio = matched_terms / len(active_tokens)
                    score *= (1.0 + coverage_ratio)

                if score >= min_score:
                    results.append((score, block))

        # Ordenar descendentemente por score
        results.sort(key=lambda x: x[0], reverse=True)

        # Normalizar scores de forma no lineal para reflejar confianza entre 0.0 y 1.0
        citations: List[Dict[str, Any]] = []
        if results:
            max_s = results[0][0]
            for score, block in results[:top_k]:
                # Función sigmoide suave / normalización de score
                normalized_score = round(min(1.0, max(0.1, score / max(max_s, 2.5))), 4)
                citations.append({
                    "page": block.page,
                    "snippet": block.text,
                    "bbox": block.bbox,
                    "score": normalized_score,
                    "raw_score": round(score, 3)
                })

        return citations


def query_document(pdf_path: str, query: str, top_k: int = 3) -> Dict[str, Any]:
    """
    Consulta un documento PDF mediante RAG determinista BM25 con citas estrictas.
    Garantiza cero alucinación: las citas son extractos literales extraídos directamente de las páginas.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"No se encontró el documento PDF: '{pdf_path}'")

    if not query.strip():
        return {
            "query": query,
            "evidence_found": False,
            "citations": [],
            "answer_summary": "La consulta está vacía. Por favor ingrese un término o pregunta a buscar."
        }

    index = DocumentIndex.from_pdf(pdf_path)
    citations = index.search(query, top_k=top_k)

    # Fallback determinista para consultas de fechas, cifras y hechos numéricos si BM25 directo no arrojó citas
    if not citations:
        date_fig_regex = re.compile(
            r"\b(?:fechas?|cifras?|estad[ií]sticas?|dates?|figures?|numbers?|chiffres?|datas?|n[uú]meros?)\b",
            re.IGNORECASE
        )
        if date_fig_regex.search(query):
            num_or_date_regex = re.compile(
                r"(?:\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b(?:19|20)\d{2}\b|\$\s*[\d,.]+|\b\d+[\.,]\d+\s*(?:%|[a-zA-Z]+)?|\b\d+\s*%)"
            )
            candidate_blocks = []
            for blk in index.blocks:
                matches = num_or_date_regex.findall(blk.text)
                if matches:
                    candidate_blocks.append((len(matches), blk))

            candidate_blocks.sort(key=lambda x: x[0], reverse=True)
            for cnt, blk in candidate_blocks[:top_k]:
                citations.append({
                    "page": blk.page,
                    "score": round(cnt * 1.5, 3),
                    "snippet": blk.text,
                    "bbox": list(blk.bbox),
                    "word_count": blk.word_count
                })

    if citations:
        top_cite = citations[0]
        # Generar respuesta contextual con cita explícita verificable
        snippet_preview = top_cite["snippet"]
        if len(snippet_preview) > 240:
            snippet_preview = snippet_preview[:240].rsplit(" ", 1)[0] + "..."

        answer = f"Según la página {top_cite['page']}: \"{snippet_preview}\""
        return {
            "query": query,
            "evidence_found": True,
            "citations": citations,
            "answer_summary": answer
        }
    else:
        return {
            "query": query,
            "evidence_found": False,
            "citations": [],
            "answer_summary": "No se encontró información relevante en el documento para responder a esta consulta."
        }


def summarize_document(pdf_path: str, max_points_per_page: int = 2) -> Dict[str, Any]:
    """
    Genera un resumen estructurado extractivo de un PDF clasificando oraciones
    por densidad informativa (riqueza léxica, términos relevantes, datos numéricos).
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"No se encontró el documento PDF: '{pdf_path}'")

    doc = fitz.open(pdf_path)
    try:
        total_pages = len(doc)
        if total_pages == 0:
            return {
                "pdf_path": os.path.abspath(pdf_path),
                "total_pages": 0,
                "summary_by_page": [],
                "overall_summary": "El documento no contiene páginas para resumir."
            }

        page_summaries: List[Dict[str, Any]] = []
        all_key_points: List[str] = []

        # Expresión regular para separar oraciones
        sentence_regex = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ0-9\"'])")

        for page_idx in range(total_pages):
            page = doc[page_idx]
            page_num = page_idx + 1
            text = page.get_text()

            # Normalizar espacios
            clean_page_text = " ".join(text.split())
            if not clean_page_text:
                page_summaries.append({
                    "page": page_num,
                    "key_points": []
                })
                continue

            raw_sentences = sentence_regex.split(clean_page_text)
            scored_sentences: List[Tuple[float, str]] = []

            for sent in raw_sentences:
                s_strip = sent.strip()
                tokens = tokenize(s_strip)
                word_count = len(tokens)

                # Descartar oraciones demasiado cortas o excesivamente largas
                if word_count < 6 or word_count > 60:
                    continue

                # Puntuación por densidad informativa:
                # 1. Contenido no vacío de stopwords
                content_words = [w for w in tokens if w not in STOPWORDS]
                lexical_diversity = len(set(content_words)) / max(1, len(content_words))

                # 2. Presencia de números o cifras
                has_numbers = bool(re.search(r"\d", s_strip))
                num_bonus = 1.3 if has_numbers else 1.0

                # 3. Penalización de longitud extrema
                length_factor = 1.0 if 12 <= word_count <= 35 else 0.8

                score = len(content_words) * lexical_diversity * num_bonus * length_factor
                scored_sentences.append((score, s_strip))

            # Ordenar por puntuación y seleccionar los mejores
            scored_sentences.sort(key=lambda x: x[0], reverse=True)
            chosen_points = [s[1] for s in scored_sentences[:max_points_per_page]]

            page_summaries.append({
                "page": page_num,
                "key_points": chosen_points
            })
            all_key_points.extend(chosen_points)

        # Construir resumen global
        if all_key_points:
            points_preview = " ".join(all_key_points[:5])
            if len(points_preview) > 400:
                points_preview = points_preview[:400].rsplit(" ", 1)[0] + "..."
            overall = f"Documento de {total_pages} páginas. Puntos destacados: {points_preview}"
        else:
            overall = f"Documento de {total_pages} páginas con contenido mayoritariamente gráfico o sin texto analizable."

        return {
            "pdf_path": os.path.abspath(pdf_path),
            "total_pages": total_pages,
            "summary_by_page": page_summaries,
            "overall_summary": overall
        }

    finally:
        doc.close()
