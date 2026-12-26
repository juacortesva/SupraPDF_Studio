"""
Sidebar de navegación lateral estilo Windows 11 Fluent UI / Antigravity (v1.1.0 Onyx).
Iconos vectoriales profesionales usando qtawesome con acento Verde Verdant / Onyx (#22C55E).
Soporte completo multi-idioma (i18n) en tiempo real.
Brand Footer informativo con tarjeta Onyx e indicador 100% Offline (UX06).
"""
from typing import Any, List, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QSizePolicy, QScrollArea
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta
from utils.theme import COLORS, TOOL_COLORS, get_icon, get_resolved_theme, theme_manager
from core.config import APP_NAME, APP_VERSION, RELEASE_CODENAME
from core.i18n import tr, i18n


class SidebarButton(QPushButton):
    """Botón de navegación lateral con icono vectorial qtawesome, etiqueta y acento corporativo."""

    def __init__(self, icon_name: str, text: str, accent_color: str = "#22C55E", parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.label_text = text
        self.accent_color = accent_color
        self._active = False

        self.setCheckable(False)
        self.setFixedHeight(34)
        self.setFixedWidth(200)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._setup_ui()
        self._apply_style(False)

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 10, 0)
        layout.setSpacing(10)

        # Indicador activo (barra lateral izquierda)
        self.active_indicator = QFrame()
        self.active_indicator.setFixedSize(3, 20)
        self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")

        # Icono vectorial en QLabel
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(20, 20)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("background: transparent; border: none;")

        # Texto
        self.text_label = QLabel(self.label_text)
        self.text_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; font-size: 9.5pt;"
        )

        layout.addWidget(self.active_indicator)
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)

        # Badge opcional (ej. BETA)
        self.badge_label = QLabel()
        self.badge_label.setStyleSheet(
            "background: rgba(245, 158, 11, 0.2); color: #F59E0B; "
            "font-family: 'Segoe UI', system-ui, sans-serif; font-size: 7pt; font-weight: 700; "
            "border-radius: 4px; padding: 1px 4px; border: 1px solid rgba(245, 158, 11, 0.4);"
        )
        self.badge_label.setVisible(False)
        layout.addWidget(self.badge_label)

        layout.addStretch()

    def set_text(self, text: str):
        """Actualiza el texto del botón dinámicamente."""
        self.label_text = text
        self.text_label.setText(text)

    def set_badge(self, text: Optional[str]):
        if text:
            self.badge_label.setText(text)
            self.badge_label.setVisible(True)
        else:
            self.badge_label.setVisible(False)

    def _apply_style(self, active: bool):
        mode = get_resolved_theme()
        if active:
            self.active_indicator.setStyleSheet(
                f"background: {self.accent_color}; border-radius: 2px;"
            )
            bg_col = "#E8F5E9" if mode == "light" else "#143D2A"
            txt_col = "#15803D" if mode == "light" else "#FFFFFF"
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_col};
                    border: 1px solid {self.accent_color};
                    border-radius: 8px;
                    text-align: left;
                    padding: 7px 12px;
                }}
            """)
            self.text_label.setStyleSheet(
                f"background: transparent; border: none; "
                f"font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; "
                f"font-size: 9.5pt; color: {txt_col}; font-weight: 600;"
            )
            pix = get_icon(self.icon_name, color=self.accent_color).pixmap(18, 18)
            self.icon_label.setPixmap(pix)
        else:
            self.active_indicator.setStyleSheet("background: transparent; border-radius: 2px;")
            bg_hov = "#F1F5F9" if mode == "light" else "#27272A"
            bdr_hov = "#CBD5E1" if mode == "light" else "#3F3F46"
            txt_inact = "#475569" if mode == "light" else "#94A3B8"
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 8px;
                    text-align: left;
                    padding: 7px 12px;
                }}
                QPushButton:hover {{
                    background-color: {bg_hov};
                    border: 1px solid {bdr_hov};
                }}
            """)
            self.text_label.setStyleSheet(
                f"background: transparent; border: none; "
                f"font-family: 'Segoe UI', 'Inter', system-ui, sans-serif; "
                f"font-size: 9.5pt; color: {txt_inact};"
            )
            pix = get_icon(self.icon_name, color=txt_inact).pixmap(18, 18)
            self.icon_label.setPixmap(pix)

    def set_active(self, active: bool):
        self._active = active
        self._apply_style(active)

    def is_active(self) -> bool:
        return self._active


class Sidebar(QWidget):
    """Panel lateral de navegación con iconos vectoriales Fluent, herramientas documentales y Brand Footer (UX06)."""

    tool_changed = Signal(int)  # Índice de la herramienta seleccionada
    about_requested = Signal()  # Disparado al hacer clic en el Brand Footer Onyx

    # 15 módulos consolidados + 1 experimental [BETA] (Configuración migrada al engranaje inferior UX06)
    TOOLS = [
        ("fa5s.home",                "sidebar.home",             "Inicio",             TOOL_COLORS["home"]),
        ("fa5s.robot",               "sidebar.ai_assistant",     "Asistente IA",       TOOL_COLORS["ai_assistant"]),
        ("fa5s.book-open",           "sidebar.viewer",           "Visor PDF",          TOOL_COLORS.get("viewer", "#22C55E")),
        ("fa5s.link",                "sidebar.merge",            "Unir PDFs",          TOOL_COLORS["merge"]),
        ("fa5s.cut",                 "sidebar.split",            "Dividir PDF",        TOOL_COLORS["split"]),
        ("fa5s.compress-arrows-alt", "sidebar.compress",         "Comprimir PDF",      TOOL_COLORS["compress"]),
        ("fa5s.lock",                "sidebar.security",         "Seguridad",          TOOL_COLORS["security"]),
        ("fa5s.wrench",              "sidebar.repair",           "Reparar PDF",        TOOL_COLORS.get("repair", "#22C55E")),
        ("fa5s.th-large",            "sidebar.organize",         "Organizar",          TOOL_COLORS["organize"]),
        ("fa5s.exchange-alt",        "sidebar.convert",          "Conversiones",       TOOL_COLORS["convert"]),
        ("fa5s.edit",                "sidebar.editor",           "Editor Visual",      TOOL_COLORS["editor"]),
        ("fa5s.images",              "sidebar.image_extractor",  "Extraer Imágenes",   TOOL_COLORS.get("image_extractor", "#22C55E")),
        ("fa5s.history",             "sidebar.history",          "Historial",          TOOL_COLORS["history"]),
        ("fa5s.fingerprint",         "sidebar.metadata",         "Metadatos",          TOOL_COLORS.get("metadata", "#22C55E")),
        ("fa5s.columns",             "sidebar.compare",          "Comparar",           TOOL_COLORS.get("compare", "#8B5CF6")),
        ("fa5s.eye",                 "sidebar.ocr",              "Reconocimiento OCR", TOOL_COLORS.get("ocr", "#22C55E")),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(216)
        self.setObjectName("sidebar")
        self._buttons: list[SidebarButton] = []
        self._current_index = 0

        self.setStyleSheet("""
            QWidget#sidebar {
                background-color: #18181B;
                border-right: 1px solid #27272A;
            }
        """)

        self._setup_ui()
        self.about_requested.connect(self.open_about_dialog)
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())
        self.update_beta_visibility()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(2)

        # === Herramientas ===
        self.tools_label = QLabel(tr("sidebar.section_tools", "MÓDULOS Y HERRAMIENTAS"))
        self.tools_label.setContentsMargins(14, 6, 0, 4)
        self.tools_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #71717A; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px;"
        )

        main_layout.addWidget(self.tools_label)

        # Contenedor desplazable para los botones de herramientas
        self.tools_container = QWidget()
        self.tools_container.setObjectName("tools_container")
        self.tools_container.setStyleSheet("background: transparent; border: none;")
        tools_layout = QVBoxLayout(self.tools_container)
        tools_layout.setContentsMargins(0, 0, 0, 0)
        tools_layout.setSpacing(2)

        # Botones de los módulos registrados en TOOLS (15 consolidados + 1 experimental [BETA])
        for i, (icon_name, key, default_name, accent_color) in enumerate(self.TOOLS):
            btn = SidebarButton(icon_name, tr(key, default_name), accent_color=accent_color)
            btn.clicked.connect(lambda checked, idx=i: self._select_tool(idx))
            self._buttons.append(btn)
            tools_layout.addWidget(btn)
            if i == 1:
                self.sep_ai = QFrame()
                self.sep_ai.setFrameShape(QFrame.Shape.HLine)
                self.sep_ai.setStyleSheet("background-color: #27272A; max-height: 1px; border: none; margin: 2px 6px;")
                tools_layout.addWidget(self.sep_ai)

        tools_layout.addStretch()

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.15);
                min-height: 20px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(255, 255, 255, 0.3);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        self.scroll_area.setWidget(self.tools_container)
        main_layout.addWidget(self.scroll_area, 1)

        # Separador sutil antes de la tarjeta Brand Footer
        self.sep_footer = QFrame()
        self.sep_footer.setFrameShape(QFrame.Shape.HLine)
        self.sep_footer.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        main_layout.addWidget(self.sep_footer)

        # Tarjeta de Información Onyx (Brand Footer - UX06)
        self.brand_footer = QFrame()
        self.brand_footer.setObjectName("brand_footer")
        self.brand_footer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.brand_footer.setToolTip(tr("sidebar.about_tooltip", "Ver información del sistema, licencias y términos (Acerca de)"))
        self.brand_footer.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.brand_footer.setMinimumHeight(46)

        footer_layout = QVBoxLayout(self.brand_footer)
        footer_layout.setContentsMargins(12, 8, 12, 10)
        footer_layout.setSpacing(3)

        self.lbl_brand_name = QLabel(f"SupraPDF {RELEASE_CODENAME} v{APP_VERSION}")
        self.lbl_brand_name.setObjectName("lbl_brand_name")
        self.lbl_brand_name.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lbl_brand_name.setMinimumHeight(18)
        self.lbl_brand_name.setStyleSheet(
            "background: transparent; border: none; font-size: 9pt; font-weight: 700; color: #FFFFFF; padding-bottom: 2px;"
        )

        self.lbl_brand_privacy = QLabel(tr("sidebar.offline_status", "● 100% Offline"))
        self.lbl_brand_privacy.setObjectName("lbl_brand_privacy")
        self.lbl_brand_privacy.setStyleSheet(
            "background: transparent; border: none; font-size: 8pt; font-weight: 600; color: #22C55E;"
        )

        footer_layout.addWidget(self.lbl_brand_name)
        footer_layout.addWidget(self.lbl_brand_privacy)

        self.brand_footer.mousePressEvent = self._on_brand_footer_clicked
        main_layout.addWidget(self.brand_footer)

        # Activar primer botón por defecto
        self._select_tool(0)

    def _on_brand_footer_clicked(self, event=None):
        """Maneja el clic en la tarjeta de marca del sidebar."""
        self.about_requested.emit()

    def open_about_dialog(self):
        """Instancia y muestra de forma modal el diálogo AboutDialog."""
        from ui.about_dialog import AboutDialog
        parent_win = self.window() if self.window() is not None else self
        dlg = AboutDialog(parent_win)
        dlg.exec()

    def update_beta_visibility(self):
        """Oculta o muestra el botón de OCR según enable_beta_features con badge [BETA]."""
        from core.settings_manager import settings_manager
        enabled = bool(settings_manager.get("enable_beta_features", False))
        for i, (icon_name, key, default_name, accent_color) in enumerate(self.TOOLS):
            if key == "sidebar.ocr":
                if i < len(self._buttons):
                    btn = self._buttons[i]
                    btn.setVisible(enabled)
                    if hasattr(btn, "set_badge"):
                        btn.set_badge("BETA" if enabled else None)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del sidebar cuando cambia el idioma."""
        self.tools_label.setText(tr("sidebar.section_tools", "MÓDULOS Y HERRAMIENTAS"))
        for i, (icon_name, key, default_name, accent_color) in enumerate(self.TOOLS):
            if i < len(self._buttons):
                self._buttons[i].set_text(tr(key, default_name))
        if hasattr(self, "brand_footer"):
            self.brand_footer.setToolTip(tr("sidebar.about_tooltip", "Ver información del sistema, licencias y términos (Acerca de)"))
        if hasattr(self, "lbl_brand_privacy"):
            self.lbl_brand_privacy.setText(tr("sidebar.offline_status", "● 100% Offline"))
        self.update_beta_visibility()

    def _select_tool(self, index: int, emit_signal: bool = True):
        for i, btn in enumerate(self._buttons):
            btn.set_active(i == index)
        self._current_index = index
        if emit_signal:
            self.tool_changed.emit(index)

    def get_current_index(self) -> int:
        return self._current_index

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del sidebar dinámicamente."""
        if mode == "light":
            self.setStyleSheet("""
                QWidget#sidebar {
                    background-color: #FFFFFF;
                    border-right: 1px solid #CBD5E1;
                }
            """)
            if hasattr(self, "tools_label"):
                self.tools_label.setStyleSheet(
                    "background: transparent; border: none; "
                    "color: #475569; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px;"
                )
            if hasattr(self, "sep_ai"):
                self.sep_ai.setStyleSheet("background-color: #CBD5E1; max-height: 1px; border: none; margin: 4px 6px;")
            if hasattr(self, "sep_footer"):
                self.sep_footer.setStyleSheet("background-color: #CBD5E1; max-height: 1px; border: none;")
            if hasattr(self, "brand_footer"):
                self.brand_footer.setStyleSheet("""
                    QFrame#brand_footer {
                        background-color: #F8FAFC;
                        border: 1px solid #E2E8F0;
                        border-radius: 8px;
                    }
                    QFrame#brand_footer:hover {
                        background-color: #F1F5F9;
                        border: 1px solid #22C55E;
                    }
                """)
                self.lbl_brand_name.setStyleSheet(
                    "background: transparent; border: none; font-size: 9pt; font-weight: 700; color: #0F172A; padding-bottom: 2px;"
                )
                self.lbl_brand_privacy.setStyleSheet(
                    "background: transparent; border: none; font-size: 8pt; font-weight: 600; color: #16A34A;"
                )
        else:
            self.setStyleSheet("""
                QWidget#sidebar {
                    background-color: #18181B;
                    border-right: 1px solid #27272A;
                }
            """)
            if hasattr(self, "tools_label"):
                self.tools_label.setStyleSheet(
                    "background: transparent; border: none; "
                    "color: #71717A; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px;"
                )
            if hasattr(self, "sep_ai"):
                self.sep_ai.setStyleSheet("background-color: #27272A; max-height: 1px; border: none; margin: 4px 6px;")
            if hasattr(self, "sep_footer"):
                self.sep_footer.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
            if hasattr(self, "brand_footer"):
                self.brand_footer.setStyleSheet("""
                    QFrame#brand_footer {
                        background-color: #1E1E22;
                        border: 1px solid #27272A;
                        border-radius: 8px;
                    }
                    QFrame#brand_footer:hover {
                        background-color: #27272A;
                        border: 1px solid #22C55E;
                    }
                """)
                self.lbl_brand_name.setStyleSheet(
                    "background: transparent; border: none; font-size: 9pt; font-weight: 700; color: #FFFFFF; padding-bottom: 2px;"
                )
                self.lbl_brand_privacy.setStyleSheet(
                    "background: transparent; border: none; font-size: 8pt; font-weight: 600; color: #22C55E;"
                )
        for btn in self._buttons:
            btn._apply_style(btn.is_active())
