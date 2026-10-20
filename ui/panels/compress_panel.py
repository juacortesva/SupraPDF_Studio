"""
Panel de Compresión de PDFs — v1.2.0-dev.
Color de herramienta: Rojo (#EF4444). Contenedor QScrollArea responsivo y acciones post-procesado.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QRadioButton, QButtonGroup,
    QFileDialog, QMessageBox, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.compressor import compress_pdf, COMPRESSION_PROFILES
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, format_file_size
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style

ACCENT = TOOL_COLORS["compress"]  # #EF4444 Rojo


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
            "max": ("fa5s.compress", "#EF4444"),
            "balanced": ("fa5s.balance-scale", "#F97316"),
            "quality": ("fa5s.gem", "#10B981")
        }
        icon_name, icon_color = icons.get(self.key, ("fa5s.file-pdf", ACCENT))
        icon_label = QLabel()
        icon_label.setPixmap(get_icon(icon_name, color=icon_color).pixmap(24, 24))
        icon_label.setFixedWidth(36)
        icon_label.setStyleSheet("background: transparent; border: none;")

        # Texto
        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        name_label = QLabel(profile["label"])
        name_label.setStyleSheet(
            "background: transparent; border: none; font-size: 11pt; font-weight: 600; color: #FFFFFF;"
        )

        desc_label = QLabel(profile["description"])
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(
            "background: transparent; border: none; font-size: 9pt; color: #ABABAB;"
        )

        text_col.addWidget(name_label)
        text_col.addWidget(desc_label)

        layout.addWidget(self.radio)
        layout.addWidget(icon_label)
        layout.addLayout(text_col, 1)

    def _apply_style(self, selected: bool):
        if selected:
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: #362022;
                    border: 1px solid {ACCENT};
                    border-radius: 12px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: #2C2C2E;
                    border: 1px solid #3D3D3F;
                    border-radius: 12px;
                }}
                QWidget:hover {{
                    border-color: {ACCENT}88;
                }}
            """)

    def set_selected(self, selected: bool):
        self._selected = selected
        self.radio.setChecked(selected)
        self._apply_style(selected)

    def mousePressEvent(self, event):
        self.radio.setChecked(True)

    def is_selected(self) -> bool:
        return self.radio.isChecked()


class CompressPanel(QWidget):
    """Panel para comprimir PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._worker = None
        self._profile_cards: list[ProfileCard] = []
        self._setup_ui()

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
        title = QLabel("Comprimir PDF")
        title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(title)
        header_row.addStretch()

        subtitle = QLabel("Reduce el tamaño de tus PDFs manteniendo la máxima calidad posible.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(
            "font-size: 9.5pt; color: #ABABAB; background: transparent; border: none;"
        )
        layout.addLayout(header_row)
        layout.addWidget(subtitle)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {ACCENT}55; max-height: 1px;")
        layout.addWidget(sep)

        # === Zona de Drop ===
        self.drop_zone = DropZone(self, single_file=True, accent_color=ACCENT)
        self.drop_zone.files_dropped.connect(self._load_file)
        layout.addWidget(self.drop_zone)

        # Info del archivo
        self.file_info_label = QLabel("Ningún archivo seleccionado")
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Perfiles de compresión ===
        profiles_label = QLabel("Nivel de compresión:")
        profiles_label.setStyleSheet(
            "color: #ABABAB; font-weight: 600; font-size: 9pt; background: transparent; border: none;"
        )
        layout.addWidget(profiles_label)

        self.radio_group = QButtonGroup(self)

        for i, (key, profile) in enumerate(COMPRESSION_PROFILES.items()):
            card = ProfileCard(key, profile, self)
            self.radio_group.addButton(card.radio, i)
            card.radio.toggled.connect(lambda checked, c=card: self._on_profile_toggled(c, checked))
            self._profile_cards.append(card)
            layout.addWidget(card)

        self._profile_cards[1].set_selected(True)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="compress")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        # === Botón de acción ===
        action_row = QHBoxLayout()
        action_row.addStretch()

        self.btn_compress = QPushButton("Comprimir PDF")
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

        self._current_file = fp
        size = os.path.getsize(fp)
        self.file_info_label.setText(
            f"{os.path.basename(fp)}  •  {format_file_size(size)}"
        )
        self.drop_zone.set_status_text(os.path.basename(fp))

    def _get_selected_profile(self) -> str:
        keys = list(COMPRESSION_PROFILES.keys())
        for i, card in enumerate(self._profile_cards):
            if card.radio.isChecked():
                return keys[i]
        return "balanced"

    def _start_compress(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, f"comprimido_{os.path.basename(self._current_file)}")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF comprimido",
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not output_path:
            return

        profile = self._get_selected_profile()

        self.progress_panel.start("Comprimiendo PDF...", output_path=output_path, input_path=self._current_file, tool_id="compress")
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
