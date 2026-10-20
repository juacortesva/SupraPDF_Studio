"""
Motor de conversiones para PrivatePDF Pro.
Soporta:
  - Imagen  → PDF   (img2pdf + Pillow)
  - PDF     → Imágenes PNG/JPG  (PyMuPDF)
  - Word    → PDF   (COM Office / respaldo LibreOffice / respaldo PyMuPDF-story)
  - PDF     → Word  (pdf2docx)
  - Excel   → PDF   (COM Office)
  - PPTX    → PDF   (COM Office)
"""

import os
import sys
import shutil
import tempfile
from pathlib import Path
from typing import Callable

import pymupdf as fitz

# ──────────────────────────────────────────────────────────────────────────────
# Constantes
# ──────────────────────────────────────────────────────────────────────────────

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif", ".gif"}

OFFICE_FORMATS = {
    "word":  {".doc", ".docx", ".odt", ".rtf"},
    "excel": {".xls", ".xlsx", ".ods", ".csv"},
    "pptx":  {".ppt", ".pptx", ".odp"},
}


# ══════════════════════════════════════════════════════════════════════════════
# 1. IMAGEN → PDF
# ══════════════════════════════════════════════════════════════════════════════

def images_to_pdf(
    input_files: list[str],
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """
    Convierte una lista de imágenes (JPG, PNG, WEBP, BMP…) en un PDF consolidado.
    Usa img2pdf para preservar la resolución original sin pérdida.
    Imágenes no compatibles con img2pdf se convierten a PNG temporalmente con Pillow.
    """
    import img2pdf
    from PIL import Image

    if not input_files:
        raise ValueError("No hay imágenes para convertir.")

    _status(status_callback, "Preparando imágenes…")
    _progress(progress_callback, 5)

    tmp_dir = tempfile.mkdtemp(prefix="ppdf_img_")
    prepared: list[str] = []

    total = len(input_files)
    try:
        for i, src in enumerate(input_files):
            _status(status_callback, f"Procesando imagen {i+1}/{total}: {Path(src).name}")
            ext = Path(src).suffix.lower()

            # img2pdf acepta JPEG y PNG nativamente; el resto se convierte
            if ext in (".jpg", ".jpeg", ".png"):
                prepared.append(src)
            else:
                # Convertir a PNG preservando resolución
                img = Image.open(src)
                if img.mode in ("RGBA", "P", "LA"):
                    img = img.convert("RGB")
                tmp_png = os.path.join(tmp_dir, f"img_{i:04d}.png")
                img.save(tmp_png, "PNG")
                prepared.append(tmp_png)

            _progress(progress_callback, int(5 + (i + 1) / total * 70))

        _status(status_callback, "Generando PDF…")
        _progress(progress_callback, 80)

        with open(output_path, "wb") as f:
            f.write(img2pdf.convert(prepared))

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ PDF generado: {Path(output_path).name} ({total} imagen(es))")
    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# 2. PDF → IMÁGENES
# ══════════════════════════════════════════════════════════════════════════════

def pdf_to_images(
    input_path: str,
    output_dir: str,
    fmt: str = "png",          # "png" | "jpg"
    dpi: int = 150,
    pages: list[int] = None,   # índices 0-based; None = todas
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """
    Convierte páginas de un PDF a imágenes PNG o JPG en alta resolución.
    """
    _status(status_callback, f"Abriendo PDF…")
    _progress(progress_callback, 5)

    doc = fitz.open(input_path)
    total_pages = doc.page_count
    page_indices = pages if pages is not None else list(range(total_pages))
    total = len(page_indices)
    stem = Path(input_path).stem
    fmt = fmt.lower().strip(".")

    os.makedirs(output_dir, exist_ok=True)

    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    generated = 0
    for i, idx in enumerate(page_indices):
        if idx < 0 or idx >= total_pages:
            continue
        _status(status_callback, f"Exportando página {idx+1}/{total_pages}…")

        page = doc[idx]
        pix = page.get_pixmap(matrix=mat, alpha=False)

        out_file = os.path.join(output_dir, f"{stem}_pag{idx+1:04d}.{fmt}")
        if fmt in ("jpg", "jpeg"):
            pix.save(out_file, output="jpeg")
        else:
            pix.save(out_file)

        generated += 1
        _progress(progress_callback, int(5 + (i + 1) / total * 90))

    doc.close()
    _progress(progress_callback, 100)
    _status(status_callback, f"✓ {generated} imagen(es) exportada(s) en {output_dir}")
    return f"Exportadas {generated} imagen(es) en:\n{output_dir}"


# ══════════════════════════════════════════════════════════════════════════════
# 3. WORD → PDF  (COM Office ➜ fallback Python)
# ══════════════════════════════════════════════════════════════════════════════

def word_to_pdf(
    input_path: str,
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """
    Convierte un archivo Word (.doc/.docx) a PDF.
    Estrategia (en orden de prioridad):
      1. Microsoft Office via COM (Windows – fidelidad perfecta)
      2. LibreOffice en línea de comandos (si está instalado)
      3. python-docx + PyMuPDF Story (conversión básica de texto)
    """
    _status(status_callback, "Iniciando conversión Word → PDF…")
    _progress(progress_callback, 10)

    # --- Intento 1: COM / MS Office ---
    if _office_com_available():
        return _word_to_pdf_com(input_path, output_path, progress_callback, status_callback)

    # --- Intento 2: LibreOffice CLI ---
    if _libreoffice_available():
        return _office_to_pdf_libreoffice(input_path, output_path, progress_callback, status_callback)

    # --- Fallback: python-docx + reportlab-like approach via PyMuPDF Story ---
    return _word_to_pdf_python(input_path, output_path, progress_callback, status_callback)


def _word_to_pdf_com(input_path, output_path, progress_callback, status_callback):
    """Usa Microsoft Word COM para conversión perfecta."""
    import comtypes
    import comtypes.client

    comtypes.CoInitialize()
    _status(status_callback, "Usando Microsoft Word (COM) para conversión…")
    _progress(progress_callback, 20)

    abs_in  = str(Path(input_path).resolve())
    abs_out = str(Path(output_path).resolve())

    try:
        word = comtypes.client.CreateObject("Word.Application")
        word.Visible = False
        try:
            doc = word.Documents.Open(abs_in, ReadOnly=True)
            _progress(progress_callback, 60)
            _status(status_callback, "Exportando a PDF con fidelidad total…")
            doc.SaveAs(abs_out, FileFormat=17)   # wdFormatPDF = 17
            doc.Close(False)
        finally:
            word.Quit()
    finally:
        comtypes.CoUninitialize()

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ Convertido con MS Word: {Path(output_path).name}")
    return output_path


def _word_to_pdf_python(input_path, output_path, progress_callback, status_callback):
    """
    Fallback puro Python: extrae párrafos con python-docx y los
    renderiza a PDF mediante PyMuPDF (texto plano con estilo básico).
    """
    from docx import Document as DocxDocument

    _status(status_callback, "Convirtiendo Word con motor Python (texto/estilo básico)…")
    _progress(progress_callback, 30)

    docx = DocxDocument(input_path)
    doc  = fitz.open()          # nuevo PDF vacío

    PAGE_W, PAGE_H = fitz.paper_size("a4")
    MARGIN = 60
    FONT_SIZE_NORMAL = 11
    FONT_SIZE_H1 = 18
    FONT_SIZE_H2 = 14
    FONT_SIZE_H3 = 12
    LINE_H = FONT_SIZE_NORMAL * 1.5

    def new_page():
        p = doc.new_page(width=PAGE_W, height=PAGE_H)
        return p, MARGIN

    page, y = new_page()

    paragraphs = list(docx.paragraphs)
    total = len(paragraphs)

    for i, para in enumerate(paragraphs):
        text = para.text.strip()
        if not text:
            y += LINE_H / 2
            if y > PAGE_H - MARGIN:
                page, y = new_page()
            continue

        # Detectar estilo de encabezado
        style_name = (para.style.name or "").lower()
        if "heading 1" in style_name or "título 1" in style_name:
            fs, bold = FONT_SIZE_H1, True
        elif "heading 2" in style_name or "título 2" in style_name:
            fs, bold = FONT_SIZE_H2, True
        elif "heading 3" in style_name or "título 3" in style_name:
            fs, bold = FONT_SIZE_H3, True
        else:
            fs, bold = FONT_SIZE_NORMAL, False

        font = "helv"
        color = (0, 0, 0)

        # Calcular cuántas líneas necesita el texto
        max_chars_per_line = max(1, int((PAGE_W - 2 * MARGIN) / (fs * 0.55)))
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            if len(current) + len(word) + 1 <= max_chars_per_line:
                current = (current + " " + word).strip()
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        for line in lines:
            if y + fs * 1.2 > PAGE_H - MARGIN:
                page, y = new_page()
            page.insert_text(
                (MARGIN, y),
                line,
                fontname=font,
                fontsize=fs,
                color=color,
            )
            y += fs * 1.5
            if bold:
                # subrayado de encabezado
                page.draw_line((MARGIN, y - 2), (PAGE_W - MARGIN, y - 2),
                               color=(0.43, 0.42, 0.91), width=0.5)

        y += LINE_H * 0.3
        _progress(progress_callback, int(30 + (i + 1) / total * 60))

    _progress(progress_callback, 95)
    _status(status_callback, "Guardando PDF…")
    doc.save(output_path, garbage=4, deflate=True)
    doc.close()

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ Convertido (modo Python): {Path(output_path).name}")
    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# 4. PDF → WORD  (pdf2docx)
# ══════════════════════════════════════════════════════════════════════════════

def pdf_to_word(
    input_path: str,
    output_path: str,
    pages: list[int] = None,    # índices 0-based; None = todas
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """
    Convierte un PDF a Word (.docx) preservando tablas, imágenes y párrafos.
    Usa pdf2docx internamente.
    """
    from pdf2docx import Converter

    _status(status_callback, "Analizando estructura del PDF…")
    _progress(progress_callback, 10)

    cv = Converter(input_path)

    _status(status_callback, "Convirtiendo PDF → Word (puede tomar un momento)…")
    _progress(progress_callback, 20)

    if pages:
        # pdf2docx usa páginas 0-based
        cv.convert(
            output_path,
            pages=pages,
            multi_processing=False,
        )
    else:
        cv.convert(output_path, multi_processing=False)

    cv.close()

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ Convertido a Word: {Path(output_path).name}")
    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# 5. EXCEL → PDF  (COM Office ➜ LibreOffice)
# ══════════════════════════════════════════════════════════════════════════════

def excel_to_pdf(
    input_path: str,
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """Convierte un archivo Excel a PDF."""
    _status(status_callback, "Iniciando conversión Excel → PDF…")
    _progress(progress_callback, 10)

    if _office_com_available():
        return _excel_to_pdf_com(input_path, output_path, progress_callback, status_callback)
    if _libreoffice_available():
        return _office_to_pdf_libreoffice(input_path, output_path, progress_callback, status_callback)

    raise RuntimeError(
        "Excel → PDF requiere Microsoft Excel o LibreOffice instalado.\n"
        "Instala alguno de los dos y vuelve a intentarlo."
    )


def _excel_to_pdf_com(input_path, output_path, progress_callback, status_callback):
    import comtypes
    import comtypes.client

    comtypes.CoInitialize()
    _status(status_callback, "Usando Microsoft Excel (COM)…")
    _progress(progress_callback, 25)

    abs_in  = str(Path(input_path).resolve())
    abs_out = str(Path(output_path).resolve())

    try:
        xl = comtypes.client.CreateObject("Excel.Application")
        xl.Visible = False
        xl.DisplayAlerts = False
        try:
            wb = xl.Workbooks.Open(abs_in, ReadOnly=True)
            _progress(progress_callback, 60)
            # xlTypePDF = 0
            wb.ExportAsFixedFormat(0, abs_out)
            wb.Close(False)
        finally:
            xl.Quit()
    finally:
        comtypes.CoUninitialize()

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ Excel convertido: {Path(output_path).name}")
    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# 6. PPTX → PDF  (COM Office ➜ LibreOffice)
# ══════════════════════════════════════════════════════════════════════════════

def pptx_to_pdf(
    input_path: str,
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """Convierte un archivo PowerPoint a PDF."""
    _status(status_callback, "Iniciando conversión PPTX → PDF…")
    _progress(progress_callback, 10)

    if _office_com_available():
        return _pptx_to_pdf_com(input_path, output_path, progress_callback, status_callback)
    if _libreoffice_available():
        return _office_to_pdf_libreoffice(input_path, output_path, progress_callback, status_callback)

    raise RuntimeError(
        "PPTX → PDF requiere Microsoft PowerPoint o LibreOffice instalado.\n"
        "Instala alguno de los dos y vuelve a intentarlo."
    )


def _pptx_to_pdf_com(input_path, output_path, progress_callback, status_callback):
    import comtypes
    import comtypes.client

    comtypes.CoInitialize()
    _status(status_callback, "Usando Microsoft PowerPoint (COM)…")
    _progress(progress_callback, 25)

    abs_in  = str(Path(input_path).resolve())
    abs_out = str(Path(output_path).resolve())

    try:
        ppt = comtypes.client.CreateObject("PowerPoint.Application")
        ppt.Visible = 1
        try:
            prs = ppt.Presentations.Open(abs_in, ReadOnly=True, WithWindow=False)
            _progress(progress_callback, 60)
            _status(status_callback, "Exportando diapositivas a PDF…")
            # ppSaveAsPDF = 32
            prs.SaveAs(abs_out, 32)
            prs.Close()
        finally:
            ppt.Quit()
    finally:
        comtypes.CoUninitialize()

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ PPTX convertido: {Path(output_path).name}")
    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS INTERNOS
# ══════════════════════════════════════════════════════════════════════════════

def _office_com_available() -> bool:
    """Detecta si COM de Office está disponible en este sistema Windows."""
    if sys.platform != "win32":
        return False
    try:
        import comtypes.client
        comtypes.client.GetActiveObject("Word.Application")
        return True
    except Exception:
        try:
            import comtypes.client
            # Intentar crear brevemente sin abrir nada real
            wd = comtypes.client.CreateObject("Word.Application")
            wd.Quit()
            return True
        except Exception:
            return False


def _libreoffice_available() -> bool:
    """Detecta si LibreOffice CLI está disponible en el PATH."""
    return shutil.which("soffice") is not None or shutil.which("libreoffice") is not None


def _office_to_pdf_libreoffice(input_path, output_path, progress_callback, status_callback):
    """Conversión mediante LibreOffice en modo headless."""
    import subprocess

    _status(status_callback, "Usando LibreOffice en modo headless…")
    _progress(progress_callback, 30)

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    out_dir = str(Path(output_path).parent)
    abs_in  = str(Path(input_path).resolve())

    result = subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf",
         "--outdir", out_dir, abs_in],
        capture_output=True, text=True, timeout=120
    )

    if result.returncode != 0:
        raise RuntimeError(f"LibreOffice falló:\n{result.stderr}")

    # LibreOffice guarda con el mismo nombre base
    lo_output = os.path.join(out_dir, Path(input_path).stem + ".pdf")
    if os.path.exists(lo_output) and lo_output != output_path:
        shutil.move(lo_output, output_path)

    _progress(progress_callback, 100)
    _status(status_callback, f"✓ Convertido con LibreOffice: {Path(output_path).name}")
    return output_path


def _progress(cb, value: int):
    if cb:
        cb(value)


def _status(cb, msg: str):
    if cb:
        cb(msg)


# ══════════════════════════════════════════════════════════════════════════════
# DETECCIÓN DE CAPACIDADES  (para mostrar en la UI)
# ══════════════════════════════════════════════════════════════════════════════

def detect_office_backend() -> dict:
    """
    Devuelve un dict con el estado de cada backend de conversión disponible.
    Usado por la UI para mostrar tooltips informativos.
    """
    has_com = _office_com_available()
    has_lo  = _libreoffice_available()

    backend_label = "No disponible"
    if has_com:
        backend_label = "Microsoft Office (COM) ✓"
    elif has_lo:
        backend_label = "LibreOffice ✓"

    return {
        "has_ms_office": has_com,
        "has_libreoffice": has_lo,
        "office_backend": backend_label,
        "word_to_pdf":   has_com or has_lo,
        "excel_to_pdf":  has_com or has_lo,
        "pptx_to_pdf":   has_com or has_lo,
        # Siempre disponibles (Python puro):
        "pdf_to_word":   True,
        "pdf_to_excel":  True,
        "pdf_to_pptx":   True,
        "images_to_pdf": True,
        "pdf_to_images": True,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 7. PDF → EXCEL (.XLSX) Y PDF → POWERPOINT (.PPTX)
# ══════════════════════════════════════════════════════════════════════════════

def pdf_to_excel(
    input_path: str,
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """Extrae tablas y texto estructurado de un PDF hacia un libro Excel (.xlsx)."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    _status(status_callback, "Analizando tablas y contenido del PDF...")
    _progress(progress_callback, 10)

    doc = fitz.open(input_path)
    total_pages = doc.page_count
    wb = openpyxl.Workbook()
    # Eliminar hoja por defecto
    default_sheet = wb.active

    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4D48A5", end_color="4D48A5", fill_type="solid")
    cell_font = Font(name="Segoe UI", size=9)

    sheets_created = 0

    for i in range(total_pages):
        page = doc[i]
        _status(status_callback, f"Procesando página {i+1} de {total_pages}...")
        _progress(progress_callback, int(10 + (i + 1) / total_pages * 75))

        tables = page.find_tables()
        sheet_title = f"Pág {i+1}"
        ws = wb.create_sheet(title=sheet_title)
        sheets_created += 1

        row_cursor = 1

        if tables.tables:
            for tab_idx, tab in enumerate(tables):
                data = tab.extract()
                if not data:
                    continue

                for r_idx, row_data in enumerate(data):
                    for c_idx, cell_value in enumerate(row_data):
                        val = cell_value.strip() if cell_value else ""
                        cell = ws.cell(row=row_cursor + r_idx, column=c_idx + 1, value=val)
                        if r_idx == 0:
                            cell.font = header_font
                            cell.fill = header_fill
                            cell.alignment = Alignment(horizontal="center", vertical="center")
                        else:
                            cell.font = cell_font
                            cell.alignment = Alignment(vertical="center")

                row_cursor += len(data) + 2
        else:
            # Fallback: extraer bloques de texto tabular
            blocks = page.get_text("blocks")
            for b in blocks:
                text_lines = b[4].splitlines()
                for line in text_lines:
                    cols = [c.strip() for c in line.split("  ") if c.strip()]
                    if cols:
                        for c_idx, val in enumerate(cols):
                            cell = ws.cell(row=row_cursor, column=c_idx + 1, value=val)
                            cell.font = cell_font
                        row_cursor += 1

    doc.close()

    # Si se crearon hojas, eliminar la inicial vacía
    if sheets_created > 0 and default_sheet in wb.worksheets:
        wb.remove(default_sheet)

    _status(status_callback, "Guardando archivo Excel (.xlsx)...")
    wb.save(output_path)
    _progress(progress_callback, 100)
    _status(status_callback, f"Convertido a Excel: {Path(output_path).name}")
    return output_path


def pdf_to_pptx(
    input_path: str,
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """Convierte cada página del PDF en una diapositiva HD de PowerPoint (.pptx)."""
    import io
    import pptx
    from pptx.util import Inches, Pt

    _status(status_callback, "Iniciando exportación a PowerPoint...")
    _progress(progress_callback, 10)

    doc = fitz.open(input_path)
    total_pages = doc.page_count
    prs = pptx.Presentation()

    # Configurar tamaño de presentación basado en la primera página
    first_page = doc[0]
    prs.slide_width = Pt(first_page.rect.width)
    prs.slide_height = Pt(first_page.rect.height)
    blank_layout = prs.slide_layouts[6]

    zoom = 150 / 72.0
    mat = fitz.Matrix(zoom, zoom)

    for i in range(total_pages):
        page = doc[i]
        _status(status_callback, f"Renderizando diapositiva {i+1} de {total_pages}...")
        _progress(progress_callback, int(10 + (i + 1) / total_pages * 80))

        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")
        img_stream = io.BytesIO(img_bytes)

        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(img_stream, 0, 0, prs.slide_width, prs.slide_height)

    doc.close()
    _status(status_callback, "Guardando presentación PowerPoint (.pptx)...")
    prs.save(output_path)
    _progress(progress_callback, 100)
    _status(status_callback, f"Convertido a PowerPoint: {Path(output_path).name}")
    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# 8. CONVERSORES CENTRALES (FLUJOS 1 Y 2)
# ══════════════════════════════════════════════════════════════════════════════

def convert_any_to_pdf(
    input_files: list[str] | str,
    output_path: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
) -> str:
    """
    FLUJO 1: Auto-detección de tipo de archivo para conversión universal a PDF.
    Soporta Word, Excel, PowerPoint e Imágenes.
    Si se envían múltiples archivos, los consolida todos en un único PDF.
    """
    if isinstance(input_files, str):
        input_files = [input_files]

    if not input_files:
        raise ValueError("No se proporcionaron archivos para convertir.")

    # Si es un solo archivo, procesar directo según su tipo
    if len(input_files) == 1:
        fp = input_files[0]
        ext = Path(fp).suffix.lower()

        if ext in IMAGE_EXTENSIONS:
            return images_to_pdf([fp], output_path, progress_callback, status_callback)
        elif ext in OFFICE_FORMATS["word"]:
            return word_to_pdf(fp, output_path, progress_callback, status_callback)
        elif ext in OFFICE_FORMATS["excel"]:
            return excel_to_pdf(fp, output_path, progress_callback, status_callback)
        elif ext in OFFICE_FORMATS["pptx"]:
            return pptx_to_pdf(fp, output_path, progress_callback, status_callback)
        elif ext == ".pdf":
            # Si ya es PDF, copiarlo directamente
            shutil.copy2(fp, output_path)
            if progress_callback: progress_callback(100)
            if status_callback: status_callback(f"PDF copiado: {Path(output_path).name}")
            return output_path
        else:
            raise ValueError(f"Formato no compatible para conversión: {ext}")

    # Si son múltiples archivos: convertir los que sean imágenes directamente,
    # o convertir cada uno a PDF temporal y unirlos
    all_images = all(Path(f).suffix.lower() in IMAGE_EXTENSIONS for f in input_files)
    if all_images:
        return images_to_pdf(input_files, output_path, progress_callback, status_callback)

    # Conversión mixta consolidada
    from core.merger import merge_pdfs
    tmp_dir = tempfile.mkdtemp(prefix="ppdf_convert_multi_")
    temp_pdfs = []
    total = len(input_files)

    try:
        for i, fp in enumerate(input_files):
            _status(status_callback, f"Procesando elemento {i+1}/{total}: {Path(fp).name}")
            ext = Path(fp).suffix.lower()
            temp_out = os.path.join(tmp_dir, f"part_{i:04d}.pdf")

            if ext in IMAGE_EXTENSIONS:
                images_to_pdf([fp], temp_out)
            elif ext in OFFICE_FORMATS["word"]:
                word_to_pdf(fp, temp_out)
            elif ext in OFFICE_FORMATS["excel"]:
                excel_to_pdf(fp, temp_out)
            elif ext in OFFICE_FORMATS["pptx"]:
                pptx_to_pdf(fp, temp_out)
            elif ext == ".pdf":
                temp_out = fp
            else:
                continue

            temp_pdfs.append(temp_out)
            _progress(progress_callback, int((i + 1) / total * 80))

        if not temp_pdfs:
            raise ValueError("No se pudo convertir ninguno de los archivos seleccionados.")

        _status(status_callback, "Consolidando todos los documentos en el PDF final...")
        merge_pdfs(temp_pdfs, output_path)
        _progress(progress_callback, 100)
        _status(status_callback, f"PDF consolidado generado con éxito: {Path(output_path).name}")
        return output_path
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def convert_pdf_to_format(
    input_path: str,
    output_path_or_dir: str,
    target_format: str,
    progress_callback: Callable = None,
    status_callback: Callable = None,
    **kwargs
) -> str:
    """
    FLUJO 2: Exportación bi-direccional desde PDF hacia cualquier formato soportado.
    Formatos válidos:
      - 'word' o 'docx'
      - 'excel' o 'xlsx'
      - 'pptx' o 'powerpoint'
      - 'png' o 'images_png'
      - 'jpg' o 'images_jpg'
    """
    fmt = target_format.lower().strip()

    if fmt in ("word", "docx"):
        return pdf_to_word(input_path, output_path_or_dir, progress_callback=progress_callback, status_callback=status_callback)
    elif fmt in ("excel", "xlsx"):
        return pdf_to_excel(input_path, output_path_or_dir, progress_callback=progress_callback, status_callback=status_callback)
    elif fmt in ("pptx", "powerpoint"):
        return pdf_to_pptx(input_path, output_path_or_dir, progress_callback=progress_callback, status_callback=status_callback)
    elif "png" in fmt:
        return pdf_to_images(input_path, output_path_or_dir, fmt="png", progress_callback=progress_callback, status_callback=status_callback)
    elif "jpg" in fmt or "jpeg" in fmt:
        return pdf_to_images(input_path, output_path_or_dir, fmt="jpg", progress_callback=progress_callback, status_callback=status_callback)
    else:
        raise ValueError(f"Formato de exportación no soportado: {target_format}")
