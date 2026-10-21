"""
SupraPDF Studio - Core Modules (v1.0.1 "Verdant").
"""
from core.i18n import tr, i18n
from core.settings_manager import settings_manager
from core.config import APP_NAME, APP_VERSION, VERSION, RELEASE_CODENAME, get_windows_display_name
from core.pdf_repair import repair_pdf
from core.page_numberer import add_page_numbers
from core.watermark_engine import apply_text_watermark

__all__ = [
    "tr", "i18n", "settings_manager", "APP_NAME", "APP_VERSION", "VERSION",
    "RELEASE_CODENAME", "get_windows_display_name", "repair_pdf",
    "add_page_numbers", "apply_text_watermark"
]
