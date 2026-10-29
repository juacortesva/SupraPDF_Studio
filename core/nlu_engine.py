"""
Motor NLU Local Offline para SupraPDF Studio (v1.0.2 Verdant).
Procesamiento de Lenguaje Natural local (100% offline) basado en Regex,
pattern matching e inferencia de intenciones para automatizar tareas en PDFs.

Intenciones soportadas:
  - IMPOSITION_NUP: Distribución N-up (2 en 1, 4 en 1, dos páginas por hoja)
  - ROTATE: Rotación de páginas (90°, 180°, 270°, orientación horizontal/vertical)
  - WATERMARK: Aplicación de marca de agua de texto ("CONFIDENCIAL", "BORRADOR", etc.)
  - COMPRESS: Compresión y optimización de tamaño de archivo
  - CONVERT_WORD: Conversión de PDF a documento Word (.docx)
  - CONVERT_IMAGES: Extracción o conversión de PDF a imágenes PNG/JPG
  - PROTECT_ENCRYPT: Cifrado AES-256 con contraseña
  - MERGE_ALL: Unión de documentos PDF
  - SPLIT_RANGES: División o extracción de rangos de páginas
  - DELETE_PAGES: Eliminación de páginas seleccionadas
  - COPYPASTE_INSPECTOR: Auditoría de fuentes, metadatos, texto oculto y detección de copy-paste
  - EXTRACT_IMAGES: Extracción de imágenes incrustadas a una carpeta
  - UNKNOWN: Intención no reconocida o consulta ambigua
"""

import os
import re
import math
import json
import shutil
import tempfile
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Any

import pymupdf as fitz

from core.editor import apply_watermark_text
from core.watermark_engine import apply_text_watermark
from core.page_numberer import add_page_numbers
from core.pdf_repair import repair_pdf
from core.compressor import compress_pdf
from core.converter import (
    pdf_to_word, pdf_to_images, pdf_to_pptx, pdf_to_excel,
    pdf_to_md, md_to_pdf, convert_any_to_pdf
)
from core.security import encrypt_pdf
from core.merger import merge_pdfs
from core.splitter import split_by_ranges
from core.organizer import delete_pages, rotate_pages
from core.nlu_agent import DynamicNLUParser, apply_nlu_annotations, consolidate_multiformat_to_pdf
from core.translator import (
    offline_translator, translate_text, detect_language,
    normalize_lang_code, LANGUAGE_DISPLAY_NAMES
)
from core.settings_manager import settings_manager
from utils.helpers import parse_page_ranges


# ──────────────────────────────────────────────────────────────────────────────
# MODELO DE DATOS NLU
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class NLUResult:
    """Representa el resultado del análisis de lenguaje natural."""
    intent: str
    confidence: float
    parameters: dict = field(default_factory=dict)
    explanation: str = ""
    action_label: str = "Ejecutar"


# ──────────────────────────────────────────────────────────────────────────────
# OPERACIONES NATIVAS DEL MOTOR NLU (IMPOSICIÓN, INSPECCIÓN, EXTRACCIÓN)
# ──────────────────────────────────────────────────────────────────────────────

def apply_nup_imposition(
    input_path: str,
    output_path: str,
    pages_per_sheet: int = 2,
    border: bool = True,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """
    Crea un nuevo PDF con imposición N-up (ej. 2 o 4 páginas por hoja).
    Utiliza PyMuPDF (`show_pdf_page`) para vectorización y nitidez 100% nativa.
    """
    if pages_per_sheet not in (2, 4):
        pages_per_sheet = 2

    if status_callback:
        status_callback(f"Abriendo PDF para imposición {pages_per_sheet} en 1...")

    src_doc = fitz.open(input_path)
    total_src_pages = src_doc.page_count
    if total_src_pages == 0:
        src_doc.close()
        raise ValueError("El documento original no contiene páginas.")

    out_doc = fitz.open()

    if pages_per_sheet == 2:
        sheet_w, sheet_h = 842.0, 595.0
        cols, rows = 2, 1
        margin_x, margin_y = 20.0, 20.0
        gap_x, gap_y = 16.0, 0.0
    else:
        sheet_w, sheet_h = 595.0, 842.0
        cols, rows = 2, 2
        margin_x, margin_y = 18.0, 18.0
        gap_x, gap_y = 12.0, 12.0

    cell_w = (sheet_w - (2 * margin_x) - ((cols - 1) * gap_x)) / cols
    cell_h = (sheet_h - (2 * margin_y) - ((rows - 1) * gap_y)) / rows

    current_sheet = None

    for i in range(total_src_pages):
        slot_idx = i % pages_per_sheet
        if slot_idx == 0:
            current_sheet = out_doc.new_page(width=sheet_w, height=sheet_h)

        col = slot_idx % cols
        row = slot_idx // cols

        x0 = margin_x + col * (cell_w + gap_x)
        y0 = margin_y + row * (cell_h + gap_y)
        x1 = x0 + cell_w
        y1 = y0 + cell_h
        target_rect = fitz.Rect(x0, y0, x1, y1)

        current_sheet.show_pdf_page(target_rect, src_doc, i, keep_proportion=True)

        if border:
            current_sheet.draw_rect(target_rect, color=(0.82, 0.82, 0.84), width=0.5)

        if progress_callback:
            progress_callback(int((i + 1) / total_src_pages * 85))
        if status_callback and (i % 4 == 0 or i == total_src_pages - 1):
            status_callback(f"Procesando página {i + 1} de {total_src_pages}...")

    src_doc.close()

    if status_callback:
        status_callback("Guardando PDF con imposición...")
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
    save_target = output_path + ".tmp.pdf" if same_file else output_path
    out_doc.save(save_target, garbage=3, deflate=True)
    out_doc.close()
    if same_file:
        os.replace(save_target, output_path)

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Imposición {pages_per_sheet} en 1 completada con éxito.")

    return output_path


def apply_rotation(
    input_path: str,
    output_path: str,
    degrees: int = 90,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Rota todas las páginas del PDF los grados indicados (90, 180, 270)."""
    valid_deg = int(degrees) % 360
    if valid_deg == 0:
        valid_deg = 90

    if status_callback:
        status_callback(f"Rotando páginas {valid_deg}°...")

    doc = fitz.open(input_path)
    total = doc.page_count

    for i, page in enumerate(doc):
        page.set_rotation((page.rotation + valid_deg) % 360)
        if progress_callback:
            progress_callback(int((i + 1) / total * 80))

    if status_callback:
        status_callback("Guardando documento rotado...")
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    same_file = os.path.abspath(input_path) == os.path.abspath(output_path)
    save_target = output_path + ".tmp.pdf" if same_file else output_path
    doc.save(save_target, garbage=3, deflate=True)
    doc.close()
    if same_file:
        os.replace(save_target, output_path)

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Documento rotado {valid_deg}° guardado.")

    return output_path


def apply_text_watermark(
    input_path: str,
    output_path: str,
    text: str = "CONFIDENCIAL",
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Aplica marca de agua de texto mediante el motor de edición."""
    clean_text = text.strip() or "CONFIDENCIAL"
    return apply_watermark_text(
        input_path=input_path,
        output_path=output_path,
        text=clean_text,
        opacity=0.3,
        angle=45,
        fontsize=52,
        progress_callback=progress_callback,
        status_callback=status_callback
    )


def extract_pdf_images(
    pdf_path: str,
    output_dir: str,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> list[str]:
    """
    Extrae todas las imágenes incrustadas dentro del documento PDF
    y las almacena en la carpeta de destino en formato PNG/JPG original.
    """
    if status_callback:
        status_callback("Inspeccionando imágenes incrustadas...")

    doc = fitz.open(pdf_path)
    os.makedirs(output_dir, exist_ok=True)
    saved_images = []
    seen_xrefs = set()
    total_pages = doc.page_count

    for pno in range(total_pages):
        page = doc[pno]
        img_list = page.get_images(full=True)
        for img in img_list:
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                base_img = doc.extract_image(xref)
                if not base_img:
                    continue
                ext = base_img.get("ext", "png")
                img_bytes = base_img.get("image")
                if not img_bytes:
                    continue
                filename = f"img_p{pno+1}_{len(saved_images)+1:03d}.{ext}"
                out_path = os.path.join(output_dir, filename)
                with open(out_path, "wb") as f:
                    f.write(img_bytes)
                saved_images.append(out_path)
            except Exception:
                continue

        if progress_callback:
            progress_callback(int((pno + 1) / total_pages * 90))

    doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Extracción finalizada: {len(saved_images)} imágenes extraídas en {output_dir}")

    return saved_images


def inspect_document_integrity(
    pdf_path: str,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> dict:
    """
    Audita la integridad técnica del PDF:
      - Analiza fuentes incrustadas y detecta mezclas de codificación
      - Detecta texto invisible, oculto o con fuentes micro (< 2.5 pt)
      - Detecta párrafos idénticos duplicados
      - Extrae y valida metadatos (Autor, Creador, Modificación, Productor)
      - Calcula un índice y nivel de riesgo de plagio / copy-paste
    """
    if status_callback:
        status_callback("Iniciando auditoría de integridad y fuentes...")

    doc = fitz.open(pdf_path)
    total_pages = doc.page_count

    fonts_found = set()
    encodings_found = set()
    hidden_text_samples = []
    paragraphs = []
    duplicate_samples = []

    for pno in range(total_pages):
        page = doc[pno]

        # 1. Análisis de fuentes
        for f in page.get_fonts(full=True):
            fname = f[3]
            fenc = f[5]
            if fname:
                fonts_found.add(fname)
            if fenc:
                encodings_found.add(fenc)

        # 2. Análisis de texto oculto / micro-texto
        try:
            page_dict = page.get_text("dict")
            for b in page_dict.get("blocks", []):
                for l in b.get("lines", []):
                    for s in l.get("spans", []):
                        txt = s.get("text", "").strip()
                        size = s.get("size", 12.0)
                        if txt and size < 2.5:
                            hidden_text_samples.append(f"Pág {pno+1}: '{txt[:50]}' (tamaño: {size:.1f}pt)")
        except Exception:
            pass

        # 3. Detección de párrafos duplicados
        try:
            blocks = page.get_text("blocks")
            for b in blocks:
                txt = b[4].strip()
                if len(txt) > 40:
                    clean = re.sub(r"\s+", " ", txt)
                    paragraphs.append((pno + 1, clean))
        except Exception:
            pass

        if progress_callback:
            progress_callback(int((pno + 1) / total_pages * 80))

    # Identificar duplicados
    seen = {}
    for pno, par in paragraphs:
        if par in seen:
            duplicate_samples.append(f"Pág {pno} duplica texto de Pág {seen[par]}: '{par[:60]}...'")
        else:
            seen[par] = pno

    # Metadatos del documento
    meta = doc.metadata or {}
    author = meta.get("author") or "No especificado"
    creator = meta.get("creator") or "No especificado"
    producer = meta.get("producer") or "No especificado"
    mod_date = meta.get("modDate") or meta.get("creationDate") or "No registrada"

    doc.close()

    # Cálculo de nivel de riesgo
    risk_score = 0
    if len(fonts_found) >= 7:
        risk_score += 2
    if len(encodings_found) >= 3:
        risk_score += 1
    if hidden_text_samples:
        risk_score += 3
    if duplicate_samples:
        risk_score += 2
    if author == "No especificado" or creator == "No especificado":
        risk_score += 1

    if risk_score >= 5:
        risk_level = "Alto"
        risk_desc = "Alta probabilidad de fragmentos copiados y pegados de fuentes heterogéneas o texto oculto."
    elif risk_score >= 2:
        risk_level = "Medio"
        risk_desc = "Variaciones tipográficas o metadatos inconsistentes que sugieren edición mixta."
    else:
        risk_level = "Bajo"
        risk_desc = "Documento íntegro con tipografías y metadatos coherentes."

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Auditoría finalizada. Nivel de riesgo: {risk_level}")

    return {
        "file_name": os.path.basename(pdf_path),
        "total_pages": total_pages,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "risk_desc": risk_desc,
        "metadata": {
            "author": author,
            "creator": creator,
            "producer": producer,
            "mod_date": mod_date,
        },
        "fonts": {
            "total_fonts": len(fonts_found),
            "font_list": list(sorted(fonts_found))[:12],
            "encodings": list(sorted(encodings_found)),
        },
        "hidden_text_detected": len(hidden_text_samples) > 0,
        "hidden_text_samples": hidden_text_samples[:5],
        "duplicate_count": len(duplicate_samples),
        "duplicate_samples": duplicate_samples[:5],
    }


# ──────────────────────────────────────────────────────────────────────────────
# INVARIANTE DE DOMINIO PDF Y COMPOSICIÓN MULTITAREA EN HOJA CARTA (612x792 pt)
# ──────────────────────────────────────────────────────────────────────────────

NON_PDF_OUTPUT_INTENTS = {
    "CONVERT_PPTX",
    "CONVERT_WORD",
    "CONVERT_EXCEL",
    "CONVERT_MD",
    "CONVERT_IMAGES",
    "EXTRACT_IMAGES",
}


def validate_pdf_invariant(
    input_files: list[str] | str,
    result: NLUResult,
    strict_reject: bool = False,
) -> tuple[bool, NLUResult, str]:
    """
    Valida la Invariante de Dominio PDF del Asistente IA:
      - Regla A: Si la entrada incluye al menos un archivo .PDF, la salida puede ser .PDF
        o cualquier formato convertible soportado (.docx, .xlsx, .pptx, .md, .png, .jpg).
      - Regla B: Si la entrada consiste únicamente en archivos externos (.pptx, .jpg, .png,
        .docx, .xlsx, .md), el resultado final DEBE ser estrictamente un documento .PDF.
      - Si una solicitud intenta convertir un archivo no-PDF directamente a otro formato no-PDF
        sin generar un PDF como eje final, se rechaza o se canaliza hacia un .PDF consolidado.
    """
    if isinstance(input_files, str):
        files = [input_files] if input_files else []
    else:
        files = [f for f in (input_files or []) if f]

    if not files:
        return True, result, ""

    has_pdf_input = any(Path(f).suffix.lower() == ".pdf" for f in files)
    produces_pdf_output = result.intent not in NON_PDF_OUTPUT_INTENTS

    if has_pdf_input or produces_pdf_output:
        return True, result, ""

    # Violación de la invariante: Entrada sin PDF + Salida no-PDF
    exts = ", ".join(sorted({Path(f).suffix.upper() for f in files}))
    invariant_msg = (
        f"Invariante de Dominio PDF activa: Los archivos de entrada ({exts}) no son documentos PDF. "
        "En SupraPDF Studio todo flujo con formatos externos debe producir un documento .PDF como resultado final."
    )
    if strict_reject:
        rejected = NLUResult(
            intent="PDF_INVARIANT_VIOLATION",
            confidence=1.0,
            parameters=dict(result.parameters),
            explanation=invariant_msg,
            action_label="Consolidar en PDF",
        )
        return False, rejected, invariant_msg

    # Canalizar automáticamente hacia consolidación/composición PDF
    channeled = NLUResult(
        intent="CONSOLIDATE_TO_PDF",
        confidence=0.95,
        parameters=dict(result.parameters),
        explanation=f"{invariant_msg}\nSe canalizará la operación para generar un documento PDF unificado.",
        action_label="Consolidar en PDF",
    )
    return False, channeled, invariant_msg


def _extract_item_text_and_preview(file_path: str, tmp_dir: str, idx: int) -> dict[str, Any]:
    """
    Extrae el texto estructurado y genera una vista previa gráfica (PNG) de cualquier
    archivo de entrada (.pptx, .jpg, .png, .pdf, .docx, .xlsx, .md) para la tubería multitarea.
    """
    p = Path(file_path)
    ext = p.suffix.lower()
    extracted_chunks: list[str] = []
    preview_png: Optional[str] = None

    # 1. Extraer texto nativo según el formato
    if ext in (".pptx", ".ppt"):
        try:
            from pptx import Presentation
            prs = Presentation(file_path)
            for s_idx, slide in enumerate(prs.slides, start=1):
                slide_lines = []
                for shape in slide.shapes:
                    if getattr(shape, "has_text_frame", False) and shape.text_frame:
                        t = shape.text_frame.text.strip()
                        if t:
                            slide_lines.append(t)
                if slide_lines:
                    extracted_chunks.append(f"[Slide {s_idx}] " + " | ".join(slide_lines))
        except Exception:
            pass

    elif ext in (".docx", ".doc"):
        try:
            import docx
            d = docx.Document(file_path)
            for para in d.paragraphs:
                if para.text.strip():
                    extracted_chunks.append(para.text.strip())
        except Exception:
            pass

    elif ext in (".md", ".markdown", ".txt", ".csv"):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                extracted_chunks.append(f.read().strip())
        except Exception:
            pass

    elif ext in (".xlsx", ".xls"):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, data_only=True)
            for sheet in wb.worksheets[:2]:
                for row in list(sheet.iter_rows(values_only=True))[:15]:
                    vals = [str(c).strip() for c in row if c is not None and str(c).strip()]
                    if vals:
                        extracted_chunks.append(" | ".join(vals))
        except Exception:
            pass

    elif ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"):
        preview_png = file_path
        # Intentar extraer metadatos/texto o comentario EXIF/PNG si existe
        try:
            from PIL import Image
            with Image.open(file_path) as im:
                info = im.info or {}
                for k in ("Description", "Comment", "Title", "UserComment", "caption", "text"):
                    if k in info and isinstance(info[k], str) and info[k].strip():
                        extracted_chunks.append(info[k].strip())
        except Exception:
            pass
        # Verificar si existe archivo sidecar .txt o usar descripción semántica del nombre de archivo
        sidecar = p.with_suffix(".txt")
        if sidecar.exists():
            try:
                extracted_chunks.append(sidecar.read_text(encoding="utf-8", errors="ignore").strip())
            except Exception:
                pass
        if not extracted_chunks:
            human_stem = re.sub(r"[_\-]+", " ", p.stem).strip()
            extracted_chunks.append(f"Imagen adjunta: {human_stem} ({ext.upper().lstrip('.')})")

    # 2. Convertir a PDF temporal (si aún no es imagen con preview) para extraer texto faltante y renderizar miniatura
    try:
        if ext == ".pdf":
            pdf_for_preview = file_path
        elif preview_png is None or not extracted_chunks:
            pdf_for_preview = os.path.join(tmp_dir, f"item_{idx}_preview.pdf")
            convert_any_to_pdf([file_path], pdf_for_preview)
        else:
            pdf_for_preview = None

        if pdf_for_preview and os.path.exists(pdf_for_preview):
            doc = fitz.open(pdf_for_preview)
            if doc.page_count > 0:
                if not extracted_chunks:
                    for pno in range(min(doc.page_count, 5)):
                        t = doc[pno].get_text("text").strip()
                        if t:
                            extracted_chunks.append(t)
                if preview_png is None:
                    pix = doc[0].get_pixmap(dpi=150, alpha=False)
                    preview_png = os.path.join(tmp_dir, f"item_{idx}_render.png")
                    pix.save(preview_png)
            doc.close()
    except Exception:
        pass

    raw_text = "\n".join(c for c in extracted_chunks if c).strip()
    if not raw_text:
        raw_text = f"Documento origen: {p.name}"

    detected_lang = detect_language(raw_text)
    return {
        "file_path": file_path,
        "file_name": p.name,
        "ext": ext,
        "raw_text": raw_text,
        "source_lang": detected_lang,
        "preview_png": preview_png,
    }


def compose_multitask_letter_pdf(
    input_files: list[str],
    output_path: str,
    target_lang: Optional[str] = "en",
    source_lang_hint: str = "auto",
    single_letter_sheet: bool = True,
    post_steps: Optional[dict[str, Any]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None,
) -> str:
    """
    Ejecuta la tubería multitarea de SupraPDF Studio bajo la Invariante PDF:
      1. Ingesta y Extracción de texto y vista previa de cada archivo (.pptx, .jpg, .png, .pdf, .docx, .md).
      2. Traducción 100% offline mediante `core/translator.py` hacia `target_lang`.
      3. Composición e Imposición en Hoja Carta estándar (US Letter: 612 x 792 pt = 8.5 x 11 in)
         usando PyMuPDF (`fitz`), dividiendo la hoja en secciones equilibradas cuando se solicita
         'en una sola hoja carta' o múltiples fuentes mixtas.
      4. Post-procesamiento opcional encadenado (marca de agua, rotación, compresión, cifrado).
    """
    if not input_files:
        raise ValueError("No se proporcionaron archivos de entrada para la tubería multitarea.")

    post_steps = post_steps or {}
    norm_target_lang = normalize_lang_code(target_lang) if target_lang else None
    tmp_dir = tempfile.mkdtemp(prefix="suprapdf_multitask_")

    try:
        # Paso 1: Ingesta y extracción
        if status_callback:
            status_callback("Paso 1/4: Extrayendo texto y representación visual de los archivos origen…")
        if progress_callback:
            progress_callback(15)

        items_data: list[dict[str, Any]] = []
        for idx, fp in enumerate(input_files):
            if os.path.exists(fp):
                item_info = _extract_item_text_and_preview(fp, tmp_dir, idx)
                items_data.append(item_info)

        if not items_data:
            raise ValueError("No fue posible procesar los archivos de entrada.")

        # Paso 2: Traducción 100% Offline
        if status_callback:
            lang_label = LANGUAGE_DISPLAY_NAMES.get(norm_target_lang or "en", norm_target_lang or "Inglés")
            status_callback(f"Paso 2/4: Traduciendo contenido offline a {lang_label}…")
        if progress_callback:
            progress_callback(45)

        for item in items_data:
            raw_txt = item["raw_text"]
            src_lang = item["source_lang"] if source_lang_hint == "auto" else normalize_lang_code(source_lang_hint)
            if norm_target_lang:
                translated = translate_text(raw_txt, source_lang=src_lang, target_lang=norm_target_lang)
                item["translated_text"] = translated
                item["target_lang"] = norm_target_lang
            else:
                item["translated_text"] = raw_txt
                item["target_lang"] = src_lang

        # Paso 3: Composición e Imposición en Hoja Carta (US Letter: 612 x 792 pt)
        if status_callback:
            status_callback("Paso 3/4: Maquetando composición en Hoja Carta (612 x 792 pt)…")
        if progress_callback:
            progress_callback(72)

        LETTER_W, LETTER_H = 612.0, 792.0
        out_doc = fitz.open()

        # Colores corporativos Verdant
        verdant_rgb = (0.133, 0.773, 0.369)   # #22C55E
        dark_slate = (0.059, 0.090, 0.165)    # #0F172A
        muted_slate = (0.392, 0.455, 0.545)   # #64748B
        card_bg = (0.973, 0.980, 0.988)       # #F8FAFC
        card_border = (0.796, 0.835, 0.882)   # #CBD5E1
        badge_bg = (0.863, 0.988, 0.906)      # #DCFCE7
        badge_fg = (0.082, 0.502, 0.239)      # #15803D

        def _render_item_card(page: fitz.Page, rect: fitz.Rect, item: dict[str, Any], index_num: int):
            """Dibuja una sección equilibrada con miniatura visual a la izquierda y texto traducido a la derecha."""
            page.draw_rect(rect, color=card_border, fill=card_bg, width=0.9)
            # Barra lateral de acento Verdant
            accent_bar = fitz.Rect(rect.x0, rect.y0, rect.x0 + 4.0, rect.y1)
            page.draw_rect(accent_bar, color=verdant_rgb, fill=verdant_rgb, width=0)

            inner_x0 = rect.x0 + 12.0
            inner_y0 = rect.y0 + 10.0
            inner_x1 = rect.x1 - 12.0
            inner_y1 = rect.y1 - 10.0

            # Encabezado de la tarjeta
            src_code = (item.get("source_lang") or "auto").upper()
            tgt_code = (item.get("target_lang") or "EN").upper()
            badge_str = f"{src_code} -> {tgt_code}" if norm_target_lang else src_code
            title_str = f"#{index_num} • {item['file_name']} ({item['ext'].upper().lstrip('.')})"

            page.insert_text(
                fitz.Point(inner_x0, inner_y0 + 11.0),
                title_str[:58],
                fontsize=10.5,
                fontname="helv",
                color=dark_slate,
            )

            # Badge de idioma en la esquina superior derecha
            badge_w = max(58.0, len(badge_str) * 6.5 + 14.0)
            badge_rect = fitz.Rect(inner_x1 - badge_w, inner_y0 - 1.0, inner_x1, inner_y0 + 15.0)
            page.draw_rect(badge_rect, color=verdant_rgb, fill=badge_bg, width=0.6)
            page.insert_textbox(
                badge_rect,
                badge_str,
                fontsize=7.5,
                fontname="helv",
                color=badge_fg,
                align=fitz.TEXT_ALIGN_CENTER,
            )

            # Línea divisoria interna
            sep_y = inner_y0 + 20.0
            page.draw_line(fitz.Point(inner_x0, sep_y), fitz.Point(inner_x1, sep_y), color=card_border, width=0.5)

            content_y0 = sep_y + 8.0
            content_h = max(40.0, inner_y1 - content_y0)
            content_w = inner_x1 - inner_x0

            preview_path = item.get("preview_png")
            if preview_path and os.path.exists(preview_path):
                # Dividir en columna visual izquierda (38%) y columna de traducción derecha (60%)
                img_w = content_w * 0.38
                img_rect = fitz.Rect(inner_x0, content_y0, inner_x0 + img_w, inner_y1)
                page.draw_rect(img_rect, color=card_border, fill=(1.0, 1.0, 1.0), width=0.5)
                try:
                    page.insert_image(img_rect, filename=preview_path, keep_proportion=True)
                except Exception:
                    pass
                txt_rect = fitz.Rect(inner_x0 + img_w + 12.0, content_y0, inner_x1, inner_y1)
            else:
                txt_rect = fitz.Rect(inner_x0, content_y0, inner_x1, inner_y1)

            # Bloque de texto traducido + extracto original
            trans_txt = item.get("translated_text", "").strip()
            orig_txt = item.get("raw_text", "").strip()
            tgt_name = LANGUAGE_DISPLAY_NAMES.get(item.get("target_lang", "en"), "Traducido")
            src_name = LANGUAGE_DISPLAY_NAMES.get(item.get("source_lang", "es"), "Original")

            composed_body = trans_txt

            # Ajustar tamaño tipográfico según el espacio disponible
            fsize = 9.0 if len(composed_body) < 450 else (8.0 if len(composed_body) < 900 else 7.2)
            page.insert_textbox(
                txt_rect,
                composed_body,
                fontsize=fsize,
                fontname="helv",
                color=dark_slate,
                align=fitz.TEXT_ALIGN_LEFT,
            )

        if single_letter_sheet:
            # Maquetar todos los elementos en UNA SOLA HOJA CARTA (612 x 792 pt) limpia y profesional
            page = out_doc.new_page(width=LETTER_W, height=LETTER_H)
            margin_x = 28.0
            margin_top = 28.0
            margin_bottom = 28.0

            avail_h = LETTER_H - margin_top - margin_bottom
            n_items = len(items_data)
            gap = 12.0 if n_items > 1 else 0.0
            slot_h = (avail_h - gap * (n_items - 1)) / max(1, n_items)

            for i, item in enumerate(items_data):
                y0 = margin_top + i * (slot_h + gap)
                y1 = y0 + slot_h
                slot_rect = fitz.Rect(margin_x, y0, LETTER_W - margin_x, y1)
                _render_item_card(page, slot_rect, item, i + 1)
        else:
            # Maquetar a razón de hasta 2 elementos por Hoja Carta (612 x 792 pt)
            margin_x = 28.0
            margin_top = 28.0
            margin_bottom = 26.0
            for i in range(0, len(items_data), 2):
                page = out_doc.new_page(width=LETTER_W, height=LETTER_H)
                batch = items_data[i:i + 2]
                avail_h = (LETTER_H - margin_top - margin_bottom)
                gap = 12.0 if len(batch) > 1 else 0.0
                slot_h = (avail_h - gap * (len(batch) - 1)) / len(batch)
                for j, item in enumerate(batch):
                    y0 = margin_top + j * (slot_h + gap)
                    slot_rect = fitz.Rect(margin_x, y0, LETTER_W - margin_x, y0 + slot_h)
                    _render_item_card(page, slot_rect, item, i + j + 1)

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        out_doc.save(output_path, garbage=3, deflate=True)
        out_doc.close()

        # Paso 4: Post-procesamiento opcional encadenado (marca de agua, rotación, compresión, cifrado)
        if status_callback:
            status_callback("Paso 4/4: Aplicando acabados y verificando invariante PDF…")
        if progress_callback:
            progress_callback(90)

        if post_steps.get("watermark_text"):
            apply_text_watermark(output_path, output_path, text=post_steps["watermark_text"])
        if post_steps.get("rotate_degrees"):
            apply_rotation(output_path, output_path, degrees=int(post_steps["rotate_degrees"]))
        if post_steps.get("compress_profile"):
            compress_pdf(output_path, output_path, profile=post_steps["compress_profile"])
        if post_steps.get("password"):
            encrypt_pdf(output_path, output_path, user_password=post_steps["password"])

        settings_manager.scrub_metadata_if_enabled(output_path)

        if progress_callback:
            progress_callback(100)
        if status_callback:
            status_callback("Orquestación multitarea y traducción offline completada con éxito.")

        return output_path
    finally:
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)


def clean_document_header(
    input_pdf: str,
    output_pdf: str,
    header_height_pt: float = 75.0,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """
    Aplica una redacción / parche blanco opaco (1, 1, 1) sobre la región superior de encabezado
    y pie de página de cada hoja de un PDF, eliminando títulos de software, marcas o banners.
    """
    if status_callback:
        status_callback("Abriendo documento y localizando regiones de encabezado…")
    if progress_callback:
        progress_callback(15)

    doc = fitz.open(input_pdf)
    total_pages = doc.page_count

    for i, page in enumerate(doc):
        p_rect = page.rect
        # Región de encabezado superior (primeros 75 pt o 15% superior)
        h_h = min(header_height_pt, p_rect.height * 0.16)
        head_rect = fitz.Rect(0, 0, p_rect.width, h_h)

        # 1. Aplicar redacción formal de PyMuPDF con relleno blanco
        page.add_redact_annot(head_rect, fill=(1.0, 1.0, 1.0))
        page.apply_redactions()

        # 2. Dibujar rectángulo blanco puro complementario
        page.draw_rect(head_rect, color=(1.0, 1.0, 1.0), fill=(1.0, 1.0, 1.0), width=0)

        # Limpiar pie de página inferior (últimos 32 pt)
        foot_rect = fitz.Rect(0, p_rect.height - 32.0, p_rect.width, p_rect.height)
        page.add_redact_annot(foot_rect, fill=(1.0, 1.0, 1.0))
        page.apply_redactions()
        page.draw_rect(foot_rect, color=(1.0, 1.0, 1.0), fill=(1.0, 1.0, 1.0), width=0)

        if progress_callback:
            progress_callback(15 + int((i + 1) / max(1, total_pages) * 80))

    os.makedirs(os.path.dirname(output_pdf) or ".", exist_ok=True)
    doc.save(output_pdf, garbage=4, deflate=True)
    doc.close()

    if status_callback:
        status_callback("Encabezado y marcas del documento eliminados con éxito.")
    if progress_callback:
        progress_callback(100)

    return output_pdf


# ──────────────────────────────────────────────────────────────────────────────
# CLASE PRINCIPAL: MOTOR NLU LOCAL EXPANDIDO
# ──────────────────────────────────────────────────────────────────────────────

class LocalNLUEngine:
    """
    Analizador NLU para clasificar intenciones en español sobre operaciones de PDFs.
    Soporta extracción de parámetros dinámicos:
      - TARGET_PATH: Rutas personalizadas de destino
      - PASSWORD: Claves y contraseñas
      - PAGE_RANGES: Rangos o listas de páginas
    """

    # Patrones Regex para imposición N-up
    PATTERNS_NUP = [
        re.compile(r"\b(?:2|dos)\s*(?:en\s*(?:1|uno)|caras|páginas?|paginas?)\s*(?:por\s*hoja|en\s*(?:una|uno))?\b", re.IGNORECASE),
        re.compile(r"\b(?:4|cuatro)\s*(?:en\s*(?:1|uno)|caras|páginas?|paginas?)\s*(?:por\s*hoja|en\s*(?:una|uno))?\b", re.IGNORECASE),
        re.compile(r"\b(?:imposici[oó]n|nup|n-up|2-up|4-up|2en1|4en1)\b", re.IGNORECASE),
        re.compile(r"\b(?:dos|2)\s*hojas?\s*(?:en|por)\s*(?:una|1|uno)\b", re.IGNORECASE),
        re.compile(r"\b(?:1|una)\s*p[aá]gina\s*horizontal\s*a\s*2\s*vertical\b", re.IGNORECASE),
        re.compile(r"\b(?:unir|poner|juntar|combinar)\s*(?:2|dos|4|cuatro)?\s*p[aá]ginas?\s*(?:en\s*(?:una|uno)|por\s*hoja)\b", re.IGNORECASE),
    ]

    # Patrones Regex para rotación (Multilingüe: es, en, fr, pt, ru, zh)
    PATTERNS_ROTATE = [
        re.compile(r"\b(?:rotar|girar|orientar|voltear)\b", re.IGNORECASE),
        re.compile(r"\b(?:rotate|turn|flip|spin)\b", re.IGNORECASE),
        re.compile(r"\b(?:tourner|faire\s*pivoter|retourner)\b", re.IGNORECASE),
        re.compile(r"\b(?:girar|rodar|inverter)\b", re.IGNORECASE),
        re.compile(r"(?:повернуть|развернуть|вращать)", re.IGNORECASE),
        re.compile(r"(?:旋转|翻转|倒转)", re.IGNORECASE),
    ]

    # Patrones Regex para marcas de agua (Multilingüe: es, en, fr, pt, ru, zh)
    PATTERNS_WATERMARK = [
        re.compile(r"\b(?:marca\s*de\s*agua|watermark|estampar|sello)\b", re.IGNORECASE),
        re.compile(r"\b(?:add\s*watermark|stamp\s*watermark)\b", re.IGNORECASE),
        re.compile(r"\b(?:filigrane|ajouter\s*filigrane|tamponner)\b", re.IGNORECASE),
        re.compile(r"\b(?:marca\s*d'?[aá]gua|adicionar\s*marca\s*d'?[aá]gua)\b", re.IGNORECASE),
        re.compile(r"(?:водяной\s*знак|добавить\s*водяной\s*знак)", re.IGNORECASE),
        re.compile(r"(?:水印|添加水印|加水印|盖章)", re.IGNORECASE),
    ]

    # Patrones Regex para reparación de PDFs dañados (Multilingüe: es, en, fr, pt, ru, zh)
    PATTERNS_REPAIR = [
        re.compile(r"\b(?:reparar|reparaci[oó]n|arreglar|recuperar|sanar|restaurar)\s*(?:el\s*|un\s*)?(?:pdf|documento|archivo)?\b", re.IGNORECASE),
        re.compile(r"\b(?:da[ñn]ado|corrupto|da[ñn]ada|corrompido|roto|ilegi?ble)\b", re.IGNORECASE),
        re.compile(r"\b(?:repair|fix|recover|restore|corrupt(?:ed)?|damaged?)\s*(?:pdf|doc|document|file)?\b", re.IGNORECASE),
        re.compile(r"\b(?:r[eé]parer|r[eé]paration|corriger|r[eé]cup[eé]rer|endommag[eé]|corrompu)\b", re.IGNORECASE),
        re.compile(r"\b(?:consertar|recupera[cç][aã]o|danificado)\b", re.IGNORECASE),
        re.compile(r"(?:восстановить|починить|исправить|поврежден(?:ный)?|битый)\s*(?:pdf|документ|файл)?", re.IGNORECASE),
        re.compile(r"(?:修复|恢复|修复损坏的|损坏的)\s*(?:pdf|文件|文档)?", re.IGNORECASE),
    ]

    # Patrones Regex para numeración / foliado de páginas (Multilingüe: es, en, fr, pt, ru, zh)
    PATTERNS_NUMBER_PAGES = [
        re.compile(r"\b(?:numerar|foliar|numeraci[oó]n|foliado|paginar|paginaci[oó]n)\b", re.IGNORECASE),
        re.compile(r"\b(?:n[uú]meros?\s*de\s*p[aá]gina|poner\s*(?:n[uú]mero|foli[oa]))\b", re.IGNORECASE),
        re.compile(r"\b(?:number|paginate|pagination|foliate|page\s*numbers?|add\s*page\s*numbers?)\b", re.IGNORECASE),
        re.compile(r"\b(?:num[eé]roter|pagination|folioter|num[eé]ros?\s*de\s*pages?)\b", re.IGNORECASE),
        re.compile(r"\b(?:numera[cç][aã]o|folia[cç][aã]o|n[uú]meros?\s*de\s*p[aá]gina)\b", re.IGNORECASE),
        re.compile(r"(?:нумерация|пронумеровать|номера\s*страниц|пагинация)", re.IGNORECASE),
        re.compile(r"(?:页码|添加页码|页面编号|编页码|加页码)", re.IGNORECASE),
    ]

    # Patrones Regex para compresión
    PATTERNS_COMPRESS = [
        re.compile(r"\b(?:comprimir|reducir\s*peso|reducir\s*tama[ñn]o|optimizar|bajar\s*peso|menos\s*pesado|m[aá]s\s*liviano)\b", re.IGNORECASE),
        re.compile(r"\b(?:compress|shrink|reduce\s*size|optimize\s*size|smaller\s*pdf|make\s*smaller|lower\s*size)\b", re.IGNORECASE),
        re.compile(r"\b(?:compresser|r[eé]duire\s*la\s*taille|optimiser)\b", re.IGNORECASE),
        re.compile(r"\b(?:comprimir|reduzir\s*tamanho|otimizar)\b", re.IGNORECASE),
        re.compile(r"(?:сжать|оптимизировать|уменьшить\s*размер)", re.IGNORECASE),
        re.compile(r"(?:压缩|减小体积|优化大小)", re.IGNORECASE),
    ]

    # Patrones Regex para conversiones
    PATTERNS_CONVERT_PPTX = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|guardar|hacer|generar).*?(?:power\s*point|powerpoint|pptx|ppt|presentaci[oó]n|diapositivas?)\b", re.IGNORECASE),
        re.compile(r"\b(?:convert|pass|export|transform|save).*?(?:power\s*point|powerpoint|pptx|ppt|presentation|slides?)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*(?:a|to|en)\s*(?:power\s*point|powerpoint|pptx|ppt)|(?:a|to)\s*(?:power\s*point|powerpoint|pptx|presentaci[oó]n|presentation))\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_EXCEL = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|extraer).*?(?:excel|xlsx|xls|hoja\s*de\s*c[aá]lculo|tablas?\s*a\s*excel)\b", re.IGNORECASE),
        re.compile(r"\b(?:convert|pass|export|transform|extract).*?(?:excel|xlsx|xls|spreadsheet|tables?\s*to\s*excel)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*(?:a|to)\s*(?:excel|xlsx)|(?:a|to)\s*(?:excel|xlsx))\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_WORD = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|guardar).*?(?:word|docx|doc)\b", re.IGNORECASE),
        re.compile(r"\b(?:convert|pass|export|transform|save).*?(?:word|docx|doc)\b", re.IGNORECASE),
        re.compile(r"\b(?:converter|passar|exportar|transformar).*?(?:word|docx|doc)\b", re.IGNORECASE),
        re.compile(r"\b(?:convertir|passer|exporter|transformer).*?(?:word|docx|doc)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*(?:a|to|vers|para)\s*(?:word|docx|doc)|(?:a|to|vers|para)\s*(?:word|docx))\b", re.IGNORECASE),
        re.compile(r"\b(?:convert\s+to\s+word|pass\s+to\s+word|convertir\s+a\s+word|exportar\s+a\s+docx|export\s+to\s+docx)\b", re.IGNORECASE),
        re.compile(r"(?:конвертировать|преобразовать|перевести)\s*(?:в\s*word|в\s*docx)", re.IGNORECASE),
        re.compile(r"(?:转换为word|转为word|导出为word|转成word)", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_MD = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|guardar|extraer).*?(?:a\s+|como\s+|hacia\s+|en\s+)?(?:markdown|\.md\b|md\b)(?!\s*(?:a\s*pdf|en\s*pdf|con\s*pdf))", re.IGNORECASE),
        re.compile(r"\b(?:convert|pass|export|transform|save|extract).*?(?:to\s+|as\s+|into\s+)?(?:markdown|\.md\b|md\b)(?!\s*(?:to\s*pdf|into\s*pdf))", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*(?:a|to)\s*(?:markdown|\.md\b|md\b)|(?:a|to)\s*(?:markdown|\.md\b))(?!\s*(?:a\s*pdf|en\s*pdf|to\s*pdf))\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_IMAGES = [
        re.compile(r"\b(?:convertir|pasar|exportar).*?(?:im[aá]genes?|fotos?|png|jpg|jpeg)\b", re.IGNORECASE),
        re.compile(r"\b(?:convert|pass|export|save).*?(?:images?|pictures?|photos?|png|jpg|jpeg)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*(?:a|to)\s*(?:im[aá]genes?|images?|png|jpg)|(?:a|to)\s*(?:images?|png|jpg))\b", re.IGNORECASE),
    ]

    PATTERNS_CONSOLIDATE_PDF = [
        re.compile(r"\b(?:convertir|pasar|consolidar|unificar|juntar|unir|combinar).*?(?:a\s*pdf|en\s*un\s*(?:solo\s*)?pdf|en\s*pdf|con\s*(?:mis\s*)?pdfs?)\b", re.IGNORECASE),
        re.compile(r"\b(?:convert|combine|join|merge|consolidate).*?(?:to\s*pdf|into\s*(?:a\s*)?pdf|in\s*pdf)\b", re.IGNORECASE),
        re.compile(r"\b(?:crear|generar|armar)\s*(?:un\s*(?:solo\s*)?)?pdf\b", re.IGNORECASE),
        re.compile(r"\b(?:convertir|pasar|unir|juntar|combinar)\s+(?:notas?\s+|archivos?\s+|documentos?\s+)?(?:\.md|md|markdown)\s+(?:a|en|con)\s+(?:mis\s+)?pdfs?\b", re.IGNORECASE),
    ]

    # Nuevos patrones
    PATTERNS_INSPECTOR = [
        re.compile(r"\b(?:copy\s*paste|copiado|pegado|plagio|plagiar)\b", re.IGNORECASE),
        re.compile(r"\b(?:auditar|auditor[ií]a|inspeccionar|inspecci[oó]n|revisar|analizar)\s*(?:el\s*documento|metadatos|fuentes|integridad|copypaste|copy\s*paste)\b", re.IGNORECASE),
        re.compile(r"\b(?:revisar\s*fuentes|auditar\s*fuentes|integridad\s*del\s*documento)\b", re.IGNORECASE),
        re.compile(r"\b(?:audit|inspect|check)\s*(?:document|fonts|integrity|copy\s*paste)\b", re.IGNORECASE),
    ]

    PATTERNS_EXTRACT_IMAGES = [
        re.compile(r"\b(?:extraer|sacar|descargar|guardar)\s*(?:todas\s*las\s*)?(?:im[aá]genes|imagenes|fotos|gr[aá]ficos|figuras)\b", re.IGNORECASE),
        re.compile(r"\b(?:extraer\s*fotos|extracci[oó]n\s*de\s*im[aá]genes|sacar\s*fotos)\b", re.IGNORECASE),
        re.compile(r"\b(?:extract\s*images?|get\s*pictures?|extract\s*pictures?|rip\s*images?|save\s*images?|get\s*images?|dump\s*images?)\b", re.IGNORECASE),
        re.compile(r"\b(?:extraire\s*(?:des|les)?\s*images|enregistrer\s*les\s*images)\b", re.IGNORECASE),
        re.compile(r"\b(?:extrair\s*(?:as)?\s*imagens|obter\s*imagens|salvar\s*imagens)\b", re.IGNORECASE),
        re.compile(r"(?:извлечь\s*изображения|достать\s*картинки)", re.IGNORECASE),
        re.compile(r"(?:提取图片|导出图片)", re.IGNORECASE),
    ]

    PATTERNS_PROTECT = [
        re.compile(r"\b(?:encript\w*|prot[eé]g\w*|prot[eé]j\w*|cifr(?:ar|ado|ar?lo|ar?la|e|en)?|bloque\w*|poner\s*(?:clave|contrase[ñn]a|password))\b", re.IGNORECASE),
        re.compile(r"\b(?:protect\w*|encrypt\w*|lock\w*|set\s*password|password\s*protect\w*)\b", re.IGNORECASE),
        re.compile(r"\b(?:prot[eé]g\w*|chiffr\w*|verrouill\w*|mot\s*de\s*passe)\b", re.IGNORECASE),
        re.compile(r"\b(?:criptograf\w*|bloque\w*|senha)\b", re.IGNORECASE),
        re.compile(r"(?:защитить|зашифровать|пароль|поставить\s*пароль|заблокировать)", re.IGNORECASE),
        re.compile(r"(?:加密|保护|设置密码|锁定|加密码)", re.IGNORECASE),
    ]

    PATTERNS_DELETE_PAGES = [
        re.compile(r"\b(?:eliminar|quitar|borrar|remover|suprimir)\s*(?:las?\s*)?p[aá]ginas?\b", re.IGNORECASE),
        re.compile(r"\b(?:delete|remove)\s*(?:the\s*)?pages?\b", re.IGNORECASE),
        re.compile(r"\b(?:supprimer|enlever)\s*(?:les\s*)?pages?\b", re.IGNORECASE),
        re.compile(r"\b(?:excluir|remover|apagar)\s*(?:as\s*)?p[aá]ginas?\b", re.IGNORECASE),
    ]

    PATTERNS_CLEAN_HEADER = [
        re.compile(r"\b(?:qu[ií]ta(?:le)?|borra(?:r)?|elimina(?:r)?|tapa(?:r)?|oculta(?:r)?|redacta(?:r)?|limpia(?:r)?)\b.*?\b(?:t[ií]tulo|encabezado|marca|header|banner|cabecera|supra\s*pdf|pie(?:\s*de\s*p[aá]gina)?)\b", re.IGNORECASE),
        re.compile(r"\b(?:sin\s*(?:t[ií]tulo|encabezado|cabecera|banner|marca)|quitar\s*(?:el\s*)?encabezado|limpiar\s*(?:el\s*)?encabezado|tapa(?:r)?\s*(?:el\s*)?t[ií]tulo)\b", re.IGNORECASE),
        re.compile(r"\b(?:remove|clean|delete|hide|redact)\s*(?:header|banner|title|watermark)\b", re.IGNORECASE),
    ]

    PATTERNS_SPLIT = [
        re.compile(r"\b(?:s[a|e]para(?:r|me|lo|la|los|las|te)?|s[a|e]p[aá]ra(?:r)?|divid(?:ir|e|a|as|an)|partir|desglosar|ext[a|r]a(?:er|e|igas?|igan?)|extraer|extaer)\b", re.IGNORECASE),
        re.compile(r"\b(?:p[aá]ginas?\s*(?:sueltas?|individuales|separadas?)|por\s*p[aá]ginas?|p[aá]gina\s*por\s*p[aá]gina)\b", re.IGNORECASE),
        re.compile(r"\b(?:en\s*(?:varios|m[uú]ltiples|distintos|diferentes)\s*pdfs?|en\s*pdfs?\s*separados?|damelas\s*en\s*pdfs?)\b", re.IGNORECASE),
        re.compile(r"\b(?:split|separate|divide|extract\s*pages?|break\s*up\s*pdf)\b", re.IGNORECASE),
        re.compile(r"\b(?:diviser|s[eé]parer|extraire\s*des\s*pages)\b", re.IGNORECASE),
        re.compile(r"\b(?:dividir|separar|extrair\s*p[aá]ginas)\b", re.IGNORECASE),
        re.compile(r"(?:разделить|разбить|извлечь\s*страницы)", re.IGNORECASE),
        re.compile(r"(?:拆分|分割|提取页面)", re.IGNORECASE),
    ]

    PATTERNS_BATCH_CONVERT = [
        re.compile(r"\b(?:cada\s*(?:archivo|documento|imagen|foto|diapositiva)\s*(?:a|en)\s*pdf|diapositivas?\s*a\s*pdfs?)\b", re.IGNORECASE),
        re.compile(r"\b(?:batch\s*convert|each\s*file\s*to\s*pdf)\b", re.IGNORECASE),
    ]

    PATTERNS_MERGE = [
        re.compile(r"\b(?:unir|combinar|juntar|consolidar)(?:\s+(?:con|pdfs?|archivos?|documentos?|todo|todos))?\b", re.IGNORECASE),
        re.compile(r"\b(?:merge|combine|join|stitch|consolidate)(?:\s+(?:files?|documents?|pdfs?|all))?\b", re.IGNORECASE),
        re.compile(r"\b(?:fusionner|combiner|unir|assembler)\b", re.IGNORECASE),
        re.compile(r"\b(?:juntar|combinar|mesclar)\b", re.IGNORECASE),
        re.compile(r"(?:объединить|соединить|склеить)", re.IGNORECASE),
        re.compile(r"(?:合并|合并文件|连接)", re.IGNORECASE),
    ]

    # Patrones para Traducción Offline y Orquestación Multitarea en Hoja Carta
    PATTERNS_TRANSLATE = [
        re.compile(r"\b(?:traducir(?:las|los|lo|la)?|traduce|traducci[oó]n|translate|trad[uú]celo(?:s|las)?)\b", re.IGNORECASE),
    ]

    PATTERNS_SINGLE_SHEET = [
        re.compile(r"\b(?:en\s+una\s+sola\s+hoja(?:\s+carta)?|una\s+sola\s+p[aá]gina|hoja\s+carta|tama[ñn]o\s+carta|colocar(?:las|los)?\s+en\s+una\s+(?:sola\s+)?hoja)\b", re.IGNORECASE),
        re.compile(r"\b(?:single\s+sheet|one\s+sheet|single\s+page|letter\s+sheet|letter\s+size)\b", re.IGNORECASE),
    ]

    # Patrones para Resumen Documental Extractivo RAG (Sprint 4 / Sprint 7 / QA Audit)
    PATTERNS_SUMMARIZE = [
        re.compile(r"\b(?:resum(?:ir|e|en|as)?|res[uú]meme|summar(?:y|ize)|conclusi[oó]n(?:es)?|puntos?\s+clave|principales?\s+puntos?|ideas?\s+principales?|key\s+points|main\s+points)\b", re.IGNORECASE),
        re.compile(r"\b(?:extrae|extraer|extract)\s+(?:las\s+|the\s+)?conclusions?\b", re.IGNORECASE),
        re.compile(r"\b(?:r[eé]sumer|r[eé]sum[eé]|points?\s+cl[eé]s?|conclusions?)\b", re.IGNORECASE),
        re.compile(r"\b(?:resumir|resumo|pontos?\s+chave|conclus[oõ]es)\b", re.IGNORECASE),
        re.compile(r"(?:резюме|краткое\s+содержание|сделать\s+резюме|выводы)", re.IGNORECASE),
        re.compile(r"(?:总结|摘要|核心要点|主要结论)", re.IGNORECASE),
    ]

    # Patrones para Auditoría Forense de Metadatos (Sprint 4 / DEC-011)
    PATTERNS_INSPECT_METADATA = [
        re.compile(r"\b(?:audit(?:a|ar|or[ií]a)?|inspecciona(?:r)?|revisa(?:r)?)\s+(?:los\s+)?metadatos\b", re.IGNORECASE),
        re.compile(r"\b(?:metadatos\s+y\s+riesgos|auditor[ií]a\s+forense|ver\s+metadatos)\b", re.IGNORECASE),
        re.compile(r"\b(?:audit|inspect|check|view|examine)\s+(?:the\s+)?metadata\b", re.IGNORECASE),
        re.compile(r"\b(?:metadata\s+and\s+risks|metadata\s+audit|forensic\s+audit)\b", re.IGNORECASE),
        re.compile(r"\b(?:auditer|inspecter|v[eé]rifier)\s+(?:les\s+)?m[eé]tadonn[eé]es\b", re.IGNORECASE),
        re.compile(r"\b(?:auditar|inspecionar|verificar)\s+(?:os\s+)?metadados\b", re.IGNORECASE),
        re.compile(r"(?:аудит\s+метаданных|инспекция\s+метаданных|проверить\s+метаданные)", re.IGNORECASE),
        re.compile(r"(?:元数据审计|检查元数据|元数据风险)", re.IGNORECASE),
    ]

    # Patrones para Consultas RAG Local BM25 con Citas (Sprint 7 / DEC-006)
    PATTERNS_RAG_QUERY = [
        re.compile(r"\b(?:fechas?\s+y\s+cifras?|fechas?\s+importantes?|cifras?\s+importantes?|datos?\s+clave|cu[aá]les\s+son\s+las\s+fechas|estad[ií]sticas?|n[uú]meros?\s+clave)\b", re.IGNORECASE),
        re.compile(r"\b(?:dates?\s+and\s+figures?|key\s+numbers?|key\s+figures?|key\s+dates?|important\s+dates?|important\s+figures?|statistics?)\b", re.IGNORECASE),
        re.compile(r"\b(?:dates?\s+et\s+chiffres?|chiffres?\s+cl[eé]s?|donn[eé]es?\s+cl[eé]s?|statistiques?)\b", re.IGNORECASE),
        re.compile(r"\b(?:datas?\s+e\s+cifras?|n[uú]meros?\s+chave|estat[ií]sticas?)\b", re.IGNORECASE),
        re.compile(r"\b(?:pregunta|consulta|busca(?:r)?\s+(?:en\s+el|sobre\s+el)\s+(?:documento|pdf)|query|search\s+(?:in\s+)?(?:the\s+)?document)\b", re.IGNORECASE),
        re.compile(r"(?:даты\s+и\s+цифры|важные\s+даты|ключевые\s+факты)", re.IGNORECASE),
        re.compile(r"(?:重要日期和数据|关键数字|查询内容)", re.IGNORECASE),
    ]

    # Patrones para OCR y digitalización de texto
    PATTERNS_OCR = [
        re.compile(r"\b(?:ocr|digitalizar|digitaliza|hacer\s+buscable|reconocer\s+texto|extraer\s+texto\s+con\s+ocr)\b", re.IGNORECASE),
        re.compile(r"\b(?:make\s+searchable|recognize\s+text|text\s+recognition)\b", re.IGNORECASE),
    ]

    INTENT_PATTERNS = {
        "CONVERT_WORD": PATTERNS_CONVERT_WORD,
        "COMPRESS_PDF": PATTERNS_COMPRESS,
        "MERGE_ALL": PATTERNS_MERGE,
        "SPLIT_PAGES": PATTERNS_SPLIT,
        "QUERY_CONTENT": PATTERNS_RAG_QUERY,
        "SUMMARIZE_DOCUMENT": PATTERNS_SUMMARIZE,
        "EXTRACT_IMAGES": PATTERNS_EXTRACT_IMAGES,
        "INSPECT_METADATA": PATTERNS_INSPECT_METADATA,
    }

    # ──────────────────────────────────────────────────────────────────────────
    # EXTRACTORES DE PARÁMETROS DINÁMICOS
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_target_language(text: str) -> str:
        """Extrae el idioma de destino en una instrucción de traducción (por defecto 'en')."""
        lower = text.lower()
        lang_patterns = [
            ("en", r"(?:al?\s+|hacia\s+(?:el\s+)?|en\s+|to\s+)(?:idioma\s+)?(?:ingl[eé]s|english)\b"),
            ("es", r"(?:al?\s+|hacia\s+(?:el\s+)?|en\s+|to\s+)(?:idioma\s+)?(?:espa[ñn]ol|castellano|spanish)\b"),
            ("ru", r"(?:al?\s+|hacia\s+(?:el\s+)?|en\s+|to\s+)(?:idioma\s+)?(?:ruso|russian)\b"),
            ("fr", r"(?:al?\s+|hacia\s+(?:el\s+)?|en\s+|to\s+)(?:idioma\s+)?(?:franc[eé]s|french)\b"),
            ("pt", r"(?:al?\s+|hacia\s+(?:el\s+)?|en\s+|to\s+)(?:idioma\s+)?(?:portugu[eé]s|portuguese)\b"),
            ("zh", r"(?:al?\s+|hacia\s+(?:el\s+)?|en\s+|to\s+)(?:idioma\s+)?(?:chino|mandar[ií]n|chinese)\b"),
        ]
        for code, pat in lang_patterns:
            # Buscar la última coincidencia (para distinguir 'en ruso ... traducirlas a inglés')
            matches = list(re.finditer(pat, lower, re.IGNORECASE))
            if matches:
                # Preferir coincidencias precedidas por 'a' / 'al' / 'hacia' / 'to' después del verbo traducir
                for m in reversed(matches):
                    prefix = lower[max(0, m.start() - 25):m.end()]
                    if re.search(r"\b(?:traduc\w*|pasar\w*|al|a\s+ingl|a\s+espa|a\s+ruso|a\s+franc|a\s+portug|a\s+chino|to)\b", prefix):
                        return code
        # Segunda pasada buscando explícitamente 'a <idioma>' o 'al <idioma>'
        explicit_to = [
            ("en", r"\b(?:al?|hacia|to)\s+(?:el\s+)?(?:ingl[eé]s|english)\b"),
            ("es", r"\b(?:al?|hacia|to)\s+(?:el\s+)?(?:espa[ñn]ol|castellano|spanish)\b"),
            ("ru", r"\b(?:al?|hacia|to)\s+(?:el\s+)?(?:ruso|russian)\b"),
            ("fr", r"\b(?:al?|hacia|to)\s+(?:el\s+)?(?:franc[eé]s|french)\b"),
            ("pt", r"\b(?:al?|hacia|to)\s+(?:el\s+)?(?:portugu[eé]s|portuguese)\b"),
            ("zh", r"\b(?:al?|hacia|to)\s+(?:el\s+)?(?:chino|mandar[ií]n|chinese)\b"),
        ]
        for code, pat in explicit_to:
            if re.search(pat, lower, re.IGNORECASE):
                return code
        return "en"

    @classmethod
    def _extract_post_steps(cls, raw_text: str) -> dict[str, Any]:
        """Extrae pasos secundarios encadenados en una instrucción multitarea."""
        lower = raw_text.lower()
        steps: dict[str, Any] = {}
        if any(p.search(lower) for p in cls.PATTERNS_WATERMARK):
            quoted = re.search(r"['\"]([^'\"]+)['\"]", raw_text)
            steps["watermark_text"] = quoted.group(1).strip() if quoted else "CONFIDENCIAL"
        if any(p.search(lower) for p in cls.PATTERNS_ROTATE):
            deg_m = re.search(r"\b(90|180|270)\b", lower)
            steps["rotate_degrees"] = int(deg_m.group(1)) if deg_m else 90
        if any(p.search(lower) for p in cls.PATTERNS_COMPRESS):
            steps["compress_profile"] = "max" if ("máxima" in lower or "max" in lower) else "balanced"
        if any(p.search(lower) for p in cls.PATTERNS_PROTECT):
            pwd = cls._extract_password(raw_text) or "1234"
            steps["password"] = pwd
        return steps

    @staticmethod
    def _extract_target_path(text: str) -> Optional[str]:
        """Extrae rutas de destino especificadas por el usuario."""
        # 1. Prefijado por palabras clave
        m = re.search(
            r"(?:guardar\s*en|gu[aá]rdalo\s*en|en\s*la\s*carpeta|hacia|destino\s*[:]?)\s*[\"']?([a-zA-Z]:[\\/][^\"'\n\r,;]+|/[^\"'\n\r,;]+)[\"']?",
            text, re.IGNORECASE
        )
        if m:
            return m.group(1).strip().rstrip(".,;")

        # 2. Ruta absoluta entre comillas
        m2 = re.search(r"[\"']([a-zA-Z]:[\\/][^\"'\n\r]+)[\"']", text)
        if m2:
            return m2.group(1).strip().rstrip(".,;")

        return None

    @staticmethod
    def _extract_password(text: str) -> Optional[str]:
        """Extrae contraseñas indicadas en el comando."""
        m = re.search(
            r"(?:con\s+)?(?:clave|contrase[ñn]a|password|senha|mot\s*de\s*passe|пароль|密码)\s*[:]?\s*(?:[\"']([^\"']+)[\"']|([A-Za-z0-9_@#$%&*!+=.-]+))",
            text, re.IGNORECASE
        )
        if m:
            val = m.group(1) or m.group(2)
            if val and val.lower() not in (
                "que", "sea", "para", "el", "pdf", "un", "una", "de", "con",
                "with", "is", "for", "avec", "pour", "com", "para", "для"
            ):
                return val.strip()
        return None

    @staticmethod
    def _extract_page_ranges_str(text: str) -> Optional[str]:
        """Extrae el texto de páginas o rangos (ej: '2, 4, 5' o '1 a 10')."""
        # "de la 1 a la 10"
        m_span = re.search(r"de\s+la\s+(?:p[aá]gina\s+)?(\d+)\s+a\s+la\s+(?:p[aá]gina\s+)?(\d+)", text, re.IGNORECASE)
        if m_span:
            return f"{m_span.group(1)}-{m_span.group(2)}"

        # "páginas 2, 4, 5" o "página 3" o "páginas 1-5"
        m_list = re.search(r"(?:p[aá]ginas?|pgs?)\s*[:]?\s*([0-9\s,\-]+)", text, re.IGNORECASE)
        if m_list:
            raw = m_list.group(1).strip().rstrip(".,;")
            if any(ch.isdigit() for ch in raw):
                return raw

        return None

    @staticmethod
    def _extract_other_file(text: str) -> Optional[str]:
        r"""Extrae una ruta de archivo adicional para unir (ej: 'unir con C:\otro.pdf')."""
        m = re.search(r"(?:con\s+(?:el\s+archivo\s+)?)([\"']?[a-zA-Z]:[\\/][^\"'\n\r,;]+\.pdf[\"']?)", text, re.IGNORECASE)
        if m:
            return m.group(1).strip("\"' ")
        return None

    # ──────────────────────────────────────────────────────────────────────────
    # PARSEO Y CLASIFICACIÓN
    # ──────────────────────────────────────────────────────────────────────────

    def parse(self, text: str) -> NLUResult:
        """
        Analiza el texto de entrada y retorna la intención clasificada con sus parámetros.
        Soporta español, inglés, francés y portugués con tolerancia léxica y normalización de diacríticos.
        """
        raw = text.strip()
        if not raw:
            return NLUResult(
                intent="UNKNOWN",
                confidence=0.0,
                parameters={},
                explanation="Por favor escribe un comando o instrucción para procesar tu documento.",
                action_label="Ayuda"
            )

        # Normalización: minúsculas, remoción de puntuación periférica y versión sin acentos
        clean_text = raw.strip("¿?¡!.,;:\"'()[]{}«» \t\n\r").lower()
        nfd = unicodedata.normalize('NFD', clean_text)
        no_accents = "".join(c for c in nfd if unicodedata.category(c) != 'Mn')

        lower = clean_text
        matches = lambda patterns: any(p.search(clean_text) or p.search(no_accents) for p in patterns)

        # Extraer parámetros dinámicos comunes
        target_path = self._extract_target_path(raw)
        password = self._extract_password(raw)
        page_ranges_str = self._extract_page_ranges_str(raw)
        other_file = self._extract_other_file(raw)

        common_params = {}
        if target_path:
            common_params["target_path"] = target_path

        # 0. OCR / Digitalización y Reconocimiento de Texto
        if matches(self.PATTERNS_OCR):
            params = dict(common_params)
            return NLUResult(
                intent="APPLY_OCR",
                confidence=0.96,
                parameters=params,
                explanation="Aplicar OCR: Reconocer texto escaneado e incrustar capa de texto buscable en el PDF.",
                action_label="Digitalizar y Aplicar OCR"
            )

        # 0A. Orquestación Multitarea Compuesta y Traducción 100% Offline (Hoja Carta PDF 612x792 pt)
        has_translate = matches(self.PATTERNS_TRANSLATE)
        has_single_sheet = matches(self.PATTERNS_SINGLE_SHEET)
        if has_translate or (has_single_sheet and matches(self.PATTERNS_MERGE)):
            target_lang = self._extract_target_language(raw) if has_translate else None
            post_steps = self._extract_post_steps(raw)
            params = dict(common_params)
            params["target_lang"] = target_lang
            params["single_letter_sheet"] = bool(has_single_sheet or True)
            params["post_steps"] = post_steps
            if other_file:
                params["other_file"] = other_file

            lang_display = LANGUAGE_DISPLAY_NAMES.get(target_lang or "en", "Inglés")
            sheet_desc = "en una sola Hoja Carta PDF (612x792 pt)" if params["single_letter_sheet"] else "en formato PDF Carta"
            post_desc = f" + {', '.join(post_steps.keys())}" if post_steps else ""
            if has_translate:
                expl = (
                    f"Orquestación Multitarea Offline: Extraer contenido de los archivos de entrada, "
                    f"traducir a {lang_display} ({(target_lang or 'en').upper()}) y maquetar {sheet_desc}{post_desc}."
                )
                act_lbl = f"Traducir a {lang_display} y Crear PDF Carta"
            else:
                expl = f"Composición Multitarea: Integrar y maquetar fuentes {sheet_desc}{post_desc}."
                act_lbl = "Componer en Hoja Carta PDF"

            return NLUResult(
                intent="MULTITASK_PIPELINE",
                confidence=0.98,
                parameters=params,
                explanation=expl,
                action_label=act_lbl,
            )

        # 0. Limpiar / Ocultar Encabezados o Marcas del Documento
        if matches(self.PATTERNS_CLEAN_HEADER):
            params = dict(common_params)
            return NLUResult(
                intent="CLEAN_HEADER",
                confidence=0.96,
                parameters=params,
                explanation="Limpieza de Encabezado: Remover y enmascarar títulos y marcas del encabezado superior del documento.",
                action_label="Limpiar Encabezado"
            )

        # 0. Anotaciones Dinámicas Semánticas (Resaltar, Enmarcar, Encerrar, Subrayar, Censurar, Tachar)
        if DynamicNLUParser.is_annotation_query(raw):
            tasks = DynamicNLUParser.parse(raw)
            if tasks:
                task_descs = [f"{t.action_spanish} {t.criterion_spanish} en {t.color_name}" for t in tasks]
                params = dict(common_params)
                params["tasks"] = tasks
                return NLUResult(
                    intent="DYNAMIC_ANNOTATION",
                    confidence=0.96,
                    parameters=params,
                    explanation=f"Anotación dinámica: {', '.join(task_descs)}.",
                    action_label="Aplicar Marcado"
                )

        # 13. Resumen Estructurado Extractivo (RAG)
        if matches(self.PATTERNS_SUMMARIZE):
            params = dict(common_params)
            params["max_points_per_page"] = 2
            return NLUResult(
                intent="SUMMARIZE_DOCUMENT",
                confidence=0.95,
                parameters=params,
                explanation="Resumen estructurado: Extracción de puntos clave y conclusiones por densidad informativa.",
                action_label="Resumir Documento"
            )

        # 14. Auditoría Forense de Metadatos
        if matches(self.PATTERNS_INSPECT_METADATA):
            params = dict(common_params)
            return NLUResult(
                intent="INSPECT_METADATA",
                confidence=0.95,
                parameters=params,
                explanation="Auditoría forense: Inspección de metadatos /Info, XMP, versiones y análisis de riesgos.",
                action_label="Auditar Metadatos"
            )

        # 15. Consulta RAG Local con Citas Estrictas
        if matches(self.PATTERNS_RAG_QUERY):
            params = dict(common_params)
            params["query"] = raw
            params["max_results"] = 3
            return NLUResult(
                intent="QUERY_CONTENT",
                confidence=0.93,
                parameters=params,
                explanation="Consulta documental RAG BM25: Búsqueda determinista de fechas, cifras y hechos con citas.",
                action_label="Consultar Contenido"
            )

        # 1. Auditoría e Inspección de Copy-Paste y Fuentes
        if matches(self.PATTERNS_INSPECTOR):
            return NLUResult(
                intent="COPYPASTE_INSPECTOR",
                confidence=0.96,
                parameters=dict(common_params),
                explanation="Auditar integridad: Analizar fuentes incrustadas, texto oculto, metadatos y riesgo de plagio/copy-paste.",
                action_label="Auditar Documento"
            )

        # 2. Extracción de imágenes incrustadas
        if matches(self.PATTERNS_EXTRACT_IMAGES):
            params = dict(common_params)
            return NLUResult(
                intent="EXTRACT_IMAGES",
                confidence=0.94,
                parameters=params,
                explanation="Extracción de imágenes: Guardar todas las imágenes incrustadas dentro del PDF en una carpeta.",
                action_label="Extraer Imágenes"
            )

        # 3. Eliminar páginas
        if matches(self.PATTERNS_DELETE_PAGES):
            params = dict(common_params)
            if page_ranges_str:
                params["page_ranges_str"] = page_ranges_str
            return NLUResult(
                intent="DELETE_PAGES",
                confidence=0.93,
                parameters=params,
                explanation=f"Eliminar páginas: Quitar las páginas seleccionadas ({page_ranges_str or 'especificadas'}).",
                action_label="Eliminar Páginas"
            )

        # 3.1 Reparación de PDF dañado o corrupto
        if matches(self.PATTERNS_REPAIR):
            params = dict(common_params)
            return NLUResult(
                intent="REPAIR_PDF",
                confidence=0.96,
                parameters=params,
                explanation="Reparación de PDF: Reconstruir y recuperar estructuras internas de documentos dañados o corruptos.",
                action_label="Reparar PDF"
            )

        # 3.2 Numeración / Foliado de páginas
        if matches(self.PATTERNS_NUMBER_PAGES):
            params = dict(common_params)
            pos = "bottom-right"
            if any(w in lower for w in ("centro", "center", "centre", "milieu", "центр", "居中", "中间")):
                pos = "top-center" if any(w in lower for w in ("arriba", "top", "haut", "верх", "顶部")) else "bottom-center"
            elif any(w in lower for w in ("izquierda", "left", "gauche", "esquerda", "слева", "左")):
                pos = "top-left" if any(w in lower for w in ("arriba", "top", "haut", "верх", "顶部")) else "bottom-left"
            elif any(w in lower for w in ("arriba", "superior", "top", "haut", "topo", "верх", "顶部")):
                pos = "top-right"

            fmt = "Página {n} de {total}"
            fmt_match = re.search(r"['\"]([^'\"]*\{n\}[^'\"]*)['\"]", raw)
            if fmt_match:
                fmt = fmt_match.group(1)

            params["position"] = pos
            params["format_str"] = fmt
            return NLUResult(
                intent="NUMBER_PAGES",
                confidence=0.95,
                parameters=params,
                explanation=f"Numeración de páginas: Foliar el documento ({pos}, formato '{fmt}').",
                action_label="Numerar Páginas"
            )

        # 4. Encriptar / Proteger con contraseña
        if matches(self.PATTERNS_PROTECT):
            params = dict(common_params)
            if password:
                params["password"] = password
                return NLUResult(
                    intent="PROTECT_ENCRYPT",
                    confidence=0.95,
                    parameters=params,
                    explanation=f"Cifrado de seguridad: Proteger el documento con contraseña AES-256 ('{password}').",
                    action_label="Encriptar PDF"
                )
            else:
                params["waiting_parameter"] = "PASSWORD"
                return NLUResult(
                    intent="PROTECT_ENCRYPT",
                    confidence=0.95,
                    parameters=params,
                    explanation="He identificado que deseas proteger tu documento con cifrado AES-256. ¿Qué contraseña deseas asignarle?",
                    action_label="Definir Contraseña"
                )

        # 4.4 Dividir / Extraer páginas individuales (SPLIT_PAGES / SPLIT_BURST)
        # Evaluado estrictamente ANTES de BATCH_CONVERT_PDF para evitar desvíos ante typos
        if matches(self.PATTERNS_SPLIT) and not matches(self.PATTERNS_NUP):
            params = dict(common_params)
            if page_ranges_str:
                params["page_ranges_str"] = page_ranges_str
            return NLUResult(
                intent="SPLIT_PAGES",
                confidence=0.96,
                parameters=params,
                explanation=f"Dividir PDF: Extraer o separar páginas en documentos PDF independientes ({page_ranges_str or 'página por página'}).",
                action_label="Dividir en Páginas"
            )

        # 4.5 Conversión por lotes a PDFs independientes (hasta 10 archivos)
        if matches(self.PATTERNS_BATCH_CONVERT):
            params = dict(common_params)
            return NLUResult(
                intent="BATCH_CONVERT_PDF",
                confidence=0.96,
                parameters=params,
                explanation="Conversión por lotes: Generar un documento PDF individual independiente por cada elemento o diapositiva (hasta 10 archivos).",
                action_label="Generar PDFs Individuales"
            )

        # 5.5 Conversiones a formatos Office / Imágenes (evaluadas ANTES de MERGE para evitar falsos positivos)
        if matches(self.PATTERNS_CONVERT_PPTX):
            params = dict(common_params)
            params["target"] = "pptx"
            return NLUResult(
                intent="CONVERT_PPTX",
                confidence=0.95,
                parameters=params,
                explanation="Exportación de presentación: Convertir documento a PowerPoint (.pptx).",
                action_label="Exportar a PowerPoint"
            )

        if matches(self.PATTERNS_CONVERT_EXCEL):
            params = dict(common_params)
            params["target"] = "xlsx"
            return NLUResult(
                intent="CONVERT_EXCEL",
                confidence=0.95,
                parameters=params,
                explanation="Exportación de datos: Extraer tablas del documento a Excel (.xlsx).",
                action_label="Exportar a Excel"
            )

        if matches(self.PATTERNS_CONVERT_WORD):
            params = dict(common_params)
            params["target"] = "docx"
            return NLUResult(
                intent="CONVERT_WORD",
                confidence=0.94,
                parameters=params,
                explanation="Conversión de documento: Transformar PDF a formato editable Word (.docx).",
                action_label="Convertir a Word"
            )

        if matches(self.PATTERNS_CONVERT_MD) and not matches(self.PATTERNS_CONSOLIDATE_PDF):
            params = dict(common_params)
            params["target"] = "md"
            return NLUResult(
                intent="CONVERT_MD",
                confidence=0.95,
                parameters=params,
                explanation="Exportación a Markdown: Extraer contenido estructurado del PDF en formato Markdown (.md).",
                action_label="Exportar a Markdown (.md)"
            )

        if matches(self.PATTERNS_CONVERT_IMAGES):
            params = dict(common_params)
            params["format"] = "jpg" if ("jpg" in lower or "jpeg" in lower) else "png"
            params["dpi"] = 150
            return NLUResult(
                intent="CONVERT_IMAGES",
                confidence=0.92,
                parameters=params,
                explanation="Exportación gráfica: Convertir páginas a imágenes HD (PNG/JPG).",
                action_label="Convertir a Imágenes"
            )

        # 6. Consolidar múltiples formatos o Unir PDFs
        if (matches(self.PATTERNS_CONSOLIDATE_PDF) or matches(self.PATTERNS_MERGE)) and not matches(self.PATTERNS_NUP):
            params = dict(common_params)
            if other_file:
                params["other_file"] = other_file
            return NLUResult(
                intent="MERGE_ALL",
                confidence=0.92,
                parameters=params,
                explanation="Consolidar en PDF: Unificar todos los archivos cargados (.pdf, .md, .png, .jpg, .pptx, .docx, .xlsx) en un único PDF.",
                action_label="Consolidar en PDF"
            )

        # 7. Imposición N-up (2 en 1 / 4 en 1)
        if matches(self.PATTERNS_NUP):
            pages_per_sheet = 4 if ("4" in lower or "cuatro" in lower) else 2
            params = dict(common_params)
            params["pages_per_sheet"] = pages_per_sheet
            return NLUResult(
                intent="IMPOSITION_NUP",
                confidence=0.95,
                parameters=params,
                explanation=f"Imposición N-up: Distribuir {pages_per_sheet} páginas por hoja de forma optimizada.",
                action_label=f"Crear {pages_per_sheet} en 1"
            )

        # 8. Rotación de páginas
        if matches(self.PATTERNS_ROTATE):
            degrees = 90
            deg_match = re.search(r"\b(90|180|270)\b", lower)
            if deg_match:
                degrees = int(deg_match.group(1))
            elif "180" in lower or "invertir" in lower or "cabeza" in lower:
                degrees = 180
            elif "izquierda" in lower or "antihorario" in lower:
                degrees = 270
            elif "derecha" in lower or "horario" in lower or "horizontal" in lower:
                degrees = 90

            params = dict(common_params)
            params["degrees"] = degrees
            return NLUResult(
                intent="ROTATE",
                confidence=0.92,
                parameters=params,
                explanation=f"Rotación de páginas: Girar el documento {degrees}°.",
                action_label=f"Rotar {degrees}°"
            )

        # 9. Marca de agua
        if matches(self.PATTERNS_WATERMARK):
            extracted_text = None
            quoted = re.search(r"['\"]([^'\"]+)['\"]", raw)
            if quoted:
                extracted_text = quoted.group(1).strip()
            else:
                after_match = re.search(
                    r"(?:marca\s*de\s*agua|watermark|estampar|sello|filigrane)\s*(?:que\s*diga\s*|de\s*texto\s*|con\s*el\s*texto\s*|con\s*texto\s*|[:])\s*([a-zA-Z0-9_\sáéíóúÁÉÍÓÚñÑ]+)",
                    raw, re.IGNORECASE
                )
                if after_match:
                    cand = after_match.group(1).strip()
                    cand = re.sub(r"\b(?:por\s*favor|en\s*el\s*pdf|al\s*pdf|en\s*todas|please|au\s*pdf)\b.*$", "", cand, flags=re.IGNORECASE).strip()
                    if cand and cand.lower() not in (
                        "marca de agua", "watermark", "filigrane", "sello",
                        "al", "un", "una", "el", "la", "los", "las", "pdf", "con", "en", "texto"
                    ):
                        extracted_text = cand.upper()

            params = dict(common_params)
            if extracted_text:
                params["text"] = extracted_text
                return NLUResult(
                    intent="WATERMARK",
                    confidence=0.92,
                    parameters=params,
                    explanation=f"Marca de agua: Estampar texto semitransparente '{extracted_text}'.",
                    action_label=f"Aplicar Marca '{extracted_text}'"
                )
            else:
                params["waiting_parameter"] = "WATERMARK_TEXT"
                return NLUResult(
                    intent="WATERMARK",
                    confidence=0.92,
                    parameters=params,
                    explanation="He identificado que deseas estampar una marca de agua en tu documento. ¿Qué texto deseas que aparezca como marca de agua?",
                    action_label="Definir Texto"
                )

        # 10. Compresión
        if matches(self.PATTERNS_COMPRESS):
            if "máxima" in lower or "max" in lower or "mucho" in lower:
                profile = "max"
            elif "calidad" in lower or "lossless" in lower:
                profile = "quality"
            else:
                profile = settings_manager.get_compressor_profile_key()
            params = dict(common_params)
            params["profile"] = profile
            return NLUResult(
                intent="COMPRESS",
                confidence=0.88,
                parameters=params,
                explanation=f"Optimización de tamaño: Comprimir PDF con perfil '{profile}'.",
                action_label="Comprimir PDF"
            )

        # 11. Conversión a Word
        if matches(self.PATTERNS_CONVERT_WORD):
            params = dict(common_params)
            params["target"] = "docx"
            return NLUResult(
                intent="CONVERT_WORD",
                confidence=0.93,
                parameters=params,
                explanation="Conversión de documento: Transformar PDF a formato editable Word (.docx).",
                action_label="Convertir a Word"
            )

        # 12. Conversión a Imágenes
        if matches(self.PATTERNS_CONVERT_IMAGES):
            params = dict(common_params)
            params["format"] = "png"
            params["dpi"] = 150
            return NLUResult(
                intent="CONVERT_IMAGES",
                confidence=0.91,
                parameters=params,
                explanation="Exportación gráfica: Convertir páginas a imágenes HD (PNG).",
                action_label="Convertir a Imágenes"
            )

        # Intención no reconocida
        return NLUResult(
            intent="UNKNOWN",
            confidence=0.20,
            parameters={},
            explanation=(
                "No pude identificar con certeza la acción solicitada sobre el documento.\n\n"
                "Puedes pedirme que resuma el archivo, extraiga fechas y cifras clave, audite los metadatos y riesgos, "
                "o realice operaciones directas como unir, dividir, comprimir, proteger o convertir tus PDFs."
            ),
            action_label="Consultar"
        )

    # Alias para compatibilidad con llamadas y suites de tests
    parse_instruction = parse


NLUEngine = LocalNLUEngine
INTENT_PATTERNS = LocalNLUEngine.INTENT_PATTERNS


# ──────────────────────────────────────────────────────────────────────────────
# DESPACHADOR DE EJECUCIÓN NLU PARA PDFWORKER
# ──────────────────────────────────────────────────────────────────────────────

def _resolve_output_path(
    input_path: str,
    target_path: Optional[str],
    default_filename: str,
    is_dir: bool = False,
    category: str = "pdf"
) -> str:
    """Resuelve la ruta final considerando TARGET_PATH o SettingsManager.get_output_dir_for_category."""
    in_p = Path(input_path)
    parent_dir = settings_manager.get_output_dir_for_category(category) or str(in_p.parent)

    if not target_path:
        if is_dir:
            out_d = os.path.join(parent_dir, default_filename)
            os.makedirs(out_d, exist_ok=True)
            return out_d
        return os.path.join(parent_dir, default_filename)

    tp = os.path.normpath(target_path.strip())

    if is_dir:
        os.makedirs(tp, exist_ok=True)
        return tp

    # Si target_path termina en separador o parece carpeta sin extensión
    has_ext = bool(os.path.splitext(tp)[1])
    if os.path.isdir(tp) or not has_ext or tp.endswith(("\\", "/")):
        os.makedirs(tp, exist_ok=True)
        return os.path.join(tp, default_filename)

    # Es una ruta con nombre de archivo
    os.makedirs(os.path.dirname(tp) or ".", exist_ok=True)
    return tp


def _clean_base_stem(stem: str) -> str:
    """Elimina sufijos redundantes acumulados en cadenas de operaciones."""
    if not stem:
        return ""
    clean = stem
    for suffix in (
        "_Procesado", "_SPDF", "_Traducido_Carta", "_Traducido", "_Comprimido",
        "_Protegido", "_Anotado", "_Dividido", "_Lote", "_Consolidado",
        "_Unido", "_SinPaginas", "_Limpio", "_pag", "_pags"
    ):
        if clean.endswith(suffix):
            clean = clean[:-len(suffix)]
    return clean


def get_intent_output_suggestion(intent: str, stem: str = "Documento") -> tuple[str, str]:
    """
    Retorna (nombre_sugerido_sin_ext, extension_exacta) según la intención detectada.
    Nomenclatura limpia sin repeticiones ni sufijos redundantes.
    """
    clean_stem = _clean_base_stem(stem)
    base = clean_stem if clean_stem and clean_stem != "Documento" else ""
    mapping = {
        "CONVERT_PPTX":       (f"{base}_Presentacion" if base else "Presentacion_Exportada", ".pptx"),
        "CONVERT_WORD":       (f"{base}_Editable" if base else "Documento_Editable", ".docx"),
        "CONVERT_EXCEL":      (f"{base}_Tablas" if base else "Tablas_Exportadas", ".xlsx"),
        "CONVERT_MD":         (f"{base}_Markdown" if base else "Documento_Markdown", ".md"),
        "MERGE_ALL":          ("Documento_Unido", ".pdf"),
        "CONSOLIDATE_TO_PDF": ("Documento_Unido", ".pdf"),
        "MULTITASK_PIPELINE": (f"{base}_Traducido" if base else "Documento_Traducido", ".pdf"),
        "TRANSLATE_PDF":      (f"{base}_Traducido" if base else "Documento_Traducido", ".pdf"),
        "COMPRESS":           (f"{base}_Comprimido" if base else "PDF_Comprimido", ".pdf"),
        "PROTECT_ENCRYPT":    (f"{base}_Protegido" if base else "Documento_Protegido", ".pdf"),
        "ROTATE":             (f"{base}_Rotado" if base else "Documento_Rotado", ".pdf"),
        "WATERMARK":          (f"{base}_MarcaAgua" if base else "Documento_MarcaAgua", ".pdf"),
        "WATERMARK_PDF":      (f"{base}_MarcaAgua" if base else "Documento_MarcaAgua", ".pdf"),
        "REPAIR_PDF":         (f"{base}_Reparado" if base else "Documento_Reparado", ".pdf"),
        "NUMBER_PAGES":       (f"{base}_Numerado" if base else "Documento_Numerado", ".pdf"),
        "IMPOSITION_NUP":     (f"{base}_2en1" if base else "Documento_2en1", ".pdf"),
        "APPLY_OCR":           (f"{base}_OCR" if base else "Documento_OCR", ".pdf"),
        "DYNAMIC_ANNOTATION": (f"{base}_Anotado" if base else "Documento_Anotado", ".pdf"),
        "SPLIT_RANGES":       (f"{base}_pag" if base else "Documento_pag", ".pdf"),
        "SPLIT_PAGES":        (f"{base}_pag" if base else "Documento_pag", ".pdf"),
        "BATCH_CONVERT_PDF":  (f"{base}_Lote" if base else "Lote_Convertido", ".pdf"),
        "DELETE_PAGES":       (f"{base}_SinPaginas" if base else "Documento_SinPaginas", ".pdf"),
        "CLEAN_HEADER":       (f"{base}_Limpio" if base else "Documento_Limpio", ".pdf"),
    }
    return mapping.get(intent, (f"{base}_SPDF" if base else "Documento_SPDF", ".pdf"))


def _ensure_extension(path_str: str, required_ext: str) -> str:
    """Garantiza que la ruta tenga la extensión requerida por la operación."""
    req = required_ext if required_ext.startswith(".") else f".{required_ext}"
    root, ext = os.path.splitext(path_str)
    if ext.lower() != req.lower():
        return f"{root}{req}"
    return path_str


def execute_nlu_action(
    result: NLUResult,
    input_path: str | list[str],
    output_path: Optional[str] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """
    Ejecuta la función del backend correspondiente al resultado NLU.
    Soporta entrada multiformato: una lista de archivos mixtos (.png, .jpg, .pptx, .pdf, .docx, .xlsx)
    se consolida automáticamente en un PDF unificado antes o durante la operación.
    """
    if isinstance(input_path, list):
        file_list = [f for f in input_path if f and os.path.exists(f)]
    elif isinstance(input_path, str) and os.path.exists(input_path):
        file_list = [input_path]
    else:
        raise FileNotFoundError(f"El archivo origen '{input_path}' no existe.")

    if not file_list:
        raise FileNotFoundError("No se encontraron archivos de entrada válidos.")

    # Validar Invariante de Dominio PDF (toda operación con archivos no-PDF debe producir un PDF)
    is_valid_inv, result, _inv_msg = validate_pdf_invariant(file_list, result, strict_reject=False)

    primary_file = file_list[0]
    in_p = Path(primary_file)
    stem = in_p.stem
    intent = result.intent
    params = result.parameters
    user_target = output_path or params.get("target_path")

    # 0A. Tubería Multitarea Compuesta + Traducción Offline en Hoja Carta (612 x 792 pt)
    if intent in ("MULTITASK_PIPELINE", "TRANSLATE_PDF"):
        tgt_lang = params.get("target_lang", "en")
        single_sheet = bool(params.get("single_letter_sheet", True))
        post_steps = params.get("post_steps") or {}
        other = params.get("other_file")
        files_to_compose = list(file_list)
        if other and os.path.exists(other) and other not in files_to_compose:
            files_to_compose.append(other)


        lang_suffix = (tgt_lang or "PDF").upper()
        default_name = f"{stem}_Traducido_{lang_suffix}_Carta.pdf" if len(files_to_compose) == 1 else f"Sintesis_Multitarea_{lang_suffix}_Carta.pdf"
        out_p = _resolve_output_path(primary_file, user_target, default_name)
        out_p = _ensure_extension(out_p, ".pdf")
        return compose_multitask_letter_pdf(
            input_files=files_to_compose,
            output_path=out_p,
            target_lang=tgt_lang,
            single_letter_sheet=single_sheet,
            post_steps=post_steps,
            progress_callback=progress_callback,
            status_callback=status_callback,
        )

    # 6. Consolidar múltiples archivos / formatos mixtos en un único PDF (MERGE_ALL / CONSOLIDATE_TO_PDF)
    if intent in ("MERGE_ALL", "CONSOLIDATE_TO_PDF"):
        out_p = _resolve_output_path(primary_file, user_target, "Documento_Unido.pdf")
        out_p = _ensure_extension(out_p, ".pdf")
        other = params.get("other_file")
        files_to_consolidate = list(file_list)
        if other and os.path.exists(other) and other not in files_to_consolidate:
            files_to_consolidate.append(other)

        return consolidate_multiformat_to_pdf(
            input_files=files_to_consolidate,
            output_path=out_p,
            progress_callback=progress_callback,
            status_callback=status_callback,
        )

    # Si hay múltiples archivos o el archivo único no es PDF (.png, .jpg, .pptx, .docx, .xlsx),
    # consolidarlos automáticamente en un PDF temporal antes de aplicar la operación solicitada
    needs_pre_consolidation = (len(file_list) > 1) or (in_p.suffix.lower() != ".pdf")
    tmp_consolidated_dir = None
    working_pdf = primary_file

    try:
        if needs_pre_consolidation:
            tmp_consolidated_dir = tempfile.mkdtemp(prefix="ppdf_nlu_multi_")
            working_pdf = os.path.join(tmp_consolidated_dir, f"{stem}_consolidado.pdf")
            if status_callback:
                status_callback("Consolidando archivos multiformato en PDF base…")
            consolidate_multiformat_to_pdf(
                input_files=file_list,
                output_path=working_pdf,
                progress_callback=None,
                status_callback=status_callback,
            )

        # 0. Anotación dinámica, multicolor y multi-criterio
        if intent == "DYNAMIC_ANNOTATION":
            tasks = params.get("tasks", [])
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_Anotado.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            saved_file, natural_msg, stats = apply_nlu_annotations(
                input_path=working_pdf,
                tasks=tasks,
                output_path=out_p,
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return json.dumps({
                "output_path": saved_file,
                "message": natural_msg,
                "stats": stats
            })

        # 1. Auditoría de Integridad y Copy-Paste
        if intent == "COPYPASTE_INSPECTOR":
            report_dict = inspect_document_integrity(
                pdf_path=working_pdf,
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return json.dumps(report_dict)

        # 2. Extracción de imágenes incrustadas
        elif intent == "EXTRACT_IMAGES":
            out_dir = _resolve_output_path(primary_file, user_target, f"{stem}_imagenes", is_dir=True, category="image")
            extract_pdf_images(
                pdf_path=working_pdf,
                output_dir=out_dir,
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return out_dir

        # 3. Eliminar páginas
        elif intent == "DELETE_PAGES":
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_SinPaginas.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            doc = fitz.open(working_pdf)
            total_p = doc.page_count
            doc.close()

            page_str = params.get("page_ranges_str", "1")
            indices = parse_page_ranges(page_str, total_p)
            if not indices:
                indices = [0]

            return delete_pages(
                input_path=working_pdf,
                output_path=out_p,
                page_indices=indices,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 4. Proteger / Encriptar con contraseña
        elif intent == "PROTECT_ENCRYPT":
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_Protegido.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            pwd = params.get("password", "1234")
            return encrypt_pdf(
                input_path=working_pdf,
                output_path=out_p,
                user_password=pwd,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 4.5 Limpiar / Ocultar Encabezados o Marcas del Documento
        elif intent == "CLEAN_HEADER":
            clean_stem = _clean_base_stem(stem)
            out_p = _resolve_output_path(primary_file, user_target, f"{clean_stem}_Limpio.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            clean_document_header(
                input_pdf=working_pdf,
                output_pdf=out_p,
                header_height_pt=75.0,
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return out_p

        # 5. Dividir / Extraer rangos en archivos PDF independientes (hasta 10)
        elif intent in ("SPLIT_PAGES", "SPLIT_RANGES"):
            # Resolver carpeta de destino limpia (sin crear subcarpetas anidadas redundantes)
            if user_target and not os.path.isdir(user_target):
                dest_dir = os.path.dirname(user_target)
                raw_prefix = Path(user_target).stem
            elif user_target and os.path.isdir(user_target):
                dest_dir = user_target
                raw_prefix = stem
            else:
                dest_dir = settings_manager.get_output_dir_for_category("pdf") or os.path.dirname(primary_file)
                raw_prefix = stem

            dest_dir = dest_dir or os.path.dirname(primary_file) or "."
            os.makedirs(dest_dir, exist_ok=True)

            base_prefix = _clean_base_stem(raw_prefix)
            if base_prefix.endswith((".pdf", ".PDF")):
                base_prefix = Path(base_prefix).stem

            doc = fitz.open(working_pdf)
            total_p = doc.page_count

            page_str = params.get("page_ranges_str")
            if page_str:
                indices = parse_page_ranges(page_str, total_p)
                ranges = []
                if indices:
                    start = indices[0]
                    prev = indices[0]
                    for x in indices[1:]:
                        if x == prev + 1:
                            prev = x
                        else:
                            ranges.append((start, prev))
                            start = x
                            prev = x
                    ranges.append((start, prev))
                else:
                    ranges = [(0, min(1, total_p - 1))]
            else:
                ranges = [(i, i) for i in range(total_p)]

            # Limitar a un máximo de 10 archivos generados por orden
            target_ranges = ranges[:10]
            is_slides = primary_file.lower().endswith((".pptx", ".ppt"))
            generated_files: list[str] = []

            for i, (r_start, r_end) in enumerate(target_ranges):
                part_doc = fitz.open()
                part_doc.insert_pdf(doc, from_page=r_start, to_page=r_end)
                if is_slides:
                    out_name = f"{base_prefix}_diapositiva_{r_start + 1:02d}.pdf"
                elif r_start == r_end:
                    out_name = f"{base_prefix}_pag_{r_start + 1:02d}.pdf"
                else:
                    out_name = f"{base_prefix}_pags_{r_start + 1:02d}_{r_end + 1:02d}.pdf"

                out_path = os.path.join(dest_dir, out_name)
                part_doc.save(out_path, garbage=4, deflate=True)
                part_doc.close()
                generated_files.append(out_path)
                if progress_callback:
                    progress_callback(int((i + 1) / len(target_ranges) * 95))

            doc.close()
            if progress_callback:
                progress_callback(100)
            if status_callback:
                status_callback(f"{len(generated_files)} página(s) extraída(s) en {dest_dir}")

            if len(generated_files) > 1:
                return generated_files
            elif len(generated_files) == 1:
                return generated_files[0]
            return dest_dir

        # 5.1 Conversión por lotes a PDFs individuales (hasta 10)
        elif intent == "BATCH_CONVERT_PDF":
            out_dir = _resolve_output_path(primary_file, user_target, f"{stem}_lote_pdf", is_dir=True)
            base_prefix = Path(user_target).stem if (user_target and not os.path.isdir(user_target)) else stem
            if base_prefix.endswith((".pdf", ".PDF")):
                base_prefix = Path(base_prefix).stem

            # Si es un solo archivo PPTX, extraer sus diapositivas como PDFs sueltos
            if len(file_list) == 1 and primary_file.lower().endswith((".pptx", ".ppt")):
                doc = fitz.open(working_pdf)
                total_slides = min(doc.page_count, 10)
                generated_files = []
                for s_idx in range(total_slides):
                    part_doc = fitz.open()
                    part_doc.insert_pdf(doc, from_page=s_idx, to_page=s_idx)
                    out_name = f"{base_prefix}_diapositiva_{s_idx + 1:02d}.pdf"
                    out_path = os.path.join(out_dir, out_name)
                    part_doc.save(out_path, garbage=4, deflate=True)
                    part_doc.close()
                    generated_files.append(out_path)
                    if progress_callback:
                        progress_callback(int((s_idx + 1) / total_slides * 95))
                doc.close()
                if progress_callback:
                    progress_callback(100)
                if status_callback:
                    status_callback(f"{len(generated_files)} diapositivas exportadas a PDF.")
                return generated_files if len(generated_files) > 1 else (generated_files[0] if generated_files else out_dir)

            # Si son múltiples archivos, convertir cada uno a su respectivo PDF
            files_to_convert = file_list[:10]
            generated_files = []
            for i, fpath in enumerate(files_to_convert):
                f_stem = Path(fpath).stem
                out_name = f"{base_prefix}_{f_stem}.pdf"
                out_path = os.path.join(out_dir, out_name)
                convert_any_to_pdf(fpath, out_path)
                generated_files.append(out_path)
                if progress_callback:
                    progress_callback(int((i + 1) / len(files_to_convert) * 95))

            if progress_callback:
                progress_callback(100)
            if status_callback:
                status_callback(f"{len(generated_files)} archivos convertidos a PDF.")
            return generated_files if len(generated_files) > 1 else (generated_files[0] if generated_files else out_dir)

        # 7. Imposición N-up
        elif intent == "IMPOSITION_NUP":
            n = params.get("pages_per_sheet", 2)
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_{n}en1.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            return apply_nup_imposition(
                input_path=working_pdf,
                output_path=out_p,
                pages_per_sheet=n,
                border=True,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 8. Rotación de páginas
        elif intent == "ROTATE":
            deg = params.get("degrees", 90)
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_Rotado_{deg}.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            return apply_rotation(
                input_path=working_pdf,
                output_path=out_p,
                degrees=deg,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 8.5 Reparación de PDF dañado
        elif intent == "REPAIR_PDF":
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_Reparado.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            repair_pdf(
                input_path=working_pdf,
                output_path=out_p,
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return out_p

        # 8.6 Numeración / Foliado de páginas
        elif intent == "NUMBER_PAGES":
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_Numerado.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            fmt = params.get("format_str", "Página {n} de {total}")
            pos = params.get("position", "bottom-right")
            f_size = float(params.get("font_size", 9.0))
            margin = float(params.get("margin", 36.0))
            return add_page_numbers(
                input_path=working_pdf,
                output_path=out_p,
                format_str=fmt,
                position=pos,
                font_size=f_size,
                margin=margin,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 9. Marca de agua
        elif intent in ("WATERMARK", "WATERMARK_PDF"):
            text = params.get("text", "CONFIDENCIAL")
            opacity = float(params.get("opacity", 0.35))
            rotation = float(params.get("rotation", 45.0))
            font_size = float(params.get("font_size", 42.0))
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_MarcaAgua.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            return apply_text_watermark(
                input_path=working_pdf,
                output_path=out_p,
                text=text,
                opacity=opacity,
                rotation=rotation,
                font_size=font_size,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 10. Compresión
        elif intent == "COMPRESS":
            prof = params.get("profile", "balanced")
            out_p = _resolve_output_path(primary_file, user_target, "PDF_Comprimido.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            return compress_pdf(
                input_path=working_pdf,
                output_path=out_p,
                profile=prof,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 11. Conversión a PowerPoint (.pptx)
        elif intent == "CONVERT_PPTX":
            out_p = _resolve_output_path(primary_file, user_target, "Presentacion_Exportada.pptx", category="conversion")
            out_p = _ensure_extension(out_p, ".pptx")
            return pdf_to_pptx(
                input_path=working_pdf,
                output_path=out_p,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 12. Conversión a Excel (.xlsx)
        elif intent == "CONVERT_EXCEL":
            out_p = _resolve_output_path(primary_file, user_target, "Tablas_Exportadas.xlsx", category="conversion")
            out_p = _ensure_extension(out_p, ".xlsx")
            return pdf_to_excel(
                input_path=working_pdf,
                output_path=out_p,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 13. Conversión a Word (.docx)
        elif intent == "CONVERT_WORD":
            out_p = _resolve_output_path(primary_file, user_target, "Documento_Editable.docx", category="conversion")
            out_p = _ensure_extension(out_p, ".docx")
            return pdf_to_word(
                input_path=working_pdf,
                output_path=out_p,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 13.5 Conversión a Markdown (.md)
        elif intent == "CONVERT_MD":
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_Markdown.md", category="conversion")
            out_p = _ensure_extension(out_p, ".md")
            return pdf_to_md(
                input_path=working_pdf,
                output_path=out_p,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        # 14. Conversión a Imágenes
        elif intent == "CONVERT_IMAGES":
            out_dir = _resolve_output_path(primary_file, user_target, f"{stem}_imagenes", is_dir=True, category="image")
            pdf_to_images(
                input_path=working_pdf,
                output_dir=out_dir,
                fmt=params.get("format", "png"),
                dpi=params.get("dpi", 150),
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return out_dir

        # 15. Resumen Estructurado Extractivo (RAG)
        elif intent == "SUMMARIZE_DOCUMENT":
            from core.tools.rag_tools import tool_summarize_pdf_document
            max_pts = params.get("max_points_per_page", 2)
            if status_callback:
                status_callback("Generando resumen estructurado extractivo...")
            res = tool_summarize_pdf_document(pdf_path=working_pdf, max_points_per_page=max_pts)
            if not res.success:
                raise RuntimeError(res.error_message or "Error al resumir el documento.")
            return json.dumps({
                "type": "summary",
                "pdf_path": working_pdf,
                "data": res.data
            })

        # 16. Auditoría Forense de Metadatos
        elif intent == "INSPECT_METADATA":
            from core.tools.analysis_tools import tool_inspect_pdf_metadata
            if status_callback:
                status_callback("Ejecutando auditoría forense de metadatos...")
            res = tool_inspect_pdf_metadata(pdf_path=working_pdf)
            if not res.success:
                raise RuntimeError(res.error_message or "Error al auditar metadatos.")
            return json.dumps({
                "type": "metadata_inspection",
                "pdf_path": working_pdf,
                "data": res.data
            })

        # 17. Consulta de Contenido RAG BM25
        elif intent == "QUERY_CONTENT":
            from core.tools.rag_tools import tool_query_pdf_content
            query_str = params.get("query") or params.get("instruction") or params.get("prompt") or ""
            max_res = params.get("max_results", 3)
            if status_callback:
                status_callback("Consultando información con citas estrictas...")
            res = tool_query_pdf_content(pdf_path=working_pdf, query=query_str, max_results=max_res)
            if not res.success:
                raise RuntimeError(res.error_message or "Error al consultar el contenido del PDF.")
            return json.dumps({
                "type": "query",
                "pdf_path": working_pdf,
                "data": res.data
            })

        # 18. Aplicar OCR a PDF buscable
        elif intent == "APPLY_OCR":
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_OCR.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            from core.ocr.ocr_tasks import run_ocr_job
            lang = params.get("lang", "spa+eng")
            return run_ocr_job(
                inputs=working_pdf,
                output_pdf=out_p,
                lang=lang,
                progress_callback=progress_callback,
                status_callback=status_callback
            )

        else:
            raise ValueError(f"Intención '{intent}' no ejecutable automáticamente.")
    finally:
        if tmp_consolidated_dir and os.path.exists(tmp_consolidated_dir):
            shutil.rmtree(tmp_consolidated_dir, ignore_errors=True)
