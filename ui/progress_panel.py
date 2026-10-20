"""
Barra de progreso flotante y panel de estado para operaciones PDF.
Iconos vectoriales profesionales y diseño 100% libre de emojis.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
import qtawesome as qta


class ProgressPanel(QWidget):
    """Panel de progreso para operaciones largas."""

    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setVisible(False)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #242426;
                border: 1px solid #38383B;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)

        # Fila superior: icono de estado + título + botón cancelar
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.status_icon = QLabel()
        self.status_icon.setFixedSize(18, 18)
        self.status_icon.setStyleSheet("background: transparent; border: none;")
        self._set_icon("fa5s.spinner", "#6E6AE8")

        self.title_label = QLabel("Procesando...")
        self.title_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 10.5pt; font-weight: 600; color: #FFFFFF;"
        )

        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setIcon(qta.icon("fa5s.times", color="#FF453A"))
        self.cancel_btn.setFixedWidth(100)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #FF453A;
                border-radius: 6px;
                color: #FF453A;
                font-size: 9pt;
                padding: 4px 8px;
                min-height: 26px;
            }
            QPushButton:hover {
                background: #FF453A;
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
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #333336;
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6E6AE8, stop:1 #4A90D9);
                border-radius: 3px;
            }
        """)

        # Mensaje de estado
        self.status_label = QLabel("Iniciando...")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 9pt;"
        )

        layout.addLayout(top_row)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)

    def _set_icon(self, icon_name: str, color: str = "#6E6AE8"):
        try:
            pix = qta.icon(icon_name, color=color).pixmap(16, 16)
            self.status_icon.setPixmap(pix)
        except Exception:
            pass

    def start(self, title: str = "Procesando..."):
        """Muestra el panel e inicia la animación."""
        self._set_icon("fa5s.circle-notch", "#6E6AE8")
        self.title_label.setText(title)
        self.title_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 10.5pt; font-weight: 600; color: #FFFFFF;"
        )
        self.progress_bar.setValue(0)
        self.status_label.setText("Iniciando...")
        self.cancel_btn.setEnabled(True)
        self.setVisible(True)

    def update_progress(self, value: int):
        self.progress_bar.setValue(value)

    def update_status(self, message: str):
        self.status_label.setText(message)

    def finish(self, success: bool, message: str):
        """Finaliza el panel con resultado."""
        self.progress_bar.setValue(100 if success else self.progress_bar.value())
        self.cancel_btn.setEnabled(False)
        if success:
            self._set_icon("fa5s.check-circle", "#30D158")
            self.title_label.setText("Completado con éxito")
            self.title_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10.5pt; font-weight: 600; color: #30D158;"
            )
        else:
            self._set_icon("fa5s.exclamation-circle", "#FF453A")
            self.title_label.setText("Error en la operación")
            self.title_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 10.5pt; font-weight: 600; color: #FF453A;"
            )
        self.status_label.setText(message)

    def reset(self):
        """Resetea y oculta el panel."""
        self.setVisible(False)
        self.progress_bar.setValue(0)
        self._set_icon("fa5s.circle-notch", "#6E6AE8")
        self.title_label.setText("Procesando...")
        self.title_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 10.5pt; font-weight: 600; color: #FFFFFF;"
        )
        self.cancel_btn.setEnabled(True)
