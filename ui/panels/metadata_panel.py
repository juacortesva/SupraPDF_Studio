"""
Panel de Inspección Forense, Edición y Sanitización de Metadatos PDF para SupraPDF Studio (v1.1.0 Onyx).
Consume el motor de dominio core/metadata/metadata_inspector.py.
Permite auditar el diccionario /Info, flujos XML XMP, permisos, fuentes, imágenes
y ejecutar purgas forenses destructivas al 100%.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit,
    QMessageBox, QFrame, QScrollArea, QFileDialog, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta

from ui.panels.base_panel import BasePanel
from ui.drop_zone import DropZone
from core.metadata.metadata_inspector import inspect_metadata, update_metadata, sanitize_metadata
from utils.helpers import (
    format_file_size,
    get_default_open_dir,
    remember_last_open_dir,
    get_output_path,
    get_unique_output_path,
)
from utils.theme import TOOL_COLORS, get_resolved_theme, theme_manager, get_theme_tokens, ThemeTokens
from core.i18n import tr, i18n

ACCENT = TOOL_COLORS.get("metadata", "#22C55E")


class StatusBadge(QFrame):
    """Badge de estado para características técnicas y de seguridad del PDF."""

    def __init__(self, text: str, is_active: bool = True, active_color: str = "#22C55E", parent=None):
        super().__init__(parent)
        self.setFixedHeight(28)
        self.active_color = active_color
        self._is_active = is_active
        self._text = text

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(6)

        self.lbl = QLabel(text)
        self.lbl.setStyleSheet("background: transparent; border: none; font-size: 8.5pt; font-weight: 600;")
        layout.addWidget(self.lbl)

        self._apply_style()

    def set_status(self, text: str, is_active: bool):
        self._text = text
        self._is_active = is_active
        self.lbl.setText(text)
        self._apply_style()

    def _apply_style(self):
        is_dark = get_resolved_theme() == "dark"
        if self._is_active:
            bg_col = "#143D2A" if is_dark else "#DCFCE7"
            txt_col = "#22C55E" if is_dark else "#15803D"
            border_col = "#22C55E"
        else:
            bg_col = "#27272A" if is_dark else "#F1F5F9"
            txt_col = "#94A3B8" if is_dark else "#64748B"
            border_col = "#3F3F46" if is_dark else "#CBD5E1"

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_col};
                border: 1px solid {border_col};
                border-radius: 6px;
            }}
        """)
        self.lbl.setStyleSheet(f"background: transparent; border: none; font-size: 8.5pt; font-weight: 600; color: {txt_col};")


class MetadataPanel(BasePanel):
    """Panel visual para la inspección forense, edición y sanitización de metadatos PDF."""

    action_completed = Signal(str, str)  # (tool_id, output_path)

    def __init__(self, parent=None):
        self._current_file: Optional[str] = None
        self._current_metadata: Optional[Dict[str, Any]] = None
        super().__init__(parent)

        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(get_resolved_theme(), get_theme_tokens())

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(32, 28, 32, 28)
        main_layout.setSpacing(16)

        # Header con Título y Subtítulo
        header_h = QHBoxLayout()
        header_h.setSpacing(14)

        self.icon_header = QLabel()
        self.icon_header.setFixedSize(36, 36)
        self.icon_header.setStyleSheet("background: transparent; border: none;")
        self.icon_header.setPixmap(qta.icon("fa5s.fingerprint", color=ACCENT).pixmap(32, 32))
        header_h.addWidget(self.icon_header)

        v_head = QVBoxLayout()
        v_head.setSpacing(2)
        self.lbl_title = QLabel(tr("panels.metadata.title", "Inspección Forense y Metadatos PDF"))
        self.lbl_title.setStyleSheet("font-size: 16pt; font-weight: 800; color: #FFFFFF; background: transparent; border: none;")

        self.lbl_subtitle = QLabel(tr("panels.metadata.subtitle", "Audita, edita y sanitiza el diccionario /Info, flujos XML XMP y huellas digitales de documentos PDF."))
        self.lbl_subtitle.setStyleSheet("font-size: 9.5pt; color: #94A3B8; background: transparent; border: none;")

        v_head.addWidget(self.lbl_title)
        v_head.addWidget(self.lbl_subtitle)
        header_h.addLayout(v_head)
        header_h.addStretch()

        main_layout.addLayout(header_h)

        # Separador superior
        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.HLine)
        self.sep.setStyleSheet("max-height: 1px; border: none;")
        main_layout.addWidget(self.sep)

        # DropZone para cargar documentos
        self.drop_zone = DropZone(
            single_file=True,
            allowed_extensions=[".pdf"],
            dialog_filter="Archivos PDF (*.pdf)",
            dialog_title="Seleccionar PDF para Auditoría de Metadatos",
            accent_color=ACCENT
        )
        self.drop_zone.files_dropped.connect(self._load_file)
        main_layout.addWidget(self.drop_zone)

        # Contenedor de Detalles del Documento (oculto hasta cargar un archivo)
        self.details_widget = QWidget()
        self.details_layout = QVBoxLayout(self.details_widget)
        self.details_layout.setContentsMargins(0, 0, 0, 0)
        self.details_layout.setSpacing(12)

        # Barra de Resumen del Documento y Badges
        self.summary_card = QFrame()
        self.summary_card.setObjectName("summary_card")
        sum_layout = QVBoxLayout(self.summary_card)
        sum_layout.setContentsMargins(14, 10, 14, 10)
        sum_layout.setSpacing(8)

        sum_top_h = QHBoxLayout()
        self.lbl_filename = QLabel("")
        self.lbl_filesize = QLabel("")

        sum_top_h.addWidget(self.lbl_filename)
        sum_top_h.addSpacing(10)
        sum_top_h.addWidget(self.lbl_filesize)
        sum_top_h.addStretch()

        # Botón para cambiar archivo
        self.btn_change_file = QPushButton(tr("buttons.change_file", "Cargar otro archivo"))
        self.btn_change_file.setIcon(qta.icon("fa5s.folder-open", color="#94A3B8"))
        self.btn_change_file.clicked.connect(self._on_change_file_clicked)
        sum_top_h.addWidget(self.btn_change_file)

        sum_layout.addLayout(sum_top_h)

        # Fila de Badges
        self.badges_layout = QHBoxLayout()
        self.badges_layout.setSpacing(8)

        self.badge_version = StatusBadge("PDF 1.4", is_active=True)
        self.badge_pages = StatusBadge("0 Páginas", is_active=True)
        self.badge_encryption = StatusBadge("Sin Cifrar", is_active=True)
        self.badge_xmp = StatusBadge("XMP: Presente", is_active=True)
        self.badge_fonts = StatusBadge("0 Fuentes", is_active=False)
        self.badge_images = StatusBadge("0 Imágenes", is_active=False)

        self.badges_layout.addWidget(self.badge_version)
        self.badges_layout.addWidget(self.badge_pages)
        self.badges_layout.addWidget(self.badge_encryption)
        self.badges_layout.addWidget(self.badge_xmp)
        self.badges_layout.addWidget(self.badge_fonts)
        self.badges_layout.addWidget(self.badge_images)
        self.badges_layout.addStretch()

        sum_layout.addLayout(self.badges_layout)
        self.details_layout.addWidget(self.summary_card)

        # Filtro de búsqueda en tiempo real
        filter_h = QHBoxLayout()
        filter_h.setSpacing(10)

        self.txt_filter = QLineEdit()
        self.txt_filter.setPlaceholderText(tr("panels.metadata.filter_placeholder", "Filtrar propiedades o valores..."))
        self.txt_filter.textChanged.connect(self._filter_table)
        filter_h.addWidget(self.txt_filter)

        self.details_layout.addLayout(filter_h)

        # Tabla interactiva de Metadatos
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels([
            tr("panels.metadata.col_category", "Categoría"),
            tr("panels.metadata.col_property", "Propiedad"),
            tr("panels.metadata.col_value", "Valor (Doble clic para editar /Info)")
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.details_layout.addWidget(self.table, 1)

        # Barra de Acciones Inferiores
        actions_h = QHBoxLayout()
        actions_h.setSpacing(12)

        # Botón Guardar Cambios
        self.btn_save_metadata = QPushButton(tr("panels.metadata.btn_save", "Guardar Metadatos Actualizados"))
        self.btn_save_metadata.setIcon(qta.icon("fa5s.save", color="#FFFFFF"))
        self.btn_save_metadata.setFixedHeight(38)
        self.btn_save_metadata.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_metadata.clicked.connect(self._on_save_metadata_clicked)
        actions_h.addWidget(self.btn_save_metadata)

        # Botón Sanitización Forense Total (Acción Destructiva)
        self.btn_sanitize = QPushButton(tr("panels.metadata.btn_sanitize", "Sanitización Forense Total (Purga Destructiva)"))
        self.btn_sanitize.setIcon(qta.icon("fa5s.trash-alt", color="#FFFFFF"))
        self.btn_sanitize.setFixedHeight(38)
        self.btn_sanitize.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sanitize.clicked.connect(self._on_sanitize_clicked)
        self.btn_sanitize.clicked.connect(self._on_sanitize_clicked)
        actions_h.addWidget(self.btn_sanitize)

        actions_h.addStretch()
        self.details_layout.addLayout(actions_h)

        main_layout.addWidget(self.details_widget, 1)

        # Estado inicial: solo DropZone visible
        self.details_widget.setVisible(False)

    def _load_file(self, files: list[str]):
        """Carga e inspecciona los metadatos de un archivo PDF."""
        if not files:
            return
        path = files[0]
        if not os.path.exists(path) or not path.lower().endswith(".pdf"):
            QMessageBox.critical(self, "Error", f"Archivo PDF inválido: '{path}'")
            return

        try:
            self._current_file = path
            remember_last_open_dir(path)
            self._current_metadata = inspect_metadata(path)
            self._populate_ui()
            self.drop_zone.setVisible(False)
            self.details_widget.setVisible(True)
        except Exception as e:
            QMessageBox.critical(self, "Fallo al inspeccionar PDF", f"No se pudo auditar el documento:\n{str(e)}")

    def _populate_ui(self):
        """Puebla los badges y la tabla interactiva a partir de la auditoría de metadatos."""
        if not self._current_metadata or not self._current_file:
            return

        meta = self._current_metadata
        filename = os.path.basename(self._current_file)
        self.lbl_filename.setText(filename)
        self.lbl_filesize.setText(f"({format_file_size(meta['file_size_bytes'])})")

        # Badges
        self.badge_version.set_status(f"PDF {meta.get('pdf_version', '1.4')}", is_active=True)
        self.badge_pages.set_status(f"{meta.get('pages_count', 0)} Páginas", is_active=True)

        is_enc = meta.get("is_encrypted", False)
        self.badge_encryption.set_status("Cifrado: Sí" if is_enc else "Sin Cifrar", is_active=not is_enc)

        has_xmp = meta.get("has_xmp", False)
        self.badge_xmp.set_status("XMP: Presente" if has_xmp else "Sin XMP", is_active=has_xmp)

        fonts_cnt = meta.get("fonts_count", 0)
        self.badge_fonts.set_status(f"{fonts_cnt} Fuentes", is_active=fonts_cnt > 0)

        images_cnt = meta.get("images_count", 0)
        self.badge_images.set_status(f"{images_cnt} Imágenes", is_active=images_cnt > 0)

        # Poblar tabla
        self.table.setRowCount(0)

        # 1. Metadatos /Info Estándar
        info_keys = [
            ("Title", "Título"),
            ("Author", "Autor"),
            ("Subject", "Asunto"),
            ("Keywords", "Palabras Clave"),
            ("Creator", "Creador / Software"),
            ("Producer", "Productor"),
            ("CreationDate", "Fecha de Creación"),
            ("ModDate", "Fecha de Modificación")
        ]
        info_dict = meta.get("info", {})
        seen_keys = set()

        for key, display_name in info_keys:
            seen_keys.add(key)
            val = info_dict.get(key, "")
            self._add_table_row("/Info Estándar", display_name, val, is_editable=True, raw_key=key)

        # Otras claves no estándar en /Info
        for k, v in info_dict.items():
            if k not in seen_keys:
                self._add_table_row("/Info Personalizado", k, str(v), is_editable=True, raw_key=k)

        # 2. Metadatos XMP
        xmp_fields = meta.get("xmp_fields", {})
        for x_k, x_v in sorted(xmp_fields.items()):
            self._add_table_row("Avanzado (XML XMP)", x_k, str(x_v), is_editable=False, raw_key=x_k)

        # 3. Propiedades Forenses y Permisos
        perms = meta.get("permissions", {})
        perm_summary = f"Impresión: {'Sí' if perms.get('can_print') else 'No'} | Copia: {'Sí' if perms.get('can_copy') else 'No'} | Modificación: {'Sí' if perms.get('can_modify') else 'No'}"
        self._add_table_row("Seguridad y Permisos", "Permisos de Acceso", perm_summary, is_editable=False, raw_key="permissions")

        fonts_list = meta.get("fonts", [])
        if fonts_list:
            fonts_str = ", ".join(f["name"] for f in fonts_list[:8])
            if len(fonts_list) > 8:
                fonts_str += f" (+{len(fonts_list) - 8} más)"
            self._add_table_row("Estructura Documental", "Fuentes Detectadas", fonts_str, is_editable=False, raw_key="fonts")

    def _add_table_row(self, category: str, prop_name: str, value: str, is_editable: bool, raw_key: str):
        row = self.table.rowCount()
        self.table.insertRow(row)

        item_cat = QTableWidgetItem(category)
        item_cat.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)

        item_prop = QTableWidgetItem(prop_name)
        item_prop.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        item_prop.setData(Qt.ItemDataRole.UserRole, raw_key)

        item_val = QTableWidgetItem(value)
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if is_editable:
            flags |= Qt.ItemFlag.ItemIsEditable
        item_val.setFlags(flags)

        self.table.setItem(row, 0, item_cat)
        self.table.setItem(row, 1, item_prop)
        self.table.setItem(row, 2, item_val)

    def _filter_table(self, query: str):
        """Filtra las filas de la tabla en base al texto ingresado."""
        q = query.strip().lower()
        for r in range(self.table.rowCount()):
            cat = self.table.item(r, 0).text().lower()
            prop = self.table.item(r, 1).text().lower()
            val = self.table.item(r, 2).text().lower()
            visible = (q in cat or q in prop or q in val) if q else True
            self.table.setRowHidden(r, not visible)

    def _on_save_metadata_clicked(self):
        """Lee los valores editados de /Info y exporta un nuevo PDF."""
        if not self._current_file:
            return

        # Recoger claves editables de la tabla
        new_meta: Dict[str, str] = {}
        for r in range(self.table.rowCount()):
            cat_item = self.table.item(r, 0)
            if cat_item and "/Info" in cat_item.text():
                prop_item = self.table.item(r, 1)
                val_item = self.table.item(r, 2)
                raw_key = prop_item.data(Qt.ItemDataRole.UserRole) or prop_item.text()
                new_meta[raw_key] = val_item.text().strip()

        default_out = get_unique_output_path(get_output_path(self._current_file, "_metadata.pdf"))
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("panels.metadata.save_dialog_title", "Guardar PDF con Metadatos Actualizados"),
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not out_path:
            return

        try:
            saved_file = update_metadata(
                pdf_path=self._current_file,
                output_pdf=out_path,
                new_metadata=new_meta
            )
            remember_last_open_dir(saved_file)
            QMessageBox.information(
                self,
                tr("dialogs.success_title", "Operación Exitosa"),
                f"El archivo con metadatos actualizados ha sido guardado exitosamente en:\n{saved_file}"
            )
            self.action_completed.emit("metadata_update", saved_file)
        except Exception as e:
            QMessageBox.critical(self, "Error al guardar", f"No se pudo guardar el archivo:\n{str(e)}")

    def _on_sanitize_clicked(self):
        """Ejecuta la purga destructiva irreversible de metadatos forenses."""
        if not self._current_file:
            return

        confirm = QMessageBox.warning(
            self,
            tr("panels.metadata.confirm_sanitize_title", "Confirmar Sanitización Forense Total"),
            tr(
                "panels.metadata.confirm_sanitize_msg",
                "¿Deseas purgar de forma destructiva e irreversible todos los metadatos /Info, flujos XML XMP, "
                "miniaturas embebidas y huellas privadas del documento?\n\n"
                "Esta acción creará un nuevo archivo PDF 100% libre de rastros forenses."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        default_out = get_unique_output_path(get_output_path(self._current_file, "_sanitized.pdf"))
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("panels.metadata.sanitize_dialog_title", "Guardar PDF Sanitizado (Limpio)"),
            default_out,
            "Archivos PDF (*.pdf)"
        )
        if not out_path:
            return

        try:
            res = sanitize_metadata(
                pdf_path=self._current_file,
                output_pdf=out_path
            )
            remember_last_open_dir(res["output_pdf"])
            removed = ", ".join(res.get("removed_fields", [])) or "Ninguno"
            xmp = "Sí" if res.get("xmp_purged") else "No"
            QMessageBox.information(
                self,
                tr("panels.metadata.sanitize_success_title", "Sanitización Forense Exitosa"),
                f"El PDF ha sido purgado y sanitizado al 100%:\n{res['output_pdf']}\n\n"
                f"• Campos /Info eliminados: {removed}\n"
                f"• Flujo XML XMP purgado: {xmp}"
            )
            self.action_completed.emit("metadata_sanitize", res["output_pdf"])
        except Exception as e:
            QMessageBox.critical(self, "Error al sanitizar", f"No se pudo sanitizar el archivo:\n{str(e)}")

    def _on_change_file_clicked(self):
        """Permite cargar otro documento restaurando la visualización de la DropZone."""
        self.details_widget.setVisible(False)
        self.drop_zone.setVisible(True)
        self._current_file = None
        self._current_metadata = None

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza las etiquetas y textos del panel cuando cambia el idioma."""
        self.lbl_title.setText(tr("panels.metadata.title", "Inspección Forense y Metadatos PDF"))
        self.lbl_subtitle.setText(tr("panels.metadata.subtitle", "Audita, edita y sanitiza el diccionario /Info, flujos XML XMP y huellas digitales de documentos PDF."))
        self.btn_change_file.setText(tr("buttons.change_file", "Cargar otro archivo"))
        self.btn_save_metadata.setText(tr("panels.metadata.btn_save", "Guardar Metadatos Actualizados"))
        self.btn_sanitize.setText(tr("panels.metadata.btn_sanitize", "Sanitización Forense Total (Purga Destructiva)"))
        self.txt_filter.setPlaceholderText(tr("panels.metadata.filter_placeholder", "Filtrar propiedades o valores..."))

    def update_theme(self, mode: str):
        """Compatibilidad con invocaciones directas de update_theme."""
        self.apply_theme(mode, get_theme_tokens(mode))

    def apply_theme(self, mode: str, tokens: ThemeTokens):
        """Ajusta integralmente todas las paletas ante cambios de tema Claro u Oscuro."""
        is_dark = mode == "dark"

        self.lbl_title.setStyleSheet(f"font-size: 16pt; font-weight: 800; color: {tokens.text_primary}; background: transparent; border: none;")
        self.lbl_subtitle.setStyleSheet(f"font-size: 9.5pt; color: {tokens.text_secondary}; background: transparent; border: none;")
        if hasattr(self, "sep"):
            self.sep.setStyleSheet(f"background-color: {tokens.border_subtle}; max-height: 1px; border: none;")

        if hasattr(self, "lbl_filename"):
            self.lbl_filename.setStyleSheet(f"font-size: 11pt; font-weight: 700; color: {tokens.text_primary}; background: transparent; border: none;")
            self.lbl_filesize.setStyleSheet(f"font-size: 9pt; color: {tokens.text_secondary}; background: transparent; border: none;")

        if hasattr(self, "summary_card"):
            self.summary_card.setStyleSheet(f"""
                QFrame#summary_card {{
                    background-color: {tokens.bg_card};
                    border: 1px solid {tokens.border_subtle};
                    border-radius: 8px;
                    padding: 10px;
                }}
            """)

        if hasattr(self, "btn_change_file"):
            self.btn_change_file.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: 1px solid {tokens.border_subtle};
                    border-radius: 6px;
                    color: {tokens.text_primary};
                    font-size: 8.5pt;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{
                    background-color: {tokens.bg_app};
                    border-color: {tokens.accent};
                    color: {tokens.text_primary};
                }}
            """)
            self.btn_change_file.setIcon(qta.icon("fa5s.folder-open", color=tokens.text_secondary))

        if hasattr(self, "txt_filter"):
            self.txt_filter.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {tokens.bg_input};
                    border: 1px solid {tokens.border_subtle};
                    border-radius: 6px;
                    color: {tokens.text_primary};
                    font-size: 9pt;
                    padding: 6px 12px;
                }}
                QLineEdit:focus {{
                    border: 1px solid {tokens.accent};
                }}
            """)

        if hasattr(self, "table"):
            self.table.setStyleSheet(f"""
                QTableWidget {{
                    background-color: {tokens.bg_table};
                    alternate-background-color: {tokens.bg_table_alt};
                    border: 1px solid {tokens.border_subtle};
                    border-radius: 8px;
                    gridline-color: {tokens.border_subtle};
                    color: {tokens.text_primary};
                    font-size: 9pt;
                }}
                QHeaderView::section {{
                    background-color: {tokens.bg_table_header};
                    color: {tokens.text_secondary};
                    font-weight: 700;
                    font-size: 8.5pt;
                    padding: 8px;
                    border: 1px solid {tokens.border_subtle};
                }}
                QTableWidget::item:selected {{
                    background-color: {'#143D2A' if is_dark else '#DCFCE7'};
                    color: {'#22C55E' if is_dark else '#15803D'};
                }}
            """)

        if hasattr(self, "btn_save_metadata"):
            self.btn_save_metadata.setStyleSheet(f"""
                QPushButton {{
                    background-color: #22C55E;
                    border: 1px solid #22C55E;
                    border-radius: 6px;
                    color: #FFFFFF;
                    font-size: 9pt;
                    font-weight: 700;
                    padding: 6px 18px;
                }}
                QPushButton:hover {{
                    background-color: #16A34A;
                    border-color: #16A34A;
                }}
                QPushButton:disabled {{
                    background-color: {'#27272A' if is_dark else '#E2E8F0'};
                    border-color: {tokens.border_subtle};
                    color: {tokens.text_muted};
                }}
            """)

        if hasattr(self, "btn_sanitize"):
            self.btn_sanitize.setStyleSheet(f"""
                QPushButton {{
                    background-color: #DC2626;
                    border: 1px solid #EF4444;
                    border-radius: 6px;
                    color: #FFFFFF;
                    font-size: 9pt;
                    font-weight: 700;
                    padding: 6px 18px;
                }}
                QPushButton:hover {{
                    background-color: #B91C1C;
                    border-color: #DC2626;
                }}
                QPushButton:disabled {{
                    background-color: {'#27272A' if is_dark else '#E2E8F0'};
                    border-color: {tokens.border_subtle};
                    color: {tokens.text_muted};
                }}
            """)

        # Badges
        for badge in (getattr(self, "badge_version", None),
                      getattr(self, "badge_pages", None),
                      getattr(self, "badge_encryption", None),
                      getattr(self, "badge_xmp", None),
                      getattr(self, "badge_fonts", None),
                      getattr(self, "badge_images", None)):
            if badge is not None and hasattr(badge, "_apply_style"):
                badge._apply_style()
