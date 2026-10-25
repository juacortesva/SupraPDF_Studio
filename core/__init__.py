"""
SupraPDF Studio - Core Modules (v1.1.0).
"""
from core.i18n import tr, i18n
from core.settings_manager import settings_manager
from core.config import APP_NAME, APP_VERSION, VERSION, RELEASE_CODENAME, get_windows_display_name
from core.pdf_repair import repair_pdf
from core.page_numberer import add_page_numbers
from core.watermark_engine import apply_text_watermark
from core.geometry import PageGeometryConfig, PageSize, PageOrientation, Margins
from core.tools import ToolRegistry, ToolResult, register_tool, ExecutionPlan
from core.history import ChatRepository
from core.converters import images_to_pdf, pdf_to_images
from core.ocr import ocr_engine, OCREngine
from core.nlp import POSTag, TaggedToken, POSTagger, pos_tagger
from core.pdf import highlight_words, redact_words, manipulate_by_pos
from core.translation import segment_text, DocumentTranslator, doc_translator
from core.comparison import compare_pdfs
from core.metadata import inspect_metadata, update_metadata, sanitize_metadata

__all__ = [
    "tr", "i18n", "settings_manager", "APP_NAME", "APP_VERSION", "VERSION",
    "RELEASE_CODENAME", "get_windows_display_name", "repair_pdf",
    "add_page_numbers", "apply_text_watermark",
    "PageGeometryConfig", "PageSize", "PageOrientation", "Margins",
    "ToolRegistry", "ToolResult", "register_tool", "ExecutionPlan",
    "ChatRepository", "images_to_pdf", "pdf_to_images", "ocr_engine", "OCREngine",
    "POSTag", "TaggedToken", "POSTagger", "pos_tagger",
    "highlight_words", "redact_words", "manipulate_by_pos",
    "segment_text", "DocumentTranslator", "doc_translator",
    "compare_pdfs", "inspect_metadata", "update_metadata", "sanitize_metadata"
]
