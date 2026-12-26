"""
Barra de progreso flotante y panel de estado con acciones rápidas y continuidad de flujo (v1.2.0-dev).
Incluye botones 'Abrir Archivo', 'Abrir Carpeta', 'Continuar procesando en...' y auditoría automática en SQLite.
"""
import os
import subprocess
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QSizePolicy, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices
import qtawesome as qta
from utils.theme import (
    COLORS, get_resolved_theme, get_theme_tokens, theme_manager, configure_floating_menu
)
from utils.tool_catalog import build_continue_menu
from core.history_repository import history_repo
from core.pipeline_manager import pipeline_manager
from core.settings_manager import settings_manager
from core.i18n import tr, i18n


class ProgressPanel(QWidget):
    """Panel de progreso para operaciones con auditoría y continuidad de pipeline."""

    cancelled = Signal()

    def __init__(self, parent=None, accent_color: str = None, tool_id: str = "generic"):
        super().__init__(parent)
        self.accent_color = accent_color or COLORS["accent_primary"]
        self.tool_id = tool_id
        self._output_path: str | None = None
        self._input_path: str | None = None
        self.setVisible(False)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)
        self.update_theme(get_resolved_theme())

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza los textos del panel de progreso y reconstruye el menú de continuidad al cambiar el idioma."""
        self.cancel_btn.setText(tr("buttons.cancel", "Cancelar"))
        is_dir = bool(self._output_path and os.path.isdir(self._output_path))
        self.btn_open_file.setText(
            tr("buttons.open_folder", "Abrir Carpeta") if is_dir else tr("buttons.open_file", "Abrir Archivo")
        )
        self.btn_open_folder.setText(tr("buttons.open_folder", "Abrir Carpeta"))
        self.btn_continue.setText(tr("buttons.continue_flow", "Continuar procesando en..."))
        self._setup_continue_menu()

    def update_theme(self, mode: str = None):
        """Actualiza el esquema cromático de la barra de progreso."""
        is_dark = get_resolved_theme() == "dark"
        bg_card = "#242426" if is_dark else "#FFFFFF"
        bdr_card = "#38383B" if is_dark else "#CBD5E1"
        txt_title = "#FFFFFF" if is_dark else "#111827"
        txt_sub = "#ABABAB" if is_dark else "#4B5563"
        pb_bg = "#333336" if is_dark else "#E2E8F0"
        btn_fld_bg = "#2C2C2E" if is_dark else "#F1F5F9"
        btn_fld_bdr = "#3D3D3F" if is_dark else "#CBD5E1"
        btn_fld_txt = "#FFFFFF" if is_dark else "#111827"

        self.setStyleSheet(f"""
            QWidget#progress_container {{
                background-color: {bg_card};
                border: 1px solid {bdr_card};
                border-radius: 10px;
            }}
        """)
        if hasattr(self, "title_label"):
            self.title_label.setStyleSheet(
                f"background: transparent; border: none; font-size: 10.5pt; font-weight: 600; color: {txt_title};"
            )
        if hasattr(self, "status_label"):
            self.status_label.setStyleSheet(
                f"background: transparent; border: none; color: {txt_sub}; font-size: 9pt;"
            )
        if hasattr(self, "progress_bar"):
            self.progress_bar.setStyleSheet(f"""
                QProgressBar {{
                    background-color: {pb_bg};
                    border: none;
                    border-radius: 3px;
                }}
                QProgressBar::chunk {{
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 {self.accent_color}, stop:1 #06B6D4);
                    border-radius: 3px;
                }}
            """)
        if hasattr(self, "btn_open_folder"):
            fld_icon_col = "#FFFFFF" if is_dark else "#1E293B"
            self.btn_open_folder.setIcon(qta.icon("fa5s.folder-open", color=fld_icon_col))
            self.btn_open_folder.setStyleSheet(f"""
                QPushButton {{
                    background-color: {btn_fld_bg};
                    border: 1px solid {btn_fld_bdr};
                    border-radius: 7px;
                    color: {btn_fld_txt};
                    font-weight: 600;
                    font-size: 9pt;
                    padding: 6px 14px;
                }}
                QPushButton:hover {{
                    background-color: {'#3A3A3C' if is_dark else '#E2E8F0'};
                    border-color: #22C55E;
                }}
            """)
        if hasattr(self, "btn_continue"):
            btn_cnt_bg = "#143D2A" if is_dark else "#DCFCE7"
            btn_cnt_txt = "#FFFFFF" if is_dark else "#15803D"
            btn_cnt_hov = "#16A34A" if is_dark else "#BBF7D0"
            self.btn_continue.setStyleSheet(f"""
                QPushButton {{
                    background-color: {btn_cnt_bg};
                    border: 1px solid #22C55E;
                    border-radius: 7px;
                    color: {btn_cnt_txt};
                    font-weight: 600;
                    font-size: 9pt;
                    padding: 6px 14px;
                }}
                QPushButton:hover {{
                    background-color: {btn_cnt_hov};
                    border-color: #22C55E;
                }}
            """)
        if hasattr(self, "continue_menu") and self.continue_menu is not None:
            configure_floating_menu(self.continue_menu)
            more_menu = getattr(self.continue_menu, "more_menu", None)
            if more_menu is not None:
                configure_floating_menu(more_menu)

    def _setup_ui(self):
        self.setStyleSheet("""
            QWidget#progress_container {
                background-color: #242426;
                border: 1px solid #38383B;
                border-radius: 10px;
            }
        """)
        self.setObjectName("progress_container")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)

        # Fila superior: icono de estado + título + botón cancelar
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.status_icon = QLabel()
        self.status_icon.setFixedSize(20, 20)
        self.status_icon.setStyleSheet("background: transparent; border: none;")
        self._set_icon("fa5s.spinner", self.accent_color)

        self.title_label = QLabel(tr("progress.processing", "Procesando..."))
        self.title_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 10.5pt; font-weight: 600; color: #FFFFFF;"
        )

        self.cancel_btn = QPushButton(tr("buttons.cancel", "Cancelar"))
        self.cancel_btn.setIcon(qta.icon("fa5s.times", color="#EF4444"))
        self.cancel_btn.setFixedWidth(105)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #EF4444;
                border-radius: 6px;
                color: #EF4444;
                font-size: 9pt;
                padding: 4px 8px;
                min-height: 26px;
            }
            QPushButton:hover {
                background: #EF4444;
                color: #FFFFFF;
            }
        """)
        self.cancel_btn.clicked.connect(self.cancelled.emit)

        top_row.addWidget(self.status_icon)
        top_row.addWidget(self.title_label)
        top_row.addStretch()
        top_row.addWidget(self.cancel_btn)

        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: #333336;
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {self.accent_color}, stop:1 #06B6D4);
                border-radius: 3px;
            }}
        """)

        # Mensaje de estado
        self.status_label = QLabel(tr("progress.starting", "Iniciando..."))
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 9pt;"
        )

        # Contenedor de acciones rápidas post-procesado y continuidad
        self.actions_widget = QWidget()
        self.actions_widget.setStyleSheet("background: transparent; border: none;")
        actions_layout = QHBoxLayout(self.actions_widget)
        actions_layout.setContentsMargins(0, 4, 0, 0)
        actions_layout.setSpacing(8)

        # Botón Abrir Archivo
        self.btn_open_file = QPushButton(tr("buttons.open_file", "Abrir Archivo"))
        self.btn_open_file.setIcon(qta.icon("fa5s.external-link-alt", color="#FFFFFF"))
        self.btn_open_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_file.setMinimumHeight(34)
        self.btn_open_file.setStyleSheet("""
            QPushButton {
                background-color: #22C55E;
                border: 1px solid #22C55E;
                border-radius: 7px;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 9pt;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #16A34A;
                border-color: #16A34A;
            }
            QPushButton:pressed {
                background-color: #15803D;
            }
        """)
        self.btn_open_file.clicked.connect(self._open_output_file)

        # Botón Abrir Carpeta
        self.btn_open_folder = QPushButton(tr("buttons.open_folder", "Abrir Carpeta"))
        self.btn_open_folder.setIcon(qta.icon("fa5s.folder-open", color="#FFFFFF"))
        self.btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_folder.setMinimumHeight(34)
        self.btn_open_folder.setStyleSheet("""
            QPushButton {
                background-color: #2C2C2E;
                border: 1px solid #3D3D3F;
                border-radius: 7px;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 9pt;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #3A3A3C;
                border-color: #22C55E;
            }
        """)
        self.btn_open_folder.clicked.connect(self._open_output_folder)

        # Botón de Continuidad: "Continuar procesando en..."
        self.btn_continue = QPushButton(tr("buttons.continue_flow", "Continuar procesando en..."))
        self.btn_continue.setIcon(qta.icon("fa5s.arrow-right", color="#22C55E"))
        self.btn_continue.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_continue.setMinimumHeight(34)
        self.btn_continue.setStyleSheet("""
            QPushButton {
                background-color: #143D2A;
                border: 1px solid #22C55E;
                border-radius: 7px;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 9pt;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #16A34A;
                border-color: #22C55E;
            }
        """)
        self._setup_continue_menu()

        actions_layout.addWidget(self.btn_open_file)
        actions_layout.addWidget(self.btn_open_folder)
        actions_layout.addWidget(self.btn_continue)
        actions_layout.addStretch()
        self.actions_widget.setVisible(False)

        layout.addLayout(top_row)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)
        layout.addWidget(self.actions_widget)

    def _setup_continue_menu(self):
        """Crea el menú contextual desplegable unificado (recientes + ...more) para el pipeline."""
        old_menu = getattr(self, "continue_menu", None)
        self.continue_menu = build_continue_menu(
            self,
            self._trigger_pipeline_transfer,
            current_tool_id=self.tool_id,
        )
        self.btn_continue.setMenu(self.continue_menu)
        if old_menu is not None:
            old_menu.deleteLater()

    def _trigger_pipeline_transfer(self, target_tool_id: str):
        """Envía el archivo activo al PipelineManager para conmutar y cargarlo."""
        if self._output_path and os.path.exists(self._output_path):
            pipeline_manager.transfer_to_tool(target_tool_id, self._output_path)
        else:
            QMessageBox.warning(
                self,
                tr("progress.file_unavailable_title", "Archivo no disponible"),
                tr("progress.file_unavailable_msg", "No hay un archivo disponible para transferir."),
            )

    def _set_icon(self, icon_name: str, color: str = None):
        try:
            c = color or self.accent_color
            pix = qta.icon(icon_name, color=c).pixmap(18, 18)
            self.status_icon.setPixmap(pix)
        except Exception:
            pass

    def set_output_path(self, path: str | list | None):
        """Registra la ruta del archivo o carpeta resultante para las acciones rápidas."""
        if isinstance(path, list) and path:
            self._output_path = str(path[0])
        elif isinstance(path, str):
            self._output_path = path
        else:
            self._output_path = None

    def start(self, title: str = None, output_path: str = None, input_path: str = None, tool_id: str = None):
        """Muestra el panel e inicia la animación."""
        if tool_id and tool_id != self.tool_id:
            self.tool_id = tool_id
            self._setup_continue_menu()
        elif tool_id:
            self.tool_id = tool_id
        if input_path:
            self._input_path = input_path
        if output_path:
            self.set_output_path(output_path)

        txt_title = get_theme_tokens().text_primary
        self._set_icon("fa5s.circle-notch", self.accent_color)
        self.title_label.setText(title or tr("progress.processing", "Procesando..."))
        self.title_label.setStyleSheet(
            f"background: transparent; border: none; font-size: 10.5pt; font-weight: 600; color: {txt_title};"
        )
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("progress.starting", "Iniciando..."))
        self.cancel_btn.setVisible(True)
        self.cancel_btn.setEnabled(True)
        self.actions_widget.setVisible(False)
        self.setVisible(True)

    def update_progress(self, value: int, message: str = None):
        self.progress_bar.setValue(value)
        if message is not None:
            self.status_label.setText(message)

    def update_status(self, message: str):
        self.status_label.setText(message)

    # Aliases retrocompatibles
    set_progress = update_progress
    set_status = update_status

    def finish(self, success: bool, message: str, output_path: str = None):
        """Finaliza el panel con resultado, registra auditoría en DB y muestra botones si tuvo éxito."""
        if output_path:
            self.set_output_path(output_path)
        elif not self._output_path and isinstance(message, str) and os.path.exists(message):
            self.set_output_path(message)

        self.progress_bar.setValue(100 if success else self.progress_bar.value())
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setVisible(False)

        # Registro automático de auditoría en base de datos SQLite
        try:
            history_repo.add_record(
                tool_id=self.tool_id,
                input_path=self._input_path,
                output_path=self._output_path,
                status="SUCCESS" if success else "FAILED"
            )
        except Exception:
            pass

        if success:
            if self._output_path and os.path.isfile(self._output_path):
                settings_manager.scrub_metadata_if_enabled(self._output_path)
            self._set_icon("fa5s.check-circle", "#22C55E")
            self.title_label.setText(tr("progress.completed", "Completado con éxito"))
            self.title_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10.5pt; font-weight: 600; color: #22C55E;"
            )
            if self._output_path and os.path.exists(self._output_path):
                is_dir = os.path.isdir(self._output_path)
                self.btn_open_file.setText(tr("buttons.open_folder", "Abrir Carpeta") if is_dir else tr("buttons.open_file", "Abrir Archivo"))
                # Refrescar menú de continuidad con herramientas recientes y estado beta actual
                self._setup_continue_menu()
                # Habilitar botón de continuidad para archivos generados
                self.btn_continue.setVisible(not is_dir)
                pipeline_manager.set_active_file(self._output_path)
                self.actions_widget.setVisible(True)
            else:
                self.actions_widget.setVisible(False)
        else:
            self._set_icon("fa5s.exclamation-circle", "#EF4444")
            self.title_label.setText(tr("progress.error", "Error en la operación"))
            self.title_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10.5pt; font-weight: 600; color: #EF4444;"
            )
            self.actions_widget.setVisible(False)

        self.status_label.setText(message)

    def _open_output_file(self):
        """Abre el archivo o directorio resultante en el sistema operativo."""
        if not self._output_path or not os.path.exists(self._output_path):
            QMessageBox.warning(self, tr("dialogs.file_not_found_title", "Archivo no encontrado"), tr("dialogs.file_not_found_msg", "El archivo resultante ya no se encuentra en la ruta."))
            return
        try:
            os.startfile(os.path.normpath(self._output_path))
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._output_path))

    def _open_output_folder(self):
        """Abre el Explorador de Windows seleccionando el archivo resultante."""
        if not self._output_path or not os.path.exists(self._output_path):
            QMessageBox.warning(self, tr("dialogs.folder_not_found_title", "Ruta no encontrada"), tr("dialogs.folder_not_found_msg", "La carpeta de destino no existe."))
            return
        norm_path = os.path.normpath(self._output_path)
        try:
            if os.path.isfile(norm_path):
                subprocess.Popen(f'explorer /select,"{norm_path}"')
            else:
                subprocess.Popen(f'explorer "{norm_path}"')
        except Exception:
            folder = norm_path if os.path.isdir(norm_path) else os.path.dirname(norm_path)
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def reset(self):
        """Resetea y oculta el panel."""
        self.setVisible(False)
        self.progress_bar.setValue(0)
        txt_title = get_theme_tokens().text_primary
        self._set_icon("fa5s.circle-notch", self.accent_color)
        self.title_label.setText(tr("progress.processing", "Procesando..."))
        self.title_label.setStyleSheet(
            f"background: transparent; border: none; font-size: 10.5pt; font-weight: 600; color: {txt_title};"
        )
        self.cancel_btn.setVisible(True)
        self.cancel_btn.setEnabled(True)
        self.actions_widget.setVisible(False)
