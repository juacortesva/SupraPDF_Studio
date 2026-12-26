"""
Componente de Nombramiento Inteligente de Archivos de Salida para SupraPDF Studio (v1.0.2 Verdant).
Proporciona un campo de entrada estilizado (QLineEdit) con sugerencia automática de nombre
y extensión correcta según el tipo de operación, permitiendo ejecución directa con Enter
o respaldo al nombre genérico si se deja en blanco.
"""
import os
from pathlib import Path
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta
from core.config import get_default_output_dir
from core.settings_manager import settings_manager
from core.i18n import tr, i18n
from utils.helpers import get_unique_output_path
from utils.theme import get_resolved_theme, theme_manager


class SmartOutputNameWidget(QWidget):
    """Barra estilizada para configurar el nombre y carpeta del archivo de salida sin bloqueos."""

    enter_pressed = Signal()

    def __init__(
        self,
        default_filename: str = "Documento_Generado.pdf",
        default_ext: str = ".pdf",
        label_text: str = "Archivo de salida:",
        parent=None,
        *,
        default_stem: Optional[str] = None,
        extension: Optional[str] = None,
        accent_color: str = "#22C55E",
        category: Optional[str] = None,
    ):
        super().__init__(parent)
        ext_val = extension if extension is not None else default_ext
        self._default_ext = ext_val if (ext_val.startswith(".") or not ext_val) else f".{ext_val}"
        if default_stem is not None:
            stem_clean = Path(default_stem).stem if "." in default_stem else default_stem
            self._default_filename = f"{stem_clean}{self._default_ext}"
        else:
            self._default_filename = default_filename
        self._accent_color = accent_color or "#22C55E"
        self._category: Optional[str] = category
        self._custom_dir: Optional[str] = None
        self._user_edited = False
        self._programmatic_change = False

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._setup_ui(label_text)
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos de la barra de nombramiento de salida."""
        if getattr(self, "_is_prefix_mode", False):
            self.lbl_label.setText(tr("output_widget.prefix_label", "Nombre base / Prefijo:"))
            self.name_input.setPlaceholderText(
                tr("output_widget.prefix_placeholder", f"Prefijo para archivos múltiples (ej. {Path(self._default_filename).stem})", stem=Path(self._default_filename).stem)
            )
            self.setToolTip(tr("output_widget.prefix_tooltip", "El texto funcionará como nombre base o prefijo para los archivos generados: {prefijo}_{indice}.pdf"))
        else:
            self.lbl_label.setText(tr("output_widget.label", "Archivo de salida:"))
            self.name_input.setPlaceholderText(
                tr("output_widget.default_placeholder", f"Por defecto: {self._default_filename}", filename=self._default_filename)
            )
        if self._custom_dir:
            folder_name = Path(self._custom_dir).name or self._custom_dir
            self.btn_folder.setText(
                tr("output_widget.dir_selected_btn", "En: {folder}").format(folder=folder_name[:18])
            )
            self.btn_folder.setToolTip(
                tr("output_widget.dir_selected_tooltip", "Carpeta de salida: {path}").format(path=self._custom_dir)
            )
        else:
            self.btn_folder.setText(tr("output_widget.btn_change_dir", "Carpeta destino"))
            self.btn_folder.setToolTip(tr("dialogs.select_output_folder", "Seleccionar carpeta de salida personalizada (opcional)"))

    def update_theme(self, mode: str = None):
        """Actualiza la apariencia y colores de la barra de nombramiento."""
        is_dark = get_resolved_theme() == "dark"
        bar_bg = "#18181B" if is_dark else "#FFFFFF"
        bar_bdr = "#27272A" if is_dark else "#CBD5E1"
        lbl_col = "#94A3B8" if is_dark else "#374151"
        inp_bg = "#121215" if is_dark else "#F8FAFC"
        inp_bdr = "#27272A" if is_dark else "#CBD5E1"
        inp_txt = "#FFFFFF" if is_dark else "#111827"
        btn_bg = "#18181B" if is_dark else "#F1F5F9"
        btn_bdr = "#27272A" if is_dark else "#CBD5E1"
        btn_txt = "#94A3B8" if is_dark else "#1F2937"

        self.setStyleSheet(f"""
            QWidget#smart_output_bar {{
                background-color: {bar_bg};
                border: 1px solid {bar_bdr};
                border-radius: 8px;
            }}
        """)
        if hasattr(self, "lbl_label"):
            self.lbl_label.setStyleSheet(
                f"color: {lbl_col}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
            )
        if hasattr(self, "name_input"):
            self.name_input.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {inp_bg};
                    border: 1px solid {inp_bdr};
                    border-radius: 6px;
                    color: {inp_txt};
                    font-size: 9.5pt;
                    font-weight: 500;
                    padding: 4px 10px;
                }}
                QLineEdit:focus {{
                    border: 1.5px solid {self._accent_color};
                    background-color: {'#161619' if is_dark else '#FFFFFF'};
                }}
            """)
        if hasattr(self, "btn_folder"):
            self.btn_folder.setStyleSheet(f"""
                QPushButton {{
                    background-color: {btn_bg};
                    border: 1px solid {btn_bdr};
                    border-radius: 6px;
                    color: {btn_txt};
                    font-size: 8.5pt;
                    font-weight: 600;
                    padding: 4px 10px;
                    min-height: 28px;
                }}
                QPushButton:hover {{
                    border-color: {self._accent_color};
                    color: {'#FFFFFF' if is_dark else '#0F172A'};
                    background-color: {'#27272A' if is_dark else '#E2E8F0'};
                }}
            """)

    def _setup_ui(self, label_text: str):
        self.setObjectName("smart_output_bar")
        self.setStyleSheet("""
            QWidget#smart_output_bar {
                background-color: #18181B;
                border: 1px solid #27272A;
                border-radius: 8px;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon("fa5s.file-signature", color="#22C55E").pixmap(16, 16))
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(icon_lbl)

        self.lbl_label = QLabel(label_text or tr("output_widget.label", "Archivo de salida:"))
        self.lbl_label.setStyleSheet(
            "color: #94A3B8; font-size: 9pt; font-weight: 600; "
            "background: transparent; border: none;"
        )
        self.lbl_label.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        layout.addWidget(self.lbl_label)

        self.name_input = QLineEdit()
        self.name_edit = self.name_input  # Alias de compatibilidad
        self._programmatic_change = True
        self.name_input.setText(self._default_filename)
        self.name_input.setPlaceholderText(tr("output_widget.default_placeholder", f"Por defecto: {self._default_filename}", filename=self._default_filename))
        self._programmatic_change = False
        self.name_input.setMinimumHeight(32)
        self.name_input.setMinimumWidth(100)
        self.name_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.name_input.setStyleSheet("""
            QLineEdit {
                background-color: #121215;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 9.5pt;
                font-weight: 500;
                padding: 4px 10px;
            }
            QLineEdit:focus {
                border: 1.5px solid #22C55E;
                background-color: #161619;
            }
        """)
        self.name_input.textEdited.connect(self._on_text_edited)
        self.name_input.returnPressed.connect(self.enter_pressed.emit)
        layout.addWidget(self.name_input, 1)

        self.btn_folder = QPushButton(tr("output_widget.btn_change_dir", "Carpeta destino"))
        self.btn_folder.setIcon(qta.icon("fa5s.folder-open", color="#22C55E"))
        self.btn_folder.setToolTip(tr("dialogs.select_output_folder", "Seleccionar carpeta de salida personalizada (opcional)"))
        self.btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_folder.setFixedHeight(32)
        self.btn_folder.setMinimumWidth(110)
        self.btn_folder.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.btn_change_dir = self.btn_folder  # Alias explícito de compatibilidad
        self.btn_folder.setStyleSheet("""
            QPushButton {
                background-color: #18181B;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #94A3B8;
                font-size: 8.5pt;
                font-weight: 600;
                padding: 4px 10px;
                min-height: 28px;
            }
            QPushButton:hover {
                border-color: #22C55E;
                color: #FFFFFF;
                background-color: #27272A;
            }
        """)
        self.btn_folder.clicked.connect(self._choose_custom_dir)
        layout.addWidget(self.btn_folder)

    def _on_text_edited(self, text: str):
        if not self._programmatic_change:
            self._user_edited = bool(text.strip())

    def set_category(self, category: Optional[str]):
        """Actualiza la categoría de salida (ej. 'pdf', 'conversion', 'image')."""
        self._category = category

    def get_category(self) -> Optional[str]:
        return self._category

    def set_as_prefix_mode(self, is_prefix: bool = True, hint: Optional[str] = None):
        """
        Configura la barra para indicar explícitamente que el nombre ingresado funcionará
        como prefijo o nombre base para operaciones que generen múltiples archivos.
        """
        self._is_prefix_mode = is_prefix
        if is_prefix:
            self.lbl_label.setText(hint or tr("output_widget.prefix_label", "Nombre base / Prefijo:"))
            self.name_input.setPlaceholderText(tr("output_widget.prefix_placeholder", f"Prefijo para archivos múltiples (ej. {Path(self._default_filename).stem})", stem=Path(self._default_filename).stem))
            self.setToolTip(tr("output_widget.prefix_tooltip", "El texto funcionará como nombre base o prefijo para los archivos generados: {prefijo}_{indice}.pdf"))
        else:
            self.lbl_label.setText(tr("output_widget.label", "Archivo de salida:"))
            self.name_input.setPlaceholderText(tr("output_widget.default_placeholder", f"Por defecto: {self._default_filename}", filename=self._default_filename))
            self.setToolTip("")

    def _choose_custom_dir(self):
        start_dir = (
            self._custom_dir
            or settings_manager.get_output_dir_for_category(self._category or "pdf")
            or get_default_output_dir()
        )
        chosen = QFileDialog.getExistingDirectory(
            self, tr("dialogs.select_output_folder", "Seleccionar carpeta de destino"), start_dir
        )
        if chosen:
            self._custom_dir = chosen
            folder_name = Path(chosen).name or chosen
            self.btn_folder.setText(
                tr("output_widget.dir_selected_btn", "En: {folder}").format(folder=folder_name[:18])
            )
            self.btn_folder.setToolTip(
                tr("output_widget.dir_selected_tooltip", "Carpeta de salida: {path}").format(path=chosen)
            )

    def set_suggested_name(self, filename: str, ext: Optional[str] = None, force: bool = False):
        """
        Actualiza el nombre sugerido y la extensión esperada.
        Si el usuario ya editó el nombre manualmente y force=False, solo corrige la extensión.
        """
        if ext is not None:
            self._default_ext = ext if (ext.startswith(".") or ext == "") else f".{ext}"

        if self._default_ext and not filename.lower().endswith(self._default_ext.lower()):
            stem_part = Path(filename).stem if "." in filename else filename
            self._default_filename = f"{stem_part}{self._default_ext}"
        else:
            self._default_filename = filename

        self.name_input.setPlaceholderText(tr("output_widget.default_placeholder", f"Por defecto: {self._default_filename}", filename=self._default_filename))

        current = self.name_input.text().strip()
        self._programmatic_change = True
        if force or not self._user_edited or not current:
            self.name_input.setText(self._default_filename)
            self._user_edited = False
        else:
            # Si el usuario escribió un nombre personalizado pero cambió el formato de salida,
            # ajustar la extensión automáticamente
            stem = Path(current).stem
            self.name_input.setText(f"{stem}{self._default_ext}" if self._default_ext else stem)
        self._programmatic_change = False

    def get_filename(self, fallback_stem: Optional[str] = None) -> str:
        """Retorna el nombre de archivo limpio con la extensión garantizada."""
        raw = self.name_input.text().strip()
        if not raw:
            if fallback_stem:
                raw = f"{Path(fallback_stem).stem}{self._default_ext}"
            else:
                raw = self._default_filename

        # Limpiar caracteres inválidos en Windows
        for ch in '<>:"/\\|?*':
            raw = raw.replace(ch, "_")

        if self._default_ext:
            if not raw.lower().endswith(self._default_ext.lower()):
                stem = Path(raw).stem if "." in raw else raw
                raw = f"{stem}{self._default_ext}"
        return raw

    def get_file_name(self, fallback_stem: Optional[str] = None) -> str:
        """Alias retrocompatible para get_filename."""
        return self.get_filename(fallback_stem=fallback_stem)

    def resolve_output_path(
        self,
        source_file: Optional[str] = None,
        is_dir: bool = False,
        *,
        reference_file: Optional[str] = None,
        fallback_stem: Optional[str] = None,
        category: Optional[str] = None,
    ) -> str:
        """
        Resuelve la ruta absoluta de salida combinando la carpeta destino (personalizada,
        por categoría según SettingsManager, o general) con el nombre inteligente configurado en el QLineEdit.
        """
        cat = category or self._category or "pdf"
        ref = source_file or reference_file

        if self._custom_dir and os.path.isdir(self._custom_dir):
            base_dir = self._custom_dir
        elif cat:
            base_dir = settings_manager.get_output_dir_for_category(cat)
        elif settings_manager.output_directory:
            base_dir = settings_manager.output_directory
        elif ref and os.path.exists(ref):
            base_dir = os.path.dirname(os.path.abspath(ref))
        else:
            base_dir = get_default_output_dir()

        os.makedirs(base_dir, exist_ok=True)
        fname = self.get_filename(fallback_stem=fallback_stem)
        if is_dir:
            stem = Path(fname).stem
            target_dir = os.path.join(base_dir, stem)
            os.makedirs(target_dir, exist_ok=True)
            return target_dir

        return get_unique_output_path(os.path.join(base_dir, fname))
