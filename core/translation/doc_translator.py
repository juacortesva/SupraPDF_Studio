"""
Motor de Traducción Documental y Segmentación de Texto para SupraPDF Studio (v1.1.0).
Implementa DEC-003 (Alternativa C: Traducción estructurada offline con prioridad ES ↔ EN,
segmentación de oraciones y reporte de cobertura con palabras omitidas).
"""

from __future__ import annotations

import re
import string
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from core.translator import LANGUAGE_ALIASES, normalize_lang_code


# =============================================================================
# Diccionarios de frases multi-palabra y léxico estructurado
# =============================================================================

PHRASEBOOK_ES_EN: Dict[str, str] = {
    "informe ejecutivo": "executive report",
    "resumen ejecutivo": "executive summary",
    "documento confidencial": "confidential document",
    "todos los derechos reservados": "all rights reserved",
    "tabla de contenidos": "table of contents",
    "términos y condiciones": "terms and conditions",
    "inteligencia artificial": "artificial intelligence",
    "aprendizaje automático": "machine learning",
    "reconocimiento de texto": "text recognition",
    "base de datos": "database",
    "procesamiento de documentos": "document processing",
    "firma digital": "digital signature",
    "contrato de confidencialidad": "non-disclosure agreement",
    "política de privacidad": "privacy policy",
    "buenas tardes": "good afternoon",
    "buenos días": "good morning",
    "muchas gracias": "thank you very much",
    "por favor": "please"
}

PHRASEBOOK_EN_ES: Dict[str, str] = {
    v: k for k, v in PHRASEBOOK_ES_EN.items()
}

# Léxico fundamental Español <-> Inglés (expandible)
LEXICON_ES_TO_EN: Dict[str, str] = {
    # Sustantivos y conceptos clave
    "documento": "document", "documentos": "documents", "archivo": "file", "archivos": "files",
    "página": "page", "páginas": "pages", "texto": "text", "imagen": "image", "imágenes": "images",
    "usuario": "user", "usuarios": "users", "sistema": "system", "sistemas": "systems",
    "informe": "report", "informes": "reports", "resumen": "summary", "análisis": "analysis",
    "introducción": "introduction", "conclusión": "conclusion", "conclusiones": "conclusions",
    "resultado": "result", "resultados": "results", "proyecto": "project", "proyectos": "projects",
    "contrato": "contract", "contratos": "contracts", "factura": "invoice", "facturas": "invoices",
    "empresa": "company", "empresas": "companies", "gobierno": "government", "seguridad": "security",
    "calidad": "quality", "fecha": "date", "tiempo": "time", "número": "number", "versión": "version",
    "año": "year", "mes": "month", "día": "day", "hora": "hour", "ciudad": "city", "país": "country",
    "nombre": "name", "título": "title", "autor": "author", "código": "code", "datos": "data",
    "servicio": "service", "servicios": "services", "herramienta": "tool", "herramientas": "tools",
    "proceso": "process", "procesos": "processes", "diseño": "design", "desarrollo": "development",

    # Verbos comunes
    "es": "is", "son": "are", "era": "was", "fueron": "were", "ser": "be", "estar": "be",
    "tiene": "has", "tienen": "have", "tener": "have", "hacer": "make", "crear": "create",
    "abrir": "open", "cerrar": "close", "guardar": "save", "editar": "edit", "leer": "read",
    "escribir": "write", "imprimir": "print", "buscar": "search", "encontrar": "find",
    "unir": "merge", "dividir": "split", "comprimir": "compress", "convertir": "convert",
    "traducir": "translate", "comparar": "compare", "resaltar": "highlight", "eliminar": "delete",
    "modificar": "modify", "actualizar": "update", "descargar": "download", "cargar": "load",

    # Adjetivos comunes
    "rápido": "fast", "rápida": "fast", "rápidos": "fast", "rápidas": "fast",
    "seguro": "secure", "segura": "secure", "seguros": "secure", "seguras": "secure",
    "bueno": "good", "buena": "good", "buenos": "good", "buenas": "good",
    "malo": "bad", "mala": "bad", "malos": "bad", "malas": "bad",
    "nuevo": "new", "nueva": "new", "nuevos": "new", "nuevas": "new",
    "viejo": "old", "vieja": "old", "viejos": "old", "viejas": "old",
    "grande": "large", "grandes": "large", "pequeño": "small", "pequeña": "small",
    "digital": "digital", "digitales": "digital", "completo": "complete", "completa": "complete",
    "oficial": "official", "oficiales": "official", "público": "public", "privado": "private",
    "local": "local", "nacional": "national", "internacional": "international",

    # Conectores y palabras funcionales
    "el": "the", "la": "the", "los": "the", "las": "the", "un": "a", "una": "a",
    "y": "and", "o": "or", "pero": "but", "de": "of", "en": "in", "para": "for",
    "con": "with", "sin": "without", "sobre": "on", "por": "by", "como": "as",
    "este": "this", "esta": "this", "estos": "these", "estas": "these",
    "no": "no", "sí": "yes", "muy": "very", "más": "more", "menos": "less"
}

# Invertir para Inglés -> Español
LEXICON_EN_TO_ES: Dict[str, str] = {
    v: k for k, v in LEXICON_ES_TO_EN.items()
}
# Ajustes precisos en EN -> ES
LEXICON_EN_TO_ES.update({
    "the": "el", "a": "un", "an": "un", "and": "y", "or": "o", "but": "pero",
    "of": "de", "in": "en", "for": "para", "with": "con", "without": "sin",
    "on": "en", "by": "por", "as": "como", "is": "es", "are": "son", "was": "era",
    "were": "eran", "have": "tienen", "has": "tiene", "this": "este", "that": "ese",
    "fast": "rápido", "secure": "seguro", "new": "nuevo", "good": "bueno", "document": "documento"
})

# Léxico para los demás idiomas (Francés, Portugués, Ruso, Chino hacia Español e Inglés)
MULTILINGUAL_LEXICON: Dict[str, Dict[str, str]] = {
    # Francés -> Español
    "fr_es": {
        "bonjour": "hola", "document": "documento", "fichier": "archivo", "page": "página",
        "texte": "texto", "image": "imagen", "rapide": "rápido", "sécurisé": "seguro",
        "rapport": "informe", "résumé": "resumen", "conclusion": "conclusión", "merci": "gracias",
        "oui": "sí", "non": "no", "avec": "con", "sans": "sin", "pour": "para", "dans": "en"
    },
    # Portugués -> Español
    "pt_es": {
        "olá": "hola", "documento": "documento", "arquivo": "archivo", "página": "página",
        "texto": "texto", "imagem": "imagen", "rápido": "rápido", "seguro": "seguro",
        "relatório": "informe", "resumo": "resumen", "conclusão": "conclusión", "obrigado": "gracias",
        "sim": "sí", "não": "no", "com": "con", "sem": "sin", "para": "para", "em": "en"
    },
    # Ruso -> Español
    "ru_es": {
        "привет": "hola", "документ": "documento", "файл": "archivo", "страница": "página",
        "текст": "texto", "изображение": "imagen", "быстрый": "rápido", "быстро": "rápido",
        "безопасный": "seguro", "отчет": "informe", "отчёт": "informe", "вывод": "conclusión",
        "спасибо": "gracias", "да": "sí", "нет": "no", "с": "con", "без": "sin", "для": "para"
    },
    # Chino -> Español
    "zh_es": {
        "你好": "hola", "文件": "documento", "文档": "documento", "页面": "página", "页": "página",
        "文本": "texto", "图片": "imagen", "快速": "rápido", "快": "rápido", "安全": "seguro",
        "报告": "informe", "总结": "resumen", "结论": "conclusión", "谢谢": "gracias",
        "是": "sí", "不": "no", "没有": "sin", "有": "con", "为了": "para", "在": "en"
    }
}


def segment_text(text: str) -> List[str]:
    """
    Divide un texto en oraciones o segmentos respetando saltos de línea y puntuación.
    """
    if not text:
        return []

    # Dividir por párrafos preservando saltos dobles
    paragraphs = text.splitlines(keepends=True)
    segments: List[str] = []

    for para in paragraphs:
        if not para.strip():
            segments.append(para)
            continue

        # Separar por signos de fin de oración preservando el delimitador
        sentence_pattern = re.compile(r"([^.!?。！？]+[.!?。！？]+|\S+)")
        matches = sentence_pattern.findall(para)
        if matches:
            segments.extend(matches)
        else:
            segments.append(para)

    return segments


def _match_case(source_word: str, target_word: str) -> str:
    """Aplica el estilo de mayúsculas/minúsculas de la palabra de origen a la traducida."""
    if not target_word:
        return target_word
    if source_word.isupper():
        return target_word.upper()
    if source_word.istitle():
        return target_word.capitalize()
    return target_word.lower()


class DocumentTranslator:
    """
    Motor de traducción documental estructurada y transparente.
    Garantiza que cualquier término no encontrado sea reportado explícitamente en omitted_words.
    """
    _instance: Optional[DocumentTranslator] = None

    @classmethod
    def get_instance(cls) -> DocumentTranslator:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _get_lexicons_for_pair(self, src: str, tgt: str) -> Tuple[Dict[str, str], Dict[str, str]]:
        """Retorna las tablas de frases y palabras para el par de idiomas solicitado."""
        if src == "es" and tgt == "en":
            return PHRASEBOOK_ES_EN, LEXICON_ES_TO_EN
        if src == "en" and tgt == "es":
            return PHRASEBOOK_EN_ES, LEXICON_EN_TO_ES

        # Pares multilingües directos
        pair_key = f"{src}_{tgt}"
        if pair_key in MULTILINGUAL_LEXICON:
            return {}, MULTILINGUAL_LEXICON[pair_key]

        # Si no hay par directo hacia español/inglés, buscar puente léxico
        direct_dict: Dict[str, str] = {}
        src_to_es = MULTILINGUAL_LEXICON.get(f"{src}_es", {})
        if tgt == "en" and src_to_es:
            for k, es_word in src_to_es.items():
                if es_word in LEXICON_ES_TO_EN:
                    direct_dict[k] = LEXICON_ES_TO_EN[es_word]
            return {}, direct_dict

        return {}, {}

    def translate_document_text(
        self,
        text: str,
        src_lang: str = "es",
        tgt_lang: str = "en"
    ) -> Dict[str, Any]:
        """
        Traduce el contenido textual entre dos idiomas soportados.
        Retorna el texto traducido, idiomas normalizados, lista de palabras omitidas
        y porcentaje exacto de cobertura léxica.
        """
        if not text:
            return {
                "translated_text": "",
                "source_lang": src_lang,
                "target_lang": tgt_lang,
                "omitted_words": [],
                "coverage_pct": 100.0
            }

        src = normalize_lang_code(src_lang, default="es")
        tgt = normalize_lang_code(tgt_lang, default="en")

        if src == tgt:
            return {
                "translated_text": text,
                "source_lang": src,
                "target_lang": tgt,
                "omitted_words": [],
                "coverage_pct": 100.0
            }

        phrasebook, word_lexicon = self._get_lexicons_for_pair(src, tgt)

        # Tratamiento especializado para Chino (sin espacios inter-palabra)
        if src == "zh":
            sorted_entries = sorted(word_lexicon.items(), key=lambda x: len(x[0]), reverse=True)
            result = text
            omitted: List[str] = []
            translated_count = 0
            for k, v in sorted_entries:
                if k in result:
                    cnt = result.count(k)
                    translated_count += cnt
                    result = result.replace(k, v)

            # Detectar ideogramas chinos remanentes no traducidos
            for ch in result:
                if '\u4e00' <= ch <= '\u9fff' and ch not in omitted:
                    omitted.append(ch)

            total = translated_count + len(omitted)
            cov = round((translated_count / total) * 100.0, 2) if total > 0 else 100.0
            return {
                "translated_text": result,
                "source_lang": src,
                "target_lang": tgt,
                "omitted_words": sorted(omitted),
                "coverage_pct": cov
            }

        working_text = text
        translated_phrases_count = 0

        # 1. Reemplazo de frases compuestas (de mayor a menor longitud)
        sorted_phrases = sorted(phrasebook.keys(), key=len, reverse=True)
        for phrase in sorted_phrases:
            target_phrase = phrasebook[phrase]
            # Búsqueda case-insensitive respetando límites de palabra
            pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
            matches = list(pattern.finditer(working_text))
            if matches:
                translated_phrases_count += len(matches)
                working_text = pattern.sub(lambda m: _match_case(m.group(), target_phrase), working_text)

        # 2. Tokenización léxica y traducción palabra por palabra
        # Coincide con secuencias alfabéticas o números/puntuación
        token_pattern = re.compile(r"([a-zA-ZáéíóúÁÉÍÓÚñÑüÜàèìòùÀÈÌÒÙâêîôûÂÊÎÔÛçÇãõÃÕäëïöüÄËÏÖÜа-яА-ЯёЁ\u4e00-\u9fff]+|[^\s\w]|\d+)")
        tokens = token_pattern.findall(working_text)

        translated_tokens: List[str] = []
        omitted_words_set: Set[str] = set()
        translated_words_count = translated_phrases_count
        total_lexical_words = translated_phrases_count

        # Reconstruir preservando espacios
        pos = 0
        result_parts: List[str] = []

        for match in token_pattern.finditer(working_text):
            # Agregar espacios previos si existían
            if match.start() > pos:
                result_parts.append(working_text[pos:match.start()])

            raw_tok = match.group()
            lower_tok = raw_tok.lower()

            # Signos de puntuación o números se preservan tal cual y no cuentan como omisiones
            if raw_tok in string.punctuation or raw_tok.isdigit() or re.fullmatch(r"[^\w\s]+", raw_tok):
                result_parts.append(raw_tok)
            elif lower_tok in word_lexicon:
                translated_val = word_lexicon[lower_tok]
                result_parts.append(_match_case(raw_tok, translated_val))
                translated_words_count += 1
                total_lexical_words += 1
            else:
                # Término no encontrado: se conserva tal cual y se anota como omitido
                result_parts.append(raw_tok)
                omitted_words_set.add(raw_tok)
                total_lexical_words += 1

            pos = match.end()

        # Agregar remanente final si existe
        if pos < len(working_text):
            result_parts.append(working_text[pos:])

        final_text = "".join(result_parts)

        # 3. Calcular métrica de cobertura
        if total_lexical_words > 0:
            coverage = round((translated_words_count / total_lexical_words) * 100.0, 2)
        else:
            coverage = 100.0

        return {
            "translated_text": final_text,
            "source_lang": src,
            "target_lang": tgt,
            "omitted_words": sorted(list(omitted_words_set)),
            "coverage_pct": coverage
        }

    def translate_text(self, text: str, source_lang: str = "es", target_lang: str = "en") -> Dict[str, Any]:
        """Alias compatible con las convenciones source_lang / target_lang."""
        return self.translate_document_text(text, src_lang=source_lang, tgt_lang=target_lang)


# Instancia singleton predeterminada
doc_translator = DocumentTranslator()


def translate_pdf_document(
    input_pdf: str,
    output_pdf: str,
    source_lang: str = "auto",
    target_lang: str = "es",
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    Traduce un documento PDF página por página de forma 100% offline y limpia.
    Preserva las dimensiones originales de cada página, fuentes proporcionales y 
    no inserta marcas de agua, cabeceras espurias ni rótulos parasitarios.
    """
    import os
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz

    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")

    doc = fitz.open(input_pdf)
    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("El documento PDF no contiene páginas.")

    out_doc = fitz.open()

    src = normalize_lang_code(source_lang) if source_lang and source_lang != "auto" else "es"
    tgt = normalize_lang_code(target_lang) if target_lang else "en"

    for p_idx in range(total_pages):
        page = doc[p_idx]
        new_page = out_doc.new_page(width=page.rect.width, height=page.rect.height)

        # Copiar imágenes si existen en la página original
        try:
            for info in page.get_image_info(xrefs=True):
                xref = info.get("xref")
                bbox = info.get("bbox")
                if xref and bbox:
                    extracted = doc.extract_image(xref)
                    if extracted and "image" in extracted:
                        new_page.insert_image(fitz.Rect(bbox), stream=extracted["image"])
        except Exception:
            pass

        # Procesar bloques de texto limpios
        blocks = page.get_text("blocks")
        for b in blocks:
            # Tupla: (x0, y0, x1, y1, text, block_no, block_type)
            if len(b) >= 7 and b[6] == 0:
                raw_text = b[4].strip()
                if not raw_text:
                    continue

                res = doc_translator.translate_document_text(raw_text, src_lang=src, tgt_lang=tgt)
                trans_text = res.get("translated_text", raw_text)

                block_rect = fitz.Rect(b[0], b[1], b[2], b[3])
                lines = [l for l in raw_text.splitlines() if l.strip()]
                num_lines = max(1, len(lines))
                initial_fsize = max(7.0, min(14.0, (block_rect.height / num_lines) * 0.85))

                fsize = initial_fsize
                while fsize > 6.0:
                    rc = new_page.insert_textbox(block_rect, trans_text, fontsize=fsize, fontname="helv", render_mode=3)
                    if rc >= 0:
                        break
                    fsize -= 0.5

                new_page.insert_textbox(
                    block_rect,
                    trans_text,
                    fontsize=fsize,
                    fontname="helv",
                    color=(0.1, 0.1, 0.1),
                    render_mode=0
                )

        if progress_callback:
            progress_callback(int((p_idx + 1) / total_pages * 90))
        if status_callback:
            status_callback(f"Traduciendo página {p_idx + 1} de {total_pages}...")

    out_dir = os.path.dirname(os.path.abspath(output_pdf))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    out_doc.save(output_pdf, garbage=4, deflate=True)
    out_doc.close()
    doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback("Traducción completada exitosamente.")

    return output_pdf
