"""
Módulo de diálogos de SupraPDF Studio (v1.1.0 Onyx).
"""
from ui.about_dialog import AboutDialog
from ui.dialogs.signature_dialog import SignatureDialog, SignaturePadCanvas, remove_white_background
from ui.dialogs.header_footer_dialog import HeaderFooterDialog
from ui.dialogs.ai_help_dialog import AIHelpDialog, should_show_ai_onboarding, set_show_ai_onboarding

__all__ = [
    "AboutDialog",
    "SignatureDialog",
    "SignaturePadCanvas",
    "remove_white_background",
    "HeaderFooterDialog",
    "AIHelpDialog",
    "should_show_ai_onboarding",
    "set_show_ai_onboarding",
]
