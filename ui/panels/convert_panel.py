"""
Panel de Conversiones de PrivatePDF Pro.
Sub-herramientas con botones de selección rápida:
  • Imagen   → PDF
  • PDF      → Imágenes
  • Word     → PDF
  • PDF      → Word
  • Excel    → PDF
  • PPTX     → PDF
"""

import os
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem,
    QComboBox, QFileDialog, QMessageBox,
    QFrame, QStackedWidget, QButtonGroup,
    QSpinBox, QCheckBox, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QFont, QColor

from ui.drop_zone import DropZone
from ui.progress_panel import ProgressPanel
from core.converter import (
    images_to_pdf, pdf_to_images,
    word_to_pdf, pdf_to_word,
    excel_to_pdf, pptx_to_pdf,
    detect_office_backend,
    IMAGE_EXTENSIONS, OFFICE_FORMATS,
)
from core.worker import PDFWorker
from utils.helpers import format_file_size, validate_pdf_file


# ──────────────────────────────────────────────────────────────────────────────
# Widget selector de sub-herramienta  (fila de "chips" en la parte superior)
# ──────────────────────────────────────────────────────────────────────────────

class ConversionChip(QPushButton):
    """Chip de selección de tipo de conversión."""

    def __init__(self, icon: str, label: str, parent=None):
        super().__init__(parent)
        self.setText(f"{icon}  {label}")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(150)
        self.setFixedHeight(40)
        self._apply_style(False)

    def _apply_style(self, active: bool):
        if active:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #6E6AE8;
                    border: none;
                    border-radius: 20px;
                    color: #FFFFFF;
                    font-size: 10pt;
                    font-weight: 600;
                    padding: 0 18px;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #2C2C2E;
                    border: 1px solid #3D3D3F;
                    border-radius: 20px;
                    color: #ABABAB;
                    font-size: 10pt;
                    padding: 0 18px;
                }
                QPushButton:hover {
                    border-color: #6E6AE8;
                    color: #FFFFFF;
                    background-color: #323240;
                }
            """)

    def setChecked(self, checked: bool):
        super().setChecked(checked)
        self._apply_style(checked)


# ──────────────────────────────────────────────────────────────────────────────
# Sub-panel: IMÁGENES → PDF
# ──────────────────────────────────────────────────────────────────────────────

class ImagesToPdfPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._setup_ui()

    def _setup_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 16, 0, 0)
        lay.setSpacing(14)

        info = _info_box(
            "📷  Convierte JPG, PNG, WEBP, BMP y más en un único PDF. "
            "La resolución original se preserva sin pérdida gracias a img2pdf."
        )
        lay.addWidget(info)

        self.drop_zone = DropZone(self, single_file=False)
        self.drop_zone.setFixedHeight(140)
        self.drop_zone.main_label.setText("Arrastra aquí tus imágenes")
        self.drop_zone.sub_label.setText("JPG · PNG · WEBP · BMP · TIFF — o haz clic para seleccionar")
        self.drop_zone.files_dropped.connect(self._add_files)
        lay.addWidget(self.drop_zone)

        # Lista + controles
        list_row = QHBoxLayout()
        self.file_list = QListWidget()
        self.file_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.file_list.setMinimumHeight(160)
        self.file_list.currentRowChanged.connect(self._on_sel)
        list_row.addWidget(self.file_list)

        ctrl = QVBoxLayout()
        ctrl.setSpacing(6)
        self.btn_up     = _ctrl_btn("▲", "Mover arriba",   self._move_up)
        self.btn_down   = _ctrl_btn("▼", "Mover abajo",    self._move_down)
        self.btn_remove = _ctrl_btn("🗑️", "Eliminar",       self._remove)
        self.btn_clear  = _ctrl_btn("✕", "Limpiar lista",  self._clear)
        self.btn_up.setEnabled(False)
        self.btn_down.setEnabled(False)
        self.btn_remove.setEnabled(False)
        for b in (self.btn_up, self.btn_down, self.btn_remove, self.btn_clear):
            ctrl.addWidget(b)
        ctrl.addStretch()
        list_row.addLayout(ctrl)
        lay.addLayout(list_row)

        self.count_label = QLabel("0 imágenes")
        self.count_label.setStyleSheet(
            "color:#ABABAB; font-size:9pt; background:transparent; border:none;"
        )

        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel)
        lay.addWidget(self.progress_panel)

        footer = QHBoxLayout()
        footer.addWidget(self.count_label)
        footer.addStretch()
        self.btn_convert = _primary_btn("📄  Convertir a PDF", 200)
        self.btn_convert.clicked.connect(self._start)
        footer.addWidget(self.btn_convert)
        lay.addLayout(footer)

    # ── helpers ──
    def _add_files(self, paths: list):
        img_paths = [p for p in paths if Path(p).suffix.lower() in IMAGE_EXTENSIONS]
        if not img_paths and paths:
            # Si arrastraron PDFs u otros, intentar añadir igual con aviso
            QMessageBox.information(self, "Formato",
                "Solo se admiten imágenes (JPG, PNG, WEBP, BMP, TIFF…)")
            return
        existing = {self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                    for i in range(self.file_list.count())}
        for p in img_paths:
            if p not in existing:
                sz = format_file_size(os.path.getsize(p))
                item = QListWidgetItem(f"  🖼️  {Path(p).name}  —  {sz}")
                item.setData(Qt.ItemDataRole.UserRole, p)
                self.file_list.addItem(item)
        self._upd_count()

    def _upd_count(self):
        n = self.file_list.count()
        self.count_label.setText(f"{n} imagen(es)")

    def _on_sel(self, row):
        has = row >= 0
        self.btn_up.setEnabled(has and row > 0)
        self.btn_down.setEnabled(has and row < self.file_list.count() - 1)
        self.btn_remove.setEnabled(has)

    def _move_up(self):
        r = self.file_list.currentRow()
        if r > 0:
            self.file_list.insertItem(r - 1, self.file_list.takeItem(r))
            self.file_list.setCurrentRow(r - 1)

    def _move_down(self):
        r = self.file_list.currentRow()
        if r < self.file_list.count() - 1:
            self.file_list.insertItem(r + 1, self.file_list.takeItem(r))
            self.file_list.setCurrentRow(r + 1)

    def _remove(self):
        r = self.file_list.currentRow()
        if r >= 0:
            self.file_list.takeItem(r)
            self._upd_count()

    def _clear(self):
        self.file_list.clear()
        self._upd_count()

    def _start(self):
        files = [self.file_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(self.file_list.count())]
        default_dir = os.path.dirname(files[0])
        default_out = os.path.join(default_dir, "imagenes.pdf")
        out, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF", default_out, "PDF (*.pdf)")
        if not out:
            return
        self.progress_panel.start("Convirtiendo imágenes a PDF…")
        self.btn_convert.setEnabled(False)
        self._worker = PDFWorker(images_to_pdf, files, out)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._done)
        self._worker.start()

    def _done(self, ok, msg):
        self.progress_panel.finish(ok, msg)
        self.btn_convert.setEnabled(True)
        if ok: QTimer.singleShot(4000, self.progress_panel.reset)

    def _cancel(self):
        _cancel_worker(self._worker, self.progress_panel)
        self.btn_convert.setEnabled(True)


# ──────────────────────────────────────────────────────────────────────────────
# Sub-panel: PDF → IMÁGENES
# ──────────────────────────────────────────────────────────────────────────────

class PdfToImagesPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._current_file = None
        self._setup_ui()

    def _setup_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 16, 0, 0)
        lay.setSpacing(14)

        info = _info_box(
            "🖼️  Exporta cada página del PDF como imagen PNG o JPG en alta resolución. "
            "Ajusta el DPI para controlar la calidad de salida."
        )
        lay.addWidget(info)

        self.drop_zone = DropZone(self, single_file=True)
        self.drop_zone.setFixedHeight(140)
        self.drop_zone.files_dropped.connect(self._load)
        lay.addWidget(self.drop_zone)

        self.file_lbl = _file_info_label()
        lay.addWidget(self.file_lbl)

        # Opciones
        opts_row = QHBoxLayout()
        opts_row.setSpacing(24)

        # Formato de salida
        fmt_col = QVBoxLayout()
        fmt_col.addWidget(_small_label("Formato de salida:"))
        self.fmt_combo = QComboBox()
        self.fmt_combo.addItems(["PNG (sin pérdida)", "JPG (más compacto)"])
        self.fmt_combo.setFixedWidth(200)
        fmt_col.addWidget(self.fmt_combo)

        # DPI
        dpi_col = QVBoxLayout()
        dpi_col.addWidget(_small_label("Resolución (DPI):"))
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 600)
        self.dpi_spin.setValue(150)
        self.dpi_spin.setSingleStep(50)
        self.dpi_spin.setFixedWidth(120)
        dpi_col.addWidget(self.dpi_spin)

        opts_row.addLayout(fmt_col)
        opts_row.addLayout(dpi_col)
        opts_row.addStretch()
        lay.addLayout(opts_row)

        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel)
        lay.addWidget(self.progress_panel)

        footer = QHBoxLayout()
        footer.addStretch()
        self.btn_convert = _primary_btn("🖼️  Exportar Imágenes", 210)
        self.btn_convert.clicked.connect(self._start)
        footer.addWidget(self.btn_convert)
        lay.addLayout(footer)
        lay.addStretch()

    def _load(self, paths):
        if not paths: return
        fp = paths[0]
        ok, err = validate_pdf_file(fp)
        if not ok:
            QMessageBox.warning(self, "Inválido", err); return
        if err == "ENCRYPTED":
            QMessageBox.warning(self, "Documento Protegido", "El PDF tiene contraseña. Descífralo en '🔐 Seguridad' antes de exportar.")
            return
        self._current_file = fp
        self.file_lbl.setText(
            f"📄  {Path(fp).name}  •  {format_file_size(os.path.getsize(fp))}"
        )
        self.drop_zone.set_status_text(Path(fp).name)

    def _start(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un PDF."); return
        default_dir = os.path.dirname(self._current_file)
        out_dir = QFileDialog.getExistingDirectory(self, "Carpeta de destino", default_dir)
        if not out_dir: return
        fmt = "jpg" if "JPG" in self.fmt_combo.currentText() else "png"
        dpi = self.dpi_spin.value()
        self.progress_panel.start("Exportando páginas como imágenes…")
        self.btn_convert.setEnabled(False)
        self._worker = PDFWorker(pdf_to_images, self._current_file, out_dir, fmt, dpi)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._done)
        self._worker.start()

    def _done(self, ok, msg):
        self.progress_panel.finish(ok, msg)
        self.btn_convert.setEnabled(True)
        if ok: QTimer.singleShot(5000, self.progress_panel.reset)

    def _cancel(self):
        _cancel_worker(self._worker, self.progress_panel)
        self.btn_convert.setEnabled(True)


# ──────────────────────────────────────────────────────────────────────────────
# Sub-panel: WORD → PDF
# ──────────────────────────────────────────────────────────────────────────────

class WordToPdfPanel(QWidget):
    def __init__(self, backend_info: dict, parent=None):
        super().__init__(parent)
        self._backend = backend_info
        self._worker = None
        self._current_file = None
        self._setup_ui()

    def _setup_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 16, 0, 0)
        lay.setSpacing(14)

        # Badge de backend
        if self._backend["has_ms_office"]:
            badge_text = "✅  Motor: Microsoft Office (COM) — fidelidad perfecta"
            badge_color = "#1A2E1A"
            badge_border = "#30D158"
        elif self._backend["has_libreoffice"]:
            badge_text = "✅  Motor: LibreOffice — buena compatibilidad"
            badge_color = "#1A2A1A"
            badge_border = "#30D158"
        else:
            badge_text = ("⚠️  Sin Office ni LibreOffice detectado. "
                          "Se usará conversión Python básica (solo texto).")
            badge_color = "#2A1E0A"
            badge_border = "#FF9F0A"

        badge = QLabel(badge_text)
        badge.setWordWrap(True)
        badge.setStyleSheet(
            f"background:{badge_color}; border:1px solid {badge_border}; "
            f"border-radius:8px; padding:10px; color:#FFFFFF; font-size:9pt;"
        )
        lay.addWidget(badge)

        info = _info_box(
            "📝  Convierte archivos Word (.doc, .docx) a PDF. "
            "Si tienes MS Office instalado, la conversión es perfecta al 100%."
        )
        lay.addWidget(info)

        self.drop_zone = DropZone(self, single_file=True)
        self.drop_zone.setFixedHeight(140)
        self.drop_zone.main_label.setText("Arrastra aquí tu archivo Word")
        self.drop_zone.sub_label.setText(".doc  ·  .docx  ·  .odt  ·  .rtf")
        self.drop_zone.files_dropped.connect(self._load)
        lay.addWidget(self.drop_zone)

        self.file_lbl = _file_info_label()
        lay.addWidget(self.file_lbl)

        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel)
        lay.addWidget(self.progress_panel)

        footer = QHBoxLayout()
        footer.addStretch()
        self.btn_convert = _primary_btn("📄  Convertir a PDF", 200)
        self.btn_convert.clicked.connect(self._start)
        footer.addWidget(self.btn_convert)
        lay.addLayout(footer)
        lay.addStretch()

    def _load(self, paths):
        if not paths: return
        fp = paths[0]
        ext = Path(fp).suffix.lower()
        if ext not in OFFICE_FORMATS["word"] and ext != ".pdf":
            QMessageBox.warning(self, "Formato no admitido",
                f"Extensión '{ext}' no es un formato Word admitido."); return
        self._current_file = fp
        self.file_lbl.setText(
            f"📝  {Path(fp).name}  •  {format_file_size(os.path.getsize(fp))}"
        )
        self.drop_zone.set_status_text(Path(fp).name)

    def _start(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un documento Word."); return
        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, Path(self._current_file).stem + ".pdf")
        out, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF", default_out, "PDF (*.pdf)")
        if not out: return
        self.progress_panel.start("Convirtiendo Word → PDF…")
        self.btn_convert.setEnabled(False)
        self._worker = PDFWorker(word_to_pdf, self._current_file, out)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._done)
        self._worker.start()

    def _done(self, ok, msg):
        self.progress_panel.finish(ok, msg)
        self.btn_convert.setEnabled(True)
        if ok: QTimer.singleShot(5000, self.progress_panel.reset)

    def _cancel(self):
        _cancel_worker(self._worker, self.progress_panel)
        self.btn_convert.setEnabled(True)


# ──────────────────────────────────────────────────────────────────────────────
# Sub-panel: PDF → WORD
# ──────────────────────────────────────────────────────────────────────────────

class PdfToWordPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._current_file = None
        self._setup_ui()

    def _setup_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 16, 0, 0)
        lay.setSpacing(14)

        info = _info_box(
            "📄→📝  Convierte un PDF a Word (.docx) preservando tablas, imágenes y "
            "formato de párrafos. Motor: pdf2docx."
        )
        lay.addWidget(info)

        self.drop_zone = DropZone(self, single_file=True)
        self.drop_zone.setFixedHeight(140)
        self.drop_zone.files_dropped.connect(self._load)
        lay.addWidget(self.drop_zone)

        self.file_lbl = _file_info_label()
        lay.addWidget(self.file_lbl)

        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel)
        lay.addWidget(self.progress_panel)

        footer = QHBoxLayout()
        footer.addStretch()
        self.btn_convert = _primary_btn("📝  Convertir a Word", 200)
        self.btn_convert.clicked.connect(self._start)
        footer.addWidget(self.btn_convert)
        lay.addLayout(footer)
        lay.addStretch()

    def _load(self, paths):
        if not paths: return
        fp = paths[0]
        ok, err = validate_pdf_file(fp)
        if not ok:
            QMessageBox.warning(self, "Inválido", err); return
        if err == "ENCRYPTED":
            QMessageBox.warning(self, "Documento Protegido", "El PDF tiene contraseña. Descífralo en '🔐 Seguridad' antes de convertirlo a Word.")
            return
        self._current_file = fp
        self.file_lbl.setText(
            f"📄  {Path(fp).name}  •  {format_file_size(os.path.getsize(fp))}"
        )
        self.drop_zone.set_status_text(Path(fp).name)

    def _start(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un PDF."); return
        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, Path(self._current_file).stem + ".docx")
        out, _ = QFileDialog.getSaveFileName(
            self, "Guardar Word", default_out, "Word (*.docx)")
        if not out: return
        self.progress_panel.start("Convirtiendo PDF → Word (pdf2docx)…")
        self.btn_convert.setEnabled(False)
        self._worker = PDFWorker(pdf_to_word, self._current_file, out)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._done)
        self._worker.start()

    def _done(self, ok, msg):
        self.progress_panel.finish(ok, msg)
        self.btn_convert.setEnabled(True)
        if ok: QTimer.singleShot(5000, self.progress_panel.reset)

    def _cancel(self):
        _cancel_worker(self._worker, self.progress_panel)
        self.btn_convert.setEnabled(True)


# ──────────────────────────────────────────────────────────────────────────────
# Sub-panel genérico: EXCEL/PPTX → PDF
# ──────────────────────────────────────────────────────────────────────────────

class OfficeToPdfPanel(QWidget):
    """Panel genérico para Excel → PDF y PPTX → PDF."""

    def __init__(self, mode: str, backend_info: dict, parent=None):
        """
        mode: 'excel' | 'pptx'
        """
        super().__init__(parent)
        self._mode = mode
        self._backend = backend_info
        self._worker = None
        self._current_file = None
        self._setup_ui()

    def _setup_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 16, 0, 0)
        lay.setSpacing(14)

        is_excel = self._mode == "excel"
        icon  = "📊" if is_excel else "📊"
        icon  = "📊" if is_excel else "🎞️"
        label = "Excel" if is_excel else "PowerPoint"
        exts  = ".xls / .xlsx / .ods" if is_excel else ".ppt / .pptx / .odp"
        conv_fn = excel_to_pdf if is_excel else pptx_to_pdf
        self._conv_fn = conv_fn

        # Badge de disponibilidad
        available = self._backend["excel_to_pdf"] if is_excel else self._backend["pptx_to_pdf"]
        if available:
            badge_txt = f"✅  Motor: {self._backend['office_backend']}"
            badge_col = "#1A2E1A"; badge_brd = "#30D158"
        else:
            badge_txt = (f"⚠️  Esta conversión requiere MS Office o LibreOffice. "
                         f"No se detectó ninguno en tu sistema.")
            badge_col = "#2A1E0A"; badge_brd = "#FF9F0A"

        badge = QLabel(badge_txt)
        badge.setWordWrap(True)
        badge.setStyleSheet(
            f"background:{badge_col}; border:1px solid {badge_brd}; "
            f"border-radius:8px; padding:10px; color:#FFFFFF; font-size:9pt;"
        )
        lay.addWidget(badge)

        info = _info_box(
            f"{icon}  Convierte archivos {label} ({exts}) a PDF usando "
            f"automatización COM de Office o LibreOffice headless."
        )
        lay.addWidget(info)

        self.drop_zone = DropZone(self, single_file=True)
        self.drop_zone.setFixedHeight(140)
        self.drop_zone.main_label.setText(f"Arrastra aquí tu archivo {label}")
        self.drop_zone.sub_label.setText(exts)
        self.drop_zone.files_dropped.connect(self._load)
        lay.addWidget(self.drop_zone)

        self.file_lbl = _file_info_label()
        lay.addWidget(self.file_lbl)

        self.progress_panel = ProgressPanel(self)
        self.progress_panel.cancelled.connect(self._cancel)
        lay.addWidget(self.progress_panel)

        footer = QHBoxLayout()
        footer.addStretch()
        self.btn_convert = _primary_btn(f"📄  Convertir a PDF", 200)
        self.btn_convert.clicked.connect(self._start)
        self.btn_convert.setEnabled(available)
        footer.addWidget(self.btn_convert)
        lay.addLayout(footer)
        lay.addStretch()

    def _load(self, paths):
        if not paths: return
        fp = paths[0]
        ext = Path(fp).suffix.lower()
        valid_exts = OFFICE_FORMATS["excel"] if self._mode == "excel" else OFFICE_FORMATS["pptx"]
        if ext not in valid_exts:
            QMessageBox.warning(self, "Formato no admitido",
                f"Extensión '{ext}' no es válida para esta conversión."); return
        self._current_file = fp
        self.file_lbl.setText(
            f"📄  {Path(fp).name}  •  {format_file_size(os.path.getsize(fp))}"
        )
        self.drop_zone.set_status_text(Path(fp).name)

    def _start(self):
        if not self._current_file:
            QMessageBox.warning(self, "Sin archivo", "Selecciona un archivo primero."); return
        lbl = "Excel" if self._mode == "excel" else "PPTX"
        default_dir = os.path.dirname(self._current_file)
        default_out = os.path.join(default_dir, Path(self._current_file).stem + ".pdf")
        out, _ = QFileDialog.getSaveFileName(
            self, f"Guardar PDF de {lbl}", default_out, "PDF (*.pdf)")
        if not out: return
        self.progress_panel.start(f"Convirtiendo {lbl} → PDF…")
        self.btn_convert.setEnabled(False)
        self._worker = PDFWorker(self._conv_fn, self._current_file, out)
        self._worker.progress.connect(self.progress_panel.update_progress)
        self._worker.status_message.connect(self.progress_panel.update_status)
        self._worker.finished.connect(self._done)
        self._worker.start()

    def _done(self, ok, msg):
        self.progress_panel.finish(ok, msg)
        self.btn_convert.setEnabled(True)
        if ok: QTimer.singleShot(5000, self.progress_panel.reset)

    def _cancel(self):
        _cancel_worker(self._worker, self.progress_panel)
        self.btn_convert.setEnabled(True)


# ══════════════════════════════════════════════════════════════════════════════
# PANEL PRINCIPAL DE CONVERSIONES
# ══════════════════════════════════════════════════════════════════════════════

class ConvertPanel(QWidget):
    """Panel principal de conversiones con chips de selección rápida."""

    TOOLS = [
        ("🖼️", "Imagen → PDF"),
        ("📄", "PDF → Imagen"),
        ("📝", "Word → PDF"),
        ("📃", "PDF → Word"),
        ("📊", "Excel → PDF"),
        ("🎞️", "PPTX → PDF"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._backend = detect_office_backend()
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 24, 32, 24)
        outer.setSpacing(0)

        # ── Encabezado ──
        title = QLabel("🔄  Conversiones")
        title.setStyleSheet(
            "font-size:20pt; font-weight:700; color:#FFFFFF; background:transparent; border:none;"
        )
        subtitle = QLabel(
            "Transforma archivos entre PDF, Word, Excel, PowerPoint e imágenes. "
            "100% local, sin internet."
        )
        subtitle.setStyleSheet(
            "font-size:10pt; color:#ABABAB; background:transparent; border:none;"
        )
        outer.addWidget(title)
        outer.addWidget(subtitle)
        outer.addSpacing(12)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color:#3D3D3F; max-height:1px;")
        outer.addWidget(sep)
        outer.addSpacing(16)

        # ── Fila de chips ──
        chips_scroll = QScrollArea()
        chips_scroll.setFixedHeight(56)
        chips_scroll.setWidgetResizable(True)
        chips_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        chips_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        chips_scroll.setFrameShape(QFrame.Shape.NoFrame)
        chips_scroll.setStyleSheet("background:transparent;")

        chips_widget = QWidget()
        chips_widget.setStyleSheet("background:transparent;")
        chips_row = QHBoxLayout(chips_widget)
        chips_row.setContentsMargins(0, 0, 0, 0)
        chips_row.setSpacing(10)

        self._chips: list[ConversionChip] = []
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)

        for i, (icon, label) in enumerate(self.TOOLS):
            chip = ConversionChip(icon, label)
            chip.setChecked(i == 0)
            chip.clicked.connect(lambda checked, idx=i: self._switch(idx))
            self._chip_group.addButton(chip, i)
            self._chips.append(chip)
            chips_row.addWidget(chip)

        chips_row.addStretch()
        chips_scroll.setWidget(chips_widget)
        outer.addWidget(chips_scroll)
        outer.addSpacing(16)

        # ── Stack de sub-paneles ──
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background:transparent;")

        self._sub_panels = [
            ImagesToPdfPanel(),
            PdfToImagesPanel(),
            WordToPdfPanel(self._backend),
            PdfToWordPanel(),
            OfficeToPdfPanel("excel", self._backend),
            OfficeToPdfPanel("pptx",  self._backend),
        ]
        for p in self._sub_panels:
            self.stack.addWidget(p)

        outer.addWidget(self.stack, 1)

        self._switch(0)

    def _switch(self, idx: int):
        self.stack.setCurrentIndex(idx)
        for i, chip in enumerate(self._chips):
            chip.setChecked(i == idx)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers de UI compartidos
# ──────────────────────────────────────────────────────────────────────────────

def _info_box(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setWordWrap(True)
    lbl.setStyleSheet(
        "background:#242426; border:1px solid #3D3D3F; border-radius:8px; "
        "padding:10px 14px; color:#ABABAB; font-size:9pt;"
    )
    return lbl


def _file_info_label() -> QLabel:
    lbl = QLabel("Ningún archivo seleccionado")
    lbl.setStyleSheet(
        "color:#6E6AE8; font-size:9pt; background:transparent; border:none;"
    )
    return lbl


def _small_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "color:#ABABAB; font-size:9pt; font-weight:600; background:transparent; border:none;"
    )
    return lbl


def _primary_btn(text: str, width: int = 180) -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName("btn_primary")
    btn.setFixedWidth(width)
    btn.setMinimumHeight(44)
    return btn


def _ctrl_btn(icon: str, tooltip: str, slot) -> QPushButton:
    btn = QPushButton(icon)
    btn.setFixedSize(40, 40)
    btn.setToolTip(tooltip)
    btn.clicked.connect(slot)
    return btn


def _cancel_worker(worker, progress_panel):
    if worker and worker.isRunning():
        worker.cancel()
        worker.wait(2000)
    progress_panel.reset()
