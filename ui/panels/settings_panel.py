from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Configuración Centralizado para SupraPDF Studio (v1.0.2 Verdant).
Permite personalizar y persistir preferencias del usuario en 'config/user_settings.json':
  - Sección Idioma e Internacionalización (i18n): Selector dinámico de 6 idiomas (es, en, fr, pt, zh, ru).
  - Sección Rutas y Archivos: Directorio predeterminado de salida ('Examinar...') y switch estilo iOS/Fluent
    para abrir automáticamente la carpeta/archivo al terminar.
  - Sección Conversión e Imágenes: Menús desplegables (QComboBox) para márgenes de Imagen a PDF
    (Sin Margen, Estándar, Amplio), tamaño de hoja predeterminado (A4, Letter, Fit_Image) y nivel de compresión.
  - Sección Seguridad y Privacidad: Switch/Checkbox estilizado para autodestrucción de metadatos personales.
  - Botón 'Guardar Preferencias': Guarda cambios en JSON e integra notificación/toast de éxito en verde Verdant (#22C55E).
"""

import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QCheckBox, QFrame, QFileDialog,
    QScrollArea, QSizePolicy, QRadioButton, QButtonGroup
)
from PySide6.QtCore import Qt, Signal, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush
import qtawesome as qta

from core.settings_manager import settings_manager
from core.config import get_default_output_dir, get_default_category_dirs
from core.i18n import tr, i18n, SUPPORTED_LANGUAGES
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager

ACCENT = TOOL_COLORS.get("settings", "#22C55E")


class FluentToggleSwitch(QCheckBox):
    """Switch interactivo estilo iOS / Windows 11 Fluent con renderizado vectorial suave en #22C55E."""

    def __init__(self, parent=None, checked: bool = False):
        super().__init__(parent)
        self.setChecked(checked)
        self.setFixedSize(46, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hitButton(self, pos):
        return self.contentsRect().contains(pos)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        radius = rect.height() / 2.0

        is_dark = get_resolved_theme() == "dark"
        if self.isChecked():
            track_color = QColor("#22C55E")
            border_color = QColor("#16A34A")
            knob_x = rect.right() - rect.height() + 2
        else:
            track_color = QColor("#27272A") if is_dark else QColor("#CBD5E1")
            border_color = QColor("#3F3F46") if is_dark else QColor("#94A3B8")
            knob_x = rect.left() + 2

        painter.setPen(QPen(border_color, 1.2))
        painter.setBrush(QBrush(track_color))
        painter.drawRoundedRect(rect, radius, radius)

        knob_diameter = rect.height() - 6
        knob_rect = QRectF(knob_x, rect.top() + 3, knob_diameter, knob_diameter)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawEllipse(knob_rect)
        painter.end()


class SettingsPanel(BasePanel):
    """Panel de Configuración y Preferencias Persistentes de SupraPDF Studio."""

    settings_saved = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._hide_toast)

        self._cards = []
        self._dir_inputs = []
        self._browse_buttons = []
        self._section_titles = []
        self._section_descs = []
        self._section_seps = []
        self._combos = []

        self._setup_ui()
        self.load_from_manager()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.container = QWidget()
        container = self.container
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(16)

        # === Encabezado ===
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.sliders-h", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("settings.title", "Configuración y Preferencias"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.btn_restore_defaults = QPushButton(tr("buttons.restore_defaults", "Restaurar Valores por Defecto"))
        self.btn_restore_defaults.setIcon(get_icon("fa5s.undo", color="#94A3B8"))
        self.btn_restore_defaults.setMinimumHeight(34)
        self.btn_restore_defaults.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_restore_defaults.setStyleSheet("""
            QPushButton {
                background-color: #202023;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #E2E8F0;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 500;
                padding: 6px 16px;
                min-height: 34px;
            }
            QPushButton:hover {
                border-color: #22C55E;
                background-color: #27272A;
                color: #FFFFFF;
            }
        """)
        self.btn_restore_defaults.clicked.connect(self._on_restore_defaults)
        header_row.addWidget(self.btn_restore_defaults)

        layout.addLayout(header_row)

        self.lbl_subtitle = QLabel(tr(
            "settings.subtitle",
            "Personaliza el idioma, directorio de salida, márgenes de conversión, compresión predeterminada y políticas de privacidad. "
            "Los cambios se almacenan localmente en config/user_settings.json."
        ))
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;")
        layout.addWidget(self.lbl_subtitle)

        self.sep_head = QFrame()
        self.sep_head.setFrameShape(QFrame.Shape.HLine)
        self.sep_head.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(self.sep_head)

        # === Notificación / Toast de Éxito (oculto por defecto) ===
        self.toast_banner = QFrame()
        self.toast_banner.setObjectName("toast_success")
        self.toast_banner.setStyleSheet("""
            QFrame#toast_success {
                background-color: #143D2A;
                border: 1.5px solid #22C55E;
                border-radius: 10px;
            }
        """)
        toast_layout = QHBoxLayout(self.toast_banner)
        toast_layout.setContentsMargins(14, 10, 14, 10)
        toast_layout.setSpacing(10)

        toast_icon = QLabel()
        toast_icon.setPixmap(get_icon("fa5s.check-circle", color="#22C55E").pixmap(18, 18))
        toast_icon.setStyleSheet("background: transparent; border: none;")
        self.lbl_toast = QLabel(tr("settings.toast_saved", "Preferencias guardadas exitosamente en config/user_settings.json"))
        self.lbl_toast.setStyleSheet(
            "color: #22C55E; font-size: 9.5pt; font-weight: 700; background: transparent; border: none;"
        )
        toast_layout.addWidget(toast_icon)
        toast_layout.addWidget(self.lbl_toast, 1)
        self.toast_banner.hide()
        layout.addWidget(self.toast_banner)

        # Estilo común para comboboxes
        init_dark = get_resolved_theme() == "dark"
        self.combo_style = f"""
            QComboBox {{
                background-color: {'#121215' if init_dark else '#FFFFFF'};
                border: 1px solid {'#27272A' if init_dark else '#CBD5E1'};
                border-radius: 7px;
                color: {'#FFFFFF' if init_dark else '#0F172A'};
                font-size: 9.5pt;
                padding: 6px 12px;
                min-height: 26px;
            }}
            QComboBox:hover, QComboBox:focus {{
                border-color: #22C55E;
            }}
            QComboBox QAbstractItemView {{
                background-color: {'#18181B' if init_dark else '#FFFFFF'};
                border: 1px solid #22C55E;
                color: {'#FFFFFF' if init_dark else '#0F172A'};
                selection-background-color: {'#143D2A' if init_dark else '#DCFCE7'};
                selection-color: {'#22C55E' if init_dark else '#15803D'};
                padding: 4px;
            }}
        """

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 0: IDIOMA E INTERNACIONALIZACIÓN (i18n)
        # ══════════════════════════════════════════════════════════════════════
        sec_i18n, self.lbl_sec_i18n_title, self.lbl_sec_i18n_desc = self._create_section_card(
            "fa5s.globe",
            tr("settings.sec_i18n_title", "Idioma e Internacionalización (i18n)"),
            tr("settings.sec_i18n_desc", "Selecciona el idioma oficial de la aplicación. La interfaz se adaptará de inmediato.")
        )
        sec_i18n_layout = sec_i18n.layout()

        row_lang = QHBoxLayout()
        self.lbl_language = QLabel(tr("settings.lbl_language", "Idioma de la interfaz:"))
        self.lbl_language.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")

        self.combo_language = QComboBox()
        self.combo_language.setStyleSheet(self.combo_style)
        self.combo_language.addItem("Español (Predeterminado)", "es")
        self.combo_language.addItem("English", "en")
        self.combo_language.addItem("Français", "fr")
        self.combo_language.addItem("Português", "pt")
        self.combo_language.addItem("简体中文", "zh")
        self.combo_language.addItem("Русский", "ru")
        self.combo_language.currentIndexChanged.connect(self._on_language_selection_changed)
        self._combos.append(self.combo_language)

        row_lang.addWidget(self.lbl_language, 1)
        row_lang.addWidget(self.combo_language, 1)
        sec_i18n_layout.addLayout(row_lang)

        layout.addWidget(sec_i18n)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 0.5: TEMA Y APARIENCIA (DARK, LIGHT, SYSTEM)
        # ══════════════════════════════════════════════════════════════════════
        sec_theme, self.lbl_sec_theme_title, self.lbl_sec_theme_desc = self._create_section_card(
            "fa5s.palette",
            tr("settings.sec_theme_title", "Apariencia y Tema"),
            tr("settings.sec_theme_desc", "Elige el esquema de color visual para la interfaz de usuario.")
        )
        sec_theme_layout = sec_theme.layout()

        row_theme = QHBoxLayout()
        self.lbl_theme = QLabel(tr("settings.lbl_theme", "Tema de la aplicación:"))
        self.lbl_theme.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")

        self.combo_theme = QComboBox()
        self.combo_theme.setStyleSheet(self.combo_style)
        self.combo_theme.addItem(tr("settings.theme_dark", "Oscuro (Predeterminado)"), "dark")
        self.combo_theme.addItem(tr("settings.theme_light", "Claro (Light Clean)"), "light")
        self.combo_theme.addItem(tr("settings.theme_system", "Sistema (Automático Windows)"), "system")
        self.combo_theme.currentIndexChanged.connect(self._on_theme_selection_changed)
        self._combos.append(self.combo_theme)

        row_theme.addWidget(self.lbl_theme, 1)
        row_theme.addWidget(self.combo_theme, 1)
        sec_theme_layout.addLayout(row_theme)

        layout.addWidget(sec_theme)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 0.8: PERFIL Y PERSONALIZACIÓN (NOMBRE / APODO)
        # ══════════════════════════════════════════════════════════════════════
        sec_user, self.lbl_sec_user_title, self.lbl_sec_user_desc = self._create_section_card(
            "fa5s.user-circle",
            tr("settings.sec_user_title", "Perfil y Personalización"),
            tr("settings.sec_user_desc", "Personaliza tu nombre o apodo para el saludo de bienvenida en el panel de inicio.")
        )
        sec_user_layout = sec_user.layout()

        row_user = QHBoxLayout()
        self.lbl_user_nickname = QLabel(tr("settings.lbl_user_nickname", "Nombre o Apodo de Bienvenida:"))
        self.lbl_user_nickname.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")

        self.input_nickname = QLineEdit()
        self.input_nickname.setPlaceholderText(tr("settings.placeholder_nickname", "Ej: Juan (dejar en blanco para usar el usuario del sistema)"))
        self.input_nickname.setMinimumHeight(34)
        nick_bg = '#121215' if get_resolved_theme() == 'dark' else '#FFFFFF'
        nick_bdr = '#27272A' if get_resolved_theme() == 'dark' else '#CBD5E1'
        nick_txt = '#FFFFFF' if get_resolved_theme() == 'dark' else '#0F172A'
        self.input_nickname.setStyleSheet(f"""
            QLineEdit {{
                background-color: {nick_bg};
                border: 1px solid {nick_bdr};
                border-radius: 6px;
                color: {nick_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                padding: 6px 12px;
            }}
            QLineEdit:focus {{
                border: 1.5px solid #22C55E;
            }}
        """)
        row_user.addWidget(self.lbl_user_nickname, 1)
        row_user.addWidget(self.input_nickname, 1)
        sec_user_layout.addLayout(row_user)

        layout.addWidget(sec_user)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 1: RUTAS Y GESTIÓN DE ARCHIVOS
        # ══════════════════════════════════════════════════════════════════════
        sec_paths, self.lbl_sec_paths_title, self.lbl_sec_paths_desc = self._create_section_card(
            "fa5s.folder-open",
            tr("settings.sec_paths_title", "Rutas y Gestión de Archivos"),
            tr("settings.sec_paths_desc", "Define dónde se guardarán tus documentos procesados y el comportamiento posterior a la exportación.")
        )
        sec_paths_layout = sec_paths.layout()

        # Selector de Modo de Guardado: Única vs Por Categoría
        self.lbl_mode = QLabel(tr("settings.lbl_org_mode", "Modo de organización de carpetas:"))
        self.lbl_mode.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        sec_paths_layout.addWidget(self.lbl_mode)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(20)

        radio_style = """
            QRadioButton {
                color: #CBD5E1;
                font-size: 9pt;
                font-weight: 600;
                spacing: 8px;
                background: transparent;
            }
            QRadioButton:hover {
                color: #FFFFFF;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 8px;
                border: 1.5px solid #475569;
                background-color: #161920;
            }
            QRadioButton::indicator:hover {
                border-color: #22C55E;
            }
            QRadioButton::indicator:checked {
                border-color: #22C55E;
                background-color: #22C55E;
            }
        """

        self.radio_mode_single = QRadioButton(tr("settings.radio_mode_single", "Carpeta Única General"))
        self.radio_mode_single.setStyleSheet(radio_style)
        self.radio_mode_single.setCursor(Qt.CursorShape.PointingHandCursor)

        self.radio_mode_category = QRadioButton(tr("settings.radio_mode_category", "Carpetas Personalizadas por Categoría"))
        self.radio_mode_category.setStyleSheet(radio_style)
        self.radio_mode_category.setCursor(Qt.CursorShape.PointingHandCursor)

        self.mode_group = QButtonGroup(self)
        self.mode_group.addButton(self.radio_mode_single, 0)
        self.mode_group.addButton(self.radio_mode_category, 1)
        self.radio_mode_single.toggled.connect(self._on_output_mode_changed)

        mode_row.addWidget(self.radio_mode_single)
        mode_row.addWidget(self.radio_mode_category)
        mode_row.addStretch()
        sec_paths_layout.addLayout(mode_row)

        # ── Contenedor: Carpeta Única General ──
        self.single_dir_container = QWidget()
        self.single_dir_container.setStyleSheet("background: transparent; border: none;")
        single_dir_layout = QVBoxLayout(self.single_dir_container)
        single_dir_layout.setContentsMargins(0, 4, 0, 0)
        single_dir_layout.setSpacing(6)

        self.lbl_dir = QLabel(tr("settings.lbl_general_dir", "Carpeta general de salida (output_directory):"))
        self.lbl_dir.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        single_dir_layout.addWidget(self.lbl_dir)

        dir_row, self.input_output_dir, self.btn_browse_general = self._create_dir_picker_row(
            "Ruta de carpeta general...", self._browse_output_directory
        )
        single_dir_layout.addLayout(dir_row)
        sec_paths_layout.addWidget(self.single_dir_container)

        # ── Contenedor: Carpetas por Categoría ──
        self.category_dirs_container = QWidget()
        self.category_dirs_container.setStyleSheet("background: transparent; border: none;")
        cat_dirs_layout = QVBoxLayout(self.category_dirs_container)
        cat_dirs_layout.setContentsMargins(0, 4, 0, 0)
        cat_dirs_layout.setSpacing(8)

        # Categoría 1: PDFs
        self.lbl_cat_pdf = QLabel(tr("settings.lbl_pdf_dir", "Documentos PDF (Unir, Dividir, Comprimir, Seguridad, Organizar):"))
        self.lbl_cat_pdf.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        cat_dirs_layout.addWidget(self.lbl_cat_pdf)
        row_pdf, self.input_cat_pdf, self.btn_browse_pdf = self._create_dir_picker_row(
            "Ruta para PDFs...", self._browse_cat_pdf
        )
        cat_dirs_layout.addLayout(row_pdf)

        # Categoría 2: Conversiones
        self.lbl_cat_conv = QLabel(tr("settings.lbl_conv_dir", "Conversiones a Office (Word .docx, Excel .xlsx, PowerPoint .pptx):"))
        self.lbl_cat_conv.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        cat_dirs_layout.addWidget(self.lbl_cat_conv)
        row_conv, self.input_cat_conv, self.btn_browse_conv = self._create_dir_picker_row(
            "Ruta para Conversiones...", self._browse_cat_conv
        )
        cat_dirs_layout.addLayout(row_conv)

        # Categoría 3: Imágenes
        self.lbl_cat_img = QLabel(tr("settings.lbl_img_dir", "Imágenes Extraídas y Convertidas (PNG, JPG):"))
        self.lbl_cat_img.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        cat_dirs_layout.addWidget(self.lbl_cat_img)
        row_img, self.input_cat_img, self.btn_browse_img = self._create_dir_picker_row(
            "Ruta para Imágenes...", self._browse_cat_img
        )
        cat_dirs_layout.addLayout(row_img)

        sec_paths_layout.addWidget(self.category_dirs_container)

        # Switch estilo iOS/Fluent: auto_open_output
        auto_open_row = QHBoxLayout()
        auto_open_row.setContentsMargins(0, 6, 0, 0)
        auto_open_text_box = QVBoxLayout()
        auto_open_text_box.setSpacing(2)
        self.lbl_auto_open_title = QLabel(tr("settings.lbl_auto_open_title", "Abrir carpeta o archivo automáticamente al terminar"))
        self.lbl_auto_open_title.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.lbl_auto_open_desc = QLabel(tr("settings.lbl_auto_open_desc", "Muestra o abre el documento generado inmediatamente después de completar cualquier operación."))
        self.lbl_auto_open_desc.setStyleSheet("color: #94A3B8; font-size: 8.5pt; background: transparent; border: none;")
        auto_open_text_box.addWidget(self.lbl_auto_open_title)
        auto_open_text_box.addWidget(self.lbl_auto_open_desc)

        self.switch_auto_open = FluentToggleSwitch(self, checked=True)
        auto_open_row.addLayout(auto_open_text_box, 1)
        auto_open_row.addWidget(self.switch_auto_open)
        sec_paths_layout.addLayout(auto_open_row)

        layout.addWidget(sec_paths)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 2: CONVERSIÓN, IMÁGENES Y COMPRESIÓN
        # ══════════════════════════════════════════════════════════════════════
        sec_conv, self.lbl_sec_conv_title, self.lbl_sec_conv_desc = self._create_section_card(
            "fa5s.exchange-alt",
            tr("settings.sec_conv_title", "Conversión, Imágenes y Compresión"),
            tr("settings.sec_conv_desc", "Ajusta los márgenes al consolidar imágenes a PDF, el formato de hoja estándar y la compresión por defecto.")
        )
        sec_conv_layout = sec_conv.layout()

        # 1. Márgenes de Imagen a PDF
        row_margin = QHBoxLayout()
        self.lbl_margin = QLabel(tr("settings.lbl_margin", "Márgenes al convertir Imagen → PDF:"))
        self.lbl_margin.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.combo_margin = QComboBox()
        self.combo_margin.setStyleSheet(self.combo_style)
        self._populate_margin_combo()
        row_margin.addWidget(self.lbl_margin, 1)
        row_margin.addWidget(self.combo_margin, 1)
        sec_conv_layout.addLayout(row_margin)

        # 2. Tamaño de hoja predeterminado
        row_psize = QHBoxLayout()
        self.lbl_psize = QLabel(tr("settings.lbl_page_size", "Tamaño de página predeterminado:"))
        self.lbl_psize.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.combo_page_size = QComboBox()
        self.combo_page_size.setStyleSheet(self.combo_style)
        self._populate_page_size_combo()
        row_psize.addWidget(self.lbl_psize, 1)
        row_psize.addWidget(self.combo_page_size, 1)
        sec_conv_layout.addLayout(row_psize)

        # 3. Nivel de compresión predeterminado
        row_comp = QHBoxLayout()
        self.lbl_comp = QLabel(tr("settings.lbl_compression", "Nivel de compresión predeterminado:"))
        self.lbl_comp.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.combo_compression = QComboBox()
        self.combo_compression.setStyleSheet(self.combo_style)
        self._populate_compression_combo()
        row_comp.addWidget(self.lbl_comp, 1)
        row_comp.addWidget(self.combo_compression, 1)
        sec_conv_layout.addLayout(row_comp)
        self._combos.extend([self.combo_margin, self.combo_page_size, self.combo_compression])

        layout.addWidget(sec_conv)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 3: SEGURIDAD Y PRIVACIDAD
        # ══════════════════════════════════════════════════════════════════════
        sec_priv, self.lbl_sec_priv_title, self.lbl_sec_priv_desc = self._create_section_card(
            "fa5s.user-shield",
            tr("settings.sec_privacy_title", "Seguridad y Privacidad (Zero-Exfiltration)"),
            tr("settings.sec_privacy_desc", "Protege tu identidad eliminando rastros de autoría y metadatos ocultos en cada exportación.")
        )
        sec_priv_layout = sec_priv.layout()

        scrub_row = QHBoxLayout()
        scrub_text_box = QVBoxLayout()
        scrub_text_box.setSpacing(2)
        self.lbl_scrub_title = QLabel(tr("settings.lbl_scrub_title", "Autodestrucción automática de metadatos al exportar (auto_scrub_metadata)"))
        self.lbl_scrub_title.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.lbl_scrub_desc = QLabel(tr(
            "settings.lbl_scrub_desc",
            "Limpia automáticamente Autor, Creador, Productor, Fechas de modificación y árbol XMP en todos los PDFs generados."
        ))
        self.lbl_scrub_desc.setWordWrap(True)
        self.lbl_scrub_desc.setStyleSheet("color: #94A3B8; font-size: 8.5pt; background: transparent; border: none;")
        scrub_text_box.addWidget(self.lbl_scrub_title)
        scrub_text_box.addWidget(self.lbl_scrub_desc)

        self.chk_scrub_metadata = FluentToggleSwitch(self, checked=False)
        scrub_row.addLayout(scrub_text_box, 1)
        scrub_row.addWidget(self.chk_scrub_metadata)
        sec_priv_layout.addLayout(scrub_row)

        # Fila Beta Features
        beta_sep = QFrame()
        beta_sep.setFrameShape(QFrame.Shape.HLine)
        beta_sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none; margin: 6px 0;")
        sec_priv_layout.addWidget(beta_sep)

        beta_row = QHBoxLayout()
        beta_text_box = QVBoxLayout()
        beta_text_box.setSpacing(2)
        self.lbl_beta_title = QLabel(tr("settings.lbl_beta_title", "Habilitar funciones experimentales (Beta)"))
        self.lbl_beta_title.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.lbl_beta_desc = QLabel(tr(
            "settings.lbl_beta_desc",
            "Activa herramientas en desarrollo como el Reconocimiento Óptico de Caracteres (OCR)."
        ))
        self.lbl_beta_desc.setWordWrap(True)
        self.lbl_beta_desc.setStyleSheet("color: #94A3B8; font-size: 8.5pt; background: transparent; border: none;")
        beta_text_box.addWidget(self.lbl_beta_title)
        beta_text_box.addWidget(self.lbl_beta_desc)

        self.chk_beta_features = FluentToggleSwitch(self, checked=False)
        beta_row.addLayout(beta_text_box, 1)
        beta_row.addWidget(self.chk_beta_features)
        sec_priv_layout.addLayout(beta_row)

        layout.addWidget(sec_priv)

        # ══════════════════════════════════════════════════════════════════════
        # BOTÓN GUARDAR PREFERENCIAS
        # ══════════════════════════════════════════════════════════════════════
        btn_row = QHBoxLayout()
        self.lbl_config_file = QLabel(tr("settings.lbl_config_file", f"Archivo de configuración: {settings_manager.config_path}", path=settings_manager.config_path))
        self.lbl_config_file.setStyleSheet("color: #64748B; font-size: 8pt; background: transparent; border: none;")
        btn_row.addWidget(self.lbl_config_file, 1)

        self.btn_save = QPushButton(tr("buttons.save_preferences", "Guardar Preferencias"))
        self.btn_save.setIcon(get_icon("fa5s.save", color="#FFFFFF"))
        self.btn_save.setMinimumHeight(40)
        self.btn_save.setMinimumWidth(230)
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_save.clicked.connect(self.save_preferences)
        btn_row.addWidget(self.btn_save)

        layout.addLayout(btn_row)
        layout.addStretch()

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _create_section_card(self, icon_name: str, title_text: str, desc_text: str) -> tuple[QFrame, QLabel, QLabel]:
        card = QFrame()
        card_bg = '#18181B' if get_resolved_theme() == 'dark' else '#FFFFFF'
        card_bdr = '#27272A' if get_resolved_theme() == 'dark' else '#CBD5E1'
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {card_bg};
                border: 1px solid {card_bdr};
                border-radius: 12px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(10)
        ic = QLabel()
        ic.setPixmap(get_icon(icon_name, color=ACCENT).pixmap(20, 20))
        ic.setStyleSheet("background: transparent; border: none;")
        t_lbl = QLabel(title_text)
        t_lbl.setStyleSheet("color: #FFFFFF; font-size: 11pt; font-weight: 700; background: transparent; border: none;")
        head.addWidget(ic)
        head.addWidget(t_lbl)
        head.addStretch()
        card_layout.addLayout(head)

        d_lbl = QLabel(desc_text)
        d_lbl.setWordWrap(True)
        d_lbl.setStyleSheet("color: #94A3B8; font-size: 8.5pt; background: transparent; border: none;")
        card_layout.addWidget(d_lbl)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        card_layout.addWidget(sep)

        self._cards.append(card)
        self._section_titles.append(t_lbl)
        self._section_descs.append(d_lbl)
        self._section_seps.append(sep)

        return card, t_lbl, d_lbl

    def _create_dir_picker_row(self, placeholder: str, browse_slot):
        """Crea una fila estilizada de QLineEdit y botón 'Examinar...'."""
        row = QHBoxLayout()
        row.setSpacing(10)
        row.setContentsMargins(0, 4, 0, 4)
        row.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setMinimumHeight(36)
        dir_bg = '#121215' if get_resolved_theme() == 'dark' else '#FFFFFF'
        dir_bdr = '#27272A' if get_resolved_theme() == 'dark' else '#CBD5E1'
        dir_txt = '#FFFFFF' if get_resolved_theme() == 'dark' else '#0F172A'
        line_edit.setStyleSheet(f"""
            QLineEdit {{
                background-color: {dir_bg};
                border: 1px solid {dir_bdr};
                border-radius: 6px;
                color: {dir_txt};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                padding: 6px 12px;
            }}
            QLineEdit:focus {{
                border: 1.5px solid #22C55E;
            }}
        """)
        btn_browse = QPushButton(tr("buttons.browse", "Examinar..."))
        btn_browse.setIcon(get_icon("fa5s.folder-open", color="#22C55E"))
        btn_browse.setMinimumHeight(36)
        btn_browse.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_browse.setStyleSheet("""
            QPushButton {
                background-color: #143D2A;
                border: 1px solid #22C55E;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                font-weight: 600;
                padding: 6px 16px;
                min-height: 34px;
            }
            QPushButton:hover {
                background-color: #22C55E;
                border-color: #22C55E;
                color: #121215;
            }
        """)
        btn_browse.clicked.connect(browse_slot)
        row.addWidget(line_edit, 1)
        row.addWidget(btn_browse)

        self._dir_inputs.append(line_edit)
        self._browse_buttons.append(btn_browse)

        return row, line_edit, btn_browse

    def _populate_margin_combo(self):
        curr = self.combo_margin.currentData() if self.combo_margin.count() > 0 else "none"
        self.combo_margin.blockSignals(True)
        self.combo_margin.clear()
        self.combo_margin.addItem(tr("settings.margin_none", "Sin Margen (0 mm — Sangrado completo)"), "none")
        self.combo_margin.addItem(tr("settings.margin_small", "Estándar (10 mm — Marco equilibrado)"), "small")
        self.combo_margin.addItem(tr("settings.margin_large", "Amplio (20 mm — Estilo editorial)"), "large")
        idx = self.combo_margin.findData(curr)
        if idx >= 0:
            self.combo_margin.setCurrentIndex(idx)
        self.combo_margin.blockSignals(False)

    def _populate_page_size_combo(self):
        curr = self.combo_page_size.currentData() if self.combo_page_size.count() > 0 else "A4"
        self.combo_page_size.blockSignals(True)
        self.combo_page_size.clear()
        self.combo_page_size.addItem(tr("settings.page_size_a4", "A4 Estándar (210 × 297 mm)"), "A4")
        self.combo_page_size.addItem(tr("settings.page_size_letter", "Carta / Letter (216 × 279 mm)"), "Letter")
        self.combo_page_size.addItem(tr("settings.page_size_fit", "Ajustar a la Imagen (Fit_Image)"), "Fit_Image")
        idx = self.combo_page_size.findData(curr)
        if idx >= 0:
            self.combo_page_size.setCurrentIndex(idx)
        self.combo_page_size.blockSignals(False)

    def _populate_compression_combo(self):
        curr = self.combo_compression.currentData() if self.combo_compression.count() > 0 else "medium"
        self.combo_compression.blockSignals(True)
        self.combo_compression.clear()
        self.combo_compression.addItem(tr("settings.comp_medium", "Media / Balanceada (Óptima relación calidad-peso)"), "medium")
        self.combo_compression.addItem(tr("settings.comp_high", "Alta Compresión (Tamaño mínimo para correo/web)"), "high")
        self.combo_compression.addItem(tr("settings.comp_lossless", "Sin Pérdida / Lossless (Máxima fidelidad visual)"), "lossless")
        idx = self.combo_compression.findData(curr)
        if idx >= 0:
            self.combo_compression.setCurrentIndex(idx)
        self.combo_compression.blockSignals(False)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza dinámicamente todos los textos cuando cambia el idioma."""
        self.lbl_title.setText(tr("settings.title", "Configuración y Preferencias"))
        self.lbl_subtitle.setText(tr(
            "settings.subtitle",
            "Personaliza el idioma, directorio de salida, márgenes de conversión, compresión predeterminada y políticas de privacidad. "
            "Los cambios se almacenan localmente en config/user_settings.json."
        ))
        self.btn_restore_defaults.setText(tr("buttons.restore_defaults", "Restaurar Valores por Defecto"))

        # Sección Idioma
        self.lbl_sec_i18n_title.setText(tr("settings.sec_i18n_title", "Idioma e Internacionalización (i18n)"))
        self.lbl_sec_i18n_desc.setText(tr("settings.sec_i18n_desc", "Selecciona el idioma oficial de la aplicación. La interfaz se adaptará de inmediato."))
        self.lbl_language.setText(tr("settings.lbl_language", "Idioma de la interfaz:"))

        # Sección Tema
        self.lbl_sec_theme_title.setText(tr("settings.sec_theme_title", "Apariencia y Tema"))
        self.lbl_sec_theme_desc.setText(tr("settings.sec_theme_desc", "Elige el esquema de color visual para la interfaz de usuario."))
        self.lbl_theme.setText(tr("settings.lbl_theme", "Tema de la aplicación:"))
        curr_theme = self.combo_theme.currentData() or "dark"
        self.combo_theme.blockSignals(True)
        self.combo_theme.clear()
        self.combo_theme.addItem(tr("settings.theme_dark", "Oscuro (Predeterminado)"), "dark")
        self.combo_theme.addItem(tr("settings.theme_light", "Claro (Light Clean)"), "light")
        self.combo_theme.addItem(tr("settings.theme_system", "Sistema (Automático Windows)"), "system")
        idx_t = self.combo_theme.findData(curr_theme)
        if idx_t >= 0:
            self.combo_theme.setCurrentIndex(idx_t)
        self.combo_theme.blockSignals(False)

        # Sección Perfil y Personalización
        self.lbl_sec_user_title.setText(tr("settings.sec_user_title", "Perfil y Personalización"))
        self.lbl_sec_user_desc.setText(tr("settings.sec_user_desc", "Personaliza tu nombre o apodo para el saludo de bienvenida en el panel de inicio."))
        self.lbl_user_nickname.setText(tr("settings.lbl_user_nickname", "Nombre o Apodo de Bienvenida:"))
        self.input_nickname.setPlaceholderText(tr("settings.placeholder_nickname", "Ej: Juan (dejar en blanco para usar el usuario del sistema)"))

        # Sección Rutas
        self.lbl_sec_paths_title.setText(tr("settings.sec_paths_title", "Rutas y Gestión de Archivos"))
        self.lbl_sec_paths_desc.setText(tr("settings.sec_paths_desc", "Define dónde se guardarán tus documentos procesados y el comportamiento posterior a la exportación."))
        self.lbl_mode.setText(tr("settings.lbl_org_mode", "Modo de organización de carpetas:"))
        self.radio_mode_single.setText(tr("settings.radio_mode_single", "Carpeta Única General"))
        self.radio_mode_category.setText(tr("settings.radio_mode_category", "Carpetas Personalizadas por Categoría"))
        self.lbl_dir.setText(tr("settings.lbl_general_dir", "Carpeta general de salida (output_directory):"))
        self.lbl_cat_pdf.setText(tr("settings.lbl_pdf_dir", "Documentos PDF (Unir, Dividir, Comprimir, Seguridad, Organizar):"))
        self.lbl_cat_conv.setText(tr("settings.lbl_conv_dir", "Conversiones a Office (Word .docx, Excel .xlsx, PowerPoint .pptx):"))
        self.lbl_cat_img.setText(tr("settings.lbl_img_dir", "Imágenes Extraídas y Convertidas (PNG, JPG):"))
        self.lbl_auto_open_title.setText(tr("settings.lbl_auto_open_title", "Abrir carpeta o archivo automáticamente al terminar"))
        self.lbl_auto_open_desc.setText(tr("settings.lbl_auto_open_desc", "Muestra o abre el documento generado inmediatamente después de completar cualquier operación."))
        for btn in (self.btn_browse_general, self.btn_browse_pdf, self.btn_browse_conv, self.btn_browse_img):
            btn.setText(tr("buttons.browse", "Examinar..."))

        # Sección Conversión
        self.lbl_sec_conv_title.setText(tr("settings.sec_conv_title", "Conversión, Imágenes y Compresión"))
        self.lbl_sec_conv_desc.setText(tr("settings.sec_conv_desc", "Ajusta los márgenes al consolidar imágenes a PDF, el formato de hoja estándar y la compresión por defecto."))
        self.lbl_margin.setText(tr("settings.lbl_margin", "Márgenes al convertir Imagen → PDF:"))
        self._populate_margin_combo()
        self.lbl_psize.setText(tr("settings.lbl_page_size", "Tamaño de página predeterminado:"))
        self._populate_page_size_combo()
        self.lbl_comp.setText(tr("settings.lbl_compression", "Nivel de compresión predeterminado:"))
        self._populate_compression_combo()

        # Sección Privacidad
        self.lbl_sec_priv_title.setText(tr("settings.sec_privacy_title", "Seguridad y Privacidad (Zero-Exfiltration)"))
        self.lbl_sec_priv_desc.setText(tr("settings.sec_privacy_desc", "Protege tu identidad eliminando rastros de autoría y metadatos ocultos en cada exportación."))
        self.lbl_scrub_title.setText(tr("settings.lbl_scrub_title", "Autodestrucción automática de metadatos al exportar (auto_scrub_metadata)"))
        self.lbl_scrub_desc.setText(tr("settings.lbl_scrub_desc", "Limpia automáticamente Autor, Creador, Productor, Fechas de modificación y árbol XMP en todos los PDFs generados."))
        self.lbl_beta_title.setText(tr("settings.lbl_beta_title", "Habilitar funciones experimentales (Beta)"))
        self.lbl_beta_desc.setText(tr("settings.lbl_beta_desc", "Activa herramientas en desarrollo como el Reconocimiento Óptico de Caracteres (OCR)."))

        # Pie
        self.lbl_config_file.setText(tr("settings.lbl_config_file", f"Archivo de configuración: {settings_manager.config_path}", path=settings_manager.config_path))
        self.btn_save.setText(tr("buttons.save_preferences", "Guardar Preferencias"))

    def _on_language_selection_changed(self, index: int):
        """Manejador reactivo para cambio en el combo de idioma."""
        selected_lang = self.combo_language.currentData()
        if not selected_lang:
            return
        # Persistir en JSON inmediatamente
        settings_manager.set("language", selected_lang, save_now=True)
        # Activar el nuevo idioma en el gestor i18n
        i18n.set_language(selected_lang)
        # Emitir señal de configuración actualizada para MainWindow
        self.settings_saved.emit(settings_manager.get_all())
        # Notificación toast en tiempo real
        self._show_toast(tr("settings.toast_lang_changed", "Idioma actualizado correctamente"))

    def _on_theme_selection_changed(self, index: int):
        """Manejador reactivo para cambio en el combo de tema visual."""
        selected_theme = self.combo_theme.currentData()
        if not selected_theme:
            return
        settings_manager.set("theme", selected_theme, save_now=True)
        from utils.theme import set_current_theme
        set_current_theme(selected_theme)
        self.settings_saved.emit(settings_manager.get_all())
        self._show_toast(tr("settings.toast_theme_changed", "Tema visual actualizado correctamente"))

    def _on_output_mode_changed(self):
        is_single = self.radio_mode_single.isChecked()
        self.single_dir_container.setVisible(is_single)
        self.category_dirs_container.setVisible(not is_single)

    def _browse_output_directory(self):
        current_dir = self.input_output_dir.text().strip() or settings_manager.output_directory
        chosen = QFileDialog.getExistingDirectory(
            self, tr("dialogs.select_output_folder", "Seleccionar carpeta predeterminada de salida"), current_dir
        )
        if chosen:
            self.input_output_dir.setText(os.path.normpath(chosen))

    def _browse_cat_pdf(self):
        current_dir = self.input_cat_pdf.text().strip() or settings_manager.category_pdf_dir
        chosen = QFileDialog.getExistingDirectory(
            self, tr("dialogs.select_pdf_folder", "Seleccionar carpeta para Documentos PDF"), current_dir
        )
        if chosen:
            self.input_cat_pdf.setText(os.path.normpath(chosen))

    def _browse_cat_conv(self):
        current_dir = self.input_cat_conv.text().strip() or settings_manager.category_conversion_dir
        chosen = QFileDialog.getExistingDirectory(
            self, tr("dialogs.select_conv_folder", "Seleccionar carpeta para Conversiones Office"), current_dir
        )
        if chosen:
            self.input_cat_conv.setText(os.path.normpath(chosen))

    def _browse_cat_img(self):
        current_dir = self.input_cat_img.text().strip() or settings_manager.category_image_dir
        chosen = QFileDialog.getExistingDirectory(
            self, tr("dialogs.select_img_folder", "Seleccionar carpeta para Imágenes"), current_dir
        )
        if chosen:
            self.input_cat_img.setText(os.path.normpath(chosen))

    def load_from_manager(self):
        """Sincroniza los controles visuales con los valores actuales de SettingsManager."""
        data = settings_manager.load()
        cat_defaults = get_default_category_dirs()

        # Idioma
        lang = data.get("language", i18n.current_language)
        idx_lang = self.combo_language.findData(lang)
        if idx_lang >= 0:
            self.combo_language.blockSignals(True)
            self.combo_language.setCurrentIndex(idx_lang)
            self.combo_language.blockSignals(False)

        # Tema
        thm = data.get("theme", "dark")
        idx_thm = self.combo_theme.findData(thm)
        if idx_thm >= 0:
            self.combo_theme.blockSignals(True)
            self.combo_theme.setCurrentIndex(idx_thm)
            self.combo_theme.blockSignals(False)

        mode = data.get("output_mode", "single")
        if mode == "by_category":
            self.radio_mode_category.setChecked(True)
            self.single_dir_container.setVisible(False)
            self.category_dirs_container.setVisible(True)
        else:
            self.radio_mode_single.setChecked(True)
            self.single_dir_container.setVisible(True)
            self.category_dirs_container.setVisible(False)

        self.input_output_dir.setText(data.get("output_directory", get_default_output_dir()))
        self.input_cat_pdf.setText(data.get("category_pdf_dir", cat_defaults["pdf"]))
        self.input_cat_conv.setText(data.get("category_conversion_dir", cat_defaults["conversion"]))
        self.input_cat_img.setText(data.get("category_image_dir", cat_defaults["image"]))

        self.switch_auto_open.setChecked(bool(data.get("auto_open_output", True)))
        if hasattr(self, "input_nickname"):
            self.input_nickname.setText(data.get("user_nickname", settings_manager.user_nickname))

        idx_m = self.combo_margin.findData(data.get("image_to_pdf_margin", "none"))
        if idx_m >= 0:
            self.combo_margin.setCurrentIndex(idx_m)

        idx_p = self.combo_page_size.findData(data.get("default_page_size", "A4"))
        if idx_p >= 0:
            self.combo_page_size.setCurrentIndex(idx_p)

        idx_c = self.combo_compression.findData(data.get("default_compression_ratio", "medium"))
        if idx_c >= 0:
            self.combo_compression.setCurrentIndex(idx_c)

        self.chk_scrub_metadata.setChecked(bool(data.get("auto_scrub_metadata", False)))
        self.chk_beta_features.setChecked(bool(data.get("enable_beta_features", False)))

    def save_preferences(self):
        """Guarda las preferencias en config/user_settings.json y muestra notificación verde Verdant (#22C55E)."""
        cat_defaults = get_default_category_dirs()
        out_mode = "by_category" if self.radio_mode_category.isChecked() else "single"

        out_dir = self.input_output_dir.text().strip() or get_default_output_dir()
        cat_pdf = self.input_cat_pdf.text().strip() or cat_defaults["pdf"]
        cat_conv = self.input_cat_conv.text().strip() or cat_defaults["conversion"]
        cat_img = self.input_cat_img.text().strip() or cat_defaults["image"]

        for d in (out_dir, cat_pdf, cat_conv, cat_img):
            try:
                os.makedirs(d, exist_ok=True)
            except Exception:
                pass

        lang = self.combo_language.currentData() or "es"
        thm = self.combo_theme.currentData() or "dark"
        nick = self.input_nickname.text().strip() if hasattr(self, "input_nickname") else ""
        settings_manager.set_user_nickname(nick, save_now=False)

        updated = {
            "language": lang,
            "theme": thm,
            "user_nickname": nick,
            "output_mode": out_mode,
            "output_directory": out_dir,
            "category_pdf_dir": cat_pdf,
            "category_conversion_dir": cat_conv,
            "category_image_dir": cat_img,
            "auto_open_output": bool(self.switch_auto_open.isChecked()),
            "image_to_pdf_margin": self.combo_margin.currentData() or "none",
            "default_page_size": self.combo_page_size.currentData() or "A4",
            "auto_scrub_metadata": bool(self.chk_scrub_metadata.isChecked()),
            "enable_beta_features": bool(self.chk_beta_features.isChecked()),
            "default_compression_ratio": self.combo_compression.currentData() or "medium",
        }
        settings_manager.update(updated, save_now=True)
        i18n.set_language(lang)
        from utils.theme import set_current_theme
        set_current_theme(thm)
        self.settings_saved.emit(updated)
        self._show_toast(tr("settings.toast_saved", "Preferencias guardadas correctamente en config/user_settings.json"))

    def _on_restore_defaults(self):
        settings_manager.reset_defaults()
        i18n.set_language("es")
        from utils.theme import set_current_theme
        set_current_theme("dark")
        self.load_from_manager()
        self.retranslate_ui()
        self.settings_saved.emit(settings_manager.get_all())
        self._show_toast(tr("settings.toast_restored", "Valores predeterminados restaurados y guardados en config/user_settings.json"))

    def _show_toast(self, message: str):
        self.lbl_toast.setText(message)
        self.toast_banner.show()
        self._toast_timer.start(4000)

    def _hide_toast(self):
        self.toast_banner.hide()

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self.update_theme(mode)

    def update_theme(self, mode: str):
        """Actualiza exhaustivamente los estilos de todas las tarjetas y controles para Modo Claro/Oscuro."""
        is_dark = mode == "dark"
        bg_card = "#18181B" if is_dark else "#FFFFFF"
        bdr_card = "#27272A" if is_dark else "#CBD5E1"
        txt_title = "#FFFFFF" if is_dark else "#111827"
        txt_sub = "#94A3B8" if is_dark else "#4B5563"
        inp_bg = "#121215" if is_dark else "#F8FAFC"
        inp_bdr = "#27272A" if is_dark else "#CBD5E1"
        inp_txt = "#FFFFFF" if is_dark else "#111827"
        sep_col = "#27272A" if is_dark else "#CBD5E1"
        btn_brw_bg = "#143D2A" if is_dark else "#DCFCE7"
        btn_brw_txt = "#FFFFFF" if is_dark else "#15803D"

        if hasattr(self, "sep_head"):
            self.sep_head.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")

        for card in self._cards:
            card.setStyleSheet(f"""
                QFrame {{
                    background-color: {bg_card};
                    border: 1px solid {bdr_card};
                    border-radius: 12px;
                }}
            """)

        for t_lbl in self._section_titles:
            t_lbl.setStyleSheet(f"color: {txt_title}; font-size: 11pt; font-weight: 700; background: transparent; border: none;")

        for d_lbl in self._section_descs:
            d_lbl.setStyleSheet(f"color: {txt_sub}; font-size: 8.5pt; background: transparent; border: none;")

        for sep in self._section_seps:
            sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")

        for inp in self._dir_inputs:
            inp.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {inp_bg};
                    border: 1px solid {inp_bdr};
                    border-radius: 6px;
                    color: {inp_txt};
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    padding: 6px 12px;
                }}
                QLineEdit:focus {{
                    border: 1.5px solid #22C55E;
                }}
            """)

        if hasattr(self, "input_nickname"):
            self.input_nickname.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {inp_bg};
                    border: 1px solid {inp_bdr};
                    border-radius: 6px;
                    color: {inp_txt};
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    padding: 6px 12px;
                }}
                QLineEdit:focus {{
                    border: 1.5px solid #22C55E;
                }}
            """)

        for cmb in self._combos:
            cmb_bg = "#18181B" if is_dark else "#FFFFFF"
            cmb_bdr = "#27272A" if is_dark else "#CBD5E1"
            cmb_txt = "#FFFFFF" if is_dark else "#111827"
            cmb.setStyleSheet(f"""
                QComboBox {{
                    background-color: {cmb_bg};
                    border: 1px solid {cmb_bdr};
                    border-radius: 6px;
                    color: {cmb_txt};
                    padding: 5px 12px;
                    font-size: 9pt;
                    font-weight: 500;
                }}
                QComboBox:hover {{
                    border-color: #22C55E;
                }}
                QComboBox::drop-down {{
                    border: none;
                    width: 24px;
                }}
                QComboBox QAbstractItemView {{
                    background-color: {cmb_bg};
                    border: 1px solid {cmb_bdr};
                    color: {cmb_txt};
                    selection-background-color: {'#27272A' if is_dark else '#DCFCE7'};
                    selection-color: {'#FFFFFF' if is_dark else '#15803D'};
                }}
            """)

        for btn in self._browse_buttons:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {btn_brw_bg};
                    border: 1px solid #22C55E;
                    border-radius: 6px;
                    color: {btn_brw_txt};
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    font-weight: 600;
                    padding: 6px 16px;
                    min-height: 34px;
                }}
                QPushButton:hover {{
                    background-color: #22C55E;
                    border-color: #22C55E;
                    color: #FFFFFF;
                }}
            """)

        if hasattr(self, "btn_restore_defaults"):
            rst_bg = "#202023" if is_dark else "#F1F5F9"
            rst_bdr = "#27272A" if is_dark else "#CBD5E1"
            rst_txt = "#E2E8F0" if is_dark else "#1F2937"
            self.btn_restore_defaults.setStyleSheet(f"""
                QPushButton {{
                    background-color: {rst_bg};
                    border: 1px solid {rst_bdr};
                    border-radius: 6px;
                    color: {rst_txt};
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13px;
                    font-weight: 500;
                    padding: 6px 16px;
                    min-height: 34px;
                }}
                QPushButton:hover {{
                    border-color: #22C55E;
                    background-color: {'#27272A' if is_dark else '#E2E8F0'};
                    color: {'#FFFFFF' if is_dark else '#111827'};
                }}
            """)

        # Labels de sección
        for lbl_name in ["lbl_language", "lbl_theme", "lbl_user_nickname", "lbl_mode", "lbl_margin", "lbl_psize", "lbl_comp"]:
            if hasattr(self, lbl_name):
                getattr(self, lbl_name).setStyleSheet(
                    f"color: {txt_title}; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;"
                )
        for lbl_name in ["lbl_dir", "lbl_cat_pdf", "lbl_cat_conv", "lbl_cat_img", "lbl_auto_open_desc", "lbl_scrub_desc"]:
            if hasattr(self, lbl_name):
                getattr(self, lbl_name).setStyleSheet(
                    f"color: {txt_sub}; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;"
                )
        for lbl_name in ["lbl_auto_open_title", "lbl_scrub_title", "lbl_beta_title"]:
            if hasattr(self, lbl_name):
                getattr(self, lbl_name).setStyleSheet(
                    f"color: {txt_title}; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;"
                )

        if hasattr(self, "switch_auto_open"):
            self.switch_auto_open.update()
        if hasattr(self, "chk_scrub_metadata"):
            self.chk_scrub_metadata.update()
        if hasattr(self, "chk_beta_features"):
            self.chk_beta_features.update()
