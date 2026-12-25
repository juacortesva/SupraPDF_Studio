from __future__ import annotations
"""
Catálogo compartido de metadatos de herramientas para SupraPDF Studio.
Centraliza iconos, colores, claves i18n, alias legados y etiquetas traducidas
para su reutilización en HomePanel, HistoryPanel y menús de continuidad.
"""

from typing import Optional

from core.i18n import tr
from utils.theme import TOOL_COLORS


TOOL_ALIASES: dict[str, str] = {
    "ai_chat": "ai_assistant",
}


# Metadatos canónicos de las 15 herramientas operativas
TOOL_METADATA: dict[str, dict] = {
    "ai_assistant": {
        "icon": "fa5s.robot",
        "title_key": "sidebar.ai_assistant",
        "default_title": "Asistente IA",
        "desc_key": "home.recent_tool_descs.ai_assistant",
        "default_desc": "Comandos inteligentes y consultas offline",
        "color": TOOL_COLORS.get("ai_assistant", "#22C55E"),
        "accent": TOOL_COLORS.get("ai_assistant", "#22C55E"),
        "index": 1,
    },
    "viewer": {
        "icon": "fa5s.book-open",
        "title_key": "sidebar.viewer",
        "default_title": "Visor PDF",
        "desc_key": "home.recent_tool_descs.viewer",
        "default_desc": "Lectura fluida y búsqueda de alta precisión",
        "color": TOOL_COLORS.get("viewer", "#22C55E"),
        "accent": TOOL_COLORS.get("viewer", "#22C55E"),
        "index": 2,
    },
    "merge": {
        "icon": "fa5s.link",
        "title_key": "sidebar.merge",
        "default_title": "Unir PDFs",
        "desc_key": "home.recent_tool_descs.merge",
        "default_desc": "Combina múltiples PDFs en un solo archivo",
        "color": TOOL_COLORS.get("merge", "#22C55E"),
        "accent": TOOL_COLORS.get("merge", "#22C55E"),
        "index": 3,
    },
    "split": {
        "icon": "fa5s.cut",
        "title_key": "sidebar.split",
        "default_title": "Dividir PDF",
        "desc_key": "home.recent_tool_descs.split",
        "default_desc": "Separa páginas o extrae rangos específicos",
        "color": TOOL_COLORS.get("split", "#22C55E"),
        "accent": TOOL_COLORS.get("split", "#22C55E"),
        "index": 4,
    },
    "compress": {
        "icon": "fa5s.compress-arrows-alt",
        "title_key": "sidebar.compress",
        "default_title": "Comprimir PDF",
        "desc_key": "home.recent_tool_descs.compress",
        "default_desc": "Reduce tamaño conservando calidad visual",
        "color": TOOL_COLORS.get("compress", "#22C55E"),
        "accent": TOOL_COLORS.get("compress", "#22C55E"),
        "index": 5,
    },
    "security": {
        "icon": "fa5s.lock",
        "title_key": "sidebar.security",
        "default_title": "Seguridad AES",
        "desc_key": "home.recent_tool_descs.security",
        "default_desc": "Cifra, descifra y protege con contraseñas",
        "color": TOOL_COLORS.get("security", "#22C55E"),
        "accent": TOOL_COLORS.get("security", "#22C55E"),
        "index": 6,
    },
    "repair": {
        "icon": "fa5s.wrench",
        "title_key": "sidebar.repair",
        "default_title": "Reparar PDF",
        "desc_key": "home.recent_tool_descs.repair",
        "default_desc": "Reconstruye tablas xref y sanea flujos",
        "color": TOOL_COLORS.get("repair", "#22C55E"),
        "accent": TOOL_COLORS.get("repair", "#22C55E"),
        "index": 7,
    },
    "organize": {
        "icon": "fa5s.th-large",
        "title_key": "sidebar.organize",
        "default_title": "Organizar Páginas",
        "desc_key": "home.recent_tool_descs.organize",
        "default_desc": "Reordena, rota o elimina páginas visualmente",
        "color": TOOL_COLORS.get("organize", "#22C55E"),
        "accent": TOOL_COLORS.get("organize", "#22C55E"),
        "index": 8,
    },
    "convert": {
        "icon": "fa5s.exchange-alt",
        "title_key": "sidebar.convert",
        "default_title": "Conversiones",
        "desc_key": "home.recent_tool_descs.convert",
        "default_desc": "A Office, imágenes, markdown o viceversa",
        "color": TOOL_COLORS.get("convert", "#22C55E"),
        "accent": TOOL_COLORS.get("convert", "#22C55E"),
        "index": 9,
    },
    "editor": {
        "icon": "fa5s.edit",
        "title_key": "sidebar.editor",
        "default_title": "Editor Visual",
        "desc_key": "home.recent_tool_descs.editor",
        "default_desc": "Anota, dibuja, resalta y firma documentos",
        "color": TOOL_COLORS.get("editor", "#06B6D4"),
        "accent": TOOL_COLORS.get("editor", "#06B6D4"),
        "index": 10,
    },
    "image_extractor": {
        "icon": "fa5s.images",
        "title_key": "sidebar.image_extractor",
        "default_title": "Extraer Imágenes",
        "desc_key": "home.recent_tool_descs.image_extractor",
        "default_desc": "Extrae imágenes incrustadas en calidad original",
        "color": TOOL_COLORS.get("image_extractor", "#22C55E"),
        "accent": TOOL_COLORS.get("image_extractor", "#22C55E"),
        "index": 11,
    },
    "history": {
        "icon": "fa5s.history",
        "title_key": "sidebar.history",
        "default_title": "Historial",
        "desc_key": "home.recent_tool_descs.history",
        "default_desc": "Registro y auditoría local de operaciones",
        "color": TOOL_COLORS.get("history", "#64748B"),
        "accent": TOOL_COLORS.get("history", "#64748B"),
        "index": 12,
    },
    "metadata": {
        "icon": "fa5s.fingerprint",
        "title_key": "sidebar.metadata",
        "default_title": "Metadatos",
        "desc_key": "home.recent_tool_descs.metadata",
        "default_desc": "Inspecciona y sanitiza metadatos forenses",
        "color": TOOL_COLORS.get("metadata", "#22C55E"),
        "accent": TOOL_COLORS.get("metadata", "#22C55E"),
        "index": 13,
    },
    "compare": {
        "icon": "fa5s.columns",
        "title_key": "sidebar.compare",
        "default_title": "Comparar",
        "desc_key": "home.recent_tool_descs.compare",
        "default_desc": "Comparador visual y textual con mapa de diferencias",
        "color": TOOL_COLORS.get("compare", "#8B5CF6"),
        "accent": TOOL_COLORS.get("compare", "#8B5CF6"),
        "index": 14,
    },
    "ocr": {
        "icon": "fa5s.eye",
        "title_key": "sidebar.ocr",
        "default_title": "Reconocimiento OCR",
        "desc_key": "home.recent_tool_descs.ocr",
        "default_desc": "Reconocimiento óptico de caracteres en escaneos",
        "color": TOOL_COLORS.get("ocr", "#22C55E"),
        "accent": TOOL_COLORS.get("ocr", "#22C55E"),
        "index": 15,
    },
}

GENERIC_TOOL_META: dict = {
    "icon": "fa5s.file-pdf",
    "title_key": "panels.history.col_tool",
    "default_title": "Operación",
    "desc_key": "",
    "default_desc": "",
    "color": TOOL_COLORS.get("history", "#64748B"),
    "accent": TOOL_COLORS.get("history", "#64748B"),
    "index": None,
}

TOOL_CATALOG: dict[str, dict] = {
    **TOOL_METADATA,
    "generic": GENERIC_TOOL_META,
}


def resolve_tool_id(tool_id: Optional[str]) -> str:
    """Normaliza un tool_id aplicando alias legados y fallback seguro a 'generic'."""
    if not tool_id:
        return "generic"
    normalized = str(tool_id).strip().lower()
    if not normalized:
        return "generic"
    resolved = TOOL_ALIASES.get(normalized, normalized)
    if resolved in TOOL_CATALOG:
        return resolved
    return "generic"


def get_tool_meta(tool_id: Optional[str]) -> dict:
    """Devuelve metadatos (icon, color, title_key, etc.) con fallback seguro para 'generic' o desconocidos."""
    resolved = resolve_tool_id(tool_id)
    return dict(TOOL_CATALOG.get(resolved, GENERIC_TOOL_META))


def get_tool_label(tool_id: Optional[str]) -> str:
    """Devuelve el nombre traducido de la herramienta vía core.i18n.tr con fallback legible."""
    meta = get_tool_meta(tool_id)
    title_key = meta.get("title_key", "")
    default_title = meta.get("default_title", "Operación")
    if title_key:
        return tr(title_key, default_title)
    return default_title
