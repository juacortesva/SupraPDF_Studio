"""
Panel de Inicio (Home Dashboard) para SupraPDF Studio (v1.0.0 "Verdant").
Ofrece saludo dinámico por hora del día, splash quotes estilo Minecraft,
grilla interactiva de accesos rápidos, actividad reciente con acceso de 1 clic
e indicador de seguridad y privacidad 100% local.
"""
import os
import random
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDesktopServices, QColor
from PySide6.QtCore import QUrl
import qtawesome as qta

from utils.theme import COLORS, TOOL_COLORS, theme_manager, get_resolved_theme
from core.i18n import tr, tr_list, i18n
from core.history_repository import history_repo
from core.config import APP_NAME, APP_AUTHOR


class QuickActionCard(QFrame):
    """Tarjeta interactiva para acceso rápido a una herramienta principal."""

    clicked = Signal()

    def __init__(self, icon_name: str, title_key: str, default_title: str,
                 desc_key: str, default_desc: str, accent_color: str = "#22C55E", parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.title_key = title_key
        self.default_title = default_title
        self.desc_key = desc_key
        self.default_desc = default_desc
        self.accent_color = accent_color

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(100)

        self._apply_style(hover=False)
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # Contenedor de icono circular / redondeado
        self.icon_box = QFrame()
        self.icon_box.setFixedSize(50, 50)
        self.icon_box.setStyleSheet(f"""
            QFrame {{
                background-color: #121215;
                border: none;
                border-radius: 10px;
            }}
        """)
        ib_layout = QVBoxLayout(self.icon_box)
        ib_layout.setContentsMargins(0, 0, 0, 0)
        ib_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon_label = QLabel()
        self.icon_label.setPixmap(qta.icon(self.icon_name, color=self.accent_color).pixmap(24, 24))
        ib_layout.addWidget(self.icon_label)
        layout.addWidget(self.icon_box)

        # Textos (Título + Descripción breve)
        text_v = QVBoxLayout()
        text_v.setContentsMargins(0, 0, 0, 0)
        text_v.setSpacing(4)
        text_v.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.lbl_title = QLabel(tr(self.title_key, self.default_title))
        self.lbl_title.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 11pt;
                font-weight: 700;
                color: #FFFFFF;
                background: transparent;
                border: none;
            }
        """)

        self.lbl_desc = QLabel(tr(self.desc_key, self.default_desc))
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 8.5pt;
                color: #94A3B8;
                background: transparent;
                border: none;
            }
        """)

        text_v.addWidget(self.lbl_title)
        text_v.addWidget(self.lbl_desc)
        layout.addLayout(text_v, 1)

        # Flecha de navegación a la derecha
        self.arrow_lbl = QLabel()
        self.arrow_lbl.setPixmap(qta.icon("fa5s.chevron-right", color="#3F3F46").pixmap(14, 14))
        self.arrow_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.arrow_lbl)

    def retranslate_ui(self):
        self.lbl_title.setText(tr(self.title_key, self.default_title))
        self.lbl_desc.setText(tr(self.desc_key, self.default_desc))

    def _apply_style(self, hover: bool):
        if hover:
            self.setStyleSheet(f"""
                QuickActionCard {{
                    background-color: #1E1E22;
                    border: 1.5px solid {self.accent_color};
                    border-radius: 12px;
                }}
            """)
            if hasattr(self, "arrow_lbl"):
                self.arrow_lbl.setPixmap(qta.icon("fa5s.chevron-right", color=self.accent_color).pixmap(14, 14))
        else:
            self.setStyleSheet("""
                QuickActionCard {{
                    background-color: #18181B;
                    border: 1px solid #27272A;
                    border-radius: 12px;
                }}
            """)
            if hasattr(self, "arrow_lbl"):
                self.arrow_lbl.setPixmap(qta.icon("fa5s.chevron-right", color="#3F3F46").pixmap(14, 14))

    def enterEvent(self, event):
        self._apply_style(hover=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._apply_style(hover=False)
        super().leaveEvent(event)
    def update_theme(self, mode: str):
        txt_col = "#0F172A" if mode == "light" else "#FFFFFF"
        desc_col = "#64748B" if mode == "light" else "#94A3B8"
        ib_bg = "#F1F5F9" if mode == "light" else "#121215"
        self.lbl_title.setStyleSheet(f"""
            QLabel {{
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 11pt;
                font-weight: 700;
                color: {txt_col};
                background: transparent;
                border: none;
            }}
        """)
        self.lbl_desc.setStyleSheet(f"""
            QLabel {{
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 8.5pt;
                color: {desc_col};
                background: transparent;
                border: none;
            }}
        """)
        self.icon_box.setStyleSheet(f"""
            QFrame {{
                background-color: {ib_bg};
                border: none;
                border-radius: 10px;
            }}
        """)
        self._apply_style(False)


    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
        else:
            super().mousePressEvent(event)


class RecentActivityItem(QFrame):
    """Fila interactiva que representa un archivo procesado recientemente."""

    def __init__(self, record: dict, parent=None):
        super().__init__(parent)
        self.record = record
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(48)
        self.setStyleSheet("""
            RecentActivityItem {
                background-color: #141417;
                border: 1px solid #222226;
                border-radius: 8px;
            }
            RecentActivityItem:hover {
                background-color: #1A1A1E;
                border-color: #27272A;
            }
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # Icono según tool_id
        tool_id = str(self.record.get("tool_id", "merge")).lower()
        icon_map = {
            "merge": "fa5s.link",
            "split": "fa5s.cut",
            "compress": "fa5s.compress-arrows-alt",
            "security": "fa5s.lock",
            "organize": "fa5s.th-large",
            "convert": "fa5s.exchange-alt",
            "editor": "fa5s.edit",
            "ai_assistant": "fa5s.robot",
        }
        icon_name = icon_map.get(tool_id, "fa5s.file-pdf")

        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon(icon_name, color="#22C55E").pixmap(16, 16))
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(icon_lbl)

        # Nombre del archivo procesado
        out_path = self.record.get("output_path") or ""
        in_path = self.record.get("input_path") or ""
        target_path = out_path if out_path else in_path
        file_name = os.path.basename(target_path) if target_path else "Documento_Procesado.pdf"

        name_lbl = QLabel(file_name)
        name_lbl.setToolTip(target_path)
        name_lbl.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9pt;
                font-weight: 600;
                color: #FFFFFF;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(name_lbl, 1)

        # Fecha y hora
        ts = self.record.get("timestamp", "")
        ts_lbl = QLabel(ts)
        ts_lbl.setStyleSheet("""
            QLabel {
                font-size: 8pt;
                color: #71717A;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(ts_lbl)

        # Estado pill
        status = str(self.record.get("status", "SUCCESS")).upper()
        status_lbl = QLabel(status)
        is_success = "SUCCESS" in status or "COMPLET" in status
        status_lbl.setStyleSheet(f"""
            QLabel {{
                font-size: 7.5pt;
                font-weight: 700;
                color: {"#22C55E" if is_success else "#EF4444"};
                background-color: {"#143D2A" if is_success else "#3A1414"};
                border-radius: 4px;
                padding: 2px 6px;
            }}
        """)
        layout.addWidget(status_lbl)

        # Botones de 1 clic: Abrir archivo / Abrir carpeta
        action_btn_style = """
            QToolButton, QPushButton {
                background-color: #202024;
                border: 1px solid #27272A;
                border-radius: 5px;
                padding: 4px;
            }
            QToolButton:hover, QPushButton:hover {
                background-color: #27272A;
                border-color: #22C55E;
            }
        """

        if target_path and os.path.exists(target_path):
            btn_open = QPushButton()
            btn_open.setIcon(qta.icon("fa5s.external-link-alt", color="#22C55E"))
            btn_open.setToolTip("Abrir archivo")
            btn_open.setFixedSize(28, 28)
            btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_open.setStyleSheet(action_btn_style)
            btn_open.clicked.connect(lambda: self._open_file(target_path))
            layout.addWidget(btn_open)

            btn_folder = QPushButton()
            btn_folder.setIcon(qta.icon("fa5s.folder-open", color="#94A3B8"))
            btn_folder.setToolTip("Abrir carpeta contenedora")
            btn_folder.setFixedSize(28, 28)
            btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_folder.setStyleSheet(action_btn_style)
            btn_folder.clicked.connect(lambda: self._open_folder(target_path))
            layout.addWidget(btn_folder)

    def _open_file(self, path: str):
        try:
            if os.name == "nt":
                os.startfile(os.path.normpath(path))
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.normpath(path)))
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.normpath(path)))

    def _open_folder(self, path: str):
        folder = os.path.dirname(os.path.normpath(path))
        if os.path.exists(folder):
            try:
                if os.name == "nt":
                    os.startfile(folder)
                else:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
            except Exception:
                QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


class HomePanel(QWidget):
    """
    Panel de Inicio (Dashboard) principal de SupraPDF Studio.
    Index 0 del StackWidget.
    """

    navigate_requested = Signal(int)

    def __init__(self, on_navigate=None, parent=None):
        super().__init__(parent)
        self.on_navigate = on_navigate
        if on_navigate:
            self.navigate_requested.connect(on_navigate)

        self._cards: list[QuickActionCard] = []
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)
        theme_manager.theme_changed.connect(self.update_theme)

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ScrollArea responsivo para adaptarse a cualquier tamaño de pantalla
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                background-color: #121215;
                border: none;
            }
            QScrollBar:vertical {
                background: #18181B;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #27272A;
                border-radius: 4px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: #22C55E;
            }
        """)

        self.container = QWidget()
        container = self.container
        container.setStyleSheet("background-color: #121215;")
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(36, 30, 36, 36)
        c_layout.setSpacing(24)

        # ══════════════════════════════════════════════════════════════════════
        # 1. ENCABEZADO: SALUDO DINÁMICO + SPLASH QUOTE MINECRAFT
        # ══════════════════════════════════════════════════════════════════════
        welcome_box = QWidget()
        welcome_box.setStyleSheet("background: transparent;")
        wb_layout = QVBoxLayout(welcome_box)
        wb_layout.setContentsMargins(0, 0, 0, 0)
        wb_layout.setSpacing(8)

        # Fila superior de saludo
        top_greeting_row = QHBoxLayout()
        top_greeting_row.setSpacing(12)

        self.lbl_greeting = QLabel()
        self.lbl_greeting.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 20pt;
                font-weight: 800;
                color: #FFFFFF;
            }
        """)
        top_greeting_row.addWidget(self.lbl_greeting)
        top_greeting_row.addStretch()

        wb_layout.addLayout(top_greeting_row)

        # Frase Splash aleatoria tipo Minecraft
        splash_row = QHBoxLayout()
        splash_row.setSpacing(8)

        self.splash_icon = QLabel()
        self.splash_icon.setPixmap(qta.icon("fa5s.bolt", color="#FCD34D").pixmap(14, 14))
        self.splash_icon.setStyleSheet("background: transparent; border: none;")

        self.lbl_splash = QPushButton()
        self.lbl_splash.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_splash.setToolTip("Haz clic para otra frase divertida")
        self.lbl_splash.setStyleSheet("""
            QPushButton {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9.5pt;
                font-style: italic;
                font-weight: 600;
                color: #FCD34D;
                background: transparent;
                border: none;
                text-align: left;
                padding: 0px;
            }
            QPushButton:hover {
                color: #FDE68A;
            }
        """)
        self.lbl_splash.clicked.connect(self._rotate_splash_quote)

        splash_row.addWidget(self.splash_icon)
        splash_row.addWidget(self.lbl_splash)
        splash_row.addStretch()

        wb_layout.addLayout(splash_row)
        c_layout.addWidget(welcome_box)

        # Separador tenue
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        c_layout.addWidget(sep)

        # ══════════════════════════════════════════════════════════════════════
        # 2. GRILLA DE ACCESOS RÁPIDOS A HERRAMIENTAS
        # ══════════════════════════════════════════════════════════════════════
        self.lbl_qa_section = QLabel(tr("home.quick_actions_title", "Acciones Rápidas"))
        self.lbl_qa_section.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13pt;
                font-weight: 700;
                color: #FFFFFF;
            }
        """)
        c_layout.addWidget(self.lbl_qa_section)

        grid_widget = QWidget()
        grid_widget.setStyleSheet("background: transparent;")
        grid_layout = QGridLayout(grid_widget)
        grid_layout.setContentsMargins(0, 0, 0, 0)
        grid_layout.setSpacing(14)

        # 8 herramientas principales con mapeo a índices de stack:
        # 1: Unir, 2: Dividir, 3: Comprimir, 4: Seguridad, 5: Organizar, 6: Conversiones, 7: Editor, 9: IA
        tool_cards_def = [
            ("fa5s.link", "home.cards.merge_title", "Unir PDFs", "home.cards.merge_desc", "Combina múltiples PDFs en un solo archivo", "#22C55E", 1),
            ("fa5s.cut", "home.cards.split_title", "Dividir PDF", "home.cards.split_desc", "Separa páginas o extrae rangos", "#22C55E", 2),
            ("fa5s.compress-arrows-alt", "home.cards.compress_title", "Comprimir PDF", "home.cards.compress_desc", "Reduce tamaño conservando calidad", "#22C55E", 3),
            ("fa5s.lock", "home.cards.security_title", "Seguridad AES", "home.cards.security_desc", "Cifra o quita contraseñas", "#22C55E", 4),
            ("fa5s.th-large", "home.cards.organize_title", "Organizar Páginas", "home.cards.organize_desc", "Reordena, rota o elimina páginas", "#22C55E", 5),
            ("fa5s.exchange-alt", "home.cards.convert_title", "Conversiones", "home.cards.convert_desc", "A Office, imágenes o viceversa", "#22C55E", 6),
            ("fa5s.edit", "home.cards.editor_title", "Editor Visual", "home.cards.editor_desc", "Anota, dibuja y firma documentos", "#06B6D4", 7),
            ("fa5s.robot", "home.cards.ai_title", "Asistente IA", "home.cards.ai_desc", "Comandos inteligentes offline", "#22C55E", 9),
        ]

        for idx, (icon_name, tkey, tdef, dkey, ddef, color, target_idx) in enumerate(tool_cards_def):
            card = QuickActionCard(icon_name, tkey, tdef, dkey, ddef, accent_color=color)
            card.clicked.connect(lambda target=target_idx: self.navigate_requested.emit(target))
            row = idx // 2
            col = idx % 2
            grid_layout.addWidget(card, row, col)
            self._cards.append(card)

        c_layout.addWidget(grid_widget)

        # ══════════════════════════════════════════════════════════════════════
        # 3. SECCIÓN DE ACTIVIDAD RECIENTE
        # ══════════════════════════════════════════════════════════════════════
        recent_header_h = QHBoxLayout()
        recent_header_h.setSpacing(10)

        self.lbl_recent_section = QLabel(tr("home.recent_activity_title", "Actividad Reciente"))
        self.lbl_recent_section.setStyleSheet("""
            QLabel {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 13pt;
                font-weight: 700;
                color: #FFFFFF;
            }
        """)
        recent_header_h.addWidget(self.lbl_recent_section)
        recent_header_h.addStretch()

        self.btn_view_all = QPushButton(tr("home.view_all_history", "Ver historial completo →"))
        self.btn_view_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_view_all.setStyleSheet("""
            QPushButton {
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                font-size: 9pt;
                font-weight: 600;
                color: #22C55E;
                background: transparent;
                border: none;
            }
            QPushButton:hover {
                color: #16A34A;
                text-decoration: underline;
            }
        """)
        self.btn_view_all.clicked.connect(lambda: self.navigate_requested.emit(8))
        recent_header_h.addWidget(self.btn_view_all)

        c_layout.addLayout(recent_header_h)

        # Contenedor de lista de actividad reciente
        self.recent_list_container = QWidget()
        self.recent_list_container.setStyleSheet("background: transparent;")
        self.recent_list_layout = QVBoxLayout(self.recent_list_container)
        self.recent_list_layout.setContentsMargins(0, 0, 0, 0)
        self.recent_list_layout.setSpacing(6)

        c_layout.addWidget(self.recent_list_container)

        c_layout.addStretch()
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        # Inicializar contenido dinámico
        self._update_greeting()
        self._rotate_splash_quote()
        self.refresh_recent_activity()

    def _update_greeting(self):
        """Calcula el saludo según la hora actual del día."""
        hour = datetime.now().hour
        user_name = "Juan"
        if 5 <= hour < 12:
            text = tr("home.greeting_morning", "¡Buenos días, {user}!", user=user_name)
        elif 12 <= hour < 19:
            text = tr("home.greeting_afternoon", "¡Buenas tardes, {user}!", user=user_name)
        else:
            text = tr("home.greeting_evening", "¡Buenas noches, {user}!", user=user_name)
        self.lbl_greeting.setText(text)

    def _rotate_splash_quote(self):
        """Selecciona una frase splash divertida aleatoria."""
        quotes = tr_list("home.splash_quotes")
        if quotes:
            quote = random.choice(quotes)
        else:
            quote = "100% Privado y Offline"
        self.lbl_splash.setText(f"« {quote} »")

    def refresh_recent_activity(self):
        """Carga y actualiza los últimos registros de actividad reciente."""
        # Limpiar elementos previos
        while self.recent_list_layout.count():
            child = self.recent_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        try:
            records = history_repo.get_history(limit=5)
        except Exception:
            records = []

        if not records:
            empty_frame = QFrame()
            empty_frame.setStyleSheet("""
                QFrame {
                    background-color: #18181B;
                    border: 1px dashed #27272A;
                    border-radius: 10px;
                    padding: 24px;
                }
            """)
            ef_layout = QVBoxLayout(empty_frame)
            ef_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ef_layout.setSpacing(8)

            inbox_icon = QLabel()
            inbox_icon.setPixmap(qta.icon("fa5s.inbox", color="#71717A").pixmap(32, 32))
            inbox_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ef_layout.addWidget(inbox_icon)

            lbl_empty = QLabel(tr("home.no_recent_activity", "No hay documentos procesados recientemente."))
            lbl_empty.setStyleSheet("font-size: 9pt; color: #71717A; font-weight: 500;")
            lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ef_layout.addWidget(lbl_empty)

            self.recent_list_layout.addWidget(empty_frame)
        else:
            for rec in records:
                item = RecentActivityItem(rec)
                self.recent_list_layout.addWidget(item)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza todos los textos del panel de inicio dinámicamente."""
        self._update_greeting()
        self.lbl_qa_section.setText(tr("home.quick_actions_title", "Acciones Rápidas"))
        self.lbl_recent_section.setText(tr("home.recent_activity_title", "Actividad Reciente"))
        self.btn_view_all.setText(tr("home.view_all_history", "Ver historial completo →"))
        for card in self._cards:
            card.retranslate_ui()
        self._rotate_splash_quote()
        self.refresh_recent_activity()

    def showEvent(self, event):
        """Refresca la actividad reciente y frase splash cada vez que se navega al panel."""
        super().showEvent(event)
        self._update_greeting()
        self.refresh_recent_activity()

    def update_theme(self, mode: str):
        """Actualiza el esquema cromático del panel de inicio según el tema."""
        bg_col = "#121215" if mode == "dark" else "#F8FAFC"
        txt_col = "#FFFFFF" if mode == "dark" else "#0F172A"
        if hasattr(self, "container"):
            self.container.setStyleSheet(f"background-color: {bg_col};")
        if hasattr(self, "lbl_greeting"):
            self.lbl_greeting.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 20pt;
                    font-weight: 800;
                    color: {txt_col};
                }}
            """)
        if hasattr(self, "lbl_qa_section"):
            self.lbl_qa_section.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13pt;
                    font-weight: 700;
                    color: {txt_col};
                    background: transparent;
                }}
            """)
        if hasattr(self, "lbl_recent_section"):
            self.lbl_recent_section.setStyleSheet(f"""
                QLabel {{
                    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
                    font-size: 13pt;
                    font-weight: 700;
                    color: {txt_col};
                    background: transparent;
                }}
            """)
        for card in self._cards:
            card.update_theme(mode)
