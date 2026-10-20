"""
Panel de Seguridad: Cifrar y Descifrar PDFs — v1.2.0-dev.
Color de herramienta: Ámbar (#EAB308). Contenedor QScrollArea responsivo y acciones post-procesado.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QFileDialog, QMessageBox,
    QFrame, QTabWidget, QCheckBox, QScrollArea
)
from PySide6.QtCore import Qt

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.security import encrypt_pdf, decrypt_pdf, is_encrypted
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, format_file_size
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style

ACCENT = TOOL_COLORS["security"]  # #EAB308 Ámbar


class SecurityPanel(QWidget):
    """Panel de cifrado y descifrado de PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._worker = None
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
        icon_title.setPixmap(get_icon("fa5s.lock", color=ACCENT).pixmap(26, 26))
        title = QLabel("Seguridad PDF")
        title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(title)
        header_row.addStretch()

        subtitle = QLabel("Protege tus documentos con cifrado AES-256 o elimina la protección existente.")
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

        # === Tabs: Cifrar / Descifrar ===
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setStyleSheet(f"""
            QTabBar::tab:selected {{
                color: {ACCENT};
                border-bottom: 2px solid {ACCENT};
                font-weight: 600;
            }}
        """)

        # -- Tab CIFRAR --
        encrypt_widget = QWidget()
        encrypt_layout = QVBoxLayout(encrypt_widget)
        encrypt_layout.setContentsMargins(16, 20, 16, 16)
        encrypt_layout.setSpacing(12)

        user_pw_label = QLabel("Contraseña de usuario (para abrir el PDF):")
        user_pw_label.setStyleSheet("background: transparent; border: none; color: #ABABAB; font-size: 9pt;")

        self.user_pw_input = QLineEdit()
        self.user_pw_input.setPlaceholderText("Contraseña para abrir el documento...")
        self.user_pw_input.setEchoMode(QLineEdit.EchoMode.Password)

        owner_pw_label = QLabel("Contraseña de propietario (opcional, para permisos):")
        owner_pw_label.setStyleSheet("background: transparent; border: none; color: #ABABAB; font-size: 9pt;")

        self.owner_pw_input = QLineEdit()
        self.owner_pw_input.setPlaceholderText("Dejar vacío para usar la misma contraseña de usuario...")
        self.owner_pw_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.show_pw_check = QCheckBox("Mostrar contraseñas")
        self.show_pw_check.toggled.connect(self._toggle_show_password)

        self.strength_label = QLabel("")
        self.strength_label.setStyleSheet("background: transparent; border: none; font-size: 9pt;")
        self.user_pw_input.textChanged.connect(self._update_strength)

        self.btn_encrypt = QPushButton("Cifrar PDF")
        self.btn_encrypt.setIcon(get_icon("fa5s.lock", color="#111113"))
        self.btn_encrypt.setMinimumHeight(44)
        self.btn_encrypt.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_encrypt.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: 1px solid {ACCENT};
                border-radius: 8px;
                color: #111113;
                font-weight: 700;
                font-size: 10pt;
            }}
            QPushButton:hover {{
                background-color: #FACC15;
                border-color: #FFFFFF;
            }}
            QPushButton:disabled {{
                background-color: #2A2A2C;
                border-color: #333335;
                color: #555558;
            }}
        """)
        self.btn_encrypt.clicked.connect(self._start_encrypt)

        encrypt_layout.addWidget(user_pw_label)
        encrypt_layout.addWidget(self.user_pw_input)
        encrypt_layout.addWidget(owner_pw_label)
        encrypt_layout.addWidget(self.owner_pw_input)
        encrypt_layout.addWidget(self.show_pw_check)
        encrypt_layout.addWidget(self.strength_label)
        encrypt_layout.addStretch()
        encrypt_layout.addWidget(self.btn_encrypt)

        # -- Tab DESCIFRAR --
        decrypt_widget = QWidget()
        decrypt_layout = QVBoxLayout(decrypt_widget)
        decrypt_layout.setContentsMargins(16, 20, 16, 16)
        decrypt_layout.setSpacing(12)

        decrypt_info = QLabel(
            "Introduce la contraseña del PDF protegido para eliminar la protección permanentemente."
        )
        decrypt_info.setWordWrap(True)
        decrypt_info.setStyleSheet(
            f"background: #242426; border: 1px solid {ACCENT}66; border-radius: 8px; "
            "padding: 12px; color: #ABABAB; font-size: 9pt;"
        )

        pw_label = QLabel("Contraseña del PDF:")
        pw_label.setStyleSheet("background: transparent; border: none; color: #ABABAB; font-size: 9pt;")

        self.decrypt_pw_input = QLineEdit()
        self.decrypt_pw_input.setPlaceholderText("Introduce la contraseña para desbloquear...")
        self.decrypt_pw_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.show_decrypt_pw_check = QCheckBox("Mostrar contraseña")
        self.show_decrypt_pw_check.toggled.connect(
            lambda checked: self.decrypt_pw_input.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
        )

        self.btn_decrypt = QPushButton("Desbloquear PDF")
        self.btn_decrypt.setIcon(get_icon("fa5s.unlock", color="#111113"))
        self.btn_decrypt.setMinimumHeight(44)
        self.btn_decrypt.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_decrypt.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                border: 1px solid {ACCENT};
                border-radius: 8px;
                color: #111113;
                font-weight: 700;
                font-size: 10pt;
            }}
            QPushButton:hover {{
                background-color: #FACC15;
                border-color: #FFFFFF;
            }}
            QPushButton:disabled {{
                background-color: #2A2A2C;
                border-color: #333335;
                color: #555558;
            }}
        """)
        self.btn_decrypt.clicked.connect(self._start_decrypt)

        decrypt_layout.addWidget(decrypt_info)
        decrypt_layout.addSpacing(6)
        decrypt_layout.addWidget(pw_label)
        decrypt_layout.addWidget(self.decrypt_pw_input)
        decrypt_layout.addWidget(self.show_decrypt_pw_check)
        decrypt_layout.addStretch()
        decrypt_layout.addWidget(self.btn_decrypt)

        self.tabs.addTab(encrypt_widget, get_icon("fa5s.lock", color=ACCENT), "Cifrar")
        self.tabs.addTab(decrypt_widget, get_icon("fa5s.unlock", color=ACCENT), "Descifrar")
        layout.addWidget(self.tabs)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="security")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _load_file(self, filepaths: list):
        if not filepaths:
            return
        fp = filepaths[0]
        valid, error = validate_pdf_file(fp)
        if not valid:
            QMessageBox.warning(self, "Archivo inválido", error)
            return

        self._current_file = fp
        size = os.path.getsize(fp)
        encrypted = is_encrypted(fp)
        enc_badge = " [PROTEGIDO]" if encrypted else " [Sin protección]"
        self.file_info_label.setText(
            f"{os.path.basename(fp)}  •  {format_file_size(size)}{enc_badge}"
        )
        self.drop_zone.set_status_text(os.path.basename(fp))

        if encrypted:
            self.tabs.setCurrentIndex(1)
        else:
            self.tabs.setCurrentIndex(0)

    def _toggle_show_password(self, checked: bool):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.user_pw_input.setEchoMode(mode)
        self.owner_pw_input.setEchoMode(mode)

    def _update_strength(self, text: str):
        if not text:
            self.strength_label.setText("")
            return
        score = 0
        if len(text) >= 8:  score += 1
        if len(text) >= 12: score += 1
        if any(c.isupper() for c in text): score += 1
        if any(c.isdigit() for c in text): score += 1
        if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in text): score += 1

        levels = [
            (1, "Muy débil", "#EF4444"),
            (2, "Débil", "#F97316"),
            (3, "Moderada", "#EAB308"),
            (4, "Fuerte", "#10B981"),
            (5, "Muy fuerte", "#10B981"),
        ]
        for min_score, label, color in levels:
            if score <= min_score:
                self.strength_label.setText(f"Fortaleza: {label}")
                self.strength_label.setStyleSheet(
                    f"background: transparent; border: none; font-size: 9pt; color: {color};"
                )
                break

    def _start_encrypt(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        user_pw = self.user_pw_input.text()
        if not user_pw:
            QMessageBox.warning(self, "Sin contraseña", "Ingresa una contraseña de usuario.")
            return

        owner_pw = self.owner_pw_input.text() or None

        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, f"cifrado_{os.path.basename(self._current_file)}")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF cifrado",
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not output_path:
            return

        self.progress_panel.start("Cifrando PDF...", output_path=output_path, input_path=self._current_file, tool_id="security")
        self.btn_encrypt.setEnabled(False)

        self._worker = PDFWorker(
            encrypt_pdf, self._current_file, output_path, user_pw, owner_pw
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _start_decrypt(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        password = self.decrypt_pw_input.text()
        if not password:
            QMessageBox.warning(self, "Sin contraseña", "Ingresa la contraseña del PDF.")
            return

        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, f"desbloqueado_{os.path.basename(self._current_file)}")

        output_path, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF desbloqueado",
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not output_path:
            return

        self.progress_panel.start("Desbloqueando PDF...", output_path=output_path, input_path=self._current_file, tool_id="security")
        self.btn_decrypt.setEnabled(False)

        self._worker = PDFWorker(
            decrypt_pdf, self._current_file, output_path, password
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_encrypt.setEnabled(True)
        self.btn_decrypt.setEnabled(True)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
            self.progress_panel.reset()
            self.btn_encrypt.setEnabled(True)
            self.btn_decrypt.setEnabled(True)
