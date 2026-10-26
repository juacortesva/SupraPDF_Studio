"""
Agente NLU Dinámico y Procesador de Anotaciones Semánticas para SupraPDF Studio (v1.0.2 Verdant).
100% Offline, basado en Regex avanzado y motor de renderizado vectorial PyMuPDF.

Permite interpretar y ejecutar solicitudes de anotación abiertas:
  - Acciones: resaltar, subrayar, encerrar (círculo/óvalo), enmarcar (caja/rectángulo), tachar, redactar/censurar.
  - Criterios: fechas, montos/cifras monetarias, correos/emails, sustantivos/entidades, palabras clave / texto exacto.
  - Colores: soporte en español (rojo, verde, azul, amarillo, morado, naranja, negro, turquesa, blanco) y códigos HEX (#RRGGBB).
"""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Any
import pymupdf as fitz
from core.settings_manager import settings_manager


# ──────────────────────────────────────────────────────────────────────────────
# MAPA DE COLORES NATIVOS Y NORMALIZACIÓN RGB
# ──────────────────────────────────────────────────────────────────────────────

SPANISH_COLORS = {
    "verde":    (0.133, 0.773, 0.369),  # #22C55E Verdant Green
    "azul":     (0.231, 0.510, 0.965),  # #3B82F6 Blue
    "rojo":     (0.937, 0.267, 0.267),  # #EF4444 Red
    "amarillo": (0.918, 0.702, 0.031),  # #EAB308 Amber / Yellow
    "morado":   (0.545, 0.361, 0.965),  # #8B5CF6 Violet
    "violeta":  (0.545, 0.361, 0.965),  # #8B5CF6 Violet
    "púrpura":  (0.545, 0.361, 0.965),
    "purpura":  (0.545, 0.361, 0.965),
    "naranja":  (0.976, 0.451, 0.086),  # #F97316 Orange
    "negro":    (0.0, 0.0, 0.0),        # #000000 Black
    "turquesa": (0.024, 0.714, 0.831),  # #06B6D4 Cyan
    "cyan":     (0.024, 0.714, 0.831),
    "blanco":   (1.0, 1.0, 1.0),
    "gris":     (0.55, 0.55, 0.58),
}

DEFAULT_ACTION_COLORS = {
    "highlight": ("verde", SPANISH_COLORS["verde"]),
    "underline": ("azul", SPANISH_COLORS["azul"]),
    "circle":    ("amarillo", SPANISH_COLORS["amarillo"]),
    "box":       ("azul", SPANISH_COLORS["azul"]),
    "strikeout": ("rojo", SPANISH_COLORS["rojo"]),
    "redact":    ("negro", SPANISH_COLORS["negro"]),
}


def extract_color(text: str, default_action: str = "highlight") -> tuple[str, tuple[float, float, float]]:
    """Extrae el color especificado por nombre en español o código hexadecimal (#RRGGBB)."""
    # 1. Código hexadecimal
    m_hex = re.search(r"#([0-9a-fA-F]{6})\b", text)
    if m_hex:
        hex_str = m_hex.group(1)
        r = int(hex_str[0:2], 16) / 255.0
        g = int(hex_str[2:4], 16) / 255.0
        b = int(hex_str[4:6], 16) / 255.0
        return f"#{hex_str}", (r, g, b)

    # 2. Nombre en español
    lower = text.lower()
    for name, rgb in SPANISH_COLORS.items():
        if re.search(rf"\b{name}\b", lower):
            return name, rgb

    # Default por acción
    def_name, def_rgb = DEFAULT_ACTION_COLORS.get(default_action, ("verde", SPANISH_COLORS["verde"]))
    return def_name, def_rgb


# ──────────────────────────────────────────────────────────────────────────────
# PATRONES REGEX PARA CRITERIOS DE EXTRACCIÓN SEMÁNTICA
# ──────────────────────────────────────────────────────────────────────────────

PATTERNS_CRITERIA = {
    "numbers": re.compile(r"\b\d+(?:[.,]\d+)?\b"),
    "emails": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "dates": re.compile(
        r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)(?:\s+de\s+\d{2,4})?)\b",
        re.IGNORECASE
    ),
    "amounts": re.compile(
        r"(?:[\$€£]|USD|EUR|COP|MXN|pesos|d[oó]lares)?\s*[\d]{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})\b\s*(?:USD|EUR|COP|MXN|pesos|d[oó]lares|\$|€)?|(?:\$|USD|EUR)\s*[\d,.]+",
        re.IGNORECASE
    ),
    "nouns": re.compile(
        r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}\b"
    ),
}


# ──────────────────────────────────────────────────────────────────────────────
# MODELO DE TAREA DE ANOTACIÓN NLU
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class AnnotationTask:
    """Representa una operación semántica de marcado en el PDF."""
    action: str            # 'highlight', 'underline', 'circle', 'box', 'strikeout', 'redact'
    criterion: str         # 'dates', 'amounts', 'emails', 'nouns', 'exact_text'
    color_name: str        # 'verde', 'azul', etc.
    color_rgb: tuple[float, float, float]
    exact_term: Optional[str] = None
    action_spanish: str = ""
    criterion_spanish: str = ""

    def __post_init__(self):
        action_names = {
            "highlight": "resaltar",
            "underline": "subrayar",
            "circle":    "encerrar",
            "box":       "enmarcar",
            "strikeout": "tachar",
            "redact":    "censurar",
        }
        criterion_names = {
            "numbers":    "los números",
            "dates":      "fechas",
            "amounts":    "montos",
            "emails":     "correos",
            "nouns":      "sustantivos",
            "exact_text": f"'{self.exact_term}'" if self.exact_term else "palabra clave",
        }
        if not self.action_spanish:
            self.action_spanish = action_names.get(self.action, self.action)
        if not self.criterion_spanish:
            self.criterion_spanish = criterion_names.get(self.criterion, self.criterion)


# ──────────────────────────────────────────────────────────────────────────────
# PARSER DE INSTRUCCIONES DINÁMICAS
# ──────────────────────────────────────────────────────────────────────────────

class DynamicNLUParser:
    """Parser flexible para interpretar comandos de anotación compuestos o individuales."""

    ACTION_PATTERNS = [
        ("highlight", re.compile(r"\b(?:resaltar?|resalta|destacar?|destaca|sombrear?|sombrea)\b", re.IGNORECASE)),
        ("underline", re.compile(r"\b(?:subrayar?|subraya|l[ií]nea\s*debajo)\b", re.IGNORECASE)),
        ("circle",    re.compile(r"\b(?:encerrar?|encierra|c[ií]rculo|circulo|[oó]valo|ovalo|rodear?|rodea)\b", re.IGNORECASE)),
        ("box",       re.compile(r"\b(?:enmarcar?|enmarca|caja|cuadro|recuadro|rect[aá]ngulo|rectangulo)\b", re.IGNORECASE)),
        ("strikeout", re.compile(r"\b(?:tachar?|tacha|rayar?|raya)\b", re.IGNORECASE)),
        ("redact",    re.compile(r"\b(?:redactar?|redacta|censurar?|censura|ocultar?|oculta|bloquear?|bloquea)\b", re.IGNORECASE)),
    ]

    CRITERION_PATTERNS = [
        ("numbers",    re.compile(r"\b(?:n[uú]meros?|d[ií]gitos?|cantidades?)\b", re.IGNORECASE)),
        ("emails",     re.compile(r"\b(?:correos?|emails?|e-mails?|direcciones?\s*de\s*correo)\b", re.IGNORECASE)),
        ("dates",      re.compile(r"\b(?:fechas?|d[ií]as?|a[ñn]os?)\b", re.IGNORECASE)),
        ("amounts",    re.compile(r"\b(?:montos?|precios?|cifras?|valores?|dinero|monedas?|pagos?)\b", re.IGNORECASE)),
        ("nouns",      re.compile(r"\b(?:sustantivos?|nombres?\s*propios?|entidades?)\b", re.IGNORECASE)),
    ]

    @classmethod
    def is_annotation_query(cls, text: str) -> bool:
        """Determina si la consulta contiene al menos una acción de anotación."""
        lower = text.lower()
        return any(pat.search(lower) for _, pat in cls.ACTION_PATTERNS)

    @classmethod
    def parse_clause(cls, clause: str, inherited_action: Optional[str] = None) -> Optional[AnnotationTask]:
        """Analiza una cláusula individual."""
        lower = clause.lower()

        # 1. Determinar acción
        action = inherited_action
        for act_name, pat in cls.ACTION_PATTERNS:
            if pat.search(lower):
                action = act_name
                break

        if not action:
            return None

        # 2. Determinar criterio
        criterion = None
        exact_term = None

        # Verificar si hay texto entre comillas o 'palabra X'
        quoted = re.search(r"['\"]([^'\"]+)['\"]", clause)
        word_match = re.search(r"\b(?:palabra|t[eé]rmino|frase|texto)\s+['\"]?([a-zA-Z0-9_\sáéíóúÁÉÍÓÚñÑ]+)['\"]?", clause, re.IGNORECASE)

        if quoted:
            criterion = "exact_text"
            exact_term = quoted.group(1).strip()
        elif word_match:
            cand = word_match.group(1).strip()
            # Limpiar posibles palabras conectoras posteriores
            cand = re.sub(r"\b(?:en|con|de|color|rojo|verde|azul|amarillo|morado|negro)\b.*$", "", cand, flags=re.IGNORECASE).strip()
            if cand and len(cand) >= 2:
                criterion = "exact_text"
                exact_term = cand

        if not criterion:
            for crit_name, pat in cls.CRITERION_PATTERNS:
                if pat.search(lower):
                    criterion = crit_name
                    break

        if not criterion:
            # Fallback a sustantivos si no especifica
            if "palabra" in lower:
                criterion = "nouns"
            else:
                criterion = "amounts" if action in ("circle", "box", "highlight") else "dates"

        # 3. Determinar color
        color_name, color_rgb = extract_color(clause, default_action=action)

        return AnnotationTask(
            action=action,
            criterion=criterion,
            color_name=color_name,
            color_rgb=color_rgb,
            exact_term=exact_term
        )

    @classmethod
    def parse(cls, text: str) -> list[AnnotationTask]:
        """
        Interpreta solicitudes compuestas (ej. 'resalta los montos en verde y enmarca las fechas en azul').
        """
        raw = text.strip()
        # Dividir por conectores copulativos comunes
        clauses = re.split(r"\s+(?:y|e|además|ademas|,|;)\s+", raw, flags=re.IGNORECASE)

        tasks: list[AnnotationTask] = []
        last_action = None

        for clause in clauses:
            task = cls.parse_clause(clause, inherited_action=last_action)
            if task:
                tasks.append(task)
                last_action = task.action

        # Si el split no generó tareas válidas, analizar la cadena entera
        if not tasks:
            task = cls.parse_clause(raw)
            if task:
                tasks.append(task)

        return tasks


# ──────────────────────────────────────────────────────────────────────────────
# MOTOR DE EJECUCIÓN GRÁFICA VECTORIAL CON PYMUPDF
# ──────────────────────────────────────────────────────────────────────────────

def apply_nlu_annotations(
    input_path: str,
    tasks: list[AnnotationTask],
    output_path: Optional[str] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> tuple[str, str, dict]:
    """
    Ejecuta las tareas de anotación en todas las páginas del PDF.
    
    Retorna:
      (output_path, natural_summary_message, stats_dict)
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"El archivo origen '{input_path}' no existe.")

    if not tasks:
        raise ValueError("No se especificaron tareas de anotación válidas.")

    if status_callback:
        status_callback("Abriendo documento para procesamiento vectorial...")

    doc = fitz.open(input_path)
    total_pages = doc.page_count
    if total_pages == 0:
        doc.close()
        raise ValueError("El documento PDF no contiene páginas.")

    stats: dict[str, int] = {}
    for i, t in enumerate(tasks):
        stats[f"task_{i}"] = 0

    has_redactions = False

    for page_idx in range(total_pages):
        page = doc[page_idx]
        page_text = page.get_text("text")

        if progress_callback:
            pct = int((page_idx + 1) / total_pages * 85)
            progress_callback(pct)

        for task_idx, task in enumerate(tasks):
            # Recolectar rectángulos de coincidencias
            matched_rects: list[fitz.Rect] = []

            if task.criterion == "exact_text" and task.exact_term:
                found = page.search_for(task.exact_term)
                if found:
                    matched_rects.extend(found)

            elif task.criterion in PATTERNS_CRITERIA:
                pat = PATTERNS_CRITERIA[task.criterion]
                for match in pat.finditer(page_text):
                    match_str = match.group(0).strip()
                    if match_str and len(match_str) >= 1:
                        # Buscar coordenadas exactas en la página
                        rects = page.search_for(match_str)
                        for r in rects:
                            # Evitar duplicados exactos
                            if not any(abs(r.x0 - mr.x0) < 1.0 and abs(r.y0 - mr.y0) < 1.0 for mr in matched_rects):
                                matched_rects.append(r)

            # Aplicar anotaciones según la acción
            for rect in matched_rects:
                if rect.is_empty or rect.is_infinite:
                    continue

                stats[f"task_{task_idx}"] += 1

                if task.action == "highlight":
                    annot = page.add_highlight_annot(rect)
                    annot.set_colors(stroke=task.color_rgb)
                    annot.update()

                elif task.action == "underline":
                    annot = page.add_underline_annot(rect)
                    annot.set_colors(stroke=task.color_rgb)
                    annot.update()

                elif task.action == "strikeout":
                    annot = page.add_strikeout_annot(rect)
                    annot.set_colors(stroke=task.color_rgb)
                    annot.update()

                elif task.action == "circle":
                    # Rectángulo con padding suave
                    expanded = fitz.Rect(rect.x0 - 3, rect.y0 - 2, rect.x1 + 3, rect.y1 + 2)
                    annot = page.add_circle_annot(expanded)
                    annot.set_colors(stroke=task.color_rgb)
                    annot.set_border(width=1.5)
                    annot.update()

                elif task.action == "box":
                    expanded = fitz.Rect(rect.x0 - 2, rect.y0 - 2, rect.x1 + 2, rect.y1 + 2)
                    annot = page.add_rect_annot(expanded)
                    annot.set_colors(stroke=task.color_rgb)
                    annot.set_border(width=1.5)
                    annot.update()

                elif task.action == "redact":
                    page.add_redact_annot(rect, fill=task.color_rgb)
                    has_redactions = True

        if has_redactions:
            page.apply_redactions()

    if status_callback:
        status_callback("Guardando PDF con marcas vectoriales...")

    # Determinar ruta de salida (respetando SettingsManager.output_directory o category_pdf_dir si no se especifica)
    if not output_path:
        in_p = Path(input_path)
        out_dir = settings_manager.get_output_dir_for_category("pdf") or str(in_p.parent)
        output_path = os.path.join(out_dir, f"{in_p.stem}_anotado.pdf")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
    save_target = output_path + ".tmp.pdf" if same_file else output_path
    doc.save(save_target, garbage=4, deflate=True)
    doc.close()
    if same_file:
        os.replace(save_target, output_path)

    settings_manager.scrub_metadata_if_enabled(output_path)

    if progress_callback:
        progress_callback(100)

    # Construir resumen natural en español con concordancia gramatical
    summary_parts = []
    past_participles = {
        "highlight": "resaltado",
        "underline": "subrayado",
        "circle":    "encerrado",
        "box":       "enmarcado",
        "strikeout": "tachado",
        "redact":    "censurado",
    }
    singular_criterion = {
        "numbers": "número",
        "dates": "fecha",
        "amounts": "monto",
        "emails": "correo",
        "nouns": "sustantivo",
    }
    plural_criterion = {
        "numbers": "números",
        "dates": "fechas",
        "amounts": "montos",
        "emails": "correos",
        "nouns": "sustantivos",
    }

    total_matches = 0
    for i, t in enumerate(tasks):
        count = stats.get(f"task_{i}", 0)
        total_matches += count
        action_word = past_participles.get(t.action, t.action)

        if t.criterion == "exact_text":
            crit_label = f"coincidencia de '{t.exact_term}'" if count == 1 else f"coincidencias de '{t.exact_term}'"
            summary_parts.append(f"{action_word} {count} {crit_label} en {t.color_name}")
        else:
            crit_label = singular_criterion.get(t.criterion, t.criterion) if count == 1 else plural_criterion.get(t.criterion, t.criterion)
            summary_parts.append(f"{action_word} {count} {crit_label} en {t.color_name}")

    if total_matches == 0:
        msg = f"He examinado el documento pero no encontré coincidencias para los criterios especificados."
    elif len(summary_parts) == 1:
        msg = f"He {summary_parts[0]} en tu documento."
    elif len(summary_parts) == 2:
        msg = f"He {summary_parts[0]} y {summary_parts[1]} en tu documento."
    else:
        msg = f"He {', '.join(summary_parts[:-1])} y {summary_parts[-1]} en tu documento."

    return output_path, msg, stats


# ──────────────────────────────────────────────────────────────────────────────
# CONSOLIDACIÓN MULTIFORMATO DE ARCHIVOS MIXTOS A PDF UNIFICADO (v0.5.0)
# ──────────────────────────────────────────────────────────────────────────────

SUPPORTED_MULTIFORMAT_EXTS = {
    ".pdf", ".md", ".markdown",
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif", ".gif",
    ".docx", ".doc", ".odt", ".rtf",
    ".xlsx", ".xls", ".ods", ".csv",
    ".pptx", ".ppt", ".odp",
}


def consolidate_multiformat_to_pdf(
    input_files: list[str] | str,
    output_path: Optional[str] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None,
) -> str:
    """
    Recibe una lista de archivos de formatos mixtos (.md, .png, .jpg, .pptx, .pdf, .docx, .xlsx)
    y los consolida automáticamente en un único documento PDF unificado respetando
    márgenes, tamaño de hoja y directorio de salida de SettingsManager.
    """
    from core.converter import convert_any_to_pdf

    if isinstance(input_files, str):
        file_list = [input_files]
    else:
        file_list = [f for f in input_files if f and os.path.exists(f)]

    if not file_list:
        raise ValueError("No se proporcionaron archivos válidos para consolidar.")

    if not output_path:
        out_dir = settings_manager.output_directory or os.path.dirname(os.path.abspath(file_list[0]))
        output_path = os.path.join(out_dir, "Documento_Unido.pdf")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    return convert_any_to_pdf(
        input_files=file_list,
        output_path=output_path,
        progress_callback=progress_callback,
        status_callback=status_callback,
        margin_mode=settings_manager.image_to_pdf_margin,
        page_size_mode=settings_manager.default_page_size,
    )

