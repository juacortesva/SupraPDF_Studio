"""
Motor de Clasificación Morfosintáctica (POS Tagger) Multilingüe para SupraPDF Studio (v1.1.0).
Implementa DEC-002 (Alternativa C: Clasificador léxico y morfológico determinista en CPU)
para los 6 idiomas oficiales: Español (es), Inglés (en), Francés (fr), Portugués (pt),
Ruso (ru) y Chino (zh).
"""

from __future__ import annotations

import re
import string
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple


class POSTag(str, Enum):
    """Categorías gramaticales canónicas estandarizadas (Universal Dependencies POS)."""
    NOUN = "NOUN"    # Sustantivo
    VERB = "VERB"    # Verbo
    ADJ = "ADJ"      # Adjetivo
    ADV = "ADV"      # Adverbio
    PRON = "PRON"    # Pronombre
    DET = "DET"      # Determinante / Artículo
    PREP = "PREP"    # Preposición / Adposición
    CONJ = "CONJ"    # Conjunción
    NUM = "NUM"      # Numeral / Cifra
    PUNCT = "PUNCT"  # Signo de puntuación
    INTJ = "INTJ"    # Interjección
    OTHER = "OTHER"  # Otro / Desconocido


@dataclass
class TaggedToken:
    """Representa un token lingüístico etiquetado con su categoría y límites de caracteres."""
    text: str
    tag: POSTag
    lemma: str = ""
    start_char: int = 0
    end_char: int = 0
    confidence: float = 1.0


# Signos de puntuación universales y caracteres tipográficos
PUNCTUATION_CHARS: Set[str] = set(string.punctuation).union({
    "¿", "¡", "«", "»", "“", "”", "‘", "’", "—", "–", "…", "•", "·",
    # Puntuación china / oriental de ancho completo
    "。", "，", "！", "？", "：", "；", "“", "”", "‘", "’", "（", "）", "【", "】", "《", "》", "、", "…", "—"
})

# Símbolos de divisas y unidades
CURRENCY_SYMBOLS: Set[str] = {"$", "€", "£", "¥", "₽", "¢", "₩", "₹", "R$", "US$"}

# Números romanos comunes
ROMAN_NUMERALS: Set[str] = {
    "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
    "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx",
    "xxi", "xxii", "xxiii", "xxiv", "xxv", "l", "c", "d", "m"
}


# =============================================================================
# Diccionarios de palabras funcionales cerradas por idioma
# =============================================================================

FUNCTION_WORDS: Dict[str, Dict[POSTag, Set[str]]] = {
    "es": {
        POSTag.DET: {
            "el", "la", "los", "las", "un", "una", "unos", "unas", "este", "esta", "estos", "estas",
            "ese", "esa", "esos", "esas", "aquel", "aquella", "aquellos", "aquellas", "mi", "mis",
            "tu", "tus", "su", "sus", "nuestro", "nuestra", "nuestros", "nuestras", "vuestro", "vuestra",
            "vuestros", "vuestras", "cuyo", "cuya", "cuyos", "cuyas", "algún", "alguno", "alguna",
            "algunos", "algunas", "ningún", "ninguno", "ninguna", "ningunos", "ningunas", "cada", "todo",
            "toda", "todos", "todas", "otro", "otra", "otros", "otras", "mucho", "mucha", "muchos", "muchas",
            "poco", "poca", "pocos", "pocas", "bastante", "bastantes", "demasiado", "demasiada"
        },
        POSTag.PREP: {
            "a", "ante", "bajo", "cabe", "con", "contra", "de", "desde", "durante", "en", "entre",
            "hacia", "hasta", "mediante", "para", "por", "según", "sin", "so", "sobre", "tras",
            "versus", "vía"
        },
        POSTag.PRON: {
            "yo", "tú", "él", "ella", "ello", "nosotros", "nosotras", "vosotros", "vosotras", "ellos", "ellas",
            "usted", "ustedes", "mí", "ti", "sí", "conmigo", "contigo", "consigo", "me", "te", "se", "nos", "os",
            "le", "les", "lo", "la", "los", "las", "alguien", "nadie", "algo", "nada", "quien", "quienes",
            "que", "cual", "cuales", "cuál", "cuáles", "quién", "quiénes", "qué"
        },
        POSTag.CONJ: {
            "y", "e", "ni", "que", "o", "u", "pero", "mas", "sino", "aunque", "porque", "pues", "ya",
            "si", "como", "cuando", "mientras", "así", "siquiera", "bien", "ora"
        },
        POSTag.ADV: {
            "no", "sí", "ya", "hoy", "ayer", "mañana", "ahora", "después", "luego", "siempre", "nunca", "jamás",
            "bien", "mal", "muy", "más", "menos", "tan", "tanto", "casi", "aquí", "acá", "ahí", "allí", "allá",
            "cerca", "lejos", "arriba", "abajo", "delante", "detrás", "dentro", "fuera", "también", "tampoco",
            "quizá", "quizás", "acaso", "tal", "vez", "apenas", "inclusive", "además"
        },
        POSTag.INTJ: {
            "hola", "adiós", "chao", "ah", "oh", "ay", "eh", "uf", "bah", "ojalá", "bravo", "hurra", "vaya"
        },
        POSTag.ADJ: {
            "rápido", "rápida", "rápidos", "rápidas", "seguro", "segura", "seguros", "seguras",
            "bueno", "buena", "buenos", "buenas", "malo", "mala", "malos", "malas",
            "grande", "grandes", "pequeño", "pequeña", "pequeños", "pequeñas",
            "nuevo", "nueva", "nuevos", "nuevas", "viejo", "vieja", "viejos", "viejas",
            "fácil", "fáciles", "difícil", "difíciles", "claro", "clara", "claros", "claras",
            "oscuro", "oscura", "oscuros", "oscuras", "alto", "alta", "altos", "altas",
            "bajo", "baja", "bajos", "bajas", "largo", "larga", "largos", "largas",
            "corto", "corta", "cortos", "cortas", "fuerte", "fuertes", "débil", "débiles",
            "libre", "libres", "limpio", "limpia", "limpios", "limpias", "cierto", "falso"
        }
    },
    "en": {
        POSTag.DET: {
            "the", "a", "an", "this", "that", "these", "those", "my", "your", "his", "her", "its",
            "our", "their", "whose", "which", "what", "any", "some", "every", "each", "all", "both",
            "either", "neither", "no", "another", "other", "much", "many", "few", "little"
        },
        POSTag.PREP: {
            "of", "in", "to", "for", "with", "on", "at", "from", "by", "about", "as", "into", "like",
            "through", "after", "over", "between", "out", "against", "during", "without", "before",
            "under", "around", "among", "across", "behind", "beyond", "off", "near", "towards", "upon"
        },
        POSTag.PRON: {
            "i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them", "myself",
            "yourself", "himself", "herself", "itself", "ourselves", "themselves", "who", "whom",
            "someone", "somebody", "something", "anyone", "anybody", "anything", "everyone", "everybody",
            "everything", "nobody", "no one", "nothing", "none"
        },
        POSTag.CONJ: {
            "and", "but", "or", "nor", "so", "yet", "for", "although", "because", "since", "unless",
            "while", "whereas", "if", "whether", "as", "though", "even", "once"
        },
        POSTag.ADV: {
            "not", "n't", "very", "too", "so", "quite", "rather", "well", "fast", "hard", "late", "early",
            "here", "there", "now", "then", "today", "yesterday", "tomorrow", "always", "never", "often",
            "sometimes", "usually", "also", "already", "still", "just", "even", "only", "again", "almost"
        },
        POSTag.INTJ: {
            "oh", "wow", "hey", "hello", "hi", "oops", "ouch", "alas", "yay", "yeah", "yes", "no"
        }
    },
    "fr": {
        POSTag.DET: {
            "le", "la", "les", "un", "une", "des", "du", "de", "ce", "cet", "cette", "ces", "mon", "ma",
            "mes", "ton", "ta", "tes", "son", "sa", "ses", "notre", "nos", "votre", "vos", "leur", "leurs",
            "chaque", "tout", "toute", "tous", "toutes", "quelque", "quelques", "aucun", "aucune"
        },
        POSTag.PREP: {
            "à", "de", "dans", "en", "pour", "avec", "sans", "sur", "sous", "par", "entre", "vers",
            "chez", "depuis", "pendant", "avant", "après", "contre", "derrière", "devant", "selon"
        },
        POSTag.PRON: {
            "je", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles", "me", "te", "se", "lui",
            "leur", "y", "en", "moi", "toi", "soi", "ceci", "cela", "ça", "celui", "celle", "ceux", "celles",
            "qui", "que", "quoi", "dont", "où", "quelqu'un", "personne", "rien"
        },
        POSTag.CONJ: {
            "et", "ou", "mais", "donc", "car", "ni", "or", "que", "si", "comme", "quand", "lorsque",
            "puisque", "quoique"
        },
        POSTag.ADV: {
            "ne", "pas", "plus", "moins", "très", "bien", "mal", "ici", "là", "maintenant", "toujours",
            "jamais", "souvent", "déjà", "encore", "aussi", "autant", "trop", "assez"
        },
        POSTag.INTJ: {
            "ah", "oh", "eh", "hé", "ouf", "hélas", "bravo", "chut", "merci"
        }
    },
    "pt": {
        POSTag.DET: {
            "o", "a", "os", "as", "um", "uma", "uns", "umas", "este", "esta", "estes", "estas", "esse",
            "essa", "esses", "essas", "aquele", "aquela", "aqueles", "aquelas", "meu", "minha", "meus",
            "minhas", "teu", "tua", "teus", "tuas", "seu", "sua", "seus", "suas", "nosso", "nossa",
            "nossos", "nossas", "todo", "toda", "todos", "todas", "cada", "algum", "alguma", "nenhum", "nenhuma"
        },
        POSTag.PREP: {
            "a", "com", "contra", "de", "desde", "em", "entre", "para", "perante", "por", "sem",
            "sob", "sobre", "trás", "até", "durante", "mediante", "conforme", "segundo"
        },
        POSTag.PRON: {
            "eu", "tu", "ele", "ela", "nós", "vós", "eles", "elas", "você", "vocês", "me", "te", "se",
            "nos", "vos", "lhe", "lhes", "o", "a", "os", "as", "mim", "ti", "si", "alguém", "ninguém",
            "algo", "nada", "quem", "que", "qual", "quais"
        },
        POSTag.CONJ: {
            "e", "ou", "mas", "porém", "contudo", "todavia", "portanto", "porque", "pois", "se", "caso",
            "embora", "conforme", "como", "quando", "que"
        },
        POSTag.ADV: {
            "não", "sim", "já", "hoje", "ontem", "amanhã", "agora", "depois", "sempre", "nunca", "jamais",
            "bem", "mal", "muito", "mais", "menos", "tão", "tanto", "quase", "aqui", "ali", "lá", "também"
        },
        POSTag.INTJ: {
            "olá", "oi", "tchau", "ah", "oh", "oba", "oxalá", "puxa", "eita", "ufa"
        }
    },
    "ru": {
        POSTag.DET: {
            "этот", "эта", "это", "эти", "тот", "та", "то", "те", "мой", "моя", "моё", "мои",
            "твой", "твоя", "твоё", "твои", "наш", "наша", "наше", "наши", "ваш", "ваша", "ваше", "ваши",
            "его", "её", "их", "свой", "своя", "своё", "свои", "каждый", "каждая", "весь", "вся", "всё", "все"
        },
        POSTag.PREP: {
            "в", "на", "с", "по", "к", "у", "о", "об", "из", "за", "от", "для", "до", "без", "под",
            "над", "через", "при", "после", "между", "перед", "сквозь", "про"
        },
        POSTag.PRON: {
            "я", "ты", "он", "она", "оно", "мы", "вы", "они", "меня", "тебя", "его", "её", "нас", "вас",
            "их", "мне", "тебе", "ему", "ей", "нам", "вам", "им", "мной", "тобой", "им", "ей", "нами",
            "вами", "ими", "себя", "кто", "что", "кто-то", "что-то", "никто", "ничто"
        },
        POSTag.CONJ: {
            "и", "а", "но", "да", "или", "либо", "что", "чтобы", "как", "если", "когда", "хотя",
            "потому", "так", "тоже", "также", "будто", "словно"
        },
        POSTag.ADV: {
            "не", "ни", "очень", "быстро", "хорошо", "плохо", "много", "мало", "никогда", "всегда",
            "уже", "еще", "ещё", "сегодня", "вчера", "завтра", "здесь", "там", "куда", "откуда", "тоже"
        },
        POSTag.INTJ: {
            "ах", "ох", "эй", "ура", "увы", "привет", "пока", "здравствуйте", "спасибо"
        }
    },
    "zh": {
        POSTag.DET: {
            "这", "那", "这个", "那个", "这些", "那些", "某", "某些", "各", "每个", "每", "全部", "所有"
        },
        POSTag.PREP: {
            "在", "从", "到", "向", "往", "朝", "对", "对于", "关于", "给", "跟", "同", "把", "被", "由", "用", "通过"
        },
        POSTag.PRON: {
            "我", "你", "您", "他", "她", "它", "我们", "你们", "他们", "她们", "它们", "自己", "别人", "大家", "什么", "谁", "哪"
        },
        POSTag.CONJ: {
            "和", "与", "跟", "同", "及", "以及", "而且", "并且", "或者", "还是", "但是", "可是", "然而", "虽然", "因为", "所以", "如果"
        },
        POSTag.ADV: {
            "很", "非常", "十分", "太", "更", "最", "也", "都", "又", "再", "还", "不", "没", "没有", "已经", "正", "常常", "总是", "立刻", "马上"
        },
        POSTag.INTJ: {
            "啊", "呀", "哇", "哦", "哼", "哈", "喂", "嗨", "哎"
        }
    }
}


# Verbos auxiliares / modales y verbos frecuentes (en minúsculas)
AUXILIARY_VERBS = {
    "es": {
        "ser", "estar", "haber", "hacer", "tener", "ir", "poder", "deber", "querer",
        "es", "son", "era", "fue", "ha", "han", "hay", "tiene", "tienen", "va", "van",
        "puede", "pueden", "traduce", "traducen", "traducir", "procesa", "procesan",
        "crea", "crean", "edita", "editan", "ejecuta", "ejecutan", "contiene", "contienen"
    },
    "en": {"be", "is", "are", "was", "were", "been", "being", "am", "have", "has", "had", "do", "does", "did", "can", "could", "will", "would", "shall", "should", "may", "might", "must"},
    "fr": {"être", "avoir", "faire", "aller", "pouvoir", "devoir", "vouloir", "est", "sont", "été", "a", "ont", "avait", "fait", "peut", "doit"},
    "pt": {"ser", "estar", "haver", "fazer", "ter", "ir", "poder", "dever", "é", "são", "era", "foi", "tem", "têm", "vai", "vão", "pode", "podem"},
    "ru": {"быть", "есть", "был", "была", "было", "были", "будет", "будут", "мочь", "может", "могут", "хотеть", "должен", "нужно"},
    "zh": {"是", "有", "在", "做", "能", "可以", "会", "应该", "要", "想", "看", "说", "去", "来", "给"}
}


class POSTagger:
    """
    Clasificador morfosintáctico determinista basado en reglas morfológicas,
    análisis de secuencias y bases léxicas para 6 idiomas.
    """
    _instance: Optional[POSTagger] = None

    @classmethod
    def get_instance(cls) -> POSTagger:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _tokenize(self, text: str, lang: str) -> List[Tuple[str, int, int]]:
        """
        Tokeniza el texto preservando índices exactos de inicio y fin de carácter.
        Para Chino (zh) realiza segmentación basada en ideogramas y puntuación.
        Para idiomas alfabéticos utiliza expresiones regulares con preservación de números y puntuación.
        """
        tokens: List[Tuple[str, int, int]] = []
        if not text:
            return tokens

        if lang == "zh":
            # Segmentación para caracteres chinos y palabras mixtas
            i = 0
            n = len(text)
            while i < n:
                ch = text[i]
                if ch.isspace():
                    i += 1
                    continue
                if ch in PUNCTUATION_CHARS:
                    tokens.append((ch, i, i + 1))
                    i += 1
                elif ch.isdigit():
                    start = i
                    while i < n and (text[i].isdigit() or text[i] in ".,%"):
                        i += 1
                    tokens.append((text[start:i], start, i))
                elif re.match(r"[\u4e00-\u9fff]", ch):
                    # Si los siguientes caracteres forman palabras compuestas de 2 caracteres conocidas
                    if i + 1 < n and re.match(r"[\u4e00-\u9fff]", text[i + 1]):
                        bigram = text[i:i + 2]
                        # Si es palabra funcional conocida de 2 caracteres
                        if any(bigram in words for words in FUNCTION_WORDS["zh"].values()):
                            tokens.append((bigram, i, i + 2))
                            i += 2
                            continue
                    tokens.append((ch, i, i + 1))
                    i += 1
                else:
                    # Caracteres alfanuméricos latinos dentro de texto chino
                    start = i
                    while i < n and not text[i].isspace() and text[i] not in PUNCTUATION_CHARS and not re.match(r"[\u4e00-\u9fff]", text[i]):
                        i += 1
                    tokens.append((text[start:i], start, i))
            return tokens

        # Patrón para lenguas alfabéticas (Español, Inglés, Francés, Portugués, Ruso)
        # 1. Monedas, números y porcentajes con múltiples separadores: $1,250.50, 1.000.000, 25%, 3.14
        # 2. Palabras con guiones o apóstrofes internos: l'arbre, don't, auto-evaluación
        # 3. Puntuación individual
        pattern = re.compile(
            r"[\$€£¥₽]?\d+(?:[.,]\d+)*%?"
            r"|[a-zA-ZáéíóúÁÉÍÓÚñÑüÜàèìòùÀÈÌÒÙâêîôûÂÊÎÔÛçÇãõÃÕäëïöüÄËÏÖÜа-яА-ЯёЁ]+(?:['’\-][a-zA-ZáéíóúÁÉÍÓÚñÑüÜàèìòùÀÈÌÒÙâêîôûÂÊÎÔÛçÇãõÃÕäëïöüÄËÏÖÜа-яА-ЯёЁ]+)?"
            r"|[^\s\w]"
        )

        for match in pattern.finditer(text):
            tok_text = match.group()
            tokens.append((tok_text, match.start(), match.end()))

        return tokens

    def _classify_token(self, token: str, lang: str, is_first_word: bool = False) -> Tuple[POSTag, float]:
        """
        Clasifica morfosintácticamente un token individual y calcula su nivel de confianza.
        """
        # 1. Signos de puntuación
        if token in PUNCTUATION_CHARS or re.fullmatch(r"[^\w\s]+", token):
            return POSTag.PUNCT, 1.0

        # 2. Numerales, porcentajes, monedas y números romanos
        clean_num = token.strip("$€£¥₽% ")
        if clean_num.replace(",", "").replace(".", "").isdigit() or any(c in token for c in CURRENCY_SYMBOLS) or "%" in token:
            return POSTag.NUM, 1.0
        if token.lower() in ROMAN_NUMERALS:
            return POSTag.NUM, 0.95

        lower = token.lower()
        lang_dict = FUNCTION_WORDS.get(lang, FUNCTION_WORDS["es"])

        # 3. Diccionarios de palabras funcionales y léxicas exactas
        for tag in (POSTag.CONJ, POSTag.PREP, POSTag.DET, POSTag.PRON, POSTag.INTJ, POSTag.ADV, POSTag.ADJ):
            if lower in lang_dict.get(tag, set()):
                return tag, 1.0

        # 4. Verbos auxiliares o modales conocidos
        if lower in AUXILIARY_VERBS.get(lang, set()):
            return POSTag.VERB, 0.98

        # 5. Reglas morfológicas y sufijos por idioma
        if lang in ("es", "pt"):
            # Adverbios en -mente
            if lower.endswith("mente"):
                return POSTag.ADV, 0.95
            # Verbos: infinitivos, gerundios, participios y conjugaciones
            if lower.endswith(("ar", "er", "ir", "ando", "endo", "indo", "ado", "ido", "aba", "aban", "aron", "ieron", "ará", "arán", "ou", "uce", "ucen", "ucir")):
                return POSTag.VERB, 0.88
            # Adjetivos típicos
            if lower.endswith(("oso", "osa", "osos", "osas", "ivo", "iva", "ivos", "ivas", "ble", "bles", "al", "ales", "ico", "ica", "icos", "icas", "ante", "ente")):
                return POSTag.ADJ, 0.85
            # Sustantivos típicos
            if lower.endswith(("ción", "ciones", "sión", "siones", "dad", "dades", "tad", "tades", "miento", "mientos", "mento", "mentos", "eza", "ezas", "ura", "uras")):
                return POSTag.NOUN, 0.90

        elif lang == "en":
            # Adverbios en -ly
            if lower.endswith("ly") and len(lower) > 3:
                return POSTag.ADV, 0.92
            # Verbos: -ing, -ed, -ize, -ise, -ate
            if lower.endswith(("ing", "ed", "ize", "ise", "ate")):
                return POSTag.VERB, 0.85
            # Adjetivos: -able, -ible, -al, -ful, -ic, -less, -ous, -ish
            if lower.endswith(("able", "ible", "ful", "less", "ous", "ical", "ish", "ive")):
                return POSTag.ADJ, 0.88
            # Sustantivos: -tion, -sion, -ment, -ness, -ity, -ance, -ence, -ship
            if lower.endswith(("tion", "sion", "ment", "ness", "ity", "ance", "ence", "ship")):
                return POSTag.NOUN, 0.90

        elif lang == "fr":
            if lower.endswith("ment") and len(lower) > 4:
                return POSTag.ADV, 0.92
            if lower.endswith(("er", "ir", "re", "issant", "ant", "ait", "aient", "era", "eront")):
                return POSTag.VERB, 0.88
            if lower.endswith(("eux", "euse", "ique", "able", "ible", "al", "el", "elle", "if", "ive")):
                return POSTag.ADJ, 0.86
            if lower.endswith(("tion", "sion", "ment", "ité", "ance", "ence", "eur", "euse")):
                return POSTag.NOUN, 0.88

        elif lang == "ru":
            # Adverbios en -о / -е
            if lower.endswith(("о", "е")) and len(lower) > 3:
                return POSTag.ADV, 0.75
            # Verbos rusos: -ть, -ти, -л, -ла, -ли, -ет, -ут, -ют, -ит, -ат, -ят
            if lower.endswith(("ть", "ти", "ла", "ли", "ло", "ет", "ут", "ют", "ит", "ат", "ят", "ешь", "ишь")):
                return POSTag.VERB, 0.88
            # Adjetivos rusos: -ый, -ий, -ой, -ая, -яя, -ое, -ее, -ые, -ие
            if lower.endswith(("ый", "ий", "ой", "ая", "яя", "ое", "ее", "ые", "ие", "ого", "его", "ому", "ему")):
                return POSTag.ADJ, 0.88
            # Sustantivos rusos: -ость, -ство, -ние, -тие
            if lower.endswith(("ость", "ство", "ние", "тия", "тие", "ция", "ций")):
                return POSTag.NOUN, 0.90

        elif lang == "zh":
            # En chino, si termina en 的 suele ser adjetivo/posesivo; en 地 suele ser adverbio; en 得 suele ser adverbial
            if token.endswith("的"):
                return POSTag.ADJ, 0.85
            if token.endswith("地"):
                return POSTag.ADV, 0.90
            if token in {"看", "听", "说", "写", "跑", "走", "吃", "喝", "买", "卖", "做", "学", "问", "工作", "学习"}:
                return POSTag.VERB, 0.95
            return POSTag.NOUN, 0.70

        # 6. Mayúscula en posición interna de oración suele ser nombre propio (NOUN)
        if token[0].isupper() and not is_first_word:
            return POSTag.NOUN, 0.85

        # 7. Fallback predeterminado para palabras léxicas abiertas
        return POSTag.NOUN, 0.65

    def tag_text(self, text: str, lang: str = "es") -> List[TaggedToken]:
        """
        Segmenta y clasifica gramaticalmente el texto ingresado en el idioma solicitado.
        Retorna lista de TaggedToken con límites de caracteres y niveles de certeza.
        """
        norm_lang = lang.lower()[:2]
        if norm_lang not in FUNCTION_WORDS:
            norm_lang = "es"

        raw_tokens = self._tokenize(text, norm_lang)
        tagged_results: List[TaggedToken] = []

        for i, (tok_text, start_idx, end_idx) in enumerate(raw_tokens):
            is_first = (i == 0) or (i > 0 and raw_tokens[i - 1][0] in {".", "!", "?", "。", "！", "？"})
            tag, conf = self._classify_token(tok_text, norm_lang, is_first_word=is_first)

            tagged_results.append(TaggedToken(
                text=tok_text,
                tag=tag,
                lemma=tok_text.lower(),
                start_char=start_idx,
                end_char=end_idx,
                confidence=round(conf, 2)
            ))

        return tagged_results

    def filter_tokens_by_tag(
        self,
        tokens: List[TaggedToken],
        tags: List[POSTag]
    ) -> List[TaggedToken]:
        """Filtra una lista de tokens preservando únicamente aquellos con las etiquetas deseadas."""
        target_set = set(tags)
        return [t for t in tokens if t.tag in target_set]


# Instancia singleton predeterminada
pos_tagger = POSTagger()
