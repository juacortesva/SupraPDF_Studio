"""
Motor NLU Local Offline para SupraPDF Studio (v1.0.0 "Verdant").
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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Any

import pymupdf as fitz

from core.editor import apply_watermark_text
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

    # Patrones Regex para rotación
    PATTERNS_ROTATE = [
        re.compile(r"\b(?:rotar|girar|orientar|voltear)\b", re.IGNORECASE),
    ]

    # Patrones Regex para marcas de agua
    PATTERNS_WATERMARK = [
        re.compile(r"\b(?:marca\s*de\s*agua|watermark|estampar|sello)\b", re.IGNORECASE),
    ]

    # Patrones Regex para compresión
    PATTERNS_COMPRESS = [
        re.compile(r"\b(?:comprimir|reducir\s*peso|reducir\s*tamaño|optimizar|bajar\s*peso|menos\s*pesado|m[aá]s\s*liviano)\b", re.IGNORECASE),
    ]

    # Patrones Regex para conversiones
    PATTERNS_CONVERT_PPTX = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|guardar|hacer|generar).*?(?:power\s*point|powerpoint|pptx|ppt|presentaci[oó]n|diapositivas?)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*a\s*(?:power\s*point|powerpoint|pptx|ppt)|a\s*(?:power\s*point|powerpoint|pptx|presentaci[oó]n))\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_EXCEL = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|extraer).*?(?:excel|xlsx|xls|hoja\s*de\s*c[aá]lculo|tablas?\s*a\s*excel)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*a\s*(?:excel|xlsx)|a\s*(?:excel|xlsx))\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_WORD = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar).*?(?:word|docx|doc)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*a\s*word|a\s*word)\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_MD = [
        re.compile(r"\b(?:convertir|pasar|exportar|transformar|guardar|extraer).*?(?:a\s+|como\s+|hacia\s+|en\s+)?(?:markdown|\.md\b|md\b)(?!\s*(?:a\s*pdf|en\s*pdf|con\s*pdf))", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*a\s*(?:markdown|\.md\b|md\b)|a\s*(?:markdown|\.md\b))(?!\s*(?:a\s*pdf|en\s*pdf))\b", re.IGNORECASE),
    ]

    PATTERNS_CONVERT_IMAGES = [
        re.compile(r"\b(?:convertir|pasar|exportar).*?(?:im[aá]genes?|fotos?|png|jpg|jpeg)\b", re.IGNORECASE),
        re.compile(r"\b(?:pdf\s*a\s*(?:im[aá]genes?|png|jpg))\b", re.IGNORECASE),
    ]

    PATTERNS_CONSOLIDATE_PDF = [
        re.compile(r"\b(?:convertir|pasar|consolidar|unificar|juntar|unir|combinar).*?(?:a\s*pdf|en\s*un\s*(?:solo\s*)?pdf|en\s*pdf|con\s*(?:mis\s*)?pdfs?)\b", re.IGNORECASE),
        re.compile(r"\b(?:crear|generar|armar)\s*(?:un\s*(?:solo\s*)?)?pdf\b", re.IGNORECASE),
        re.compile(r"\b(?:convertir|pasar|unir|juntar|combinar)\s+(?:notas?\s+|archivos?\s+|documentos?\s+)?(?:\.md|md|markdown)\s+(?:a|en|con)\s+(?:mis\s+)?pdfs?\b", re.IGNORECASE),
    ]

    # Nuevos patrones
    PATTERNS_INSPECTOR = [
        re.compile(r"\b(?:copy\s*paste|copiado|pegado|plagio|plagiar)\b", re.IGNORECASE),
        re.compile(r"\b(?:auditar|auditor[ií]a|inspeccionar|inspecci[oó]n|revisar|analizar)\s*(?:el\s*documento|metadatos|fuentes|integridad|copypaste|copy\s*paste)\b", re.IGNORECASE),
        re.compile(r"\b(?:revisar\s*fuentes|auditar\s*fuentes|integridad\s*del\s*documento)\b", re.IGNORECASE),
    ]

    PATTERNS_EXTRACT_IMAGES = [
        re.compile(r"\b(?:extraer|sacar|descargar|guardar)\s*(?:todas\s*las\s*)?(?:im[aá]genes|fotos|gr[aá]ficos|figuras)\b", re.IGNORECASE),
        re.compile(r"\b(?:extraer\s*fotos|extracci[oó]n\s*de\s*im[aá]genes)\b", re.IGNORECASE),
    ]

    PATTERNS_PROTECT = [
        re.compile(r"\b(?:encriptar|proteger|cifrar|bloquear|poner\s*(?:clave|contrase[ñn]a|password))\b", re.IGNORECASE),
    ]

    PATTERNS_DELETE_PAGES = [
        re.compile(r"\b(?:eliminar|quitar|borrar|remover|suprimir)\s*(?:las?\s*)?p[aá]ginas?\b", re.IGNORECASE),
    ]

    PATTERNS_SPLIT = [
        re.compile(r"\b(?:dividir|separar|extraer\s*p[aá]ginas?|partir)\b", re.IGNORECASE),
    ]

    PATTERNS_MERGE = [
        re.compile(r"\b(?:unir|combinar|juntar|consolidar)(?:\s+(?:con|pdfs?|archivos?|documentos?|todo|todos))?\b", re.IGNORECASE),
    ]

    # ──────────────────────────────────────────────────────────────────────────
    # EXTRACTORES DE PARÁMETROS DINÁMICOS
    # ──────────────────────────────────────────────────────────────────────────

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
            r"(?:con\s+)?(?:clave|contrase[ñn]a|password)\s*[:]?\s*(?:[\"']([^\"']+)[\"']|([A-Za-z0-9_@#$%&*!+=.-]+))",
            text, re.IGNORECASE
        )
        if m:
            val = m.group(1) or m.group(2)
            if val and val.lower() not in ("que", "sea", "para", "el", "pdf", "un", "una"):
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
        """Extrae una ruta de archivo adicional para unir (ej: 'unir con C:\otro.pdf')."""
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

        lower = raw.lower()

        # Extraer parámetros dinámicos comunes
        target_path = self._extract_target_path(raw)
        password = self._extract_password(raw)
        page_ranges_str = self._extract_page_ranges_str(raw)
        other_file = self._extract_other_file(raw)

        common_params = {}
        if target_path:
            common_params["target_path"] = target_path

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

        # 1. Auditoría e Inspección de Copy-Paste y Fuentes
        if any(p.search(lower) for p in self.PATTERNS_INSPECTOR):
            return NLUResult(
                intent="COPYPASTE_INSPECTOR",
                confidence=0.96,
                parameters=dict(common_params),
                explanation="Auditar integridad: Analizar fuentes incrustadas, texto oculto, metadatos y riesgo de plagio/copy-paste.",
                action_label="Auditar Documento"
            )

        # 2. Extracción de imágenes incrustadas
        if any(p.search(lower) for p in self.PATTERNS_EXTRACT_IMAGES):
            params = dict(common_params)
            return NLUResult(
                intent="EXTRACT_IMAGES",
                confidence=0.94,
                parameters=params,
                explanation="Extracción de imágenes: Guardar todas las imágenes incrustadas dentro del PDF en una carpeta.",
                action_label="Extraer Imágenes"
            )

        # 3. Eliminar páginas
        if any(p.search(lower) for p in self.PATTERNS_DELETE_PAGES):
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

        # 4. Encriptar / Proteger con contraseña
        if any(p.search(lower) for p in self.PATTERNS_PROTECT):
            params = dict(common_params)
            pwd = password or "1234"
            params["password"] = pwd
            return NLUResult(
                intent="PROTECT_ENCRYPT",
                confidence=0.94,
                parameters=params,
                explanation=f"Cifrado de seguridad: Proteger el documento con contraseña AES-256 ('{pwd}').",
                action_label="Encriptar PDF"
            )

        # 5. Dividir / Extraer rangos de páginas
        if any(p.search(lower) for p in self.PATTERNS_SPLIT) and not any(p.search(lower) for p in self.PATTERNS_NUP):
            params = dict(common_params)
            if page_ranges_str:
                params["page_ranges_str"] = page_ranges_str
            return NLUResult(
                intent="SPLIT_RANGES",
                confidence=0.91,
                parameters=params,
                explanation=f"Dividir PDF: Extraer o separar por rangos ({page_ranges_str or 'por páginas individuales'}).",
                action_label="Dividir PDF"
            )

        # 5.5 Conversiones a formatos Office / Imágenes (evaluadas ANTES de MERGE para evitar falsos positivos)
        if any(p.search(lower) for p in self.PATTERNS_CONVERT_PPTX):
            params = dict(common_params)
            params["target"] = "pptx"
            return NLUResult(
                intent="CONVERT_PPTX",
                confidence=0.95,
                parameters=params,
                explanation="Exportación de presentación: Convertir documento a PowerPoint (.pptx).",
                action_label="Exportar a PowerPoint"
            )

        if any(p.search(lower) for p in self.PATTERNS_CONVERT_EXCEL):
            params = dict(common_params)
            params["target"] = "xlsx"
            return NLUResult(
                intent="CONVERT_EXCEL",
                confidence=0.95,
                parameters=params,
                explanation="Exportación de datos: Extraer tablas del documento a Excel (.xlsx).",
                action_label="Exportar a Excel"
            )

        if any(p.search(lower) for p in self.PATTERNS_CONVERT_WORD):
            params = dict(common_params)
            params["target"] = "docx"
            return NLUResult(
                intent="CONVERT_WORD",
                confidence=0.94,
                parameters=params,
                explanation="Conversión de documento: Transformar PDF a formato editable Word (.docx).",
                action_label="Convertir a Word"
            )

        if any(p.search(lower) for p in self.PATTERNS_CONVERT_MD) and not any(p.search(lower) for p in self.PATTERNS_CONSOLIDATE_PDF):
            params = dict(common_params)
            params["target"] = "md"
            return NLUResult(
                intent="CONVERT_MD",
                confidence=0.95,
                parameters=params,
                explanation="Exportación a Markdown: Extraer contenido estructurado del PDF en formato Markdown (.md).",
                action_label="Exportar a Markdown (.md)"
            )

        if any(p.search(lower) for p in self.PATTERNS_CONVERT_IMAGES):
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
        if (any(p.search(lower) for p in self.PATTERNS_CONSOLIDATE_PDF) or any(p.search(lower) for p in self.PATTERNS_MERGE)) and not any(p.search(lower) for p in self.PATTERNS_NUP):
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
        for pat in self.PATTERNS_NUP:
            if pat.search(lower):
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
        if any(p.search(lower) for p in self.PATTERNS_ROTATE):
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
        if any(p.search(lower) for p in self.PATTERNS_WATERMARK):
            extracted_text = "CONFIDENCIAL"
            quoted = re.search(r"['\"]([^'\"]+)['\"]", raw)
            if quoted:
                extracted_text = quoted.group(1).strip()
            else:
                after_match = re.search(r"(?:marca\s*de\s*agua|watermark|estampar|que\s*diga)\s*[:]?\s*([a-zA-Z0-9_\sáéíóúÁÉÍÓÚñÑ]+)", raw, re.IGNORECASE)
                if after_match:
                    cand = after_match.group(1).strip()
                    cand = re.sub(r"\b(?:por\s*favor|en\s*el\s*pdf|al\s*pdf|en\s*todas)\b.*$", "", cand, flags=re.IGNORECASE).strip()
                    if cand:
                        extracted_text = cand.upper()

            params = dict(common_params)
            params["text"] = extracted_text
            return NLUResult(
                intent="WATERMARK",
                confidence=0.90,
                parameters=params,
                explanation=f"Marca de agua: Estampar texto semitransparente '{extracted_text}'.",
                action_label=f"Aplicar Marca '{extracted_text}'"
            )

        # 10. Compresión
        if any(p.search(lower) for p in self.PATTERNS_COMPRESS):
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
        if any(p.search(lower) for p in self.PATTERNS_CONVERT_WORD):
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
        if any(p.search(lower) for p in self.PATTERNS_CONVERT_IMAGES):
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
                "No pude identificar con certeza la acción solicitada.\n"
                "Puedes probar comandos como:\n"
                " • 'Analizar copy paste y metadatos'\n"
                " • 'Extraer todas las imágenes'\n"
                " • 'Proteger con contraseña Secret2026'\n"
                " • 'Eliminar páginas 2, 4'\n"
                " • '2 páginas por hoja'\n"
                " • 'Rotar 90 grados a la derecha'\n"
                " • 'Comprimir y guardar en C:\\Temp'"
            ),
            action_label="Consultar"
        )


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


def get_intent_output_suggestion(intent: str, stem: str = "Documento") -> tuple[str, str]:
    """
    Retorna (nombre_sugerido_sin_ext, extension_exacta) según la intención detectada.
    Garantiza que una conversión a PowerPoint use .pptx y jamás sea nombrada como PDF unido.
    """
    base = stem if stem and stem != "Documento" else ""
    mapping = {
        "CONVERT_PPTX":       (f"{base}_Presentacion" if base else "Presentacion_Exportada", ".pptx"),
        "CONVERT_WORD":       (f"{base}_Editable" if base else "Documento_Editable", ".docx"),
        "CONVERT_EXCEL":      (f"{base}_Tablas" if base else "Tablas_Exportadas", ".xlsx"),
        "CONVERT_MD":         (f"{base}_Markdown" if base else "Documento_Markdown", ".md"),
        "MERGE_ALL":          ("Documento_Unido", ".pdf"),
        "CONSOLIDATE_TO_PDF": ("Documento_Unido", ".pdf"),
        "COMPRESS":           (f"{base}_Comprimido" if base else "PDF_Comprimido", ".pdf"),
        "PROTECT_ENCRYPT":    (f"{base}_Protegido" if base else "Documento_Protegido", ".pdf"),
        "ROTATE":             (f"{base}_Rotado" if base else "Documento_Rotado", ".pdf"),
        "WATERMARK":          (f"{base}_MarcaAgua" if base else "Documento_MarcaAgua", ".pdf"),
        "IMPOSITION_NUP":     (f"{base}_2en1" if base else "Documento_2en1", ".pdf"),
        "DYNAMIC_ANNOTATION": (f"{base}_Anotado" if base else "Documento_Anotado", ".pdf"),
        "DELETE_PAGES":       (f"{base}_SinPaginas" if base else "Documento_SinPaginas", ".pdf"),
    }
    return mapping.get(intent, (f"{base}_Procesado" if base else "Documento_Procesado", ".pdf"))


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

    primary_file = file_list[0]
    in_p = Path(primary_file)
    stem = in_p.stem
    intent = result.intent
    params = result.parameters
    user_target = output_path or params.get("target_path")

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

        # 5. Dividir / Extraer rangos
        elif intent == "SPLIT_RANGES":
            out_dir = _resolve_output_path(primary_file, user_target, f"{stem}_dividido", is_dir=True)
            doc = fitz.open(working_pdf)
            total_p = doc.page_count
            doc.close()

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

            split_by_ranges(
                input_path=working_pdf,
                ranges=ranges,
                output_dir=out_dir,
                progress_callback=progress_callback,
                status_callback=status_callback
            )
            return out_dir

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

        # 9. Marca de agua
        elif intent == "WATERMARK":
            text = params.get("text", "CONFIDENCIAL")
            out_p = _resolve_output_path(primary_file, user_target, f"{stem}_MarcaAgua.pdf")
            out_p = _ensure_extension(out_p, ".pdf")
            return apply_text_watermark(
                input_path=working_pdf,
                output_path=out_p,
                text=text,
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

        else:
            raise ValueError(f"Intención '{intent}' no ejecutable automáticamente.")
    finally:
        if tmp_consolidated_dir and os.path.exists(tmp_consolidated_dir):
            shutil.rmtree(tmp_consolidated_dir, ignore_errors=True)
