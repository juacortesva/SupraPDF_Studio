from __future__ import annotations
from ui.panels.base_panel import BasePanel
"""
Panel de Compresión de PDFs — v0.5.0-dev.
Color de herramienta: Verde Verdant (#22C55E). Incluye nombramiento inteligente de salida y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QRadioButton, QButtonGroup,
    QMessageBox, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.compressor import compress_pdf, COMPRESSION_PROFILES
from core.settings_manager import settings_manager
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, format_file_size
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS["compress"]  # #22C55E Verde Verdant


class ProfileCard(QWidget):
    """Tarjeta visual para un perfil de compresión."""

    def __init__(self, key: str, profile: dict, parent=None):
        super().__init__(parent)
        self.key = key
        self._selected = False

        self.setMinimumHeight(80)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui(profile)
        self._apply_style(False)

    def _setup_ui(self, profile: dict):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        # Radio
        self.radio = QRadioButton()
        self.radio.setStyleSheet(f"""
            QRadioButton::indicator {{ width: 18px; height: 18px; }}
            QRadioButton::indicator:checked {{
                background-color: {ACCENT};
                border-color: {ACCENT};
            }}
        """)

        # Icono vectorial
        icons = {
            "max": ("fa5s.compress", "#22C55E"),
            "balanced": ("fa5s.balance-scale", "#06B6D4"),
            "quality": ("fa5s.gem", "#22C55E")
        }
        icon_name, icon_color = icons.get(self.key, ("fa5s.file-pdf", ACCENT))
        icon_label = QLabel()
        icon_label.setPixmap(get_icon(icon_name, color=icon_color).pixmap(24, 24))
        icon_label.setFixedWidth(36)
        icon_label.setStyleSheet("background: transparent; border: none;")

        # Texto
        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        lbl = tr(f"panels.compress.profile_{self.key}_label", profile["label"])
        desc = tr(f"panels.compress.profile_{self.key}_desc", profile["description"])
        self.name_label = QLabel(lbl)
        self.name_label.setStyleSheet(
            "background: transparent; border: none; font-size: 11pt; font-weight: 600; color: #FFFFFF;"
        )

        self.desc_label = QLabel(desc)
        self.desc_label.setWordWrap(True)
        self.desc_label.setStyleSheet(
            "background: transparent; border: none; font-size: 9pt; color: #94A3B8;"
        )

        text_col.addWidget(self.name_label)
        text_col.addWidget(self.desc_label)

        layout.addWidget(self.radio)
        layout.addWidget(icon_label)
        layout.addLayout(text_col, 1)

    def _apply_style(self, selected: bool):
        mode = get_resolved_theme()
        if selected:
            bg_col = "#E8F5E9" if mode == "light" else "#143D2A"
            txt_col = "#0F172A" if mode == "light" else "#FFFFFF"
            desc_col = "#334155" if mode == "light" else "#CBD5E1"
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_col};
                    border: 1px solid {ACCENT};
                    border-radius: 12px;
                }}
            """)
        else:
            bg_col = "#FFFFFF" if mode == "light" else "#242628"
            bdr_col = "#CBD5E1" if mode == "light" else "#27272A"
            txt_col = "#0F172A" if mode == "light" else "#FFFFFF"
            desc_col = "#64748B" if mode == "light" else "#94A3B8"
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_col};
                    border: 1px solid {bdr_col};
                    border-radius: 12px;
                }}
                QWidget:hover {{
                    border-color: #22C55E;
                }}
            """)
        if hasattr(self, "name_label"):
            self.name_label.setStyleSheet(
                f"background: transparent; border: none; font-size: 11pt; font-weight: 600; color: {txt_col};"
            )
        if hasattr(self, "desc_label"):
            self.desc_label.setStyleSheet(
                f"background: transparent; border: none; font-size: 9pt; color: {desc_col};"
            )

    def update_theme(self, mode: str):
        self._apply_style(self.radio.isChecked())

    def retranslate_ui(self):
        lbl = tr(f"panels.compress.profile_{self.key}_label", COMPRESSION_PROFILES[self.key]["label"])
        desc = tr(f"panels.compress.profile_{self.key}_desc", COMPRESSION_PROFILES[self.key]["description"])
        self.name_label.setText(lbl)
        self.desc_label.setText(desc)

    def set_selected(self, selected: bool):
        self._selected = selected
        self.radio.setChecked(selected)
        self._apply_style(selected)

    def mousePressEvent(self, event):
        self.radio.setChecked(True)

    def is_selected(self) -> bool:
        return self.radio.isChecked()


class CompressPanel(BasePanel):
    """Panel para comprimir PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._worker = None
        self._profile_cards: list[ProfileCard] = []
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de compresión al cambiar el idioma."""
        self.lbl_title.setText(tr("panels.compress.title", "Comprimir PDF"))
        self.lbl_subtitle.setText(tr("panels.compress.subtitle", "Reduce el tamaño de tus PDFs manteniendo la máxima calidad posible."))
        self.btn_compress.setText(tr("buttons.compress_document", "Comprimir Documento"))
        if hasattr(self, "profiles_label"):
            self.profiles_label.setText(tr("panels.compress.level_label", "Nivel de compresión:"))
        if not self._current_file and hasattr(self, "file_info_label"):
            self.file_info_label.setText(tr("panels.compress.no_file", "Ningún archivo seleccionado"))
        for card in self._profile_cards:
            card.retranslate_ui()

    def update_theme(self, mode: str):
        """Actualiza estilos visuales según el tema activo."""
        if mode == "light":
            self.lbl_subtitle.setStyleSheet(
                "font-size: 9.5pt; color: #64748B; background: transparent; border: none;"
            )
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #E2E8F0; max-height: 1px; border: none;")
            if hasattr(self, "profiles_label"):
                self.profiles_label.setStyleSheet(
                    "color: #475569; font-weight: 600; font-size: 9pt; background: transparent; border: none;"
                )
        else:
            self.lbl_subtitle.setStyleSheet(
                "font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;"
            )
            if hasattr(self, "sep"):
                self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
            if hasattr(self, "profiles_label"):
                self.profiles_label.setStyleSheet(
                    "color: #94A3B8; font-weight: 600; font-size: 9pt; background: transparent; border: none;"
                )
        for card in self._profile_cards:
            card.update_theme(mode)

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
        layout.setSpacing(14)

        # === Encabezado ===
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.compress-arrows-alt", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.compress.title", "Comprimir PDF"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.lbl_subtitle = QLabel(tr("panels.compress.subtitle", "Reduce el tamaño de tus PDFs manteniendo la máxima calidad posible."))
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;"
        )
        layout.addLayout(header_row)
        layout.addWidget(self.lbl_subtitle)

        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(self.sep)

        # === Zona de Drop ===
        self.drop_zone = DropZone(self, single_file=True, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        # Info del archivo
        self.file_info_label = QLabel(tr("panels.compress.no_file", "Ningún archivo seleccionado"))
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Perfiles de compresión ===
        self.profiles_label = QLabel(tr("panels.compress.level_label", "Nivel de compresión:"))
        self.profiles_label.setStyleSheet(
            "color: #94A3B8; font-weight: 600; font-size: 9pt; background: transparent; border: none;"
        )
        layout.addWidget(self.profiles_label)

        self.radio_group = QButtonGroup(self)

        for i, (key, profile) in enumerate(COMPRESSION_PROFILES.items()):
            card = ProfileCard(key, profile, self)
            self.radio_group.addButton(card.radio, i)
            card.radio.toggled.connect(lambda checked, c=card: self._on_profile_toggled(c, checked))
            self._profile_cards.append(card)
            layout.addWidget(card)

        self.apply_user_settings()

        # === Nombramiento inteligente de archivo de salida ===
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="PDF_Comprimido.pdf",
            default_ext=".pdf",
            label_text=tr("panels.compress.output_label", "Nombre del PDF comprimido:"),
            parent=self,
            category="pdf"
        )
        self.output_name_bar.enter_pressed.connect(self._start_compress)
        layout.addWidget(self.output_name_bar)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="compress")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        # === Botón de acción ===
        action_row = QHBoxLayout()
        action_row.addStretch()

        self.btn_compress = QPushButton(tr("buttons.compress_document", "Comprimir Documento"))
        self.btn_compress.setIcon(get_icon("fa5s.compress-arrows-alt", color="#FFFFFF"))
        self.btn_compress.setMinimumWidth(200)
        self.btn_compress.setMinimumHeight(44)
        self.btn_compress.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_compress.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_compress.clicked.connect(self._start_compress)

        action_row.addWidget(self.btn_compress)
        layout.addLayout(action_row)
        layout.addStretch()

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def apply_user_settings(self):
        """Selecciona el perfil de compresión predeterminado configurado en SettingsManager."""
        pref_key = settings_manager.get_compressor_profile_key()
        for card in self._profile_cards:
            if card.key == pref_key:
                card.set_selected(True)
                return
        if len(self._profile_cards) > 1:
            self._profile_cards[1].set_selected(True)

    def _on_profile_toggled(self, card: ProfileCard, checked: bool):
        for c in self._profile_cards:
            c._apply_style(c.radio.isChecked())

    def _load_file(self, filepaths: list):
        if not filepaths:
            return
        fp = filepaths[0]
        valid, error = validate_pdf_file(fp)
        if not valid:
            QMessageBox.warning(self, "Archivo inválido", error)
            return

        if error == "ENCRYPTED":
            QMessageBox.warning(
                self, "Documento Protegido",
                f"El archivo '{os.path.basename(fp)}' está protegido con contraseña.\n\n"
                "Para poder comprimirlo, primero retira la contraseña en la pestaña 'Seguridad'."
            )
            return

        self.progress_panel.reset()
        self.btn_compress.setEnabled(True)
        self._current_file = fp
        size = os.path.getsize(fp)
        self.file_info_label.setText(
            f"{os.path.basename(fp)}  •  {format_file_size(size)}"
        )
        self.drop_zone.set_status_text(os.path.basename(fp))
        self.output_name_bar.set_suggested_name(f"{Path(fp).stem}_Comprimido.pdf", ".pdf")

    def _get_selected_profile(self) -> str:
        keys = list(COMPRESSION_PROFILES.keys())
        for i, card in enumerate(self._profile_cards):
            if card.radio.isChecked():
                return keys[i]
        return "balanced"

    def _start_compress(self):
        if not self._current_file:
            QMessageBox.warning(self, tr("panels.compress.msg_no_file_title", "Sin archivo"), tr("panels.compress.msg_no_file_desc", "Selecciona un archivo PDF primero."))
            return

        output_path = self.output_name_bar.resolve_output_path(self._current_file)
        profile = self._get_selected_profile()

        self.progress_panel.start(tr("panels.compress.progress_title", "Comprimiendo PDF..."), output_path=output_path, input_path=self._current_file, tool_id="compress")
        self.btn_compress.setEnabled(False)

        self._worker = PDFWorker(
            compress_pdf,
            self._current_file, output_path, profile
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_compress.setEnabled(True)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
        self.progress_panel.reset()
        self.btn_compress.setEnabled(True)
