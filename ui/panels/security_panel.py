"""
Panel de Seguridad: Cifrar y Descifrar PDFs — v0.5.0-dev.
Color de herramienta: Verde Verdant (#22C55E). Incluye nombramiento inteligente de salida y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QMessageBox,
    QFrame, QTabWidget, QCheckBox, QScrollArea,
    QComboBox, QSpinBox, QDoubleSpinBox, QSizePolicy
)
from PySide6.QtCore import Qt

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.security import encrypt_pdf, decrypt_pdf, is_encrypted
from core.pdf_repair import repair_pdf
from core.watermark_engine import apply_text_watermark
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, format_file_size
from utils.theme import get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS["security"]  # #22C55E Verde Verdant


class SecurityPanel(QWidget):
    """Panel de cifrado y descifrado de PDFs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._worker = None
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de seguridad al cambiar de idioma."""
        self.lbl_title.setText(tr("panels.security.title", "Seguridad AES-256"))
        self.lbl_subtitle.setText(tr("panels.security.subtitle", "Protege con contraseña o remueve restricciones de seguridad."))

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del panel de seguridad según el tema activo."""
        is_light = mode == "light"
        sub_col = "#4B5563" if is_light else "#94A3B8"
        sep_col = "#CBD5E1" if is_light else "#27272A"
        lbl_col = "#374151" if is_light else "#94A3B8"
        inp_bg = "#FFFFFF" if is_light else "#18181B"
        inp_bdr = "#CBD5E1" if is_light else "#27272A"
        inp_txt = "#111827" if is_light else "#FFFFFF"

        self.lbl_subtitle.setStyleSheet(
            f"font-size: 9.5pt; color: {sub_col}; background: transparent; border: none;"
        )
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        if hasattr(self, "decrypt_info"):
            bg_dec = "#F8FAFC" if is_light else "#242628"
            bdr_dec = "#CBD5E1" if is_light else "#27272A"
            txt_dec = "#111827" if is_light else "#94A3B8"
            info_style = f"background: {bg_dec}; border: 1px solid {bdr_dec}; border-radius: 8px; padding: 12px; color: {txt_dec}; font-size: 9pt;"
            self.decrypt_info.setStyleSheet(info_style)
            if hasattr(self, "watermark_info"):
                self.watermark_info.setStyleSheet(info_style)
            if hasattr(self, "repair_info"):
                self.repair_info.setStyleSheet(info_style)
        for lbl_attr in ("user_pw_label", "owner_pw_label", "pw_label"):
            if hasattr(self, lbl_attr):
                getattr(self, lbl_attr).setStyleSheet(
                    f"background: transparent; border: none; color: {lbl_col}; font-size: 9pt;"
                )
        for inp_attr in ("user_pw_input", "owner_pw_input", "decrypt_pw_input"):
            if hasattr(self, inp_attr):
                getattr(self, inp_attr).setStyleSheet(f"""
                    QLineEdit {{
                        background-color: {inp_bg};
                        border: 1px solid {inp_bdr};
                        border-radius: 6px;
                        color: {inp_txt};
                        padding: 6px 10px;
                    }}
                    QLineEdit:focus {{
                        border: 1.5px solid {ACCENT};
                    }}
                """)

    def _setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.container = QWidget()
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(14)

        # === Encabezado ===
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        icon_title = QLabel()
        icon_title.setPixmap(get_icon("fa5s.lock", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.security.title", "Seguridad PDF"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.lbl_subtitle = QLabel(tr("panels.security.subtitle", "Protege tus documentos con cifrado AES-256 o elimina la protección existente."))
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
        self.file_info_label = QLabel("Ningún archivo seleccionado")
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Nombramiento inteligente de archivo de salida ===
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Protegido.pdf",
            default_ext=".pdf",
            label_text="Nombre del PDF resultante:",
            parent=self
        )
        self.output_name_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.output_name_bar.enter_pressed.connect(self._trigger_active_tab_action)
        layout.addWidget(self.output_name_bar)

        # === Tabs: Cifrar / Descifrar ===
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setMinimumHeight(300)
        self.tabs.setStyleSheet(f"""
            QTabBar::tab:selected {{
                color: {ACCENT};
                border-bottom: 2px solid {ACCENT};
                font-weight: 600;
            }}
        """)
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # -- Tab CIFRAR --
        encrypt_widget = QWidget()
        encrypt_layout = QVBoxLayout(encrypt_widget)
        encrypt_layout.setContentsMargins(16, 20, 16, 16)
        encrypt_layout.setSpacing(12)

        user_pw_label = QLabel("Contraseña de usuario (para abrir el PDF):")
        user_pw_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.user_pw_label = user_pw_label

        self.user_pw_input = QLineEdit()
        self.user_pw_input.setPlaceholderText("Contraseña para abrir el documento...")
        self.user_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.user_pw_input.returnPressed.connect(self._start_encrypt)

        owner_pw_label = QLabel("Contraseña de propietario (opcional, para permisos):")
        owner_pw_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.owner_pw_label = owner_pw_label

        self.owner_pw_input = QLineEdit()
        self.owner_pw_input.setPlaceholderText("Dejar vacío para usar la misma contraseña de usuario...")
        self.owner_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.owner_pw_input.returnPressed.connect(self._start_encrypt)

        self.show_pw_check = QCheckBox("Mostrar contraseñas")
        self.show_pw_check.toggled.connect(self._toggle_show_password)

        self.strength_label = QLabel("")
        self.strength_label.setStyleSheet("background: transparent; border: none; font-size: 9pt;")
        self.user_pw_input.textChanged.connect(self._update_strength)

        self.btn_encrypt = QPushButton("Cifrar PDF")
        self.btn_encrypt.setIcon(get_icon("fa5s.lock", color="#FFFFFF"))
        self.btn_encrypt.setMinimumHeight(44)
        self.btn_encrypt.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_encrypt.setStyleSheet(get_accent_button_style(ACCENT))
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

        self.decrypt_info = QLabel(
            "Introduce la contraseña del PDF protegido para eliminar la protección permanentemente."
        )
        self.decrypt_info.setWordWrap(True)
        self.decrypt_info.setStyleSheet(
            "background: #242628; border: 1px solid #27272A; border-radius: 8px; "
            "padding: 12px; color: #94A3B8; font-size: 9pt;"
        )

        pw_label = QLabel("Contraseña del PDF:")
        pw_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.pw_label = pw_label

        self.decrypt_pw_input = QLineEdit()
        self.decrypt_pw_input.setPlaceholderText("Introduce la contraseña para desbloquear...")
        self.decrypt_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.decrypt_pw_input.returnPressed.connect(self._start_decrypt)

        self.show_decrypt_pw_check = QCheckBox("Mostrar contraseña")
        self.show_decrypt_pw_check.toggled.connect(
            lambda checked: self.decrypt_pw_input.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
        )

        self.btn_decrypt = QPushButton("Desbloquear PDF")
        self.btn_decrypt.setIcon(get_icon("fa5s.unlock", color="#FFFFFF"))
        self.btn_decrypt.setMinimumHeight(44)
        self.btn_decrypt.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_decrypt.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_decrypt.clicked.connect(self._start_decrypt)

        decrypt_layout.addWidget(self.decrypt_info)
        decrypt_layout.addSpacing(6)
        decrypt_layout.addWidget(pw_label)
        decrypt_layout.addWidget(self.decrypt_pw_input)
        decrypt_layout.addWidget(self.show_decrypt_pw_check)
        decrypt_layout.addStretch()
        decrypt_layout.addWidget(self.btn_decrypt)

        # -- Tab MARCA DE AGUA --
        watermark_widget = QWidget()
        wm_layout = QVBoxLayout(watermark_widget)
        wm_layout.setContentsMargins(16, 20, 16, 16)
        wm_layout.setSpacing(12)

        self.watermark_info = QLabel(
            "Estampa una marca de agua tipográfica con rotación y transparencia personalizada en cada página."
        )
        self.watermark_info.setWordWrap(True)
        self.watermark_info.setStyleSheet(
            "background: #242628; border: 1px solid #27272A; border-radius: 8px; "
            "padding: 12px; color: #94A3B8; font-size: 9pt;"
        )
        wm_layout.addWidget(self.watermark_info)

        wm_text_row = QHBoxLayout()
        wm_text_row.setSpacing(10)
        lbl_wmt = QLabel("Texto de marca de agua:")
        lbl_wmt.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.txt_watermark = QLineEdit("CONFIDENCIAL")
        self.txt_watermark.setPlaceholderText("Ej: CONFIDENCIAL, COPIA, BORRADOR...")
        wm_text_row.addWidget(lbl_wmt)
        wm_text_row.addWidget(self.txt_watermark, 1)
        wm_layout.addLayout(wm_text_row)

        wm_params_row = QHBoxLayout()
        wm_params_row.setSpacing(14)

        lbl_op = QLabel("Opacidad:")
        lbl_op.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.spin_wm_opacity = QDoubleSpinBox()
        self.spin_wm_opacity.setRange(0.05, 1.0)
        self.spin_wm_opacity.setSingleStep(0.05)
        self.spin_wm_opacity.setValue(0.25)

        lbl_rot = QLabel("Rotación:")
        lbl_rot.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.combo_wm_rotation = QComboBox()
        self.combo_wm_rotation.addItem("45° Diagonal", 45.0)
        self.combo_wm_rotation.addItem("0° Horizontal", 0.0)
        self.combo_wm_rotation.addItem("90° Vertical", 90.0)
        self.combo_wm_rotation.addItem("-45° Diagonal Inversa", -45.0)

        lbl_sz = QLabel("Tamaño:")
        lbl_sz.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.spin_wm_size = QSpinBox()
        self.spin_wm_size.setRange(10, 120)
        self.spin_wm_size.setValue(40)

        lbl_col = QLabel("Color:")
        lbl_col.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.combo_wm_color = QComboBox()
        self.combo_wm_color.addItem("Gris Suave", (0.5, 0.5, 0.5))
        self.combo_wm_color.addItem("Rojo Alerta", (0.937, 0.267, 0.267))
        self.combo_wm_color.addItem("Azul Corporativo", (0.231, 0.510, 0.965))
        self.combo_wm_color.addItem("Verde Verdant", (0.133, 0.773, 0.369))

        wm_params_row.addWidget(lbl_op)
        wm_params_row.addWidget(self.spin_wm_opacity)
        wm_params_row.addWidget(lbl_rot)
        wm_params_row.addWidget(self.combo_wm_rotation)
        wm_params_row.addWidget(lbl_sz)
        wm_params_row.addWidget(self.spin_wm_size)
        wm_params_row.addWidget(lbl_col)
        wm_params_row.addWidget(self.combo_wm_color)
        wm_params_row.addStretch()
        wm_layout.addLayout(wm_params_row)

        self.btn_watermark = QPushButton("Estampar Marca de Agua")
        self.btn_watermark.setIcon(get_icon("fa5s.stamp", color="#FFFFFF"))
        self.btn_watermark.setMinimumHeight(44)
        self.btn_watermark.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_watermark.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_watermark.clicked.connect(self._start_watermark)
        wm_layout.addStretch()
        wm_layout.addWidget(self.btn_watermark)

        # -- Tab REPARAR PDF --
        repair_widget = QWidget()
        repair_layout = QVBoxLayout(repair_widget)
        repair_layout.setContentsMargins(16, 20, 16, 16)
        repair_layout.setSpacing(14)

        self.repair_info = QLabel(
            "Sanea y rescata archivos PDF corruptos, dañados o con tablas XRef rotas mediante "
            "reconstrucción profunda y desfragmentación de objetos con pikepdf (recover=True)."
        )
        self.repair_info.setWordWrap(True)
        self.repair_info.setStyleSheet(
            "background: #242628; border: 1px solid #27272A; border-radius: 8px; "
            "padding: 12px; color: #94A3B8; font-size: 9pt;"
        )
        repair_layout.addWidget(self.repair_info)

        repair_features = QLabel(
            "• Recuperación de tablas XRef rotas o ausentes.\n"
            "• Saneamiento del árbol de páginas y referencias huérfanas.\n"
            "• Verificación de integridad post-reconstrucción."
        )
        repair_features.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 8.5pt; line-height: 1.4;")
        repair_layout.addWidget(repair_features)

        self.btn_repair = QPushButton("Reparar Documento PDF")
        self.btn_repair.setIcon(get_icon("fa5s.tools", color="#FFFFFF"))
        self.btn_repair.setMinimumHeight(44)
        self.btn_repair.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_repair.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_repair.clicked.connect(self._start_repair)
        repair_layout.addStretch()
        repair_layout.addWidget(self.btn_repair)

        self.tabs.addTab(encrypt_widget, get_icon("fa5s.lock", color=ACCENT), "Cifrar")
        self.tabs.addTab(decrypt_widget, get_icon("fa5s.unlock", color=ACCENT), "Descifrar")
        self.tabs.addTab(watermark_widget, get_icon("fa5s.stamp", color=ACCENT), "Marca de Agua")
        self.tabs.addTab(repair_widget, get_icon("fa5s.tools", color=ACCENT), "Reparar PDF")
        layout.addWidget(self.tabs)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="security")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        self.scroll.setWidget(self.container)
        outer_layout.addWidget(self.scroll)

    def _on_tab_changed(self, idx: int):
        stem = Path(self._current_file).stem if self._current_file else "Documento"
        if idx == 0:
            self.output_name_bar.set_suggested_name(f"{stem}_Protegido.pdf", ".pdf")
        elif idx == 1:
            self.output_name_bar.set_suggested_name(f"{stem}_Desbloqueado.pdf", ".pdf")
        elif idx == 2:
            self.output_name_bar.set_suggested_name(f"{stem}_MarcaAgua.pdf", ".pdf")
        else:
            self.output_name_bar.set_suggested_name(f"{stem}_Reparado.pdf", ".pdf")

    def _trigger_active_tab_action(self):
        idx = self.tabs.currentIndex()
        if idx == 0:
            self._start_encrypt()
        elif idx == 1:
            self._start_decrypt()
        elif idx == 2:
            self._start_watermark()
        else:
            self._start_repair()

    def _load_file(self, filepaths: list):
        if not filepaths:
            return
        fp = filepaths[0]
        valid, error = validate_pdf_file(fp)
        if not valid:
            QMessageBox.warning(self, "Archivo inválido", error)
            return

        self.progress_panel.reset()
        self.btn_encrypt.setEnabled(True)
        self.btn_decrypt.setEnabled(True)
        if hasattr(self, "btn_watermark"):
            self.btn_watermark.setEnabled(True)
        if hasattr(self, "btn_repair"):
            self.btn_repair.setEnabled(True)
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
            self._on_tab_changed(1)
        else:
            self.tabs.setCurrentIndex(0)
            self._on_tab_changed(0)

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
            (2, "Débil", "#EF4444"),
            (3, "Moderada", "#06B6D4"),
            (4, "Fuerte", "#22C55E"),
            (5, "Muy fuerte", "#22C55E"),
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
        output_path = self.output_name_bar.resolve_output_path(self._current_file)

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

        output_path = self.output_name_bar.resolve_output_path(self._current_file)

        self.progress_panel.start("Desbloqueando PDF...", output_path=output_path, input_path=self._current_file, tool_id="security")
        self.btn_decrypt.setEnabled(False)

        self._worker = PDFWorker(
            decrypt_pdf, self._current_file, output_path, password
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _start_watermark(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        text = self.txt_watermark.text().strip() or "CONFIDENCIAL"
        opacity = self.spin_wm_opacity.value()
        rotation = self.combo_wm_rotation.currentData() or 45.0
        font_size = self.spin_wm_size.value()
        color = self.combo_wm_color.currentData() or (0.5, 0.5, 0.5)

        output_path = self.output_name_bar.resolve_output_path(self._current_file)
        self.progress_panel.start("Estampando marca de agua...", output_path=output_path, input_path=self._current_file, tool_id="security")
        self.btn_watermark.setEnabled(False)

        self._worker = PDFWorker(
            apply_text_watermark,
            self._current_file,
            output_path,
            text,
            opacity,
            rotation,
            color,
            font_size
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _start_repair(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo PDF primero.")
            return

        output_path = self.output_name_bar.resolve_output_path(self._current_file)
        self.progress_panel.start("Reparando PDF dañado con pikepdf...", output_path=output_path, input_path=self._current_file, tool_id="security")
        self.btn_repair.setEnabled(False)

        def _do_repair(inp, out, progress_callback=None, status_callback=None):
            ok = repair_pdf(inp, out, progress_callback=progress_callback, status_callback=status_callback)
            if ok:
                return out
            raise RuntimeError("La reparación del archivo no pudo completarse.")

        self._worker = PDFWorker(
            _do_repair,
            self._current_file,
            output_path
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_encrypt.setEnabled(True)
        self.btn_decrypt.setEnabled(True)
        if hasattr(self, "btn_watermark"):
            self.btn_watermark.setEnabled(True)
        if hasattr(self, "btn_repair"):
            self.btn_repair.setEnabled(True)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
        self.progress_panel.reset()
        self.btn_encrypt.setEnabled(True)
        self.btn_decrypt.setEnabled(True)
        if hasattr(self, "btn_watermark"):
            self.btn_watermark.setEnabled(True)
        if hasattr(self, "btn_repair"):
            self.btn_repair.setEnabled(True)
