"""
Diálogo modal de onboarding y ayuda contextual para el Asistente IA (Sprint 9B - AI04).
Explica visualmente las capacidades del asistente con soporte para "No volver a mostrar".
"""
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QCheckBox, QFrame, QScrollArea, QWidget
)
from PySide6.QtCore import Qt, QSettings
import qtawesome as qta
from utils.theme import get_resolved_theme, TOOL_COLORS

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

    def __init__(self, icon_name: str, title: str, description: str, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(14)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon(icon_name, color=ACCENT).pixmap(24, 24))
        icon_lbl.setFixedSize(30, 30)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("background: transparent; border: none;")

        text_box = QVBoxLayout()
        text_box.setSpacing(3)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("font-size: 10pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;")

        self.desc_lbl = QLabel(description)
        self.desc_lbl.setWordWrap(True)
        self.desc_lbl.setStyleSheet("font-size: 8.5pt; color: #94A3B8; background: transparent; border: none;")

        text_box.addWidget(self.title_lbl)
        text_box.addWidget(self.desc_lbl)

        layout.addWidget(icon_lbl)
        layout.addLayout(text_box, 1)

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
        self.setWindowTitle("¿Qué puedo hacer con el Asistente IA?")
        self.setFixedSize(580, 600)
        self.setModal(True)

        self._setup_ui()
        self._apply_theme()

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

        self.lbl_head_title = QLabel("Capacidades del Asistente IA Onyx")
        self.lbl_head_title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #FFFFFF; background: transparent; border: none;")

        self.lbl_head_subtitle = QLabel("Inteligencia documental 100% offline y privada — Cero fugas a la nube")
        self.lbl_head_subtitle.setStyleSheet(f"font-size: 9pt; font-weight: 600; color: {ACCENT}; background: transparent; border: none;")

        head_text.addWidget(self.lbl_head_title)
        head_text.addWidget(self.lbl_head_subtitle)

        head.addWidget(icon_header)
        head.addLayout(head_text, 1)
        root.addLayout(head)

        # Separador
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        root.addWidget(sep)

        # Área de tarjetas de capacidades con scroll suave
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent; border: none;")

        card_container = QWidget()
        card_layout = QVBoxLayout(card_container)
        card_layout.setContentsMargins(0, 4, 0, 4)
        card_layout.setSpacing(10)

        self.cards = [
            CapabilityCard(
                "fa5s.search",
                "Consultas con Citas Exactas (RAG Local BM25)",
                "Haz preguntas en lenguaje natural sobre tus documentos PDF. El motor analiza el contenido en RAM y responde con citas textuales y números de página verificables."
            ),
            CapabilityCard(
                "fa5s.fingerprint",
                "Inspección y Sanitización Forense de Metadatos",
                "Audita instantáneamente información oculta, software de autoría, fechas de modificación y purga metadatos destructivamente con un solo comando."
            ),
            CapabilityCard(
                "fa5s.language",
                "Traducción Estructurada Multilingüe",
                "Traduce párrafos y documentos completos entre español, inglés, francés, portugués, ruso y chino respetando términos técnicos y nombres propios."
            ),
            CapabilityCard(
                "fa5s.highlighter",
                "Manipulación y Redacción Visual Inteligente",
                "Solicita acciones como 'resalta todos los verbos en verde', 'censura los números de tarjeta' o 'subraya las fechas importantes'."
            ),
            CapabilityCard(
                "fa5s.chart-bar",
                "Extracción de Datos y Resumen Ejecutivo",
                "Genera síntesis clave, extrae tablas, detecta riesgos de copy-paste y recopila conclusiones sin subir un solo byte a servidores externos."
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

        self.chk_dont_show = QCheckBox("No volver a mostrar este mensaje al iniciar")
        self.chk_dont_show.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_dont_show.setStyleSheet("""
            QCheckBox {
                color: #94A3B8;
                font-size: 8.5pt;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
        """)
        # Si ya estaba configurado para no mostrar, reflejar en el checkbox
        self.chk_dont_show.setChecked(not should_show_ai_onboarding())

        self.btn_accept = QPushButton("¡Entendido!")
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

    def _on_accept_clicked(self):
        """Al confirmar, guarda la preferencia en QSettings y cierra el diálogo."""
        dont_show = self.chk_dont_show.isChecked()
        set_show_ai_onboarding(not dont_show)
        self.accept()

    def _apply_theme(self):
        mode = get_resolved_theme()
        bg_dlg = "#121215" if mode == "dark" else "#FFFFFF"
        self.setStyleSheet(f"QDialog {{ background-color: {bg_dlg}; }}")
        if mode == "light":
            self.lbl_head_title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #0F172A; background: transparent; border: none;")
            self.chk_dont_show.setStyleSheet("color: #475569; font-size: 8.5pt;")
        for card in self.cards:
            card.apply_theme(mode)
