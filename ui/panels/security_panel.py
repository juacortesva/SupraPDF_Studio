from __future__ import annotations
"""
Panel de Seguridad: Cifrar y Descifrar PDFs — v0.5.0-dev.
Color de herramienta: Verde Verdant (#22C55E). Incluye nombramiento inteligente de salida y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QLineEdit, QMessageBox,
    QFrame, QTabWidget, QCheckBox, QScrollArea,
    QComboBox, QSpinBox, QDoubleSpinBox, QSlider, QSizePolicy
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QPainter, QColor, QPen, QIcon

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.security import encrypt_pdf, decrypt_pdf, is_encrypted
from core.watermark_engine import apply_text_watermark
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, format_file_size
from utils.theme import ThemeTokens, get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS["security"]  # #22C55E Verde Verdant


def _create_color_icon(r: float, g: float, b: float, size: int = 14) -> QIcon:
    """Genera un badge circular sutil de muestra de color para opciones de tinta."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor.fromRgbF(r, g, b))
    painter.setPen(QPen(QColor(120, 120, 120, 140), 1))
    painter.drawEllipse(1, 1, size - 2, size - 2)
    painter.end()
    return QIcon(pix)


class SecurityPanel(BasePanel):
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
        if hasattr(self, "tabs"):
            self.tabs.setTabText(0, tr("panels.security.tab_encrypt", "Cifrar"))
            self.tabs.setTabText(1, tr("panels.security.tab_decrypt", "Descifrar"))
            self.tabs.setTabText(2, tr("panels.security.tab_watermark", "Marca de Agua"))
        if hasattr(self, "btn_encrypt"):
            self.btn_encrypt.setText(tr("panels.security.btn_encrypt", "Cifrar PDF"))
        if hasattr(self, "btn_decrypt"):
            self.btn_decrypt.setText(tr("panels.security.btn_decrypt", "Desbloquear PDF"))
        if hasattr(self, "btn_watermark"):
            self.btn_watermark.setText(tr("panels.security.btn_watermark", "Estampar Marca de Agua"))
        if hasattr(self, "lbl_wmt"):
            self.lbl_wmt.setText(tr("panels.security.wm_text", "Texto de marca de agua:"))
        if hasattr(self, "lbl_op"):
            self.lbl_op.setText(tr("panels.security.wm_opacity", "Opacidad:"))
        if hasattr(self, "lbl_rot"):
            self.lbl_rot.setText(tr("panels.security.wm_rotation", "Rotación:"))
        if hasattr(self, "lbl_sz"):
            self.lbl_sz.setText(tr("panels.security.wm_size", "Tamaño de fuente:"))
        if hasattr(self, "lbl_col"):
            self.lbl_col.setText(tr("panels.security.wm_color", "Color de tinta:"))
        if hasattr(self, "txt_watermark"):
            self.txt_watermark.setPlaceholderText(tr("panels.security.wm_placeholder", "Ej: CONFIDENCIAL, COPIA, BORRADOR..."))
        if hasattr(self, "watermark_info"):
            self.watermark_info.setText(tr("panels.security.wm_info", "Estampa una marca de agua tipográfica con rotación y transparencia personalizada en cada página."))
        if hasattr(self, "decrypt_info"):
            self.decrypt_info.setText(tr("panels.security.decrypt_info", "Introduce la contraseña del PDF protegido para eliminar la protección permanentemente."))
        if hasattr(self, "user_pw_label"):
            self.user_pw_label.setText(tr("panels.security.user_pw", "Contraseña de usuario (para abrir el PDF):"))
        if hasattr(self, "owner_pw_label"):
            self.owner_pw_label.setText(tr("panels.security.owner_pw", "Contraseña de propietario (opcional, para permisos):"))
        if hasattr(self, "pw_label"):
            self.pw_label.setText(tr("panels.security.pw_label", "Contraseña del PDF:"))
        if hasattr(self, "show_pw_check"):
            self.show_pw_check.setText(tr("panels.security.show_pw", "Mostrar contraseñas"))
        if hasattr(self, "show_decrypt_pw_check"):
            self.show_decrypt_pw_check.setText(tr("panels.security.show_pw_single", "Mostrar contraseña"))
        if hasattr(self, "user_pw_input"):
            self.user_pw_input.setPlaceholderText(tr("panels.security.user_pw_placeholder", "Contraseña para abrir el documento..."))
        if hasattr(self, "owner_pw_input"):
            self.owner_pw_input.setPlaceholderText(tr("panels.security.owner_pw_placeholder", "Dejar vacío para usar la misma contraseña de usuario..."))
        if hasattr(self, "decrypt_pw_input"):
            self.decrypt_pw_input.setPlaceholderText(tr("panels.security.decrypt_pw_placeholder", "Introduce la contraseña para desbloquear..."))
        if hasattr(self, "combo_wm_rotation") and self.combo_wm_rotation.count() >= 4:
            self.combo_wm_rotation.setItemText(0, tr("panels.security.rot_45", "45° Diagonal"))
            self.combo_wm_rotation.setItemText(1, tr("panels.security.rot_0", "0° Horizontal"))
            self.combo_wm_rotation.setItemText(2, tr("panels.security.rot_90", "90° Vertical"))
            self.combo_wm_rotation.setItemText(3, tr("panels.security.rot_m45", "-45° Diagonal Inversa"))
        if hasattr(self, "combo_wm_color") and self.combo_wm_color.count() >= 4:
            self.combo_wm_color.setItemText(0, tr("panels.security.col_gray", "Gris Suave"))
            self.combo_wm_color.setItemText(1, tr("panels.security.col_red", "Rojo Alerta"))
            self.combo_wm_color.setItemText(2, tr("panels.security.col_blue", "Azul Tenue"))
            self.combo_wm_color.setItemText(3, tr("panels.security.col_black", "Negro Carbón"))
        if not self._current_file and hasattr(self, "file_info_label"):
            self.file_info_label.setText(tr("panels.security.no_file", "Ningún archivo seleccionado"))

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self.update_theme(mode)

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del panel de seguridad según el tema activo."""
        is_light = mode == "light"
        sub_col = "#4B5563" if is_light else "#94A3B8"
        sep_col = "#CBD5E1" if is_light else "#27272A"
        lbl_col = "#374151" if is_light else "#A1A1AA"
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
        if hasattr(self, "card_watermark"):
            card_bg = "#FFFFFF" if is_light else "#18181B"
            card_bdr = "#E5E7EB" if is_light else "#27272A"
            self.card_watermark.setStyleSheet(f"""
                QFrame#cardWatermark {{
                    background-color: {card_bg};
                    border: 1px solid {card_bdr};
                    border-radius: 8px;
                    padding: 16px;
                }}
            """)
        for lbl_wm in ("lbl_wmt", "lbl_op", "lbl_rot", "lbl_sz", "lbl_col", "lbl_wm_opacity_val"):
            if hasattr(self, lbl_wm):
                getattr(self, lbl_wm).setStyleSheet(
                    f"background: transparent; border: none; color: {lbl_col}; font-size: 9pt; font-weight: 600;"
                )
        if hasattr(self, "txt_watermark"):
            self.txt_watermark.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {inp_bg};
                    border: 1px solid {inp_bdr};
                    border-radius: 6px;
                    color: {inp_txt};
                    padding: 8px 10px;
                    font-size: 9.5pt;
                }}
                QLineEdit:focus {{
                    border: 1.5px solid {ACCENT};
                }}
            """)
        for ctrl_wm in ("combo_wm_rotation", "combo_wm_color", "spin_wm_size"):
            if hasattr(self, ctrl_wm):
                getattr(self, ctrl_wm).setStyleSheet(f"""
                    background-color: {inp_bg};
                    border: 1px solid {inp_bdr};
                    border-radius: 6px;
                    color: {inp_txt};
                    padding: 6px 10px;
                    font-size: 9pt;
                """)
        if hasattr(self, "slider_wm_opacity"):
            slider_groove = "#E5E7EB" if is_light else "#27272A"
            self.slider_wm_opacity.setStyleSheet(f"""
                QSlider::groove:horizontal {{
                    height: 5px;
                    background: {slider_groove};
                    border-radius: 2px;
                }}
                QSlider::sub-page:horizontal {{
                    background: {ACCENT};
                    border-radius: 2px;
                }}
                QSlider::handle:horizontal {{
                    background: {ACCENT};
                    border: 1px solid #16A34A;
                    width: 14px;
                    height: 14px;
                    margin: -5px 0;
                    border-radius: 7px;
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
        self.file_info_label = QLabel(tr("panels.security.no_file", "Ningún archivo seleccionado"))
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Nombramiento inteligente de archivo de salida ===
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Protegido.pdf",
            default_ext=".pdf",
            label_text=tr("panels.security.output_label", "Nombre del PDF resultante:"),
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

        user_pw_label = QLabel(tr("panels.security.user_pw", "Contraseña de usuario (para abrir el PDF):"))
        user_pw_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.user_pw_label = user_pw_label

        self.user_pw_input = QLineEdit()
        self.user_pw_input.setPlaceholderText(tr("panels.security.user_pw_placeholder", "Contraseña para abrir el documento..."))
        self.user_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.user_pw_input.returnPressed.connect(self._start_encrypt)

        owner_pw_label = QLabel(tr("panels.security.owner_pw", "Contraseña de propietario (opcional, para permisos):"))
        owner_pw_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.owner_pw_label = owner_pw_label

        self.owner_pw_input = QLineEdit()
        self.owner_pw_input.setPlaceholderText(tr("panels.security.owner_pw_placeholder", "Dejar vacío para usar la misma contraseña de usuario..."))
        self.owner_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.owner_pw_input.returnPressed.connect(self._start_encrypt)

        self.show_pw_check = QCheckBox("Mostrar contraseñas")
        self.show_pw_check.toggled.connect(self._toggle_show_password)

        self.strength_label = QLabel("")
        self.strength_label.setStyleSheet("background: transparent; border: none; font-size: 9pt;")
        self.user_pw_input.textChanged.connect(self._update_strength)

        self.btn_encrypt = QPushButton(tr("panels.security.btn_encrypt", "Cifrar PDF"))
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
            tr("panels.security.decrypt_info", "Introduce la contraseña del PDF protegido para eliminar la protección permanentemente.")
        )
        self.decrypt_info.setWordWrap(True)
        # Estilo dinámico aplicado por update_theme

        pw_label = QLabel(tr("panels.security.pw_label", "Contraseña del PDF:"))
        pw_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.pw_label = pw_label

        self.decrypt_pw_input = QLineEdit()
        self.decrypt_pw_input.setPlaceholderText(tr("panels.security.decrypt_pw_placeholder", "Introduce la contraseña para desbloquear..."))
        self.decrypt_pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.decrypt_pw_input.returnPressed.connect(self._start_decrypt)

        self.show_decrypt_pw_check = QCheckBox("Mostrar contraseña")
        self.show_decrypt_pw_check.toggled.connect(
            lambda checked: self.decrypt_pw_input.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
        )

        self.btn_decrypt = QPushButton(tr("panels.security.btn_decrypt", "Desbloquear PDF"))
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
        wm_layout.setSpacing(14)

        self.watermark_info = QLabel(
            tr("panels.security.wm_info", "Estampa una marca de agua tipográfica con rotación y transparencia personalizada en cada página.")
        )
        self.watermark_info.setWordWrap(True)
        wm_layout.addWidget(self.watermark_info)

        # Tarjeta estructurada central
        self.card_watermark = QFrame()
        self.card_watermark.setObjectName("cardWatermark")
        card_wm_layout = QVBoxLayout(self.card_watermark)
        card_wm_layout.setContentsMargins(18, 16, 18, 16)
        card_wm_layout.setSpacing(14)

        # Fila 1: Texto de Marca de Agua (QLineEdit ocupando todo el ancho)
        row1_box = QVBoxLayout()
        row1_box.setSpacing(6)
        self.lbl_wmt = QLabel(tr("panels.security.wm_text", "Texto de marca de agua:"))
        self.txt_watermark = QLineEdit("CONFIDENCIAL")
        self.txt_watermark.setPlaceholderText(tr("panels.security.wm_placeholder", "Ej: CONFIDENCIAL, COPIA, BORRADOR..."))
        row1_box.addWidget(self.lbl_wmt)
        row1_box.addWidget(self.txt_watermark)
        card_wm_layout.addLayout(row1_box)

        # Disposición en Grid de 2 Columnas para Opciones
        grid_opts = QGridLayout()
        grid_opts.setHorizontalSpacing(18)
        grid_opts.setVerticalSpacing(12)

        # Fila 2 (Columna Izquierda): Opacidad (QSlider + etiqueta %)
        col_op_box = QVBoxLayout()
        col_op_box.setSpacing(6)
        self.lbl_op = QLabel(tr("panels.security.wm_opacity", "Opacidad:"))
        op_slider_row = QHBoxLayout()
        op_slider_row.setSpacing(8)
        self.slider_wm_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_wm_opacity.setRange(5, 100)
        self.slider_wm_opacity.setSingleStep(5)
        self.slider_wm_opacity.setValue(25)
        self.lbl_wm_opacity_val = QLabel("25%")
        self.lbl_wm_opacity_val.setFixedWidth(38)
        self.lbl_wm_opacity_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.slider_wm_opacity.valueChanged.connect(lambda v: self.lbl_wm_opacity_val.setText(f"{v}%"))
        op_slider_row.addWidget(self.slider_wm_opacity, 1)
        op_slider_row.addWidget(self.lbl_wm_opacity_val)
        col_op_box.addWidget(self.lbl_op)
        col_op_box.addLayout(op_slider_row)
        grid_opts.addLayout(col_op_box, 0, 0)

        # Fila 2 (Columna Derecha): Rotación (QComboBox)
        col_rot_box = QVBoxLayout()
        col_rot_box.setSpacing(6)
        self.lbl_rot = QLabel(tr("panels.security.wm_rotation", "Rotación:"))
        self.combo_wm_rotation = QComboBox()
        self.combo_wm_rotation.addItem(tr("panels.security.rot_45", "45° Diagonal"), 45.0)
        self.combo_wm_rotation.addItem(tr("panels.security.rot_0", "0° Horizontal"), 0.0)
        self.combo_wm_rotation.addItem(tr("panels.security.rot_90", "90° Vertical"), 90.0)
        self.combo_wm_rotation.addItem(tr("panels.security.rot_m45", "-45° Diagonal Inversa"), -45.0)
        col_rot_box.addWidget(self.lbl_rot)
        col_rot_box.addWidget(self.combo_wm_rotation)
        grid_opts.addLayout(col_rot_box, 0, 1)

        # Fila 3 (Columna Izquierda): Tamaño de fuente (QSpinBox 10 a 120 pt)
        col_sz_box = QVBoxLayout()
        col_sz_box.setSpacing(6)
        self.lbl_sz = QLabel(tr("panels.security.wm_size", "Tamaño de fuente:"))
        self.spin_wm_size = QSpinBox()
        self.spin_wm_size.setRange(10, 120)
        self.spin_wm_size.setValue(40)
        self.spin_wm_size.setSuffix(" pt")
        col_sz_box.addWidget(self.lbl_sz)
        col_sz_box.addWidget(self.spin_wm_size)
        grid_opts.addLayout(col_sz_box, 1, 0)

        # Fila 3 (Columna Derecha): Color de tinta (QComboBox con muestras)
        col_col_box = QVBoxLayout()
        col_col_box.setSpacing(6)
        self.lbl_col = QLabel(tr("panels.security.wm_color", "Color de tinta:"))
        self.combo_wm_color = QComboBox()
        colors = [
            ("col_gray", "Gris Suave", (0.5, 0.5, 0.5)),
            ("col_red", "Rojo Alerta", (0.937, 0.267, 0.267)),
            ("col_blue", "Azul Tenue", (0.231, 0.510, 0.965)),
            ("col_black", "Negro Carbón", (0.12, 0.12, 0.12)),
        ]
        for ckey, cname, cdata in colors:
            icon = _create_color_icon(cdata[0], cdata[1], cdata[2])
            self.combo_wm_color.addItem(icon, tr(f"panels.security.{ckey}", cname), cdata)
        col_col_box.addWidget(self.lbl_col)
        col_col_box.addWidget(self.combo_wm_color)
        grid_opts.addLayout(col_col_box, 1, 1)

        card_wm_layout.addLayout(grid_opts)
        wm_layout.addWidget(self.card_watermark)

        # Botón de Acción proporcionado (máximo 320px)
        btn_box = QHBoxLayout()
        btn_box.setSpacing(0)
        btn_box.addStretch()

        self.btn_watermark = QPushButton(tr("panels.security.btn_watermark", "Estampar Marca de Agua"))
        self.btn_watermark.setIcon(get_icon("fa5s.stamp", color="#FFFFFF"))
        self.btn_watermark.setMinimumHeight(44)
        self.btn_watermark.setMaximumWidth(320)
        self.btn_watermark.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_watermark.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_watermark.clicked.connect(self._start_watermark)
        btn_box.addWidget(self.btn_watermark)
        wm_layout.addLayout(btn_box)
        wm_layout.addStretch()

        self.tabs.addTab(encrypt_widget, get_icon("fa5s.lock", color=ACCENT), tr("panels.security.tab_encrypt", "Cifrar"))
        self.tabs.addTab(decrypt_widget, get_icon("fa5s.unlock", color=ACCENT), tr("panels.security.tab_decrypt", "Descifrar"))
        self.tabs.addTab(watermark_widget, get_icon("fa5s.stamp", color=ACCENT), tr("panels.security.tab_watermark", "Marca de Agua"))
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
        else:
            self.output_name_bar.set_suggested_name(f"{stem}_MarcaAgua.pdf", ".pdf")

    def _trigger_active_tab_action(self):
        idx = self.tabs.currentIndex()
        if idx == 0:
            self._start_encrypt()
        elif idx == 1:
            self._start_decrypt()
        else:
            self._start_watermark()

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
            QMessageBox.warning(self, tr("panels.security.msg_no_file_title", "Sin archivo"), tr("panels.security.msg_no_file_desc", "Selecciona un archivo PDF primero."))
            return

        user_pw = self.user_pw_input.text()
        if not user_pw:
            QMessageBox.warning(self, tr("panels.security.msg_no_pw_title", "Sin contraseña"), tr("panels.security.msg_enter_user_pw", "Ingresa una contraseña de usuario."))
            return

        owner_pw = self.owner_pw_input.text() or None
        output_path = self.output_name_bar.resolve_output_path(self._current_file)

        self.progress_panel.start(tr("panels.security.progress_encrypting", "Cifrando PDF..."), output_path=output_path, input_path=self._current_file, tool_id="security")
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
            QMessageBox.warning(self, tr("panels.security.msg_no_file_title", "Sin archivo"), tr("panels.security.msg_no_file_desc", "Selecciona un archivo PDF primero."))
            return

        password = self.decrypt_pw_input.text()
        if not password:
            QMessageBox.warning(self, tr("panels.security.msg_no_pw_title", "Sin contraseña"), tr("panels.security.msg_enter_pdf_pw", "Ingresa la contraseña del PDF."))
            return

        output_path = self.output_name_bar.resolve_output_path(self._current_file)

        self.progress_panel.start(tr("panels.security.progress_decrypting", "Desbloqueando PDF..."), output_path=output_path, input_path=self._current_file, tool_id="security")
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
            QMessageBox.warning(self, tr("panels.security.msg_no_file_title", "Sin archivo"), tr("panels.security.msg_no_file_desc", "Selecciona un archivo PDF primero."))
            return

        text = self.txt_watermark.text().strip() or "CONFIDENCIAL"
        opacity = self.slider_wm_opacity.value() / 100.0 if hasattr(self, "slider_wm_opacity") else 0.25
        rotation = self.combo_wm_rotation.currentData()
        if rotation is None:
            rotation = 45.0
        font_size = self.spin_wm_size.value()
        color = self.combo_wm_color.currentData() or (0.5, 0.5, 0.5)

        output_path = self.output_name_bar.resolve_output_path(self._current_file)
        self.progress_panel.start(tr("panels.security.progress_watermarking", "Estampando marca de agua..."), output_path=output_path, input_path=self._current_file, tool_id="security")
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

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_encrypt.setEnabled(True)
        self.btn_decrypt.setEnabled(True)
        if hasattr(self, "btn_watermark"):
            self.btn_watermark.setEnabled(True)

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
