"""
Diálogo de Feedback & Sugerencias para SupraPDF Studio (v1.0.0 "Verdant").
Permite a los usuarios calificar la app, enviar sugerencias o reportar incidencias.
100% Offline: los datos se persisten en local (%APPDATA%/SupraPDF_Studio/feedback.json).
"""
import os
import json
from datetime import datetime
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QComboBox, QFrame, QMessageBox, QWidget
)
from PySide6.QtCore import Qt
import qtawesome as qta

from core.i18n import tr
from core.history_repository import get_db_path


def _get_feedback_file() -> str:
    db_path = get_db_path()
    base_dir = os.path.dirname(db_path)
    return os.path.join(base_dir, "feedback.json")


class StarRatingWidget(QWidget):
    """Selector visual de calificación por estrellas usando iconos QtAwesome."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rating = 5
        self._buttons = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        for i in range(1, 6):
            btn = QPushButton()
            btn.setFixedSize(36, 36)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #202024;
                    border: 1px solid #27272A;
                    border-radius: 6px;
                }
                QPushButton:hover {
                    background-color: #27272A;
                    border-color: #22C55E;
                }
            """)
            btn.clicked.connect(lambda checked, star=i: self.set_rating(star))
            self._buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()
        self._update_icons()

    def set_rating(self, rating: int):
        self._rating = rating
        self._update_icons()

    def rating(self) -> int:
        return self._rating

    def _update_icons(self):
        for i, btn in enumerate(self._buttons, 1):
            if i <= self._rating:
                btn.setIcon(qta.icon("fa5s.star", color="#22C55E"))
            else:
                btn.setIcon(qta.icon("fa5r.star", color="#71717A"))


class FeedbackDialog(QDialog):
    """Diálogo corporativo elegante para enviar feedback y sugerencias."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("feedback.dialog_title", "Feedback & Sugerencias"))
        self.setFixedSize(540, 560)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog {
                background-color: #121215;
                color: #FFFFFF;
                font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
            }
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Encabezado
        header_h = QHBoxLayout()
        header_h.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(qta.icon("fa5s.comment-dots", color="#22C55E").pixmap(28, 28))
        header_h.addWidget(icon_lbl)

        title_v = QVBoxLayout()
        title_v.setSpacing(3)
        self.lbl_title = QLabel(tr("feedback.dialog_title", "Feedback & Sugerencias"))
        self.lbl_title.setStyleSheet("font-size: 14pt; font-weight: 700; color: #FFFFFF;")
        self.lbl_subtitle = QLabel(
            tr("feedback.subtitle", "Tu opinión ayuda a hacer SupraPDF Studio aún mejor.")
        )
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet("font-size: 9pt; color: #94A3B8;")
        title_v.addWidget(self.lbl_title)
        title_v.addWidget(self.lbl_subtitle)
        header_h.addLayout(title_v)
        header_h.addStretch()

        layout.addLayout(header_h)

        # Separador
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        sep1.setStyleSheet("background-color: #27272A; max-height: 1px; border: none;")
        layout.addWidget(sep1)

        # Calificación
        self.lbl_rating = QLabel(tr("feedback.rating_label", "¿Cómo calificarías tu experiencia?"))
        self.lbl_rating.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #E2E8F0;")
        layout.addWidget(self.lbl_rating)

        self.rating_widget = StarRatingWidget()
        layout.addWidget(self.rating_widget)

        # Tipo de comentario
        self.lbl_cat = QLabel(tr("feedback.category_label", "Tipo de comentario:"))
        self.lbl_cat.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #E2E8F0;")
        layout.addWidget(self.lbl_cat)

        self.cat_combo = QComboBox()
        self.cat_combo.setFixedHeight(34)
        self.cat_combo.setStyleSheet("""
            QComboBox {
                background-color: #18181B;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                padding: 4px 12px;
                font-size: 9pt;
            }
            QComboBox:hover {
                border-color: #3F3F46;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background-color: #18181B;
                border: 1px solid #27272A;
                selection-background-color: #143D2A;
                selection-color: #22C55E;
                color: #FFFFFF;
                padding: 4px;
            }
        """)
        self.cat_combo.addItem(tr("feedback.cat_suggestion", "Sugerencia de nueva función"), "suggestion")
        self.cat_combo.addItem(tr("feedback.cat_bug", "Reporte de error o bug"), "bug")
        self.cat_combo.addItem(tr("feedback.cat_praise", "Felicitación / Experiencia positiva"), "praise")
        self.cat_combo.addItem(tr("feedback.cat_other", "Otro"), "other")
        layout.addWidget(self.cat_combo)

        # Área de texto
        self.lbl_comment = QLabel(tr("feedback.comments_label", "Tus comentarios o sugerencias:"))
        self.lbl_comment.setStyleSheet("font-size: 9.5pt; font-weight: 600; color: #E2E8F0;")
        layout.addWidget(self.lbl_comment)

        self.txt_comments = QTextEdit()
        self.txt_comments.setPlaceholderText(
            tr("feedback.placeholder", "Cuéntanos qué te gusta, qué podemos mejorar...")
        )
        self.txt_comments.setStyleSheet("""
            QTextEdit {
                background-color: #18181B;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 9.5pt;
                padding: 10px;
            }
            QTextEdit:focus {
                border-color: #22C55E;
            }
        """)
        layout.addWidget(self.txt_comments)

        # Nota de privacidad
        privacy_note = QLabel(
            tr("feedback.legal_note", "SupraPDF Studio es 100% offline. Este feedback se almacena de forma local y anónima.")
        )
        privacy_note.setWordWrap(True)
        privacy_note.setStyleSheet("font-size: 8pt; color: #71717A;")
        layout.addWidget(privacy_note)

        # Botones de acción
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        # Botón Enviar vía Web / GitHub
        self.btn_web_github = QPushButton(tr("feedback.send_web_btn", "Enviar vía GitHub / Web"))
        self.btn_web_github.setIcon(qta.icon("fa5b.github", color="#22C55E"))
        self.btn_web_github.setFixedHeight(34)
        self.btn_web_github.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_web_github.setStyleSheet("""
            QPushButton {
                background-color: #143D2A;
                border: 1px solid #22C55E;
                border-radius: 6px;
                color: #FFFFFF;
                padding: 6px 14px;
                font-size: 9pt;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #22C55E;
                border-color: #22C55E;
                color: #FFFFFF;
            }
        """)
        self.btn_web_github.clicked.connect(self._open_web_github_issue)
        btn_layout.addWidget(self.btn_web_github)

        btn_layout.addStretch()

        self.btn_cancel = QPushButton(tr("feedback.cancel_btn", "Cerrar"))
        self.btn_cancel.setFixedHeight(34)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #202024;
                border: 1px solid #27272A;
                border-radius: 6px;
                color: #E2E8F0;
                padding: 6px 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #27272A;
            }
        """)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_send = QPushButton(tr("feedback.send_btn", "Guardar Localmente"))
        self.btn_send.setIcon(qta.icon("fa5s.paper-plane", color="#FFFFFF"))
        self.btn_send.setFixedHeight(34)
        self.btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_send.setStyleSheet("""
            QPushButton {
                background-color: #22C55E;
                border: 1px solid #22C55E;
                border-radius: 6px;
                color: #FFFFFF;
                padding: 6px 18px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #16A34A;
                border-color: #16A34A;
            }
            QPushButton:pressed {
                background-color: #15803D;
            }
        """)
        self.btn_send.clicked.connect(self._submit_feedback)
        btn_layout.addWidget(self.btn_send)

        layout.addLayout(btn_layout)

    def _save_local_feedback(self) -> dict:
        text = self.txt_comments.toPlainText().strip()
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rating": self.rating_widget.rating(),
            "category": self.cat_combo.currentData(),
            "comments": text,
        }
        try:
            target_file = _get_feedback_file()
            existing = []
            if os.path.exists(target_file):
                with open(target_file, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            existing.append(record)
            with open(target_file, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Feedback] Error saving feedback: {e}")
        return record

    def _open_web_github_issue(self):
        """Abre el repositorio oficial de GitHub con la plantilla de issue prellenada."""
        import urllib.parse
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl

        self._save_local_feedback()

        category = self.cat_combo.currentText()
        text = self.txt_comments.toPlainText().strip()
        rating = self.rating_widget.rating()
        title = f"[{category}] Sugerencia / Feedback v1.0.0"
        stars = "⭐" * rating
        body = (
            f"### Feedback de Usuario — SupraPDF Studio\n\n"
            f"- **Tipo de Comentario:** {category}\n"
            f"- **Calificación:** {stars} ({rating}/5)\n\n"
            f"### Detalle / Sugerencia:\n"
            f"{text if text else 'Sin comentarios adicionales.'}\n\n"
            f"---\n"
            f"*Enviado desde SupraPDF Studio v1.0.0 \"Verdant\" (100% Offline)*\n"
        )
        params = {
            "title": title,
            "body": body,
        }
        url = f"https://github.com/juacortesva/pdf-suite/issues/new?{urllib.parse.urlencode(params)}"
        QDesktopServices.openUrl(QUrl(url))
        self.accept()

    def _submit_feedback(self):
        self._save_local_feedback()
        QMessageBox.information(
            self,
            tr("feedback.dialog_title", "Feedback & Sugerencias"),
            tr("feedback.success_msg", "¡Muchas gracias por tus comentarios! Han sido registrados localmente.")
        )
        self.accept()
