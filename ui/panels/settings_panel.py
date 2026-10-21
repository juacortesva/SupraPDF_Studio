"""
Panel de Configuración Centralizado para SupraPDF Studio (v1.0.0 "Verdant").
Permite personalizar y persistir preferencias del usuario en 'config/user_settings.json':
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
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style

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

        if self.isChecked():
            track_color = QColor("#22C55E")
            border_color = QColor("#16A34A")
            knob_x = rect.right() - rect.height() + 2
        else:
            track_color = QColor("#27272A")
            border_color = QColor("#3F3F46")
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


class SettingsPanel(QWidget):
    """Panel de Configuración y Preferencias Persistentes de PrivatePDF Pro."""

    settings_saved = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._hide_toast)

        self._setup_ui()
        self.load_from_manager()

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(16)

        # === Encabezado ===
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.sliders-h", color=ACCENT).pixmap(26, 26))
        title = QLabel("Configuración y Preferencias")
        title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(title)
        header_row.addStretch()

        self.btn_restore_defaults = QPushButton("Restaurar Valores por Defecto")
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

        subtitle = QLabel(
            "Personaliza el directorio de salida, márgenes de conversión, compresión predeterminada y políticas de privacidad. "
            "Los cambios se almacenan localmente en config/user_settings.json."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;")
        layout.addWidget(subtitle)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(sep)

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
        self.lbl_toast = QLabel("Preferencias guardadas exitosamente en config/user_settings.json")
        self.lbl_toast.setStyleSheet(
            "color: #22C55E; font-size: 9.5pt; font-weight: 700; background: transparent; border: none;"
        )
        toast_layout.addWidget(toast_icon)
        toast_layout.addWidget(self.lbl_toast, 1)
        self.toast_banner.hide()
        layout.addWidget(self.toast_banner)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 1: RUTAS Y ARCHIVOS
        # ══════════════════════════════════════════════════════════════════════
        sec_paths = self._create_section_card(
            "fa5s.folder-open",
            "Rutas y Gestión de Archivos",
            "Define dónde se guardarán tus documentos procesados y el comportamiento posterior a la exportación."
        )
        sec_paths_layout = sec_paths.layout()

        # Selector de Modo de Guardado: Única vs Por Categoría
        lbl_mode = QLabel("Modo de organización de carpetas:")
        lbl_mode.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        sec_paths_layout.addWidget(lbl_mode)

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

        self.radio_mode_single = QRadioButton("Carpeta Única General")
        self.radio_mode_single.setStyleSheet(radio_style)
        self.radio_mode_single.setCursor(Qt.CursorShape.PointingHandCursor)

        self.radio_mode_category = QRadioButton("Carpetas Personalizadas por Categoría")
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

        lbl_dir = QLabel("Carpeta general de salida (output_directory):")
        lbl_dir.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        single_dir_layout.addWidget(lbl_dir)

        dir_row, self.input_output_dir = self._create_dir_picker_row(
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
        lbl_cat_pdf = QLabel("Documentos PDF (Unir, Dividir, Comprimir, Seguridad, Organizar):")
        lbl_cat_pdf.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        cat_dirs_layout.addWidget(lbl_cat_pdf)
        row_pdf, self.input_cat_pdf = self._create_dir_picker_row(
            "Ruta para PDFs...", self._browse_cat_pdf
        )
        cat_dirs_layout.addLayout(row_pdf)

        # Categoría 2: Conversiones
        lbl_cat_conv = QLabel("Conversiones a Office (Word .docx, Excel .xlsx, PowerPoint .pptx):")
        lbl_cat_conv.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        cat_dirs_layout.addWidget(lbl_cat_conv)
        row_conv, self.input_cat_conv = self._create_dir_picker_row(
            "Ruta para Conversiones...", self._browse_cat_conv
        )
        cat_dirs_layout.addLayout(row_conv)

        # Categoría 3: Imágenes
        lbl_cat_img = QLabel("Imágenes Extraídas y Convertidas (PNG, JPG):")
        lbl_cat_img.setStyleSheet("color: #94A3B8; font-size: 8.5pt; font-weight: 500; background: transparent; border: none;")
        cat_dirs_layout.addWidget(lbl_cat_img)
        row_img, self.input_cat_img = self._create_dir_picker_row(
            "Ruta para Imágenes...", self._browse_cat_img
        )
        cat_dirs_layout.addLayout(row_img)

        sec_paths_layout.addWidget(self.category_dirs_container)

        # Switch estilo iOS/Fluent: auto_open_output
        auto_open_row = QHBoxLayout()
        auto_open_row.setContentsMargins(0, 6, 0, 0)
        auto_open_text_box = QVBoxLayout()
        auto_open_text_box.setSpacing(2)
        lbl_auto_open_title = QLabel("Abrir carpeta o archivo automáticamente al terminar")
        lbl_auto_open_title.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        lbl_auto_open_desc = QLabel("Muestra o abre el documento generado inmediatamente después de completar cualquier operación.")
        lbl_auto_open_desc.setStyleSheet("color: #94A3B8; font-size: 8.5pt; background: transparent; border: none;")
        auto_open_text_box.addWidget(lbl_auto_open_title)
        auto_open_text_box.addWidget(lbl_auto_open_desc)

        self.switch_auto_open = FluentToggleSwitch(self, checked=True)
        auto_open_row.addLayout(auto_open_text_box, 1)
        auto_open_row.addWidget(self.switch_auto_open)
        sec_paths_layout.addLayout(auto_open_row)

        layout.addWidget(sec_paths)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 2: CONVERSIÓN, IMÁGENES Y COMPRESIÓN
        # ══════════════════════════════════════════════════════════════════════
        sec_conv = self._create_section_card(
            "fa5s.exchange-alt",
            "Conversión, Imágenes y Compresión",
            "Ajusta los márgenes al consolidar imágenes a PDF, el formato de hoja estándar y la compresión por defecto."
        )
        sec_conv_layout = sec_conv.layout()

        combo_style = """
            QComboBox {
                background-color: #121215;
                border: 1px solid #27272A;
                border-radius: 7px;
                color: #FFFFFF;
                font-size: 9.5pt;
                padding: 6px 12px;
                min-height: 24px;
            }
            QComboBox:hover, QComboBox:focus {
                border-color: #22C55E;
            }
            QComboBox QAbstractItemView {
                background-color: #18181B;
                border: 1px solid #22C55E;
                color: #FFFFFF;
                selection-background-color: #143D2A;
                selection-color: #22C55E;
            }
        """

        # 1. Márgenes de Imagen a PDF
        row_margin = QHBoxLayout()
        lbl_margin = QLabel("Márgenes al convertir Imagen → PDF:")
        lbl_margin.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.combo_margin = QComboBox()
        self.combo_margin.setStyleSheet(combo_style)
        self.combo_margin.addItem("Sin Margen (0 mm — Sangrado completo)", "none")
        self.combo_margin.addItem("Estándar (10 mm — Marco equilibrado)", "small")
        self.combo_margin.addItem("Amplio (20 mm — Estilo editorial)", "large")
        row_margin.addWidget(lbl_margin, 1)
        row_margin.addWidget(self.combo_margin, 1)
        sec_conv_layout.addLayout(row_margin)

        # 2. Tamaño de hoja predeterminado
        row_psize = QHBoxLayout()
        lbl_psize = QLabel("Tamaño de página predeterminado:")
        lbl_psize.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.combo_page_size = QComboBox()
        self.combo_page_size.setStyleSheet(combo_style)
        self.combo_page_size.addItem("A4 Estándar (210 × 297 mm)", "A4")
        self.combo_page_size.addItem("Carta / Letter (216 × 279 mm)", "Letter")
        self.combo_page_size.addItem("Ajustar a la Imagen (Fit_Image)", "Fit_Image")
        row_psize.addWidget(lbl_psize, 1)
        row_psize.addWidget(self.combo_page_size, 1)
        sec_conv_layout.addLayout(row_psize)

        # 3. Nivel de compresión predeterminado
        row_comp = QHBoxLayout()
        lbl_comp = QLabel("Nivel de compresión predeterminado:")
        lbl_comp.setStyleSheet("color: #E2E8F0; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        self.combo_compression = QComboBox()
        self.combo_compression.setStyleSheet(combo_style)
        self.combo_compression.addItem("Media / Balanceada (Óptima relación calidad-peso)", "medium")
        self.combo_compression.addItem("Alta Compresión (Tamaño mínimo para correo/web)", "high")
        self.combo_compression.addItem("Sin Pérdida / Lossless (Máxima fidelidad visual)", "lossless")
        row_comp.addWidget(lbl_comp, 1)
        row_comp.addWidget(self.combo_compression, 1)
        sec_conv_layout.addLayout(row_comp)

        layout.addWidget(sec_conv)

        # ══════════════════════════════════════════════════════════════════════
        # SECCIÓN 3: SEGURIDAD Y PRIVACIDAD
        # ══════════════════════════════════════════════════════════════════════
        sec_priv = self._create_section_card(
            "fa5s.user-shield",
            "Seguridad y Privacidad (Zero-Exfiltration)",
            "Protege tu identidad eliminando rastros de autoría y metadatos ocultos en cada exportación."
        )
        sec_priv_layout = sec_priv.layout()

        scrub_row = QHBoxLayout()
        scrub_text_box = QVBoxLayout()
        scrub_text_box.setSpacing(2)
        lbl_scrub_title = QLabel("Autodestrucción automática de metadatos al exportar (auto_scrub_metadata)")
        lbl_scrub_title.setStyleSheet("color: #FFFFFF; font-size: 9.5pt; font-weight: 600; background: transparent; border: none;")
        lbl_scrub_desc = QLabel(
            "Limpia automáticamente Autor, Creador, Productor, Fechas de modificación y árbol XMP en todos los PDFs generados."
        )
        lbl_scrub_desc.setWordWrap(True)
        lbl_scrub_desc.setStyleSheet("color: #94A3B8; font-size: 8.5pt; background: transparent; border: none;")
        scrub_text_box.addWidget(lbl_scrub_title)
        scrub_text_box.addWidget(lbl_scrub_desc)

        self.chk_scrub_metadata = FluentToggleSwitch(self, checked=False)
        scrub_row.addLayout(scrub_text_box, 1)
        scrub_row.addWidget(self.chk_scrub_metadata)
        sec_priv_layout.addLayout(scrub_row)

        layout.addWidget(sec_priv)

        # ══════════════════════════════════════════════════════════════════════
        # BOTÓN GUARDAR PREFERENCIAS
        # ══════════════════════════════════════════════════════════════════════
        btn_row = QHBoxLayout()
        self.lbl_config_file = QLabel(f"Archivo de configuración: {settings_manager.config_path}")
        self.lbl_config_file.setStyleSheet("color: #64748B; font-size: 8pt; background: transparent; border: none;")
        btn_row.addWidget(self.lbl_config_file, 1)

        self.btn_save = QPushButton("Guardar Preferencias")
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

    def _create_section_card(self, icon_name: str, title_text: str, desc_text: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #18181B;
                border: 1px solid #27272A;
                border-radius: 12px;
            }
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

        return card

    def _create_dir_picker_row(self, placeholder: str, browse_slot):
        """Crea una fila estilizada de QLineEdit y botón 'Examinar...'."""
        row = QHBoxLayout()
        row.setSpacing(10)
        row.setContentsMargins(0, 4, 0, 4)
        row.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setMinimumHeight(36)
        line_edit.setStyleSheet("""
            QLineEdit {
                background-color: #121215;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13px;
                padding: 6px 12px;
            }
            QLineEdit:focus {
                border: 1.5px solid #22C55E;
            }
        """)
        btn_browse = QPushButton("Examinar...")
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
        return row, line_edit

    def _on_output_mode_changed(self):
        is_single = self.radio_mode_single.isChecked()
        self.single_dir_container.setVisible(is_single)
        self.category_dirs_container.setVisible(not is_single)

    def _browse_output_directory(self):
        current_dir = self.input_output_dir.text().strip() or settings_manager.output_directory
        chosen = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta predeterminada de salida", current_dir
        )
        if chosen:
            self.input_output_dir.setText(os.path.normpath(chosen))

    def _browse_cat_pdf(self):
        current_dir = self.input_cat_pdf.text().strip() or settings_manager.category_pdf_dir
        chosen = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta para Documentos PDF", current_dir
        )
        if chosen:
            self.input_cat_pdf.setText(os.path.normpath(chosen))

    def _browse_cat_conv(self):
        current_dir = self.input_cat_conv.text().strip() or settings_manager.category_conversion_dir
        chosen = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta para Conversiones Office", current_dir
        )
        if chosen:
            self.input_cat_conv.setText(os.path.normpath(chosen))

    def _browse_cat_img(self):
        current_dir = self.input_cat_img.text().strip() or settings_manager.category_image_dir
        chosen = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta para Imágenes", current_dir
        )
        if chosen:
            self.input_cat_img.setText(os.path.normpath(chosen))

    def load_from_manager(self):
        """Sincroniza los controles visuales con los valores actuales de SettingsManager."""
        data = settings_manager.load()
        cat_defaults = get_default_category_dirs()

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

        updated = {
            "output_mode": out_mode,
            "output_directory": out_dir,
            "category_pdf_dir": cat_pdf,
            "category_conversion_dir": cat_conv,
            "category_image_dir": cat_img,
            "auto_open_output": bool(self.switch_auto_open.isChecked()),
            "image_to_pdf_margin": self.combo_margin.currentData() or "none",
            "default_page_size": self.combo_page_size.currentData() or "A4",
            "auto_scrub_metadata": bool(self.chk_scrub_metadata.isChecked()),
            "default_compression_ratio": self.combo_compression.currentData() or "medium",
        }
        settings_manager.update(updated, save_now=True)
        self.settings_saved.emit(updated)
        self._show_toast("✓ Preferencias guardadas correctamente en config/user_settings.json")

    def _on_restore_defaults(self):
        settings_manager.reset_defaults()
        self.load_from_manager()
        self.settings_saved.emit(settings_manager.get_all())
        self._show_toast("✓ Valores predeterminados restaurados y guardados en config/user_settings.json")

    def _show_toast(self, message: str):
        self.lbl_toast.setText(message)
        self.toast_banner.show()
        self._toast_timer.start(4000)

    def _hide_toast(self):
        self.toast_banner.hide()
