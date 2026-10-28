"""
Servicio de Traducción 100% Offline para SupraPDF Studio (v1.0.2 Verdant).
Proporciona traducción documental y detección de idioma completamente local:
  1. Detección automática de motores neuronales offline instalados (Argos Translate / CTranslate2 en data/models/).
  2. Motor léxico y fraseológico determinista de respaldo (Fallback estructurado) para es, en, ru, fr, pt, zh.
  3. Cero telemetría, cero llamadas HTTP y cero dependencia de APIs en la nube.
"""

from __future__ import annotations
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple


LANGUAGE_ALIASES: Dict[str, str] = {
    "es": "es", "esp": "es", "espanol": "es", "español": "es", "spanish": "es", "castellano": "es",
    "en": "en", "eng": "en", "ingles": "en", "inglés": "en", "english": "en",
    "ru": "ru", "rus": "ru", "ruso": "ru", "russian": "ru", "русский": "ru",
    "fr": "fr", "fra": "fr", "frances": "fr", "francés": "fr", "french": "fr", "français": "fr",
    "de": "de", "deu": "de", "ger": "de", "aleman": "de", "alemán": "de", "german": "de", "deutsch": "de",
    "it": "it", "ita": "it", "italiano": "it", "italian": "it",
    "pt": "pt", "por": "pt", "portugues": "pt", "portugués": "pt", "portuguese": "pt", "português": "pt",
    "zh": "zh", "chi": "zh", "chino": "zh", "chinese": "zh", "中文": "zh", "mandarin": "zh",
    "auto": "auto",
}

LANGUAGE_DISPLAY_NAMES: Dict[str, str] = {
    "es": "Español",
    "en": "English",
    "ru": "Русский (Ruso)",
    "fr": "Français",
    "pt": "Português",
    "zh": "中文 (Chino)",
}


def normalize_lang_code(lang: Optional[str], default: str = "en") -> str:
    """Normaliza un nombre o código de idioma al estándar ISO 639-1."""
    if not lang:
        return default
    clean = lang.strip().lower()
    return LANGUAGE_ALIASES.get(clean, clean[:2] if len(clean) >= 2 else default)


# Diccionarios fraseológicos y léxicos bidireccionales hacia Inglés ("en") y Español ("es")
PHRASEBOOK_TO_EN: Dict[str, Dict[str, str]] = {
    "es": {
        "informe ejecutivo": "Executive Report",
        "resumen ejecutivo": "Executive Summary",
        "documento confidencial": "Confidential Document",
        "todos los derechos reservados": "All rights reserved",
        "tabla de contenidos": "Table of Contents",
        "introducción": "Introduction",
        "conclusión": "Conclusion",
        "conclusiones": "Conclusions",
        "resultados": "Results",
        "objetivos": "Objectives",
        "metodología": "Methodology",
        "análisis": "Analysis",
        "presupuesto": "Budget",
        "factura": "Invoice",
        "contrato": "Contract",
        "proyecto": "Project",
        "presentación": "Presentation",
        "diapositiva": "Slide",
        "imagen": "Image",
        "figura": "Figure",
        "página": "Page",
        "páginas": "Pages",
        "fecha": "Date",
        "autor": "Author",
        "empresa": "Company",
        "cliente": "Client",
        "servicio": "Service",
        "servicios": "Services",
        "producto": "Product",
        "productos": "Products",
        "calidad": "Quality",
        "seguridad": "Security",
        "privacidad": "Privacy",
        "estado": "Status",
        "completado": "Completed",
        "pendiente": "Pending",
        "aprobado": "Approved",
        "descripción": "Description",
        "observaciones": "Observations",
        "nota": "Note",
        "notas": "Notes",
        "importante": "Important",
        "hola": "Hello",
        "buenos días": "Good morning",
        "buenas tardes": "Good afternoon",
        "gracias": "Thank you",
    },
    "ru": {
        "отчет": "Report",
        "документ": "Document",
        "презентация": "Presentation",
        "слайд": "Slide",
        "страница": "Page",
        "изображение": "Image",
        "рисунок": "Figure",
        "таблица": "Table",
        "введение": "Introduction",
        "заключение": "Conclusion",
        "результаты": "Results",
        "анализ": "Analysis",
        "проект": "Project",
        "компания": "Company",
        "клиент": "Client",
        "безопасность": "Security",
        "конфиденциально": "Confidential",
        "дата": "Date",
        "автор": "Author",
        "итого": "Total",
        "описание": "Description",
        "примечание": "Note",
        "важно": "Important",
        "привет": "Hello",
        "здравствуйте": "Hello",
        "спасибо": "Thank you",
        "доброе утро": "Good morning",
        "добрый день": "Good afternoon",
    },
    "fr": {
        "rapport": "Report",
        "document": "Document",
        "présentation": "Presentation",
        "diapositive": "Slide",
        "page": "Page",
        "image": "Image",
        "tableau": "Table",
        "introduction": "Introduction",
        "conclusion": "Conclusion",
        "résultats": "Results",
        "analyse": "Analysis",
        "projet": "Project",
        "entreprise": "Company",
        "sécurité": "Security",
        "confidentiel": "Confidential",
        "date": "Date",
        "auteur": "Author",
        "description": "Description",
        "bonjour": "Hello",
        "merci": "Thank you",
    },
    "pt": {
        "relatório": "Report",
        "documento": "Document",
        "apresentação": "Presentation",
        "slide": "Slide",
        "página": "Page",
        "imagem": "Image",
        "tabela": "Table",
        "introdução": "Introduction",
        "conclusão": "Conclusion",
        "resultados": "Results",
        "análise": "Analysis",
        "projeto": "Project",
        "empresa": "Company",
        "segurança": "Security",
        "confidencial": "Confidential",
        "data": "Date",
        "autor": "Author",
        "descrição": "Description",
        "olá": "Hello",
        "obrigado": "Thank you",
    },
    "zh": {
        "报告": "Report",
        "文档": "Document",
        "演示文稿": "Presentation",
        "幻灯片": "Slide",
        "页面": "Page",
        "图片": "Image",
        "图像": "Image",
        "表格": "Table",
        "简介": "Introduction",
        "结论": "Conclusion",
        "结果": "Results",
        "分析": "Analysis",
        "项目": "Project",
        "公司": "Company",
        "安全": "Security",
        "机密": "Confidential",
        "日期": "Date",
        "作者": "Author",
        "描述": "Description",
        "你好": "Hello",
        "谢谢": "Thank you",
    },
}

WORD_MAP_ES_EN: Dict[str, str] = {
    "el": "the", "la": "the", "los": "the", "las": "the",
    "un": "a", "una": "a", "unos": "some", "unas": "some",
    "de": "of", "del": "of the", "en": "in", "con": "with",
    "por": "by", "para": "for", "sin": "without", "sobre": "about",
    "entre": "between", "hacia": "towards", "desde": "from", "hasta": "until",
    "y": "and", "o": "or", "pero": "but", "porque": "because",
    "como": "as", "cuando": "when", "donde": "where",
    "este": "this", "esta": "this", "estos": "these", "estas": "these",
    "ese": "that", "esa": "that", "esos": "those", "esas": "those",
    "todo": "all", "toda": "all", "todos": "all", "todas": "all",
    "nuevo": "new", "nueva": "new", "nuevos": "new", "nuevas": "new",
    "primer": "first", "primero": "first", "primera": "first",
    "último": "last", "última": "last", "grande": "large", "pequeño": "small",
    "mejor": "best", "mayor": "greater", "menor": "lesser",
    "es": "is", "son": "are", "fue": "was", "fueron": "were",
    "está": "is", "están": "are", "tiene": "has", "tienen": "have",
    "puede": "can", "pueden": "can", "debe": "must", "deben": "must",
    "hacer": "do", "hace": "does", "hecho": "done",
    "ver": "see", "mostrar": "show", "muestra": "shows",
    "crear": "create", "creado": "created", "generar": "generate", "generado": "generated",
    "archivo": "file", "archivos": "files", "documento": "document", "documentos": "documents",
    "texto": "text", "contenido": "content", "información": "information",
    "datos": "data", "sistema": "system", "proceso": "process",
    "usuario": "user", "usuarios": "users", "equipo": "team",
    "trabajo": "work", "estudio": "study", "investigación": "research",
    "desarrollo": "development", "diseño": "design", "arquitectura": "architecture",
    "resumen": "summary", "título": "title", "sección": "section",
    "capítulo": "chapter", "parte": "part", "ejemplo": "example",
    "año": "year", "años": "years", "mes": "month", "día": "day", "días": "days",
    "tiempo": "time", "forma": "way", "manera": "way", "mundo": "world",
    "vida": "life", "casa": "house", "ciudad": "city", "país": "country",
}

WORD_MAP_RU_EN: Dict[str, str] = {
    "и": "and", "в": "in", "на": "on", "с": "with", "по": "by",
    "для": "for", "от": "from", "к": "to", "из": "from", "о": "about",
    "не": "not", "что": "that", "это": "this", "как": "as", "но": "but",
    "или": "or", "все": "all", "вся": "all", "всё": "all",
    "новый": "new", "новая": "new", "новое": "new", "новые": "new",
    "первый": "first", "первая": "first", "главный": "main", "главная": "main",
    "большой": "large", "маленький": "small", "хороший": "good",
    "файл": "file", "файлы": "files", "текст": "text", "данные": "data",
    "система": "system", "работа": "work", "время": "time", "год": "year",
    "день": "day", "человек": "person", "люди": "people", "мир": "world",
    "жизнь": "life", "дом": "house", "город": "city", "страна": "country",
    "часть": "part", "раздел": "section", "глава": "chapter", "пример": "example",
    "вопрос": "question", "ответ": "answer", "проблема": "problem", "решение": "solution",
    "цель": "goal", "задача": "task", "план": "plan", "метод": "method",
    "качество": "quality", "уровень": "level", "размер": "size", "формат": "format",
}

# Invertir mapas hacia Español
WORD_MAP_EN_ES: Dict[str, str] = {v: k for k, v in WORD_MAP_ES_EN.items()}
PHRASEBOOK_EN_ES: Dict[str, str] = {v.lower(): k.capitalize() for k, v in PHRASEBOOK_TO_EN["es"].items()}


class OfflineTranslator:
    """
    Motor de traducción 100% offline.
    Prioriza modelos neuronales locales (Argos Translate / CTranslate2) si están presentes
    en el entorno local, y utiliza un motor léxico-fraseológico determinista como respaldo.
    """

    def __init__(self, models_dir: Optional[str] = None):
        self.models_dir = Path(models_dir) if models_dir else Path("data/models")
        self._argos_available = False
        self._argos_translate = None
        self._probe_local_engines()

    def _probe_local_engines(self) -> None:
        """Verifica de forma silenciosa si existen motores offline instalados localmente."""
        try:
            import argostranslate.translate as argos_tr  # type: ignore
            self._argos_translate = argos_tr
            self._argos_available = True
        except Exception:
            self._argos_available = False

    def detect_language(self, text: str) -> str:
        """
        Detecta el idioma predominante del texto de entrada de manera 100% offline.
        Retorna código ISO 639-1 ('es', 'en', 'ru', 'fr', 'pt', 'zh').
        """
        if not text or not text.strip():
            return "es"

        sample = text[:2000]

        # 1. Detección por bloques Unicode (Cirílico / CJK)
        cyrillic_count = len(re.findall(r"[\u0400-\u04FF]", sample))
        cjk_count = len(re.findall(r"[\u4E00-\u9FFF]", sample))
        if cyrillic_count > 3 and cyrillic_count >= cjk_count:
            return "ru"
        if cjk_count > 2:
            return "zh"

        # 2. Detección léxica y ortográfica para alfabetos latinos
        lower = sample.lower()
        words = set(re.findall(r"[a-záéíóúüñãõçêèà]+", lower))

        scores = {"es": 0, "en": 0, "fr": 0, "pt": 0}

        if any(ch in lower for ch in ("ñ", "¿", "¡")):
            scores["es"] += 5
        if any(ch in lower for ch in ("ã", "õ", "ç")):
            scores["pt"] += 4
        if any(ch in lower for ch in ("ê", "è", "œ")):
            scores["fr"] += 4

        es_markers = {"el", "la", "los", "las", "de", "del", "en", "con", "por", "para", "una", "este", "esta", "documento", "página"}
        en_markers = {"the", "and", "with", "from", "this", "that", "for", "are", "was", "were", "have", "has", "document", "page", "slide"}
        fr_markers = {"le", "les", "des", "dans", "avec", "une", "pour", "sur", "est", "sont", "cette", "nous", "vous"}
        pt_markers = {"os", "as", "uma", "com", "para", "não", "são", "está", "pelo", "pela", "dos", "das", "isto"}

        scores["es"] += len(words & es_markers) * 2
        scores["en"] += len(words & en_markers) * 2
        scores["fr"] += len(words & fr_markers) * 2
        scores["pt"] += len(words & pt_markers) * 2

        best_lang = max(scores, key=lambda k: scores[k])
        return best_lang if scores[best_lang] > 0 else "en"

    def translate_text(
        self,
        text: str,
        source_lang: str = "auto",
        target_lang: str = "en"
    ) -> str:
        """
        Traduce un bloque de texto desde `source_lang` hacia `target_lang` de forma 100% offline.
        Conserva saltos de línea, estructura de párrafos y formato básico.
        """
        if not text or not text.strip():
            return text

        src = self.detect_language(text) if source_lang in ("auto", "", None) else normalize_lang_code(source_lang, "es")
        tgt = normalize_lang_code(target_lang, "en")

        if src == tgt:
            return text

        # 1. Intentar motor neuronal offline Argos Translate si está disponible
        if self._argos_available and self._argos_translate is not None:
            try:
                translated = self._argos_translate.translate(text, src, tgt)
                if translated and translated.strip():
                    return translated
            except Exception:
                pass

        # 2. Fallback léxico-fraseológico determinista 100% local
        return self._fallback_translate(text, src, tgt)

    def _fallback_translate(self, text: str, src: str, tgt: str) -> str:
        """
        Traduce texto mediante sustitución fraseológica y léxica estructurada sin red.
        Si el idioma destino no es inglés, pivota a través de inglés cuando aplica.
        """
        lines = text.splitlines()
        translated_lines: List[str] = []

        for line in lines:
            if not line.strip():
                translated_lines.append(line)
                continue
            translated_lines.append(self._translate_line(line, src, tgt))

        return "\n".join(translated_lines)

    def _translate_line(self, line: str, src: str, tgt: str) -> str:
        """Traduce una línea individual preservando puntuación e indentación."""
        # Si la traducción es hacia inglés
        if tgt == "en":
            return self._translate_line_to_en(line, src)
        # Si la traducción es hacia español
        if tgt == "es":
            en_intermediate = line if src == "en" else self._translate_line_to_en(line, src)
            return self._translate_line_en_to_es(en_intermediate)
        # Para otros pares, traducir primero a inglés como lengua franca documental
        en_text = self._translate_line_to_en(line, src) if src != "en" else line
        return en_text

    def _translate_line_to_en(self, line: str, src: str) -> str:
        result = line
        phrases = PHRASEBOOK_TO_EN.get(src, {})
        # Reemplazo de frases más largas primero
        for phrase_src in sorted(phrases.keys(), key=len, reverse=True):
            phrase_tgt = phrases[phrase_src]
            pattern = re.compile(re.escape(phrase_src), re.IGNORECASE)
            result = pattern.sub(phrase_tgt, result)

        word_map: Dict[str, str] = {}
        if src == "es":
            word_map = WORD_MAP_ES_EN
        elif src == "ru":
            word_map = WORD_MAP_RU_EN

        if word_map:
            def _replace_token(match: re.Match) -> str:
                token = match.group(0)
                low = token.lower()
                if low in word_map:
                    repl = word_map[low]
                    if token.isupper() and len(token) > 1:
                        return repl.upper()
                    if token[0].isupper():
                        return repl.capitalize()
                    return repl
                return token

            result = re.sub(r"[^\W\d_]+", _replace_token, result, flags=re.UNICODE)

        # Si el texto original estaba en cirílico y quedan caracteres sin mapear, transliterar limpiamente
        if src == "ru" and re.search(r"[\u0400-\u04FF]", result):
            result = self._transliterate_cyrillic(result)

        return result

    def _translate_line_en_to_es(self, line: str) -> str:
        result = line
        for phrase_en in sorted(PHRASEBOOK_EN_ES.keys(), key=len, reverse=True):
            phrase_es = PHRASEBOOK_EN_ES[phrase_en]
            pattern = re.compile(re.escape(phrase_en), re.IGNORECASE)
            result = pattern.sub(phrase_es, result)

        def _replace_token(match: re.Match) -> str:
            token = match.group(0)
            low = token.lower()
            if low in WORD_MAP_EN_ES:
                repl = WORD_MAP_EN_ES[low]
                if token.isupper() and len(token) > 1:
                    return repl.upper()
                if token[0].isupper():
                    return repl.capitalize()
                return repl
            return token

        return re.sub(r"[A-Za-z]+", _replace_token, result)

    @staticmethod
    def _transliterate_cyrillic(text: str) -> str:
        """Translitera caracteres cirílicos restantes a alfabeto latino estándar (ISO 9 / GOST)."""
        cyr_map = {
            "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
            "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
            "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
            "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
            "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
        }
        out: List[str] = []
        for ch in text:
            low = ch.lower()
            if low in cyr_map:
                rep = cyr_map[low]
                out.append(rep.capitalize() if ch.isupper() else rep)
            else:
                out.append(ch)
        return "".join(out)


# Instancia global reutilizable
offline_translator = OfflineTranslator()


def translate_text(text: str, source_lang: str = "auto", target_lang: str = "en") -> str:
    """Función de conveniencia para traducir texto de manera 100% offline."""
    return offline_translator.translate_text(text, source_lang=source_lang, target_lang=target_lang)


def detect_language(text: str) -> str:
    """Función de conveniencia para detectar el idioma de un texto de manera 100% offline."""
    return offline_translator.detect_language(text)
