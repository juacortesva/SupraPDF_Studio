from __future__ import annotations
"""
Panel de Organización de PDFs: Rotar páginas y eliminar páginas — v0.5.0-dev.
Color de herramienta: Verde Verdant (#22C55E). Incluye nombramiento inteligente de salida y pipeline continuo.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QMessageBox,
    QFrame, QTabWidget, QButtonGroup, QScrollArea, QSizePolicy,
    QComboBox, QSpinBox
)
from PySide6.QtCore import Qt

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from ui.output_name_widget import SmartOutputNameWidget
from core.organizer import rotate_pages, delete_pages
from core.page_numberer import add_page_numbers
from core.worker import PDFWorker
from utils.helpers import validate_pdf_file, parse_page_ranges, format_file_size
from utils.theme import ThemeTokens, get_icon, TOOL_COLORS, get_accent_button_style, get_resolved_theme, theme_manager
from core.i18n import tr, i18n
import pymupdf as fitz

ACCENT = TOOL_COLORS["organize"]  # #22C55E Verde Verdant


class RotationButton(QPushButton):
    """Botón de rotación con ícono vectorial y acento Verde Ejecutivo."""

    def __init__(self, icon_name: str, label: str, degrees: int, parent=None):
        super().__init__(parent)
        self.degrees = degrees
        self.icon_name = icon_name
        self.label_str = label
        self.setIcon(get_icon(icon_name, color=ACCENT))
        self.setText(label)
        self.setMinimumSize(115, 56)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_theme(get_resolved_theme())

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self.update_theme(mode)

    def update_theme(self, mode: str):
        if mode == "light":
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: #FFFFFF;
                    border: 1px solid #CBD5E1;
                    border-radius: 10px;
                    color: #475569;
                    font-size: 9pt;
                    padding: 6px 10px;
                }}
                QPushButton:hover {{
                    border-color: {ACCENT};
                    color: #0F172A;
                }}
                QPushButton:checked {{
                    background-color: #E8F5E9;
                    border: 1.5px solid {ACCENT};
                    color: #15803D;
                    font-weight: 600;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: #242628;
                    border: 1px solid #27272A;
                    border-radius: 10px;
                    color: #94A3B8;
                    font-size: 9pt;
                    padding: 6px 10px;
                }}
                QPushButton:hover {{
                    border-color: {ACCENT};
                    color: #FFFFFF;
                }}
                QPushButton:checked {{
                    background-color: #133A2E;
                    border: 1.5px solid {ACCENT};
                    color: #FFFFFF;
                    font-weight: 600;
                }}
            """)


class OrganizePanel(BasePanel):
    """Panel para organizar páginas: rotar y eliminar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file = None
        self._page_count = 0
        self._worker = None
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de organizar al cambiar de idioma."""
        self.lbl_title.setText(tr("panels.organize.title", "Organizar Páginas"))
        self.lbl_subtitle.setText(tr("panels.organize.subtitle", "Reordena, rota o elimina páginas visualmente."))
        if hasattr(self, "tabs"):
            self.tabs.setTabText(0, tr("panels.organize.tab_rotate", "Rotar Páginas"))
            self.tabs.setTabText(1, tr("panels.organize.tab_delete", "Eliminar Páginas"))
            self.tabs.setTabText(2, tr("panels.organize.tab_number", "Foliado y Numeración"))
        if hasattr(self, "rot_label"):
            self.rot_label.setText(tr("panels.organize.rot_title", "Selecciona la rotación:"))
        if hasattr(self, "pages_rot_label"):
            self.pages_rot_label.setText(tr("panels.organize.pages_rot_label", "Páginas a rotar (dejar vacío = todas):"))
        if hasattr(self, "rot_pages_input"):
            self.rot_pages_input.setPlaceholderText(tr("panels.organize.rot_pages_placeholder", "Ej: 1, 3-5, 7  —  o vacío para rotar todas"))
        if hasattr(self, "btn_rotate"):
            self.btn_rotate.setText(tr("panels.organize.btn_rotate", "Rotar Páginas"))
        if hasattr(self, "del_pages_label"):
            self.del_pages_label.setText(tr("panels.organize.del_title", "Páginas a eliminar:"))
        if hasattr(self, "del_pages_input"):
            self.del_pages_input.setPlaceholderText(tr("panels.organize.del_pages_placeholder", "Ej: 2, 4-6, 8  (números de página del documento)"))
        if hasattr(self, "btn_delete"):
            self.btn_delete.setText(tr("panels.organize.btn_delete", "Eliminar Páginas"))
        if hasattr(self, "page_count_label"):
            if not self._current_file:
                self.page_count_label.setText(tr("panels.organize.select_file_hint", "Selecciona un archivo para ver el número de páginas."))
            else:
                self.page_count_label.setText(tr("panels.organize.page_count_display", "El documento tiene {n} páginas.").format(n=self._page_count))
        if hasattr(self, "btn_number"):
            self.btn_number.setText(tr("panels.organize.btn_number", "Aplicar Foliado / Numeración"))
        if hasattr(self, "combo_number_pos") and self.combo_number_pos.count() >= 6:
            self.combo_number_pos.setItemText(0, tr("panels.organize.num_pos_br", "Pie de página (Derecha)"))
            self.combo_number_pos.setItemText(1, tr("panels.organize.num_pos_bc", "Pie de página (Centro)"))
            self.combo_number_pos.setItemText(2, tr("panels.organize.num_pos_bl", "Pie de página (Izquierda)"))
            self.combo_number_pos.setItemText(3, tr("panels.organize.num_pos_tr", "Encabezado (Derecha)"))
            self.combo_number_pos.setItemText(4, tr("panels.organize.num_pos_tc", "Encabezado (Centro)"))
            self.combo_number_pos.setItemText(5, tr("panels.organize.num_pos_tl", "Encabezado (Izquierda)"))
        if hasattr(self, "output_name_bar") and hasattr(self.output_name_bar, "lbl_label"):
            self.output_name_bar.lbl_label.setText(tr("panels.organize.output_label", "Nombre del PDF organizado:"))
        if not self._current_file and hasattr(self, "file_info_label"):
            self.file_info_label.setText(tr("panels.organize.no_file", "Ningún archivo seleccionado"))

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        self.update_theme(mode)

    def update_theme(self, mode: str):
        """Actualiza el estilo visual del panel según el tema."""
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
        if hasattr(self, "delete_info"):
            bg_del = "#F8FAFC" if is_light else "#242628"
            bdr_del = "#CBD5E1" if is_light else "#27272A"
            txt_del = "#111827" if is_light else "#94A3B8"
            del_style = f"background: {bg_del}; border: 1px solid {bdr_del}; border-radius: 8px; padding: 12px; color: {txt_del}; font-size: 9pt;"
            self.delete_info.setStyleSheet(del_style)
            if hasattr(self, "number_info"):
                self.number_info.setStyleSheet(del_style)
        for lbl_attr in ("rot_label", "pages_rot_label", "del_pages_label"):
            if hasattr(self, lbl_attr):
                getattr(self, lbl_attr).setStyleSheet(
                    f"background: transparent; border: none; color: {lbl_col}; font-size: 9pt;"
                )
        for inp_attr in ("rot_pages_input", "del_pages_input"):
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
        if hasattr(self, "page_count_label"):
            self.page_count_label.setStyleSheet(
                f"background: transparent; border: none; color: {sub_col}; font-size: 9pt;"
            )
        if hasattr(self, "rot_btn_group"):
            for b in self.rot_btn_group.buttons():
                if isinstance(b, RotationButton):
                    b.update_theme(mode)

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
        icon_title.setPixmap(get_icon("fa5s.th-large", color=ACCENT).pixmap(26, 26))
        self.lbl_title = QLabel(tr("panels.organize.title", "Organizar PDF"))
        self.lbl_title.setStyleSheet(
            f"font-size: 19pt; font-weight: 700; color: {ACCENT}; background: transparent; border: none;"
        )
        header_row.addWidget(icon_title)
        header_row.addWidget(self.lbl_title)
        header_row.addStretch()

        self.lbl_subtitle = QLabel(tr("panels.organize.subtitle", "Rota páginas en cualquier dirección o elimina páginas no deseadas."))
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
        self.file_info_label = QLabel(tr("panels.organize.no_file", "Ningún archivo seleccionado"))
        self.file_info_label.setStyleSheet(
            f"color: {ACCENT}; font-size: 9pt; font-weight: 600; background: transparent; border: none;"
        )
        layout.addWidget(self.file_info_label)

        # === Nombramiento inteligente de archivo de salida ===
        self.output_name_bar = SmartOutputNameWidget(
            default_filename="Documento_Rotado.pdf",
            default_ext=".pdf",
            label_text=tr("panels.organize.output_label", "Nombre del PDF organizado:"),
            parent=self
        )
        self.output_name_bar.enter_pressed.connect(self._trigger_active_tab_action)
        layout.addWidget(self.output_name_bar)

        # === Tabs ===
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setStyleSheet(f"""
            QTabBar::tab:selected {{
                color: {ACCENT};
                border-bottom: 2px solid {ACCENT};
                font-weight: 600;
            }}
        """)
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # -- Tab ROTAR --
        rotate_widget = QWidget()
        rotate_layout = QVBoxLayout(rotate_widget)
        rotate_layout.setContentsMargins(16, 20, 16, 16)
        rotate_layout.setSpacing(14)

        rot_label = QLabel(tr("panels.organize.rot_title", "Selecciona la rotación:"))
        rot_label.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.rot_label = rot_label

        rot_buttons_row = QHBoxLayout()
        rot_buttons_row.setSpacing(10)

        self.rot_btn_group = QButtonGroup(self)
        rotations = [
            ("fa5s.undo", "90° Izquierda", -90),
            ("fa5s.redo", "90° Derecha", 90),
            ("fa5s.sync-alt", "180°", 180),
        ]

        for i, (icon_name, label, deg) in enumerate(rotations):
            btn = RotationButton(icon_name, label, deg)
            self.rot_btn_group.addButton(btn, i)
            rot_buttons_row.addWidget(btn)

        self.rot_btn_group.buttons()[1].setChecked(True)

        pages_rot_label = QLabel(tr("panels.organize.pages_rot_label", "Páginas a rotar (dejar vacío = todas):"))
        pages_rot_label.setStyleSheet(
            "background: transparent; border: none; color: #94A3B8; font-size: 9pt;"
        )
        self.pages_rot_label = pages_rot_label

        self.rot_pages_input = QLineEdit()
        self.rot_pages_input.setPlaceholderText(tr("panels.organize.rot_pages_placeholder", "Ej: 1, 3-5, 7  —  o vacío para rotar todas"))
        self.rot_pages_input.setMaximumWidth(420)
        self.rot_pages_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.rot_pages_input.returnPressed.connect(self._start_rotate)

        self.btn_rotate = QPushButton(tr("panels.organize.btn_rotate", "Rotar Páginas"))
        self.btn_rotate.setIcon(get_icon("fa5s.redo", color="#FFFFFF"))
        self.btn_rotate.setMinimumHeight(44)
        self.btn_rotate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_rotate.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_rotate.clicked.connect(self._start_rotate)

        rotate_layout.addWidget(rot_label)
        rotate_layout.addLayout(rot_buttons_row)
        rotate_layout.addWidget(pages_rot_label)
        rotate_layout.addWidget(self.rot_pages_input)
        rotate_layout.addStretch()
        rotate_layout.addWidget(self.btn_rotate)

        # -- Tab ELIMINAR --
        delete_widget = QWidget()
        delete_layout = QVBoxLayout(delete_widget)
        delete_layout.setContentsMargins(16, 20, 16, 16)
        delete_layout.setSpacing(14)

        self.delete_info = QLabel(
            "Las páginas eliminadas no se pueden recuperar del archivo original. "
            "Se guardará una nueva copia del documento."
        )
        self.delete_info.setWordWrap(True)
        # Estilo dinámico aplicado por update_theme

        del_pages_label = QLabel(tr("panels.organize.del_title", "Páginas a eliminar:"))
        del_pages_label.setStyleSheet(
            "background: transparent; border: none; color: #94A3B8; font-size: 9pt;"
        )
        self.del_pages_label = del_pages_label

        self.del_pages_input = QLineEdit()
        self.del_pages_input.setPlaceholderText(tr("panels.organize.del_pages_placeholder", "Ej: 2, 4-6, 8  (números de página del documento)"))
        self.del_pages_input.setMaximumWidth(420)
        self.del_pages_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.del_pages_input.returnPressed.connect(self._start_delete)

        self.page_count_label = QLabel(tr("panels.organize.select_file_hint", "Selecciona un archivo para ver el número de páginas."))
        self.page_count_label.setStyleSheet(
            "background: transparent; border: none; color: #64748B; font-size: 9pt;"
        )

        self.btn_delete = QPushButton(tr("panels.organize.btn_delete", "Eliminar Páginas"))
        self.btn_delete.setIcon(get_icon("fa5s.trash-alt", color="#FFFFFF"))
        self.btn_delete.setObjectName("btn_danger")
        self.btn_delete.setMinimumHeight(44)
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self._start_delete)

        delete_layout.addWidget(self.delete_info)
        delete_layout.addSpacing(8)
        delete_layout.addWidget(del_pages_label)
        delete_layout.addWidget(self.del_pages_input)
        delete_layout.addWidget(self.page_count_label)
        delete_layout.addStretch()
        delete_layout.addWidget(self.btn_delete)

        # -- Tab NUMERAR PÁGINAS (FOLIADO) --
        number_widget = QWidget()
        number_layout = QVBoxLayout(number_widget)
        number_layout.setContentsMargins(16, 20, 16, 16)
        number_layout.setSpacing(12)

        self.number_info = QLabel(
            "Agrega numeración o foliado tipográfico profesional a cada página del documento."
        )
        self.number_info.setWordWrap(True)
        # Estilo dinámico aplicado por update_theme
        number_layout.addWidget(self.number_info)

        fmt_row = QHBoxLayout()
        fmt_row.setSpacing(10)
        lbl_fmt = QLabel(tr("panels.organize.num_fmt_title", "Formato de numeración:"))
        lbl_fmt.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.combo_number_format = QComboBox()
        self.combo_number_format.setEditable(True)
        self.combo_number_format.addItems([
            "Página {page} de {total}",
            "{page} / {total}",
            "Pág. {page}",
            "- {page} -",
            "{page}",
        ])
        fmt_row.addWidget(lbl_fmt)
        fmt_row.addWidget(self.combo_number_format, 1)
        number_layout.addLayout(fmt_row)

        pos_row = QHBoxLayout()
        pos_row.setSpacing(10)
        lbl_pos = QLabel(tr("panels.organize.num_pos_title", "Posición en la hoja:"))
        lbl_pos.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.combo_number_pos = QComboBox()
        self.combo_number_pos.addItem(tr("panels.organize.num_pos_br", "Inferior Derecha (bottom-right)"), "bottom-right")
        self.combo_number_pos.addItem(tr("panels.organize.num_pos_bc", "Inferior Centro (bottom-center)"), "bottom-center")
        self.combo_number_pos.addItem(tr("panels.organize.num_pos_bl", "Inferior Izquierda (bottom-left)"), "bottom-left")
        self.combo_number_pos.addItem(tr("panels.organize.num_pos_tr", "Superior Derecha (top-right)"), "top-right")
        self.combo_number_pos.addItem(tr("panels.organize.num_pos_tc", "Superior Centro (top-center)"), "top-center")
        self.combo_number_pos.addItem(tr("panels.organize.num_pos_tl", "Superior Izquierda (top-left)"), "top-left")
        pos_row.addWidget(lbl_pos)
        pos_row.addWidget(self.combo_number_pos, 1)
        number_layout.addLayout(pos_row)

        opts_row = QHBoxLayout()
        opts_row.setSpacing(16)
        lbl_size = QLabel(tr("panels.organize.num_size_title", "Tamaño de fuente:"))
        lbl_size.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.spin_number_size = QSpinBox()
        self.spin_number_size.setRange(7, 36)
        self.spin_number_size.setValue(10)

        lbl_margin = QLabel(tr("panels.organize.num_margin_title", "Margen (pt):"))
        lbl_margin.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-size: 9pt;")
        self.spin_number_margin = QSpinBox()
        self.spin_number_margin.setRange(10, 100)
        self.spin_number_margin.setValue(36)

        opts_row.addWidget(lbl_size)
        opts_row.addWidget(self.spin_number_size)
        opts_row.addSpacing(16)
        opts_row.addWidget(lbl_margin)
        opts_row.addWidget(self.spin_number_margin)
        opts_row.addStretch()
        number_layout.addLayout(opts_row)

        self.btn_number = QPushButton(tr("panels.organize.btn_number", "Aplicar Foliado / Numeración"))
        self.btn_number.setIcon(get_icon("fa5s.sort-numeric-down", color="#FFFFFF"))
        self.btn_number.setMinimumHeight(44)
        self.btn_number.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_number.setStyleSheet(get_accent_button_style(ACCENT))
        self.btn_number.clicked.connect(self._start_number_pages)
        number_layout.addStretch()
        number_layout.addWidget(self.btn_number)

        self.tabs.addTab(rotate_widget, get_icon("fa5s.redo", color=ACCENT), tr("panels.organize.tab_rotate", "Rotar Páginas"))
        self.tabs.addTab(delete_widget, get_icon("fa5s.trash-alt", color="#EF4444"), tr("panels.organize.tab_delete", "Eliminar Páginas"))
        self.tabs.addTab(number_widget, get_icon("fa5s.sort-numeric-down", color=ACCENT), tr("panels.organize.tab_number", "Foliado y Numeración"))
        layout.addWidget(self.tabs)

        # === Panel de progreso ===
        self.progress_panel = ProgressPanel(self, accent_color=ACCENT, tool_id="organize")
        self.progress_panel.cancelled.connect(self._cancel_operation)
        layout.addWidget(self.progress_panel)

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

    def _on_tab_changed(self, idx: int):
        stem = Path(self._current_file).stem if self._current_file else "Documento"
        if idx == 0:
            self.output_name_bar.set_suggested_name(f"{stem}_Rotado.pdf", ".pdf")
        elif idx == 1:
            self.output_name_bar.set_suggested_name(f"{stem}_Sin_Paginas.pdf", ".pdf")
        else:
            self.output_name_bar.set_suggested_name(f"{stem}_Numerado.pdf", ".pdf")

    def _trigger_active_tab_action(self):
        if self.tabs.currentIndex() == 0:
            self._start_rotate()
        elif self.tabs.currentIndex() == 1:
            self._start_delete()
        else:
            self._start_number_pages()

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
                "Para poder rotar o eliminar páginas, descífralo primero en la pestaña 'Seguridad'."
            )
            return

        self.progress_panel.reset()
        self.btn_rotate.setEnabled(True)
        self.btn_delete.setEnabled(True)
        if hasattr(self, "btn_number"):
            self.btn_number.setEnabled(True)
        self._current_file = fp
        try:
            doc = fitz.open(fp)
            self._page_count = doc.page_count
            doc.close()
        except Exception:
            self._page_count = 0

        size = os.path.getsize(fp)
        self.file_info_label.setText(
            f"{os.path.basename(fp)}  •  {self._page_count} páginas  •  {format_file_size(size)}"
        )
        self.page_count_label.setText(
            f"El documento tiene {self._page_count} página(s)."
        )
        self.drop_zone.set_status_text(os.path.basename(fp))
        self._on_tab_changed(self.tabs.currentIndex())

    def _start_rotate(self):
        if not self._current_file:
            QMessageBox.warning(self, tr("panels.compress.msg_no_file_title", "Sin archivo"), tr("panels.organize.msg_no_file", "Selecciona un archivo PDF primero."))
            return

        checked_btn = self.rot_btn_group.checkedButton()
        if not checked_btn:
            QMessageBox.warning(self, tr("dialogs.warning", "Aviso"), tr("panels.organize.msg_no_rot", "Selecciona un ángulo de rotación."))
            return
        rotation = checked_btn.degrees

        pages_text = self.rot_pages_input.text().strip()
        if pages_text:
            page_indices = parse_page_ranges(pages_text, self._page_count)
            if not page_indices:
                QMessageBox.warning(self, tr("dialogs.warning", "Aviso"), tr("panels.organize.msg_invalid_range", "El rango de páginas es inválido."))
                return
        else:
            page_indices = None

        output_path = self.output_name_bar.resolve_output_path(self._current_file)

        self.progress_panel.start(tr("panels.organize.progress_rotating", "Rotando páginas del PDF..."), output_path=output_path, input_path=self._current_file, tool_id="organize")
        self.btn_rotate.setEnabled(False)

        self._worker = PDFWorker(
            rotate_pages, self._current_file, output_path, rotation, page_indices
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _start_delete(self):
        if not self._current_file:
            QMessageBox.warning(self, tr("panels.compress.msg_no_file_title", "Sin archivo"), tr("panels.organize.msg_no_file", "Selecciona un archivo PDF primero."))
            return

        pages_text = self.del_pages_input.text().strip()
        if not pages_text:
            QMessageBox.warning(self, tr("dialogs.warning", "Aviso"), tr("panels.organize.msg_no_del_pages", "Indica las páginas a eliminar."))
            return

        page_indices = parse_page_ranges(pages_text, self._page_count)
        if not page_indices:
            QMessageBox.warning(self, tr("dialogs.warning", "Aviso"), tr("panels.organize.msg_invalid_range", "El rango de páginas es inválido o está vacío."))
            return

        output_path = self.output_name_bar.resolve_output_path(self._current_file)

        self.progress_panel.start(tr("panels.organize.progress_deleting", "Eliminando páginas del PDF..."), output_path=output_path, input_path=self._current_file, tool_id="organize")
        self.btn_delete.setEnabled(False)

        self._worker = PDFWorker(
            delete_pages, self._current_file, output_path, page_indices
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _start_number_pages(self):
        if not self._current_file:
            QMessageBox.warning(self, tr("panels.compress.msg_no_file_title", "Sin archivo"), tr("panels.organize.msg_no_file", "Selecciona un archivo PDF primero."))
            return

        fmt = self.combo_number_format.currentText().strip() or "Página {page} de {total}"
        pos = self.combo_number_pos.currentData() or "bottom-right"
        f_size = self.spin_number_size.value()
        margin = float(self.spin_number_margin.value())

        output_path = self.output_name_bar.resolve_output_path(self._current_file)
        self.progress_panel.start(tr("panels.organize.progress_numbering", "Insertando foliado en el PDF..."), output_path=output_path, input_path=self._current_file, tool_id="organize")
        self.btn_number.setEnabled(False)

        self._worker = PDFWorker(
            add_page_numbers,
            self._current_file,
            output_path,
            fmt,
            pos,
            f_size,
            margin
        )
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_finished(self, success: bool, message: str):
        self.progress_panel.finish(success, message)
        self.btn_rotate.setEnabled(True)
        self.btn_delete.setEnabled(True)
        if hasattr(self, "btn_number"):
            self.btn_number.setEnabled(True)

    def _cancel_operation(self):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(2000)
        self.progress_panel.reset()
        self.btn_rotate.setEnabled(True)
        self.btn_delete.setEnabled(True)
        if hasattr(self, "btn_number"):
            self.btn_number.setEnabled(True)
