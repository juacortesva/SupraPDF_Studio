"""
Diálogo modal de onboarding y ayuda contextual para el Asistente IA (Sprint 9B - AI04).
Explica visualmente las capacidades del asistente con soporte para "No volver a mostrar".
Totalmente internacionalizado con claves 'ai_capabilities.*'.
"""
import sys
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QCheckBox, QFrame, QScrollArea, QWidget
)
from PySide6.QtCore import Qt, QSettings
import qtawesome as qta
from utils.theme import get_resolved_theme, TOOL_COLORS
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("ai_assistant", "#22C55E")
SETTINGS_KEY_ONBOARDING = "ai/show_onboarding"


def should_show_ai_onboarding() -> bool:
    """Verifica si debe mostrarse el onboarding al abrir el asistente IA."""
    settings = QSettings("SupraPDF", "SupraPDF_Studio")
    val = settings.value(SETTINGS_KEY_ONBOARDING, True)
    if isinstance(val, str):
        return val.lower() in ("true", "1", "yes")
    return bool(val)


def set_show_ai_onboarding(show: bool) -> None:
    """Guarda la preferencia del usuario sobre mostrar el onboarding."""
    settings = QSettings("SupraPDF", "SupraPDF_Studio")
    settings.setValue(SETTINGS_KEY_ONBOARDING, bool(show))


class CapabilityCard(QFrame):
    """Tarjeta visual compacta que describe una capacidad del Asistente IA."""

    def __init__(self, icon_name: str, title: str, description: str, key_title: str = "", key_desc: str = "", parent=None):
        super().__init__(parent)
        self.key_title = key_title
        self.key_desc = key_desc
        self.default_title = title
        self.default_desc = description

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(14)

        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(qta.icon(icon_name, color=ACCENT).pixmap(24, 24))
        self.icon_lbl.setFixedSize(30, 30)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")

        text_box = QVBoxLayout()
        text_box.setSpacing(3)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 10pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;")

        self.desc_lbl = QLabel(description)
        self.desc_lbl.setWordWrap(True)
        self.desc_lbl.setStyleSheet("font-size: 8.5pt; color: #94A3B8; background: transparent; border: none;")

        text_box.addWidget(self.title_lbl)
        text_box.addWidget(self.desc_lbl)

        layout.addWidget(self.icon_lbl)
        layout.addLayout(text_box, 1)

    def set_content(self, title: str, description: str):
        self.title_lbl.setText(title)
        self.desc_lbl.setText(description)

    def apply_theme(self, mode: str):
        if mode == "light":
            self.setStyleSheet("""
                CapabilityCard {
                    background-color: #F8FAFC;
                    border: 1px solid #E2E8F0;
                    border-radius: 8px;
                }
            """)
            self.title_lbl.setStyleSheet("font-size: 10pt; font-weight: 700; color: #0F172A; background: transparent; border: none;")
            self.desc_lbl.setStyleSheet("font-size: 8.5pt; color: #475569; background: transparent; border: none;")
        else:
            self.setStyleSheet("""
                CapabilityCard {
                    background-color: #1E1E22;
                    border: 1px solid #27272A;
                    border-radius: 8px;
                }
            """)
            self.title_lbl.setStyleSheet("font-size: 10pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;")
            self.desc_lbl.setStyleSheet("font-size: 8.5pt; color: #94A3B8; background: transparent; border: none;")


class AIHelpDialog(QDialog):
    """Diálogo modal moderno de ayuda contextual y bienvenida para el Asistente IA."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("ai_capabilities.dialog_title", "¿Qué puedo hacer con el Asistente IA?"))
        self.setFixedSize(580, 600)
        self.setModal(True)

        self._setup_ui()
        self._apply_theme()
        i18n.language_changed.connect(self.retranslate_ui)

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        # Encabezado
        head = QHBoxLayout()
        head.setSpacing(12)

        icon_header = QLabel()
        icon_header.setPixmap(qta.icon("fa5s.robot", color=ACCENT).pixmap(28, 28))
        icon_header.setStyleSheet("background: transparent; border: none;")

        head_text = QVBoxLayout()
        head_text.setSpacing(2)

        self.lbl_head_title = QLabel(tr("ai_capabilities.head_title", "Capacidades del Asistente IA Onyx"))
        self.lbl_head_title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;")

        self.lbl_head_subtitle = QLabel(
            tr("ai_capabilities.head_subtitle", "Inteligencia documental 100% offline y privada — Cero fugas a la nube")
        )
        self.lbl_head_subtitle.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {ACCENT}; background: transparent; border: none;")

        head_text.addWidget(self.lbl_head_title)
        head_text.addWidget(self.lbl_head_subtitle)

        head.addWidget(icon_header)
        head.addLayout(head_text, 1)
        root.addLayout(head)

        # Separador
        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        root.addWidget(self.sep)

        # Área de tarjetas de capacidades con scroll suave
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent; border: none;")
        if scroll.viewport() is not None:
            scroll.viewport().setStyleSheet("background: transparent; border: none;")

        card_container = QWidget()
        card_container.setStyleSheet("background: transparent; border: none;")
        card_layout = QVBoxLayout(card_container)
        card_layout.setContentsMargins(0, 4, 0, 4)
        card_layout.setSpacing(10)

        self.cards = [
            CapabilityCard(
                "fa5s.search",
                tr("ai_capabilities.card_rag_title", "Consultas con Citas Exactas (RAG Local BM25)"),
                tr(
                    "ai_capabilities.card_rag_desc",
                    "Haz preguntas en lenguaje natural sobre tus documentos PDF. El motor analiza el contenido en RAM y responde con citas textuales y números de página verificables."
                ),
                key_title="ai_capabilities.card_rag_title",
                key_desc="ai_capabilities.card_rag_desc"
            ),
            CapabilityCard(
                "fa5s.fingerprint",
                tr("ai_capabilities.card_metadata_title", "Inspección y Sanitización Forense de Metadatos"),
                tr(
                    "ai_capabilities.card_metadata_desc",
                    "Audita instantáneamente información oculta, software de autoría, fechas de modificación y purga metadatos destructivamente con un solo comando."
                ),
                key_title="ai_capabilities.card_metadata_title",
                key_desc="ai_capabilities.card_metadata_desc"
            ),
            CapabilityCard(
                "fa5s.images",
                tr("ai_capabilities.card_extractor_title", "Extracción Nativa de Recursos"),
                tr(
                    "ai_capabilities.card_extractor_desc",
                    "Recupera todas las fotos, figuras y gráficos incrustados en su calidad original sin rasterizar el documento."
                ),
                key_title="ai_capabilities.card_extractor_title",
                key_desc="ai_capabilities.card_extractor_desc"
            ),
            CapabilityCard(
                "fa5s.highlighter",
                tr("ai_capabilities.card_visual_title", "Manipulación y Redacción Visual Inteligente"),
                tr(
                    "ai_capabilities.card_visual_desc",
                    "Solicita acciones como 'resalta todos los verbos en verde', 'censura los números de tarjeta' o 'subraya las fechas importantes'."
                ),
                key_title="ai_capabilities.card_visual_title",
                key_desc="ai_capabilities.card_visual_desc"
            ),
            CapabilityCard(
                "fa5s.chart-bar",
                tr("ai_capabilities.card_summary_title", "Extracción de Datos y Resumen Ejecutivo"),
                tr(
                    "ai_capabilities.card_summary_desc",
                    "Genera síntesis clave, extrae tablas, detecta riesgos de copy-paste y recopila conclusiones sin subir un solo byte a servidores externos."
                ),
                key_title="ai_capabilities.card_summary_title",
                key_desc="ai_capabilities.card_summary_desc"
            ),
        ]

        for card in self.cards:
            card_layout.addWidget(card)

        scroll.setWidget(card_container)
        root.addWidget(scroll, 1)

        # Pie con Checkbox y Botón Entendido
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 8, 0, 0)
        foot.setSpacing(12)

        self.chk_dont_show = QCheckBox(tr("ai_capabilities.chk_dont_show", "No volver a mostrar este mensaje al iniciar"))
        self.chk_dont_show.setCursor(Qt.CursorShape.PointingHandCursor)
        # Si ya estaba configurado para no mostrar, reflejar en el checkbox
        self.chk_dont_show.setChecked(not should_show_ai_onboarding())

        self.btn_accept = QPushButton(tr("ai_capabilities.btn_accept", "¡Entendido!"))
        self.btn_close = self.btn_accept  # Alias
        self.btn_accept.setFixedSize(110, 34)
        self.btn_accept.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_accept.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: none;
                border-radius: 6px;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 9.5pt;
            }}
            QPushButton:hover {{
                background-color: #16A34A;
            }}
        """)
        self.btn_accept.clicked.connect(self._on_accept_clicked)

        foot.addWidget(self.chk_dont_show)
        foot.addStretch()
        foot.addWidget(self.btn_accept)
        root.addLayout(foot)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del diálogo al cambiar de idioma."""
        self.setWindowTitle(tr("ai_capabilities.dialog_title", "¿Qué puedo hacer con el Asistente IA?"))
        self.lbl_head_title.setText(tr("ai_capabilities.head_title", "Capacidades del Asistente IA Onyx"))
        self.lbl_head_subtitle.setText(
            tr("ai_capabilities.head_subtitle", "Inteligencia documental 100% offline y privada — Cero fugas a la nube")
        )
        for card in self.cards:
            if card.key_title and card.key_desc:
                card.set_content(
                    tr(card.key_title, card.default_title),
                    tr(card.key_desc, card.default_desc)
                )
        self.chk_dont_show.setText(tr("ai_capabilities.chk_dont_show", "No volver a mostrar este mensaje al iniciar"))
        self.btn_accept.setText(tr("ai_capabilities.btn_accept", "¡Entendido!"))

    def _on_accept_clicked(self):
        """Al confirmar, guarda la preferencia en QSettings y cierra el diálogo."""
        dont_show = self.chk_dont_show.isChecked()
        set_show_ai_onboarding(not dont_show)
        self.accept()

    def _apply_theme(self):
        mode = get_resolved_theme()
        is_light = mode == "light"
        bg_dlg = "#FFFFFF" if is_light else "#121215"
        title_col = "#0F172A" if is_light else "#FFFFFF"
        sep_col = "#E2E8F0" if is_light else "#27272A"
        chk_txt = "#475569" if is_light else "#94A3B8"
        chk_bdr = "#CBD5E1" if is_light else "#3F3F46"
        chk_bg = "#FFFFFF" if is_light else "#18181B"

        self.setStyleSheet(f"QDialog {{ background-color: {bg_dlg}; }}")
        self.lbl_head_title.setStyleSheet(
            f"font-size: 14pt; font-weight: 700; color: {title_col}; background: transparent; border: none;"
        )
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        self.chk_dont_show.setStyleSheet(f"""
            QCheckBox {{
                background-color: transparent;
                border: none;
                color: {chk_txt};
                font-size: 8.5pt;
                spacing: 8px;
                padding: 2px 6px 2px 2px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border: 1px solid {chk_bdr};
                border-radius: 4px;
                background-color: {chk_bg};
            }}
            QCheckBox::indicator:hover {{
                border-color: {ACCENT};
            }}
            QCheckBox::indicator:checked {{
                background-color: {ACCENT};
                border-color: {ACCENT};
            }}
        """)
        for card in self.cards:
            card.apply_theme(mode)


# Alias oficial para compatibilidad
AICapabilitiesDialog = AIHelpDialog
