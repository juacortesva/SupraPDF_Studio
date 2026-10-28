"""
Motor de Traducción Documental y Segmentación de Texto para SupraPDF Studio (v1.1.0).
Implementa DEC-003 (Alternativa C: Traducción estructurada offline con prioridad ES ↔ EN,
segmentación de oraciones y reporte de cobertura con palabras omitidas).
Soporta Nivel 1 (Argos Translate offline si está instalado) y Nivel 2 (Phrasebook & Léxico estructurado de alta cobertura).
"""

from __future__ import annotations

import os
import re
import shutil
import string
import tempfile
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
    "aprendizaje profundo": "deep learning",
    "reconocimiento de texto": "text recognition",
    "base de datos": "database",
    "procesamiento de documentos": "document processing",
    "firma digital": "digital signature",
    "contrato de confidencialidad": "non-disclosure agreement",
    "política de privacidad": "privacy policy",
    "buenas tardes": "good afternoon",
    "buenos días": "good morning",
    "buenas noches": "good evening",
    "muchas gracias": "thank you very much",
    "por favor": "please",
    "hola mundo": "hello world",
    "este es": "this is",
    "esta es": "this is",
    "estos son": "these are",
    "estas son": "these are",
    "documento de actividad de diseño": "design activity document",
    "actividad de diseño": "design activity",
    "interfaz de usuario": "user interface",
    "ingeniería de software": "software engineering",
    "análisis de datos": "data analysis",
    "guía de usuario": "user guide",
    "manual de usuario": "user manual",
    "informe anual": "annual report",
    "estado financiero": "financial statement",
    "descripción general del proyecto": "project overview",
}

PHRASEBOOK_EN_ES: Dict[str, str] = {
    v: k for k, v in PHRASEBOOK_ES_EN.items()
}
# Frases directas adicionales para EN -> ES
PHRASEBOOK_EN_ES.update({
    "hello world": "hola mundo",
    "this is": "este es",
    "design activity document": "documento de actividad de diseño",
    "design activity": "actividad de diseño",
    "user interface": "interfaz de usuario",
    "software engineering": "ingeniería de software",
    "data analysis": "análisis de datos",
    "user guide": "guía de usuario",
    "user manual": "manual de usuario",
    "annual report": "informe anual",
    "financial statement": "estado financiero",
    "project overview": "descripción general del proyecto",
    "executive summary": "resumen ejecutivo",
    "executive report": "informe ejecutivo",
    "confidential document": "documento confidencial",
    "all rights reserved": "todos los derechos reservados",
    "table of contents": "tabla de contenidos",
    "terms and conditions": "términos y condiciones",
    "privacy policy": "política de privacidad",
    "artificial intelligence": "inteligencia artificial",
    "machine learning": "aprendizaje automático",
    "deep learning": "aprendizaje profundo",
    "text recognition": "reconocimiento de texto",
    "digital signature": "firma digital",
    "non-disclosure agreement": "contrato de confidencialidad",
    "thank you very much": "muchas gracias",
    "good morning": "buenos días",
    "good afternoon": "buenas tardes",
    "good evening": "buenas noches",
    "please": "por favor",
})

# Léxico fundamental Español <-> Inglés (alta cobertura)
LEXICON_ES_TO_EN: Dict[str, str] = {
    # Sustantivos y conceptos clave
    "documento": "document", "documentos": "documents", "archivo": "file", "archivos": "files",
    "carpeta": "folder", "carpetas": "folders",
    "página": "page", "páginas": "pages", "texto": "text", "textos": "texts",
    "imagen": "image", "imágenes": "images",
    "mundo": "world", "mundos": "worlds",
    "actividad": "activity", "actividades": "activities",
    "diseño": "design", "diseños": "designs",
    "usuario": "user", "usuarios": "users", "sistema": "system", "sistemas": "systems",
    "informe": "report", "informes": "reports", "resumen": "summary", "análisis": "analysis",
    "introducción": "introduction", "conclusión": "conclusion", "conclusiones": "conclusions",
    "resultado": "result", "resultados": "results", "proyecto": "project", "proyectos": "projects",
    "prueba": "test", "pruebas": "tests", "muestra": "sample", "muestras": "samples",
    "guía": "guide", "guías": "guides", "manual": "manual", "manuales": "manuales",
    "visión": "vision", "revisión": "review", "revisiones": "reviews",
    "contrato": "contract", "contratos": "contracts", "factura": "invoice", "facturas": "invoices",
    "empresa": "company", "empresas": "companies", "gobierno": "government", "seguridad": "security",
    "calidad": "quality", "fecha": "date", "tiempo": "time", "número": "number", "versión": "version",
    "año": "year", "mes": "month", "día": "day", "hora": "hour", "ciudad": "city", "país": "country",
    "nombre": "name", "título": "title", "subtítulo": "subtitle", "autor": "author",
    "código": "code", "datos": "data", "servicio": "service", "servicios": "services",
    "herramienta": "tool", "herramientas": "tools", "proceso": "process", "procesos": "processes",
    "desarrollo": "development", "rendimiento": "performance", "optimización": "optimization",
    "encabezado": "header", "pie": "footer",

    # Verbos comunes
    "es": "is", "son": "are", "era": "was", "eran": "were", "fueron": "were", "ser": "be", "estar": "be",
    "sido": "been", "estado": "been",
    "tiene": "has", "tienen": "have", "tener": "have", "tenía": "had", "tenían": "had",
    "hacer": "make", "crear": "create", "hace": "makes", "hizo": "made",
    "abrir": "open", "cerrar": "close", "guardar": "save", "editar": "edit", "leer": "read",
    "escribir": "write", "imprimir": "print", "buscar": "search", "encontrar": "find",
    "unir": "merge", "dividir": "split", "comprimir": "compress", "convertir": "convert",
    "traducir": "translate", "comparar": "compare", "resaltar": "highlight", "eliminar": "delete",
    "modificar": "modify", "actualizar": "update", "descargar": "download", "cargar": "load",
    "puede": "can", "podría": "could", "debe": "must", "debería": "should",

    # Adjetivos comunes
    "rápido": "fast", "rápida": "fast", "rápidos": "fast", "rápidas": "fast",
    "lento": "slow", "lenta": "slow",
    "seguro": "secure", "segura": "secure", "seguros": "secure", "seguras": "secure",
    "bueno": "good", "buena": "good", "buenos": "good", "buenas": "good",
    "malo": "bad", "mala": "bad", "malos": "bad", "malas": "bad",
    "nuevo": "new", "nueva": "new", "nuevos": "new", "nuevas": "new",
    "viejo": "old", "vieja": "old", "viejos": "old", "viejas": "old",
    "grande": "large", "grandes": "large", "pequeño": "small", "pequeña": "small",
    "alto": "high", "alta": "high", "bajo": "low", "baja": "low",
    "digital": "digital", "digitales": "digital", "completo": "complete", "completa": "complete",
    "oficial": "official", "oficiales": "official", "público": "public", "privado": "private",
    "local": "local", "nacional": "national", "internacional": "international",

    # Conectores y palabras funcionales
    "el": "the", "la": "the", "los": "the", "las": "the", "un": "a", "una": "a", "unos": "some", "unas": "some",
    "y": "and", "o": "or", "pero": "but", "de": "of", "en": "in", "para": "for",
    "con": "with", "sin": "without", "sobre": "on", "por": "by", "como": "as",
    "este": "this", "esta": "this", "estos": "these", "estas": "these", "ese": "that", "esa": "that",
    "no": "no", "sí": "yes", "muy": "very", "más": "more", "menos": "less",
    "mucho": "much", "muchos": "many", "todo": "all", "todos": "all", "cada": "every",
    "hola": "hello", "gracias": "thanks"
}

# Invertir para Inglés -> Español
LEXICON_EN_TO_ES: Dict[str, str] = {
    v: k for k, v in LEXICON_ES_TO_EN.items()
}
# Ajustes precisos en EN -> ES
LEXICON_EN_TO_ES.update({
    "the": "el", "a": "un", "an": "un", "and": "y", "or": "o", "but": "pero",
    "of": "de", "in": "en", "for": "para", "with": "con", "without": "sin",
    "on": "en", "by": "por", "as": "como", "at": "en", "to": "a", "from": "de",
    "is": "es", "are": "son", "was": "era", "were": "eran", "be": "ser", "been": "sido",
    "have": "tienen", "has": "tiene", "had": "tenía",
    "this": "este", "that": "ese", "these": "estos", "those": "esos",
    "fast": "rápido", "secure": "seguro", "new": "nuevo", "good": "bueno",
    "document": "documento", "documents": "documentos",
    "activity": "actividad", "activities": "actividades",
    "design": "diseño", "designs": "diseños",
    "world": "mundo", "worlds": "mundos",
    "page": "página", "pages": "páginas",
    "file": "archivo", "files": "archivos",
    "text": "texto", "texts": "textos",
    "image": "imagen", "images": "imágenes",
    "user": "usuario", "users": "usuarios",
    "system": "sistema", "systems": "sistemas",
    "hello": "hola", "hi": "hola",
    "yes": "sí", "no": "no", "not": "no",
    "all": "todos", "some": "algunos", "every": "cada",
    "more": "más", "less": "menos", "very": "muy"
})

# Léxico para los demás idiomas hacia Español e Inglés
MULTILINGUAL_LEXICON: Dict[str, Dict[str, str]] = {
    # Francés -> Español
    "fr_es": {
        "bonjour": "hola", "document": "documento", "fichier": "archivo", "page": "página",
        "texte": "texto", "image": "imagen", "rapide": "rápido", "sécurisé": "seguro",
        "rapport": "informe", "résumé": "resumen", "conclusion": "conclusión", "merci": "gracias",
        "oui": "sí", "non": "no", "avec": "con", "sans": "sin", "pour": "para", "dans": "en",
        "activité": "actividad", "monde": "mundo", "système": "sistema", "utilisateur": "usuario"
    },
    # Portugués -> Español
    "pt_es": {
        "olá": "hola", "documento": "documento", "arquivo": "archivo", "página": "página",
        "texto": "texto", "imagem": "imagen", "rápido": "rápido", "seguro": "seguro",
        "relatório": "informe", "resumo": "resumen", "conclusão": "conclusión", "obrigado": "gracias",
        "sim": "sí", "não": "no", "com": "con", "sem": "sin", "para": "para", "em": "en",
        "atividade": "actividad", "mundo": "mundo", "sistema": "sistema", "usuário": "usuario"
    },
    # Alemán -> Español
    "de_es": {
        "hallo": "hola", "dokument": "documento", "datei": "archivo", "seite": "página",
        "text": "texto", "bild": "imagen", "schnell": "rápido", "sicher": "seguro",
        "bericht": "informe", "zusammenfassung": "resumen", "fazit": "conclusión", "danke": "gracias",
        "ja": "sí", "nein": "no", "mit": "con", "ohne": "sin", "für": "para", "in": "en",
        "aktivität": "actividad", "welt": "mundo", "system": "sistema", "benutzer": "usuario"
    },
    # Italiano -> Español
    "it_es": {
        "ciao": "hola", "documento": "documento", "file": "archivo", "pagina": "página",
        "testo": "texto", "immagine": "imagen", "veloce": "rápido", "sicuro": "seguro",
        "rapporto": "informe", "riassunto": "resumen", "conclusione": "conclusión", "grazie": "gracias",
        "sì": "sí", "no": "no", "con": "con", "senza": "sin", "per": "para", "in": "en",
        "attività": "actividad", "mondo": "mundo", "sistema": "sistema", "utente": "usuario"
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


def _translate_with_argos(text: str, src: str, tgt: str) -> Optional[str]:
    """
    Nivel 1: Intenta traducir texto con Argos Translate si está disponible offline.
    Retorna None si el paquete o los modelos no están instalados.
    """
    try:
        import argostranslate.translate
        return argostranslate.translate.translate(text, src, tgt)
    except Exception:
        return None


def segment_text(text: str) -> List[str]:
    """
    Divide un texto en oraciones o segmentos respetando saltos de línea y puntuación.
    """
    if not text:
        return []

    paragraphs = text.splitlines(keepends=True)
    segments: List[str] = []

    for para in paragraphs:
        if not para.strip():
            segments.append(para)
            continue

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

        # Si el origen es español o inglés hacia fr/de/it/pt
        tgt_to_es = MULTILINGUAL_LEXICON.get(f"{tgt}_es", {})
        if tgt_to_es:
            es_to_tgt = {es_w: foreign_w for foreign_w, es_w in tgt_to_es.items()}
            if src == "es":
                return {}, es_to_tgt
            if src == "en":
                for en_w, es_w in LEXICON_EN_TO_ES.items():
                    if es_w in es_to_tgt:
                        direct_dict[en_w] = es_to_tgt[es_w]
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

        # Nivel 1: Intento vía Argos Translate (si está instalado)
        argos_result = _translate_with_argos(text, src, tgt)
        if argos_result and argos_result.strip():
            return {
                "translated_text": argos_result,
                "source_lang": src,
                "target_lang": tgt,
                "omitted_words": [],
                "coverage_pct": 100.0
            }

        # Nivel 2: Traducción estructurada por Phrasebook y Léxico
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
        token_pattern = re.compile(r"([a-zA-ZáéíóúÁÉÍÓÚñÑüÜàèìòùÀÈÌÒÙâêîôûÂÊÎÔÛçÇãõÃÕäëïöüÄËÏÖÜа-яА-ЯёЁ\u4e00-\u9fff]+|[^\s\w]|\d+)")

        translated_tokens: List[str] = []
        omitted_words_set: Set[str] = set()
        translated_words_count = translated_phrases_count
        total_lexical_words = translated_phrases_count

        # Reconstruir preservando espacios
        pos = 0
        result_parts: List[str] = []

        for match in token_pattern.finditer(working_text):
            # Preservar espacios previos si existían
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

    def translate_pdf_to_markdown(
        self,
        input_pdf: str,
        source_lang: str = "auto",
        target_lang: str = "es",
        progress_callback: Optional[Callable[..., None]] = None,
        status_callback: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Extrae y traduce un documento PDF estructurado a Markdown con cabeceras por página."""
        return translate_pdf_to_markdown(
            input_pdf=input_pdf,
            source_lang=source_lang,
            target_lang=target_lang,
            progress_callback=progress_callback,
            status_callback=status_callback,
        )

    def export_to_md(self, markdown_text: str, output_path: str) -> str:
        return export_to_md(markdown_text, output_path)

    def export_to_txt(self, markdown_text: str, output_path: str) -> str:
        return export_to_txt(markdown_text, output_path)

    def export_to_docx(self, markdown_text: str, output_path: str) -> str:
        return export_to_docx(markdown_text, output_path)

    def export_to_pdf(self, markdown_text: str, output_path: str, margin_cm: float = 2.5) -> str:
        return export_to_layout_pdf(markdown_text, output_path, margin_cm=margin_cm)


# Instancia singleton predeterminada
doc_translator = DocumentTranslator()


def _emit_progress(
    progress_callback: Optional[Callable[..., None]],
    status_callback: Optional[Callable[[str], None]],
    pct: int,
    msg: str,
) -> None:
    """Emite progreso soportando callbacks de 1 argumento `(pct,)` o 2 argumentos `(pct, msg)`."""
    if progress_callback:
        try:
            progress_callback(pct, msg)
        except TypeError:
            progress_callback(pct)
    if status_callback:
        status_callback(msg)


def translate_pdf_to_markdown(
    input_pdf: str,
    source_lang: str = "auto",
    target_lang: str = "es",
    progress_callback: Optional[Callable[..., None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    Pipeline del Lector Bilingüe:
      1. Itera las páginas del PDF extrayendo los bloques de texto limpios con `page.get_text("blocks")`.
      2. Traduce los párrafos en segundo plano emitiendo el progreso página por página
         (`progress_callback(pct, f"Traduciendo página {i+1}/{total}...")`).
      3. Ensambla el texto completo con cabeceras de página Markdown (`## Página X\n\n`)
         y retorna el texto final listo para la UI y la exportación.
    """
    import pymupdf as fitz
    from core.translator import detect_language

    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")

    doc = fitz.open(input_pdf)
    total = len(doc)
    if total == 0:
        doc.close()
        raise ValueError("El documento PDF no contiene páginas.")

    tgt = normalize_lang_code(target_lang, default="es") if target_lang else "es"
    auto_detect = not source_lang or source_lang == "auto"
    src = "en" if auto_detect else normalize_lang_code(source_lang, default="en")

    page_sections: List[str] = []

    try:
        for i in range(total):
            page = doc[i]
            blocks = page.get_text("blocks")

            # Ordenar bloques por lectura natural (arriba a abajo, izquierda a derecha)
            text_blocks = [
                b for b in blocks
                if len(b) >= 7 and b[6] == 0 and str(b[4]).strip()
            ]
            text_blocks.sort(key=lambda b: (round(float(b[1]) / 8.0), float(b[0])))

            if auto_detect and i == 0 and text_blocks:
                sample_text = "\n".join(str(b[4]).strip() for b in text_blocks[:4])
                detected = detect_language(sample_text)
                if detected:
                    src = detected
                    if src == tgt:
                        src = "en" if tgt != "en" else "es"

            translated_paragraphs: List[str] = []
            for idx_b, b in enumerate(text_blocks):
                raw_para = re.sub(r"[ \t]+", " ", str(b[4]).strip())
                if not raw_para:
                    continue
                res = doc_translator.translate_document_text(raw_para, src_lang=src, tgt_lang=tgt)
                trans_para = res.get("translated_text", raw_para).strip()

                # Si es el primer bloque corto de la página en mayúsculas o título, resaltarlo
                if idx_b == 0 and len(trans_para) <= 85 and "\n" not in trans_para and not trans_para.endswith("."):
                    translated_paragraphs.append(f"**{trans_para}**")
                else:
                    translated_paragraphs.append(trans_para)

            page_header = f"## Página {i + 1}\n\n"
            if translated_paragraphs:
                page_body = "\n\n".join(translated_paragraphs)
            else:
                page_body = "_Sin texto extraíble en esta página._"

            page_sections.append(f"{page_header}{page_body}")

            pct = int(((i + 1) / total) * 100)
            msg = f"Traduciendo página {i + 1}/{total}..."
            _emit_progress(progress_callback, status_callback, pct, msg)
    finally:
        doc.close()

    return "\n\n---\n\n".join(page_sections) if len(page_sections) > 1 else (page_sections[0] if page_sections else "")


# Alias semántico
extract_and_translate_pdf = translate_pdf_to_markdown


def export_to_md(markdown_text: str, output_path: str) -> str:
    """Guarda el contenido traducido en formato Markdown puro (.md) con codificación UTF-8."""
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown_text or "")
    return os.path.abspath(output_path)


def export_to_txt(markdown_text: str, output_path: str) -> str:
    """Guarda el contenido traducido en texto plano (.txt) con codificación UTF-8."""
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # Limpiar marcadores de formato Markdown básicos conservando estructura legible
    plain = markdown_text or ""
    plain = re.sub(r"^#{1,6}\s*", "", plain, flags=re.MULTILINE)
    plain = re.sub(r"\*\*(.*?)\*\*", r"\1", plain)
    plain = re.sub(r"_(.*?)_", r"\1", plain)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(plain)
    return os.path.abspath(output_path)


def export_to_docx(markdown_text: str, output_path: str) -> str:
    """
    Genera un documento Word (.docx) formateado a partir del Markdown traducido
    usando `python-docx` si está disponible (o estructura OpenXML nativa como respaldo).
    """
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    try:
        from docx import Document

        doc = Document()
        for raw_block in (markdown_text or "").split("\n\n"):
            block = raw_block.strip()
            if not block or block == "---":
                continue
            if block.startswith("## "):
                doc.add_heading(block[3:].strip(), level=2)
            elif block.startswith("# "):
                doc.add_heading(block[2:].strip(), level=1)
            elif block.startswith("### "):
                doc.add_heading(block[4:].strip(), level=3)
            else:
                p = doc.add_paragraph()
                # Procesar negritas inline **texto**
                parts = re.split(r"(\*\*.*?\*\*)", block)
                for part in parts:
                    if part.startswith("**") and part.endswith("**") and len(part) > 4:
                        run = p.add_run(part[2:-2])
                        run.bold = True
                    elif part:
                        p.add_run(part)
        doc.save(output_path)
        return os.path.abspath(output_path)
    except ImportError:
        import zipfile
        from xml.sax.saxutils import escape

        paragraphs_xml = []
        for line in (markdown_text or "").splitlines():
            clean = line.strip()
            if not clean or clean == "---":
                continue
            clean = re.sub(r"^#{1,6}\s*", "", clean)
            clean = re.sub(r"\*\*(.*?)\*\*", r"\1", clean)
            paragraphs_xml.append(
                f"<w:p><w:r><w:t>{escape(clean)}</w:t></w:r></w:p>"
            )

        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body>{''.join(paragraphs_xml)}</w:body></w:document>"
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        )
        rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/></Relationships>'
        )
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", rels)
            zf.writestr("word/document.xml", doc_xml)
        return os.path.abspath(output_path)


def export_to_layout_pdf(
    markdown_text: str,
    output_path: str,
    margin_cm: float = 2.5,
) -> str:
    """
    Crea un nuevo PDF limpio desde cero con PyMuPDF insertando el texto traducido
    con flujo continuo, saltos de página automáticos y márgenes profesionales de 2.5 cm,
    sin tocar ni ensuciar la plantilla del PDF original.
    """
    import pymupdf as fitz

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # Dimensiones A4 estándar en puntos (595 x 842 pt) y margen de 2.5 cm (~70.87 pt)
    page_w, page_h = 595.0, 842.0
    margin_pt = float(margin_cm) * 72.0 / 2.54
    usable_w = page_w - 2.0 * margin_pt

    doc = fitz.open()
    page = doc.new_page(width=page_w, height=page_h)
    y_cursor = margin_pt

    blocks = [b.strip() for b in (markdown_text or "").split("\n\n") if b.strip()]
    if not blocks:
        blocks = ["(Documento vacío)"]

    for idx, block in enumerate(blocks):
        if block == "---":
            # Separador de página lógico: avanzar o abrir nueva página si estamos cerca del final
            if y_cursor > page_h - margin_pt - 100:
                page = doc.new_page(width=page_w, height=page_h)
                y_cursor = margin_pt
            else:
                y_cursor += 12.0
            continue

        is_h1 = block.startswith("# ")
        is_h2 = block.startswith("## ")
        is_bold = block.startswith("**") and block.endswith("**") and len(block) > 4

        clean_text = block
        if is_h1:
            clean_text = block[2:].strip()
            fsize = 15.0
            fontname = "hebo"
            color = (0.08, 0.45, 0.22)
        elif is_h2:
            clean_text = block[3:].strip()
            fsize = 13.0
            fontname = "hebo"
            color = (0.10, 0.12, 0.16)
        elif is_bold:
            clean_text = block[2:-2].strip()
            fsize = 11.0
            fontname = "hebo"
            color = (0.12, 0.14, 0.18)
        else:
            clean_text = re.sub(r"\*\*(.*?)\*\*", r"\1", block)
            clean_text = re.sub(r"_(.*?)_", r"\1", clean_text)
            fsize = 10.5
            fontname = "helv"
            color = (0.15, 0.17, 0.20)

        line_h = fsize * 1.45
        chars_per_line = max(25, int(usable_w / (fsize * 0.52)))
        wrapped_lines_count = sum(
            max(1, (len(line) // chars_per_line) + 1)
            for line in clean_text.splitlines() or [clean_text]
        )
        needed_h = max(line_h * 1.5, wrapped_lines_count * line_h + 8.0)

        if y_cursor + needed_h > page_h - margin_pt:
            page = doc.new_page(width=page_w, height=page_h)
            y_cursor = margin_pt

        rect = fitz.Rect(margin_pt, y_cursor, page_w - margin_pt, page_h - margin_pt)
        rc = page.insert_textbox(
            rect,
            clean_text,
            fontsize=fsize,
            fontname=fontname,
            color=color,
        )
        if rc < 0:
            # Si el párrafo es muy extenso, abrir página nueva e insertar
            page = doc.new_page(width=page_w, height=page_h)
            y_cursor = margin_pt
            rect = fitz.Rect(margin_pt, y_cursor, page_w - margin_pt, page_h - margin_pt)
            page.insert_textbox(rect, clean_text, fontsize=fsize, fontname=fontname, color=color)

        y_cursor += needed_h + (6.0 if (is_h1 or is_h2) else 4.0)

    doc.save(output_path, garbage=4, clean=True, deflate=True)
    doc.close()
    return os.path.abspath(output_path)


# Aliases de exportación para compatibilidad amplia
export_markdown_to_md = export_to_md
export_markdown_to_txt = export_to_txt
export_markdown_to_docx = export_to_docx
export_markdown_to_pdf = export_to_layout_pdf
generate_layout_pdf = export_to_layout_pdf


def _insert_translated_text_smart(
    page: Any,
    rect: Any,
    translated_text: str,
    original_text: str,
    color: Tuple[float, float, float] = (0.1, 0.1, 0.1),
    fontname: str = "helv",
    min_fsize: float = 4.5
) -> None:
    """
    Inserta texto traducido en el bounding box original ajustando inteligentemente
    el tamaño de fuente para evitar colisiones y desbordes.
    """
    import pymupdf as fitz

    lines = [line for line in original_text.splitlines() if line.strip()]
    num_lines = max(1, len(lines))
    initial_fsize = max(7.0, min(14.0, (rect.height / num_lines) * 0.85))

    fsize = initial_fsize
    box = fitz.Rect(rect)
    fitted = False

    # Probar ajuste de fuente en documento temporal para no ensuciar la página real
    tmp_doc = fitz.open()
    tmp_page = tmp_doc.new_page(width=page.rect.width, height=page.rect.height)

    while fsize >= min_fsize:
        rc = tmp_page.insert_textbox(box, translated_text, fontsize=fsize, fontname=fontname)
        if rc >= 0:
            fitted = True
            break
        tmp_doc.close()
        tmp_doc = fitz.open()
        tmp_page = tmp_doc.new_page(width=page.rect.width, height=page.rect.height)
        fsize -= 0.5

    tmp_doc.close()

    # Si aún no cupo con el tamaño mínimo, expandir ligeramente el rectángulo dentro de los límites de página
    if not fitted:
        max_x = min(page.rect.width - 5, box.x1 + 35)
        max_y = min(page.rect.height - 5, box.y1 + 15)
        box = fitz.Rect(box.x0, box.y0, max_x, max_y)
        fsize = max(min_fsize, fsize)

    # Inserción definitiva limpia
    rc = page.insert_textbox(box, translated_text, fontsize=fsize, fontname=fontname, color=color, render_mode=0)
    if rc < 0:
        # Fallback a insert_text para garantizar que el texto siempre se inserte
        page.insert_text(
            fitz.Point(box.x0, min(page.rect.height - 5, box.y0 + fsize)),
            translated_text,
            fontsize=fsize,
            fontname=fontname,
            color=color
        )


def translate_pdf_document(
    input_pdf: str,
    output_pdf: Optional[str] = None,
    source_lang: str = "auto",
    target_lang: str = "es",
    progress_callback: Optional[Callable[..., None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    Traduce un documento PDF página por página de forma 100% offline y limpia.
    Si `output_pdf` es None, retorna la cadena Markdown estructurada del Lector Bilingüe.
    Si `output_pdf` termina en `.md`, `.txt` o `.docx`, exporta al formato indicado.
    """
    import pymupdf as fitz

    if output_pdf is None:
        return translate_pdf_to_markdown(
            input_pdf=input_pdf,
            source_lang=source_lang,
            target_lang=target_lang,
            progress_callback=progress_callback,
            status_callback=status_callback,
        )

    lower_out = output_pdf.lower()
    if lower_out.endswith((".md", ".txt", ".docx")):
        md_content = translate_pdf_to_markdown(
            input_pdf=input_pdf,
            source_lang=source_lang,
            target_lang=target_lang,
            progress_callback=progress_callback,
            status_callback=status_callback,
        )
        if lower_out.endswith(".md"):
            return export_to_md(md_content, output_pdf)
        if lower_out.endswith(".txt"):
            return export_to_txt(md_content, output_pdf)
        return export_to_docx(md_content, output_pdf)

    if not os.path.exists(input_pdf):
        raise FileNotFoundError(f"Archivo PDF de entrada no encontrado: '{input_pdf}'")

    doc = fitz.open(input_pdf)
    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("El documento PDF no contiene páginas.")

    src = normalize_lang_code(source_lang) if source_lang and source_lang != "auto" else "en"
    tgt = normalize_lang_code(target_lang) if target_lang else "es"

    for p_idx in range(total_pages):
        page = doc[p_idx]

        # 1. Recolectar bloques de texto a traducir y sus rectángulos
        blocks = page.get_text("blocks")
        text_items: List[Tuple[fitz.Rect, str, str]] = []

        for b in blocks:
            # Tupla de bloque: (x0, y0, x1, y1, text, block_no, block_type)
            if len(b) >= 7 and b[6] == 0:
                raw_text = b[4].strip()
                if not raw_text:
                    continue

                res = doc_translator.translate_document_text(raw_text, src_lang=src, tgt_lang=tgt)
                trans_text = res.get("translated_text", raw_text)
                block_rect = fitz.Rect(b[0], b[1], b[2], b[3])
                text_items.append((block_rect, trans_text, raw_text))

        # 2. Redactar el texto original respetando imágenes y vectores existentes
        for rect, _, _ in text_items:
            page.add_redact_annot(rect, fill=(1, 1, 1))

        if text_items:
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)

        # 3. Insertar el texto traducido exactamente en la posición del bloque
        for rect, trans_text, raw_text in text_items:
            _insert_translated_text_smart(page, rect, trans_text, raw_text)

        pct = int((p_idx + 1) / total_pages * 90)
        msg = f"Traduciendo página {p_idx + 1}/{total_pages}..."
        _emit_progress(progress_callback, status_callback, pct, msg)

    out_dir = os.path.dirname(os.path.abspath(output_pdf))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # Manejar caso donde input_pdf y output_pdf son el mismo archivo
    is_same_file = os.path.abspath(input_pdf) == os.path.abspath(output_pdf)
    save_target = output_pdf + ".tmp.pdf" if is_same_file else output_pdf

    doc.save(save_target, garbage=4, deflate=True)
    doc.close()

    if is_same_file:
        if os.path.exists(output_pdf):
            os.remove(output_pdf)
        shutil.move(save_target, output_pdf)

    _emit_progress(progress_callback, status_callback, 100, "Traducción completada exitosamente.")

    return output_pdf
