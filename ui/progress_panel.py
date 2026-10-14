"""
Barra de progreso flotante y panel de estado para operaciones PDF.
Muestra progreso, mensajes de estado y botón de cancelar.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class ProgressPanel(QWidget):
    """Panel de progreso para operaciones largas."""

    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setVisible(False)
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #2C2C2E;
                border: 1px solid #3D3D3F;
                border-radius: 12px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)

        # Fila superior: título + botón cancelar
        top_row = QHBoxLayout()

        self.title_label = QLabel("Procesando...")
        self.title_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 11pt; font-weight: 600; color: #FFFFFF;"
        )

        self.cancel_btn = QPushButton("✕ Cancelar")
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
                color: white;
            }
        """)
        self.cancel_btn.clicked.connect(self.cancelled.emit)

        top_row.addWidget(self.title_label)
        top_row.addStretch()
        top_row.addWidget(self.cancel_btn)

        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #3A3A3C;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6E6AE8, stop:1 #4A90D9);
                border-radius: 4px;
            }
        """)

        # Mensaje de estado
        self.status_label = QLabel("Iniciando...")
        self.status_label.setStyleSheet(
            "background: transparent; border: none; "
            "color: #ABABAB; font-size: 9pt;"
        )

        layout.addLayout(top_row)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)

    def start(self, title: str = "Procesando..."):
        """Muestra el panel e inicia la animación."""
        self.title_label.setText(title)
        self.progress_bar.setValue(0)
        self.status_label.setText("Iniciando...")
        self.cancel_btn.setEnabled(True)
        self.setVisible(True)

    def update_progress(self, value: int):
        """Actualiza el valor de la barra de progreso."""
        self.progress_bar.setValue(value)

    def update_status(self, message: str):
        """Actualiza el mensaje de estado."""
        self.status_label.setText(message)

    def finish(self, success: bool, message: str):
        """Finaliza el panel con resultado."""
        self.progress_bar.setValue(100 if success else self.progress_bar.value())
        self.cancel_btn.setEnabled(False)
        if success:
            self.title_label.setText("✅ Completado")
            self.title_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 11pt; font-weight: 600; color: #30D158;"
            )
        else:
            self.title_label.setText("❌ Error")
            self.title_label.setStyleSheet(
                "background: transparent; border: none; "
                "font-size: 11pt; font-weight: 600; color: #FF453A;"
            )
        self.status_label.setText(message)

    def reset(self):
        """Resetea y oculta el panel."""
        self.setVisible(False)
        self.progress_bar.setValue(0)
        self.title_label.setText("Procesando...")
        self.title_label.setStyleSheet(
            "background: transparent; border: none; "
            "font-size: 11pt; font-weight: 600; color: #FFFFFF;"
        )
        self.cancel_btn.setEnabled(True)
