"""
Diálogo corporativo 'Acerca de SupraPDF Studio' (v1.1.2 Onyx).
Presenta la información del autor (Juan David Cortés Vaca), arquitectura 100% offline,
y accesos directos para consultar la Licencia GNU AGPL-3.0, Avisos de Terceros, Términos y Privacidad, y Novedades.
Cumple con el Requisito F16 erradicando fondos sombreados o artefactos en etiquetas.
Totalmente internacionalizado para soportar cambio de idioma dinámico.
"""
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextBrowser, QFrame, QStackedWidget, QWidget, QSizePolicy
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap, QDesktopServices
import qtawesome as qta

from core.config import (
    APP_NAME, APP_VERSION, RELEASE_CODENAME, APP_AUTHOR, APP_EMAIL,
    GITHUB_REPO_URL, OFFICIAL_WEBSITE_URL, get_asset_path, get_root_dir
)
from core.i18n import tr, i18n
from utils.theme import get_resolved_theme


class AboutDialog(QDialog):
    """Diálogo enriquecido Acerca de SupraPDF Studio con visor de licencia y términos."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dialogs.about_title", f"Acerca de {APP_NAME}", name=APP_NAME))
        self.setMinimumWidth(620)
        self.setMinimumHeight(500)
        self.resize(640, 540)
        self.setModal(True)
        self._current_tab = "info"
        is_dark = get_resolved_theme() == "dark"
        bg_dlg = "#121215" if is_dark else "#FFFFFF"
        txt_dlg = "#FFFFFF" if is_dark else "#0F172A"
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg_dlg};
                color: {txt_dlg};
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            }}
            QLabel {{
                background: transparent;
                border: none;
            }}
        """)
        self._setup_ui()
        i18n.language_changed.connect(self.retranslate_ui)

    def _setup_ui(self):
        is_dark = get_resolved_theme() == "dark"
        txt_col = "#FFFFFF" if is_dark else "#111827"
        txt_sub = "#94A3B8" if is_dark else "#4B5563"
        brw_bg = "#18181B" if is_dark else "#FFFFFF"
        brw_bdr = "#27272A" if is_dark else "#D1D5DB"
        brw_txt = "#CBD5E1" if is_dark else "#111827"
        sep_col = "#27272A" if is_dark else "#D1D5DB"
        btn_bg = "#202024" if is_dark else "#F3F4F6"
        btn_bdr = "#27272A" if is_dark else "#D1D5DB"
        btn_txt = "#E2E8F0" if is_dark else "#111827"
        btn_hov = "#27272A" if is_dark else "#E5E7EB"

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 20)
        main_layout.setSpacing(14)

        # Header con logo y versión
        header_h = QHBoxLayout()
        header_h.setSpacing(16)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(52, 52)
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        icon_path = get_asset_path("icon.png")
        if os.path.exists(icon_path):
            icon_lbl.setPixmap(
                QPixmap(icon_path).scaled(52, 52, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
        else:
            icon_lbl.setPixmap(qta.icon("fa5s.shield-alt", color="#22C55E").pixmap(48, 48))
        header_h.addWidget(icon_lbl)

        v_info = QVBoxLayout()
        v_info.setSpacing(3)

        self.title_lbl = QLabel(f"{APP_NAME}")
        self.title_lbl.setStyleSheet(f"font-size: 16pt; font-weight: 800; color: {txt_col}; background: transparent; border: none;")

        self.ver_lbl = QLabel(tr("about.version_offline", f"Versión {APP_VERSION} {RELEASE_CODENAME}  •  100% Offline & Private", version=APP_VERSION, codename=RELEASE_CODENAME))
        self.ver_lbl.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #22C55E; background: transparent; border: none;")

        self.author_lbl = QLabel(tr("about.author_license", f"SupraPDF Studio v{APP_VERSION} {RELEASE_CODENAME} (2026) - Copyright (c) 2026 {APP_AUTHOR}", author=APP_AUTHOR))
        self.author_lbl.setStyleSheet(f"font-size: 8.5pt; color: {txt_sub}; background: transparent; border: none;")

        v_info.addWidget(self.title_lbl)
        v_info.addWidget(self.ver_lbl)
        v_info.addWidget(self.author_lbl)
        header_h.addLayout(v_info)
        header_h.addStretch()

        main_layout.addLayout(header_h)

        # Separador
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {sep_col}; max-height: 1px; border: none;")
        main_layout.addWidget(sep)

        # Visor de texto / Documentación
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: {brw_bg};
                border: 1px solid {brw_bdr};
                border-radius: 8px;
                color: {brw_txt};
                font-family: 'Segoe UI', 'Inter', monospace, system-ui;
                font-size: 9pt;
                padding: 12px;
                line-height: 1.4;
            }}
        """)
        self._show_general_info()
        main_layout.addWidget(self.browser, 1)

        # Barra de botones de navegación legal y técnica
        nav_h = QHBoxLayout()
        nav_h.setSpacing(8)

        btn_style = f"""
            QPushButton {{
                background-color: {btn_bg};
                border: 1px solid {btn_bdr};
                border-radius: 6px;
                color: {btn_txt};
                font-size: 8.5pt;
                font-weight: 600;
                padding: 6px 12px;
            }}
            QPushButton:hover {{
                background-color: {btn_hov};
                border-color: #22C55E;
                color: {'#FFFFFF' if is_dark else '#0F172A'};
            }}
        """

        self.btn_info = QPushButton(tr("about.btn_about", "Acerca de"))
        self.btn_info.setIcon(qta.icon("fa5s.info-circle", color="#22C55E"))
        self.btn_info.setStyleSheet(btn_style)
        self.btn_info.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_info.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.btn_info.setMinimumWidth(0)
        self.btn_info.clicked.connect(self._show_general_info)
        self.btn_about = self.btn_info
        nav_h.addWidget(self.btn_info)

        self.btn_license = QPushButton(tr("about.btn_license", "Ver Licencia AGPL-3.0"))
        self.btn_license.setIcon(qta.icon("fa5s.certificate", color="#22C55E"))
        self.btn_license.setStyleSheet(btn_style)
        self.btn_license.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_license.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.btn_license.setMinimumWidth(0)
        self.btn_license.clicked.connect(self._show_license)
        nav_h.addWidget(self.btn_license)

        self.btn_privacy = QPushButton(tr("about.btn_privacy", "Términos y Privacidad"))
        self.btn_privacy.setIcon(qta.icon("fa5s.user-shield", color="#22C55E"))
        self.btn_privacy.setStyleSheet(btn_style)
        self.btn_privacy.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_privacy.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.btn_privacy.setMinimumWidth(0)
        self.btn_privacy.clicked.connect(self._show_privacy)
        self.btn_terms = self.btn_privacy
        nav_h.addWidget(self.btn_privacy)

        self.btn_whats_new = QPushButton(tr("about.btn_whats_new", "Novedades v1.1.2"))
        self.btn_whats_new.setIcon(qta.icon("fa5s.bullhorn", color="#22C55E"))
        self.btn_whats_new.setStyleSheet(btn_style)
        self.btn_whats_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_whats_new.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.btn_whats_new.setMinimumWidth(0)
        self.btn_whats_new.clicked.connect(self._show_whats_new)
        nav_h.addWidget(self.btn_whats_new)

        nav_h.addStretch()
        main_layout.addLayout(nav_h)

        # Barra inferior de cierre
        bottom_h = QHBoxLayout()
        bottom_h.setSpacing(10)

        self.btn_git = QPushButton(tr("about.btn_github", "Repositorio GitHub"))
        self.btn_git.setIcon(qta.icon("fa5b.github", color="#22C55E"))
        self.btn_git.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_git.setStyleSheet(btn_style)
        self.btn_git.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL)))
        bottom_h.addWidget(self.btn_git)

        self.btn_web = QPushButton(tr("about.btn_website", "Sitio Web Oficial"))
        self.btn_web.setIcon(qta.icon("fa5s.globe", color="#22C55E"))
        self.btn_web.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_web.setStyleSheet(btn_style)
        self.btn_web.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(OFFICIAL_WEBSITE_URL)))
        bottom_h.addWidget(self.btn_web)

        self.btn_third_party = QPushButton(tr("about.btn_third_party", "Avisos de Terceros"))
        self.btn_third_party.setIcon(qta.icon("fa5s.file-alt", color="#22C55E"))
        self.btn_third_party.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_third_party.setStyleSheet(btn_style)
        self.btn_third_party.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.btn_third_party.setMinimumWidth(0)
        self.btn_third_party.clicked.connect(self._show_third_party)
        bottom_h.addWidget(self.btn_third_party)

        bottom_h.addStretch()

        self.btn_close = QPushButton(tr("buttons.close", "Cerrar"))
        self.btn_close.setFixedSize(90, 32)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #22C55E;
                border: 1px solid #22C55E;
                border-radius: 6px;
                color: #FFFFFF;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #16A34A;
            }
        """)
        self.btn_close.clicked.connect(self.accept)
        bottom_h.addWidget(self.btn_close)

        main_layout.addLayout(bottom_h)

    def retranslate_ui(self, lang_code: str = None):
        """Actualiza dinámicamente las cadenas traducibles del diálogo Acerca de."""
        self.setWindowTitle(tr("dialogs.about_title", f"Acerca de {APP_NAME}", name=APP_NAME))
        self.ver_lbl.setText(tr("about.version_offline", f"Versión {APP_VERSION} {RELEASE_CODENAME}  •  100% Offline & Private", version=APP_VERSION, codename=RELEASE_CODENAME))
        self.author_lbl.setText(tr("about.author_license", f"SupraPDF Studio v{APP_VERSION} {RELEASE_CODENAME} (2026) - Copyright (c) 2026 {APP_AUTHOR}", author=APP_AUTHOR))

        self.btn_info.setText(tr("about.btn_about", "Acerca de"))
        self.btn_license.setText(tr("about.btn_license", "Ver Licencia AGPL-3.0"))
        self.btn_privacy.setText(tr("about.btn_privacy", "Términos y Privacidad"))
        self.btn_whats_new.setText(tr("about.btn_whats_new", "Novedades v1.1.2"))
        self.btn_git.setText(tr("about.btn_github", "Repositorio GitHub"))
        self.btn_web.setText(tr("about.btn_website", "Sitio Web Oficial"))
        self.btn_third_party.setText(tr("about.btn_third_party", "Avisos de Terceros"))
        self.btn_close.setText(tr("buttons.close", "Cerrar"))

        if self._current_tab == "info":
            self._show_general_info()
        elif self._current_tab == "license":
            self._show_license()
        elif self._current_tab == "privacy":
            self._show_privacy()
        elif self._current_tab == "third_party":
            self._show_third_party()
        elif self._current_tab == "whats_new":
            self._show_whats_new()

    def _show_general_info(self):
        self._current_tab = "info"
        is_dark = get_resolved_theme() == "dark"
        body_txt = "#E2E8F0" if is_dark else "#1F2937"
        list_txt = "#94A3B8" if is_dark else "#374151"
        sub_h_col = "#38BDF8" if is_dark else "#0284C7"
        foot_txt = "#71717A" if is_dark else "#4B5563"

        desc_p1 = tr(
            "about.desc_p1",
            f"<b>{APP_NAME}</b> es una suite profesional de ingeniería documental y gestión de archivos PDF, "
            f"diseñada para profesionales, empresas y organizaciones que exigen <b>máxima privacidad, rendimiento ultrarrápido y cero telemetría</b>.",
            app_name=APP_NAME
        )
        principles_title = tr("about.principles_title", "Principios Clave de la Arquitectura:")
        principle_offline = tr("about.principle_offline", "<b>100% Desconectada (Offline-First):</b> Cero llamadas a APIs en la nube, cero telemetría externa. Tus archivos nunca salen de tu ordenador.")
        principle_native = tr("about.principle_native", "<b>Rendimiento Nativo en C++:</b> Motores PyMuPDF y pikepdf de ultra alta velocidad con arquitectura Lazy Loading.")
        principle_multilingual = tr("about.principle_multilingual", "<b>Soporte Multi-Idioma Permanente:</b> Español, Inglés, Francés, Portugués, Chino Simplificado y Ruso.")
        principle_tools = tr("about.principle_tools", "<b>Herramientas Integradas:</b> Unir, Dividir, Comprimir, Seguridad AES-256, Organizar, Conversiones Office bidireccionales, Editor visual, Metadatos forenses y Asistente IA offline.")
        footer_credits = tr(
            "about.footer_credits",
            f"Desarrollado por <b>{APP_AUTHOR}</b>. Contacto: <b>{APP_EMAIL}</b> • SupraPDF Studio v{APP_VERSION} {RELEASE_CODENAME} (2026) - Copyright (c) 2026 {APP_AUTHOR}.",
            author=APP_AUTHOR, email=APP_EMAIL
        )

        html = f"""
        <div style="font-family: 'Segoe UI', sans-serif;">
            <h3 style="color: #22C55E; margin-top: 0;">{APP_NAME} v{APP_VERSION} {RELEASE_CODENAME}</h3>
            <p style="color: {body_txt}; line-height: 1.5;">
                {desc_p1}
            </p>
            <h4 style="color: {sub_h_col}; margin-bottom: 6px;">{principles_title}</h4>
            <ul style="color: {list_txt}; margin-top: 0; line-height: 1.5;">
                <li>{principle_offline}</li>
                <li>{principle_native}</li>
                <li>{principle_multilingual}</li>
                <li>{principle_tools}</li>
            </ul>
            <p style="color: {foot_txt}; font-size: 8.5pt; margin-top: 14px;">
                {footer_credits}
            </p>
        </div>
        """
        self.browser.setHtml(html)

    def _show_license(self):
        self._current_tab = "license"
        root = get_root_dir()
        lang = getattr(i18n, "current_language", "es")
        candidates = [
            os.path.join(root, "docs", "legal", f"LICENSE_{lang}.txt"),
            os.path.join(root, f"LICENSE_{lang}.txt"),
            os.path.join(root, "LICENSE"),
        ]
        lic_path = next((p for p in candidates if os.path.exists(p)), candidates[-1])
        content = tr("about.license_missing", "No se encontró el archivo LICENSE en el directorio raíz.")
        if os.path.exists(lic_path):
            try:
                with open(lic_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                content = str(e)

        self.browser.setPlainText(content)

    def _show_privacy(self):
        self._current_tab = "privacy"
        root = get_root_dir()
        lang = getattr(i18n, "current_language", "es")
        candidates = [
            os.path.join(root, "docs", "legal", f"TERMS_AND_PRIVACY_{lang}.md"),
            os.path.join(root, "docs", "legal", "TERMS_AND_PRIVACY.md"),
            os.path.join(root, f"TERMS_AND_PRIVACY_{lang}.md"),
            os.path.join(root, "TERMS_AND_PRIVACY.md"),
            os.path.join(root, "PRIVACY.md"),
        ]
        priv_path = next((p for p in candidates if os.path.exists(p)), candidates[-1])
        content = tr("about.privacy_missing", "No se encontró el archivo de términos y privacidad (docs/legal/TERMS_AND_PRIVACY.md).")
        if os.path.exists(priv_path):
            try:
                with open(priv_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                content = str(e)

        self.browser.setPlainText(content)

    def _show_third_party(self):
        self._current_tab = "third_party"
        root = get_root_dir()
        notices_path = os.path.join(root, "THIRD_PARTY_NOTICES.md")
        content = tr("about.third_party_missing", "No se encontró el archivo THIRD_PARTY_NOTICES.md en el directorio raíz.")
        if os.path.exists(notices_path):
            try:
                with open(notices_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                content = str(e)

        if hasattr(self.browser, "setMarkdown"):
            self.browser.setMarkdown(content)
        else:
            self.browser.setPlainText(content)

    def _show_whats_new(self):
        self._current_tab = "whats_new"
        is_dark = get_resolved_theme() == "dark"
        body_txt = "#E2E8F0" if is_dark else "#1F2937"

        title_v110 = tr("about.whats_new_title_v110", "Novedades de la versión 1.1.0 Onyx")
        li_lazy = tr("about.whats_new_lazy", "<b>Arranque Perezoso Instantáneo (Lazy Loading):</b> Factoría desacoplada LazyPanelFactory que reduce drásticamente el tiempo de inicio en frío de la aplicación cargando paneles bajo demanda.")
        li_meta = tr("about.whats_new_meta", "<b>Inspección y Sanitización Forense de Metadatos:</b> Nueva pestaña especializada para auditar el diccionario /Info, flujos XML XMP, permisos, fuentes e imágenes, con purga destructiva 100% irreversible.")
        li_compare = tr("about.whats_new_compare", "<b>Comparador Visual y Textual de PDFs:</b> Comparación estructural, textual y de píxeles nativa con mapa de calor diferencial y generación de informe en PDF.")
        li_ocr = tr("about.whats_new_ocr", "<b>Motor OCR Nativo de Windows (WinRT):</b> Reconocimiento óptico de alta precisión en documentos escaneados sin inflar el tamaño del archivo.")
        li_pos = tr("about.whats_new_pos", "<b>NLP y Clasificador Morfosintáctico POS:</b> Análisis gramatical en 6 idiomas y manipulación de contenido guiada por categorías lingüísticas.")

        title_v103 = tr("about.whats_new_title_v103", "Versión 1.0.3 (Histórico)")
        li_dpi = tr("about.whats_new_v103_dpi", "<b>Hit-Testing Win32 High-DPI:</b> Corrección en intercepción de bordes para pantallas de portátiles y configuraciones multi-monitor con escalado (125%, 150%, 175%, 200%), eliminando falsos cursores de redimensionamiento.")
        li_pickers = tr("about.whats_new_v103_pickers", "<b>Selectores de Apertura Seguros:</b> Cascada determinista a carpetas de usuario (último directorio abierto &gt; Descargas &gt; Escritorio &gt; Documentos &gt; Home) en DropZone, Editor y Asistente IA.")
        li_editor = tr("about.whats_new_v103_editor", "<b>Editor Visual Responsivo (720p / 768p):</b> Arquitectura elástica desacoplada en lienzo y controles, reubicación ergonómica de zoom al preview bar inferior y compactación de nombres de salida sin desbordes.")
        li_isolation = tr("about.whats_new_v103_isolation", "<b>Aislamiento Certificado de Salidas:</b> Garantía de desacople total entre directorios de lectura de archivos y la carpeta de destino configurada por el usuario.")

        title_v102 = tr("about.whats_new_title_v102", "Versión 1.0.2 (Histórico)")
        li_name = tr("about.whats_new_v102_name", "<b>Detección de Nombre Nativo de Windows:</b> Saludo dinámico enriquecido con los nombres de pila de la cuenta de Windows / Microsoft.")
        li_repair = tr("about.whats_new_v102_repair", "<b>Reparación Profesional de PDFs (pikepdf):</b> Saneamiento automático de árboles XRef rotos y rescate de documentos corruptos.")
        li_foliado = tr("about.whats_new_v102_foliado", "<b>Foliado y Numeración de Páginas:</b> Numeración tipográfica flexible con selección de cuadrantes y formatos dinámicos.")
        li_watermark = tr("about.whats_new_v102_watermark", "<b>Motor de Marcas de Agua:</b> Estampado de marcas de agua con rotación y transparencia en interfaz y asistente.")

        html = f"""
        <div style="font-family: 'Segoe UI', sans-serif;">
            <h3 style="color: #22C55E; margin-top: 0;">{title_v110}</h3>
            <ul style="color: {body_txt}; line-height: 1.5;">
                <li>{li_lazy}</li>
                <li>{li_meta}</li>
                <li>{li_compare}</li>
                <li>{li_ocr}</li>
                <li>{li_pos}</li>
            </ul>
            <h4 style="color: #22C55E; margin-top: 14px;">{title_v103}</h4>
            <ul style="color: {body_txt}; line-height: 1.5;">
                <li>{li_dpi}</li>
                <li>{li_pickers}</li>
                <li>{li_editor}</li>
                <li>{li_isolation}</li>
            </ul>
            <h4 style="color: #22C55E; margin-top: 14px;">{title_v102}</h4>
            <ul style="color: {body_txt}; line-height: 1.5;">
                <li>{li_name}</li>
                <li>{li_repair}</li>
                <li>{li_foliado}</li>
                <li>{li_watermark}</li>
            </ul>
        </div>
        """
        self.browser.setHtml(html)
