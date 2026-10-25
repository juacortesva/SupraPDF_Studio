"""
Motor de edición y visor interactivo de PDFs para SupraPDF Studio (v1.0.2 Verdant).
Funcionalidades:
  - Renderizado de páginas a QImage / QPixmap en alta resolución (DPI 150-200) con PyMuPDF
  - Consolidación y exportación vectorial de elementos del canvas (export_edited_pdf):
    trazos libres (Lápiz), cajas de texto editables, rectángulos, círculos y líneas
  - Marca de agua (texto rotado con opacidad o imagen PNG transparente)
  - Estampado de firma (imagen o texto en posiciones predefinidas o coordenadas)
  - Numeración de páginas configurable (formatos, alineaciones y márgenes)
  - Manipulación y guardado de páginas (reordenar, eliminar, rotar)
"""

import io
import math
import os
from pathlib import Path
from typing import Callable, Optional
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
from PySide6.QtGui import QImage, QPixmap


# ──────────────────────────────────────────────────────────────────────────────
# 1. RENDERIZADO DE MINIATURAS Y PÁGINAS HD (Bytes, QImage y QPixmap)
# ──────────────────────────────────────────────────────────────────────────────

def render_page_pixmap_bytes(doc: fitz.Document, page_index: int, dpi: int = 150) -> bytes:
    """Renderiza una página de fitz.Document a bytes PNG en alta resolución."""
    if page_index < 0 or page_index >= doc.page_count:
        raise ValueError(f"Índice de página {page_index} fuera de rango.")

    page = doc[page_index]
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    return pix.tobytes("png")


def render_page_to_qimage(
    input_path_or_doc,
    page_index: int,
    dpi: int = 150,
    rotation_offset: int = 0
) -> tuple[QImage, float, float]:
    """
    Renderiza una página PDF a un objeto QImage en alta resolución (150-200 DPI).
    Retorna (qimage, pdf_page_width, pdf_page_height).
    """
    close_doc = False
    if isinstance(input_path_or_doc, str):
        doc = fitz.open(input_path_or_doc)
        close_doc = True
    else:
        doc = input_path_or_doc

    try:
        if page_index < 0 or page_index >= doc.page_count:
            raise ValueError(f"Índice de página {page_index} fuera de rango.")

        page = doc[page_index]
        orig_rot = page.rotation
        if rotation_offset != 0:
            page.set_rotation((orig_rot + rotation_offset) % 360)

        pdf_w = float(page.rect.width)
        pdf_h = float(page.rect.height)

        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        qimg = QImage(
            pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888
        ).copy()

        if rotation_offset != 0 and not close_doc:
            page.set_rotation(orig_rot)

        return qimg, pdf_w, pdf_h
    finally:
        if close_doc:
            doc.close()


def render_page_to_qpixmap(
    input_path_or_doc,
    page_index: int,
    dpi: int = 150,
    rotation_offset: int = 0
) -> tuple[QPixmap, float, float]:
    """
    Renderiza una página PDF a QPixmap en alta resolución (150-200 DPI).
    Retorna (qpixmap, pdf_page_width, pdf_page_height).
    """
    qimg, pdf_w, pdf_h = render_page_to_qimage(
        input_path_or_doc, page_index, dpi=dpi, rotation_offset=rotation_offset
    )
    return QPixmap.fromImage(qimg), pdf_w, pdf_h


def render_page_thumbnail(input_path_or_doc, page_index: int, target_width: int = 180) -> bytes:
    """Genera bytes PNG de la miniatura de una página optimizada para ancho específico."""
    close_doc = False
    if isinstance(input_path_or_doc, str):
        doc = fitz.open(input_path_or_doc)
        close_doc = True
    else:
        doc = input_path_or_doc

    try:
        page = doc[page_index]
        rect = page.rect
        scale = target_width / max(1.0, rect.width)
        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        return pix.tobytes("png")
    finally:
        if close_doc:
            doc.close()


def render_page_hd(input_path_or_doc, page_index: int, zoom: float = 2.0) -> bytes:
    """Genera bytes PNG de una página en alta resolución para el visor central."""
    close_doc = False
    if isinstance(input_path_or_doc, str):
        doc = fitz.open(input_path_or_doc)
        close_doc = True
    else:
        doc = input_path_or_doc

    try:
        page = doc[page_index]
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        return pix.tobytes("png")
    finally:
        if close_doc:
            doc.close()


# ──────────────────────────────────────────────────────────────────────────────
# 2. GENERADORES DE MARCA DE AGUA CON PILLOW
# ──────────────────────────────────────────────────────────────────────────────

def _make_text_watermark_png(
    text: str,
    page_w: int,
    page_h: int,
    angle: int = 45,
    opacity: float = 0.3,
    color_rgb: tuple[int, int, int] = (6, 182, 212),
    fontsize: int = 54
) -> bytes:
    """
    Crea una imagen PNG transparente del tamaño exacto de la página
    con el texto centrado y rotado en el ángulo indicado.
    """
    diag = int((page_w ** 2 + page_h ** 2) ** 0.5) * 2
    canvas = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    alpha = max(0, min(255, int(255 * opacity)))
    fill_color = (color_rgb[0], color_rgb[1], color_rgb[2], alpha)

    font = None
    font_candidates = ["arial.ttf", "segoeui.ttf", "calibri.ttf", "tahoma.ttf"]
    for fn in font_candidates:
        try:
            font = ImageFont.truetype(fn, fontsize)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    cx, cy = diag // 2, diag // 2
    draw.text((cx - tw // 2, cy - th // 2), text, font=font, fill=fill_color)

    rotated = canvas.rotate(angle, resample=Image.Resampling.BICUBIC)

    x0 = (diag - page_w) // 2
    y0 = (diag - page_h) // 2
    cropped = rotated.crop((x0, y0, x0 + page_w, y0 + page_h))

    buf = io.BytesIO()
    cropped.save(buf, format="PNG")
    return buf.getvalue()


def _make_image_watermark_png(
    image_path: str,
    page_w: int,
    page_h: int,
    opacity: float = 0.3,
    scale: float = 0.5
) -> bytes:
    """Prepara una imagen como marca de agua semitransparente centrada."""
    src_img = Image.open(image_path).convert("RGBA")

    max_w = int(page_w * scale)
    max_h = int(page_h * scale)
    src_img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

    alpha = max(0.0, min(1.0, opacity))
    r, g, b, a = src_img.split()
    a = a.point(lambda p: int(p * alpha))
    src_img.putalpha(a)

    canvas = Image.new("RGBA", (page_w, page_h), (0, 0, 0, 0))
    paste_x = (page_w - src_img.width) // 2
    paste_y = (page_h - src_img.height) // 2
    canvas.paste(src_img, (paste_x, paste_y), mask=src_img)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


# ──────────────────────────────────────────────────────────────────────────────
# 3. APLICAR MARCA DE AGUA
# ──────────────────────────────────────────────────────────────────────────────

def apply_watermark_text(
    input_path: str,
    output_path: str,
    text: str,
    opacity: float = 0.3,
    angle: int = 45,
    fontsize: int = 54,
    color_rgb: tuple[int, int, int] = (6, 182, 212),
    pages: Optional[list[int]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Aplica una marca de agua de texto al PDF."""
    if not text.strip():
        raise ValueError("El texto de la marca de agua no puede estar vacío.")

    if status_callback:
        status_callback("Abriendo PDF...")
    doc = fitz.open(input_path)
    total_pages = doc.page_count
    target_pages = set(pages) if pages is not None else set(range(total_pages))

    total = len(target_pages)
    for i, pno in enumerate(target_pages):
        if pno < 0 or pno >= total_pages:
            continue
        page = doc[pno]
        rect = page.rect
        w, h = int(rect.width), int(rect.height)

        png_bytes = _make_text_watermark_png(
            text, w, h, angle=angle, opacity=opacity, color_rgb=color_rgb, fontsize=fontsize
        )
        page.insert_image(rect, stream=png_bytes, overlay=True)

        if progress_callback:
            progress_callback(int((i + 1) / total * 85))
        if status_callback and (i % 5 == 0 or i == total - 1):
            status_callback(f"Aplicando marca de agua en página {pno + 1}...")

    if status_callback:
        status_callback("Guardando PDF...")
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Marca de agua aplicada en {os.path.basename(output_path)}")
    return output_path


def apply_watermark_image(
    input_path: str,
    output_path: str,
    image_path: str,
    opacity: float = 0.3,
    scale: float = 0.5,
    pages: Optional[list[int]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Aplica una imagen como marca de agua centrada en el PDF."""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"La imagen {image_path} no existe.")

    if status_callback:
        status_callback("Abriendo PDF...")
    doc = fitz.open(input_path)
    total_pages = doc.page_count
    target_pages = set(pages) if pages is not None else set(range(total_pages))

    total = len(target_pages)
    for i, pno in enumerate(target_pages):
        if pno < 0 or pno >= total_pages:
            continue
        page = doc[pno]
        rect = page.rect
        w, h = int(rect.width), int(rect.height)

        png_bytes = _make_image_watermark_png(
            image_path, w, h, opacity=opacity, scale=scale
        )
        page.insert_image(rect, stream=png_bytes, overlay=True)

        if progress_callback:
            progress_callback(int((i + 1) / total * 85))

    if status_callback:
        status_callback("Guardando PDF...")
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Marca de agua con imagen aplicada: {os.path.basename(output_path)}")
    return output_path


# ──────────────────────────────────────────────────────────────────────────────
# 4. ESTAMPAR FIRMA O TEXTO
# ──────────────────────────────────────────────────────────────────────────────

def stamp_signature(
    input_path: str,
    output_path: str,
    sig_image_path: Optional[str] = None,
    sig_text: Optional[str] = None,
    target_page: int = 0,
    position: str = "bottom-right",
    margin_x: float = 40.0,
    margin_y: float = 40.0,
    width_pt: float = 160.0,
    height_pt: float = 70.0,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Estampa una imagen de firma o texto en una posición específica de una página."""
    if status_callback:
        status_callback("Abriendo documento...")
    doc = fitz.open(input_path)
    if target_page < 0 or target_page >= doc.page_count:
        doc.close()
        raise ValueError(f"Página destino {target_page + 1} no válida.")

    page = doc[target_page]
    pw, ph = page.rect.width, page.rect.height

    if position == "bottom-right":
        x0 = pw - margin_x - width_pt
        y0 = ph - margin_y - height_pt
    elif position == "bottom-left":
        x0 = margin_x
        y0 = ph - margin_y - height_pt
    elif position == "bottom-center":
        x0 = (pw - width_pt) / 2
        y0 = ph - margin_y - height_pt
    elif position == "top-right":
        x0 = pw - margin_x - width_pt
        y0 = margin_y
    elif position == "top-left":
        x0 = margin_x
        y0 = margin_y
    elif position == "top-center":
        x0 = (pw - width_pt) / 2
        y0 = margin_y
    elif position == "center":
        x0 = (pw - width_pt) / 2
        y0 = (ph - height_pt) / 2
    else:
        x0 = pw - margin_x - width_pt
        y0 = ph - margin_y - height_pt

    stamp_rect = fitz.Rect(x0, y0, x0 + width_pt, y0 + height_pt)

    if progress_callback:
        progress_callback(40)

    if sig_image_path and os.path.exists(sig_image_path):
        if status_callback:
            status_callback("Insertando firma de imagen...")
        page.insert_image(stamp_rect, filename=sig_image_path, overlay=True)

    if sig_text and sig_text.strip():
        if status_callback:
            status_callback("Insertando texto de firma...")
        text_rect = fitz.Rect(stamp_rect.x0, stamp_rect.y1 - 25, stamp_rect.x1 + 100, stamp_rect.y1 + 10)
        page.insert_textbox(
            text_rect,
            sig_text.strip(),
            fontsize=9,
            color=(0.1, 0.1, 0.2),
            fontname="helv",
            align=fitz.TEXT_ALIGN_LEFT
        )

    if progress_callback:
        progress_callback(80)
    if status_callback:
        status_callback("Guardando documento firmado...")

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Firma estampada en página {target_page + 1}")
    return output_path


# ──────────────────────────────────────────────────────────────────────────────
# 5. NUMERACIÓN DE PÁGINAS
# ──────────────────────────────────────────────────────────────────────────────

def add_page_numbers(
    input_path: str,
    output_path: str,
    format_str: str = "Página {page} de {total}",
    position: str = "bottom-center",
    start_num: int = 1,
    fontsize: float = 10.0,
    margin: float = 36.0,
    color_rgb: tuple[float, float, float] = (0.4, 0.4, 0.4),
    pages: Optional[list[int]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Inserta numeración de páginas en el encabezado o pie de página."""
    if status_callback:
        status_callback("Abriendo PDF...")
    doc = fitz.open(input_path)
    total_pages = doc.page_count
    target_pages = sorted(list(pages)) if pages is not None else list(range(total_pages))

    align_map = {
        "left": fitz.TEXT_ALIGN_LEFT,
        "center": fitz.TEXT_ALIGN_CENTER,
        "right": fitz.TEXT_ALIGN_RIGHT,
    }

    is_top = position.startswith("top")
    align_name = position.split("-")[-1]
    align = align_map.get(align_name, fitz.TEXT_ALIGN_CENTER)

    total_count = len(target_pages)
    for i, pno in enumerate(target_pages):
        if pno < 0 or pno >= total_pages:
            continue
        page = doc[pno]
        pw, ph = page.rect.width, page.rect.height

        curr_page_num = start_num + i
        label = format_str.format(page=curr_page_num, total=total_pages)

        box_height = fontsize * 2.2
        if is_top:
            y0 = margin
            y1 = margin + box_height
        else:
            y0 = ph - margin - box_height
            y1 = ph - margin

        x0 = margin
        x1 = pw - margin
        rect = fitz.Rect(x0, y0, x1, y1)

        page.insert_textbox(
            rect,
            label,
            fontsize=fontsize,
            fontname="helv",
            color=color_rgb,
            align=align
        )

        if progress_callback:
            progress_callback(int((i + 1) / total_count * 85))

    if status_callback:
        status_callback("Guardando PDF numerado...")
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Numeración agregada: {os.path.basename(output_path)}")
    return output_path


# ──────────────────────────────────────────────────────────────────────────────
# 6. ANOTACIONES INTERACTIVAS Y MAPEO DE COORDENADAS CANVAS -> PYMUPDF
# ──────────────────────────────────────────────────────────────────────────────

def _normalize_color(c) -> tuple[float, float, float]:
    """Normaliza una tupla RGB o string Hex a (r, g, b) en rango 0.0..1.0 para PyMuPDF."""
    if isinstance(c, str):
        h = c.lstrip("#")
        if len(h) == 6:
            return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)
        return (0.02, 0.71, 0.83)
    if isinstance(c, (tuple, list)) and len(c) >= 3:
        r, g, b = float(c[0]), float(c[1]), float(c[2])
        if r > 1.0 or g > 1.0 or b > 1.0:
            return (r / 255.0, g / 255.0, b / 255.0)
        return (max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)))
    return (0.02, 0.71, 0.83)


def _map_coord(
    x: float,
    y: float,
    pw: float,
    ph: float,
    canvas_size: Optional[tuple[float, float]] = None
) -> tuple[float, float]:
    """
    Mapea coordenadas desde el QGraphicsScene (canvas_size = (cw, ch))
    o desde coordenadas normalizadas (0.0..1.0) hacia el espacio real de PyMuPDF (pw, ph).
    """
    if canvas_size and canvas_size[0] > 0 and canvas_size[1] > 0:
        cw, ch = float(canvas_size[0]), float(canvas_size[1])
        return (x / cw) * pw, (y / ch) * ph
    return x * pw, y * ph


def apply_annotations_to_page(page: fitz.Page, annotations: list[dict]):
    """
    Aplica una lista de elementos dibujados/añadidos sobre un fitz.Page.
    Soporta tanto coordenadas de escena (con `canvas_size`) como coordenadas normalizadas (0..1).
    """
    if not annotations:
        return

    pw = float(page.rect.width)
    ph = float(page.rect.height)

    for ann in annotations:
        ann_type = str(ann.get("type", "")).lower()
        canvas_size = ann.get("canvas_size")
        scale_ratio = (pw / float(canvas_size[0])) if (canvas_size and canvas_size[0] > 0) else 1.0

        if ann_type in ("pen", "pencil"):
            points = ann.get("points", [])
            color = _normalize_color(ann.get("color", (0.02, 0.71, 0.83)))
            raw_w = float(ann.get("width", ann.get("stroke_width", 2.5)))
            width = max(0.75, raw_w * scale_ratio if canvas_size else raw_w)

            if len(points) >= 2:
                fitz_pts = [
                    fitz.Point(*_map_coord(pt[0], pt[1], pw, ph, canvas_size))
                    for pt in points
                ]
                page.draw_polyline(fitz_pts, color=color, width=width, overlay=True)
            elif len(points) == 1:
                px, py = _map_coord(points[0][0], points[0][1], pw, ph, canvas_size)
                radius = max(1.0, width / 2.0)
                page.draw_circle(fitz.Point(px, py), radius, color=color, fill=color, overlay=True)

        elif ann_type == "line":
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            px0, py0 = _map_coord(x0, y0, pw, ph, canvas_size)
            px1, py1 = _map_coord(x1, y1, pw, ph, canvas_size)
            color = _normalize_color(ann.get("stroke_color", ann.get("color", (0.02, 0.71, 0.83))))
            raw_w = float(ann.get("stroke_width", ann.get("width", 2.0)))
            width = max(0.75, raw_w * scale_ratio if canvas_size else raw_w)
            page.draw_line(fitz.Point(px0, py0), fitz.Point(px1, py1), color=color, width=width, overlay=True)

        elif ann_type == "rect":
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            px0, py0 = _map_coord(x0, y0, pw, ph, canvas_size)
            px1, py1 = _map_coord(x1, y1, pw, ph, canvas_size)
            rx0, rx1 = min(px0, px1), max(px0, px1)
            ry0, ry1 = min(py0, py1), max(py0, py1)
            rect = fitz.Rect(rx0, ry0, rx1, ry1)
            stroke_color = _normalize_color(ann.get("stroke_color", ann.get("color", (0.02, 0.71, 0.83))))
            raw_fill = ann.get("fill_color")
            fill_color = _normalize_color(raw_fill) if raw_fill else None
            raw_w = float(ann.get("stroke_width", ann.get("width", 2.0)))
            width = max(0.75, raw_w * scale_ratio if canvas_size else raw_w)
            page.draw_rect(rect, color=stroke_color, fill=fill_color, width=width, overlay=True)

        elif ann_type in ("circle", "ellipse"):
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            px0, py0 = _map_coord(x0, y0, pw, ph, canvas_size)
            px1, py1 = _map_coord(x1, y1, pw, ph, canvas_size)
            rx0, rx1 = min(px0, px1), max(px0, px1)
            ry0, ry1 = min(py0, py1), max(py0, py1)
            rect = fitz.Rect(rx0, ry0, rx1, ry1)
            stroke_color = _normalize_color(ann.get("stroke_color", ann.get("color", (0.02, 0.71, 0.83))))
            raw_fill = ann.get("fill_color")
            fill_color = _normalize_color(raw_fill) if raw_fill else None
            raw_w = float(ann.get("stroke_width", ann.get("width", 2.0)))
            width = max(0.75, raw_w * scale_ratio if canvas_size else raw_w)
            opacity = float(ann.get("opacity", 1.0))
            page.draw_oval(rect, color=stroke_color, fill=fill_color, width=width, stroke_opacity=opacity, fill_opacity=opacity, overlay=True)

        elif ann_type == "arrow":
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            px0, py0 = _map_coord(x0, y0, pw, ph, canvas_size)
            px1, py1 = _map_coord(x1, y1, pw, ph, canvas_size)
            color = _normalize_color(ann.get("stroke_color", ann.get("color", (0.02, 0.71, 0.83))))
            raw_w = float(ann.get("stroke_width", ann.get("width", 2.0)))
            width = max(0.75, raw_w * scale_ratio if canvas_size else raw_w)
            opacity = float(ann.get("opacity", 1.0))

            page.draw_line(fitz.Point(px0, py0), fitz.Point(px1, py1), color=color, width=width, stroke_opacity=opacity, overlay=True)
            dx, dy = px1 - px0, py1 - py0
            length = math.hypot(dx, dy)
            if length > 2.0:
                angle = math.atan2(dy, dx)
                head_len = min(length * 0.35, max(12.0, width * 3.5))
                w1_x = px1 - head_len * math.cos(angle - math.pi / 6.0)
                w1_y = py1 - head_len * math.sin(angle - math.pi / 6.0)
                w2_x = px1 - head_len * math.cos(angle + math.pi / 6.0)
                w2_y = py1 - head_len * math.sin(angle + math.pi / 6.0)
                page.draw_line(fitz.Point(px1, py1), fitz.Point(w1_x, w1_y), color=color, width=width, stroke_opacity=opacity, overlay=True)
                page.draw_line(fitz.Point(px1, py1), fitz.Point(w2_x, w2_y), color=color, width=width, stroke_opacity=opacity, overlay=True)

        elif ann_type in ("star", "polygon"):
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            px0, py0 = _map_coord(x0, y0, pw, ph, canvas_size)
            px1, py1 = _map_coord(x1, y1, pw, ph, canvas_size)
            rx0, rx1 = min(px0, px1), max(px0, px1)
            ry0, ry1 = min(py0, py1), max(py0, py1)
            cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
            r_outer = min(rx1 - rx0, ry1 - ry0) / 2.0
            r_inner = r_outer * 0.42
            color = _normalize_color(ann.get("stroke_color", ann.get("color", (0.02, 0.71, 0.83))))
            raw_fill = ann.get("fill_color")
            fill_color = _normalize_color(raw_fill) if raw_fill else None
            raw_w = float(ann.get("stroke_width", ann.get("width", 2.0)))
            width = max(0.75, raw_w * scale_ratio if canvas_size else raw_w)
            opacity = float(ann.get("opacity", 1.0))

            if r_outer > 1.0:
                star_pts = []
                for i in range(10):
                    ang = (i * math.pi / 5.0) - (math.pi / 2.0)
                    r = r_outer if (i % 2 == 0) else r_inner
                    star_pts.append(fitz.Point(cx + r * math.cos(ang), cy + r * math.sin(ang)))
                star_pts.append(star_pts[0])
                page.draw_polyline(star_pts, color=color, fill=fill_color, width=width, stroke_opacity=opacity, fill_opacity=opacity, overlay=True)

        elif ann_type in ("image", "signature", "stamp"):
            x, y = ann.get("pos", (0, 0))
            w = float(ann.get("width", 120))
            h = float(ann.get("height", 60))
            px, py = _map_coord(x, y, pw, ph, canvas_size)
            pw_scaled = w * scale_ratio if canvas_size else w
            ph_scaled = h * scale_ratio if canvas_size else h
            rect = fitz.Rect(px, py, px + pw_scaled, py + ph_scaled)
            img_bytes = ann.get("image_bytes")
            img_path = ann.get("image_path")
            if img_bytes:
                page.insert_image(rect, stream=img_bytes, overlay=True)
            elif img_path and os.path.exists(img_path):
                page.insert_image(rect, filename=img_path, overlay=True)

        elif ann_type == "text":
            x, y = ann.get("pos", (0.1, 0.1))
            px, py = _map_coord(x, y, pw, ph, canvas_size)
            text = str(ann.get("text", "")).strip()
            if not text:
                continue
            raw_fs = float(ann.get("fontsize", 14.0))
            fontsize = max(6.0, raw_fs * scale_ratio if canvas_size else raw_fs)
            color = _normalize_color(ann.get("color", (0.02, 0.71, 0.83)))

            # Insertar línea por línea con page.insert_text para garantizar visibilidad 100%
            lines = text.splitlines()
            line_height = fontsize * 1.25
            for idx_line, line in enumerate(lines):
                baseline_y = py + fontsize + (idx_line * line_height)
                page.insert_text(
                    fitz.Point(px, baseline_y),
                    line,
                    fontsize=fontsize,
                    fontname="helv",
                    color=color,
                    overlay=True
                )


def export_edited_pdf(
    input_path: str,
    output_path: str,
    annotations_by_page: Optional[dict[int, list[dict]]] = None,
    page_order: Optional[list[int]] = None,
    rotations: Optional[dict[int, int]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """
    Consolida y exporta un PDF con el orden de páginas, rotaciones y todos los elementos
    interactivos añadidos en el canvas (Lápiz, Cajas de Texto, Rectángulos, Círculos, Líneas).
    """
    if status_callback:
        status_callback("Abriendo documento base para consolidación...")

    src_doc = fitz.open(input_path)
    if page_order is None:
        page_order = list(range(src_doc.page_count))

    if not page_order:
        src_doc.close()
        raise ValueError("El documento debe contener al menos una página.")

    out_doc = fitz.open()
    total = len(page_order)

    for new_idx, orig_idx in enumerate(page_order):
        out_doc.insert_pdf(src_doc, from_page=orig_idx, to_page=orig_idx)
        page = out_doc[new_idx]

        if rotations and new_idx in rotations:
            rot = rotations[new_idx]
            page.set_rotation((page.rotation + rot) % 360)

        if annotations_by_page and new_idx in annotations_by_page:
            if status_callback:
                status_callback(f"Consolidando anotaciones en página {new_idx + 1}...")
            apply_annotations_to_page(page, annotations_by_page[new_idx])

        if progress_callback:
            progress_callback(int((new_idx + 1) / total * 88))

    src_doc.close()

    if status_callback:
        status_callback("Guardando PDF exportado...")
    out_doc.save(output_path, garbage=4, deflate=True)
    out_doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"PDF exportado con éxito: {os.path.basename(output_path)}")
    return output_path


def save_reordered_document(
    input_path: str,
    output_path: str,
    page_order: list[int],
    rotations: Optional[dict[int, int]] = None,
    annotations_by_page: Optional[dict[int, list[dict]]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """Alias compatible con export_edited_pdf para guardar orden, rotaciones y anotaciones."""
    return export_edited_pdf(
        input_path=input_path,
        output_path=output_path,
        annotations_by_page=annotations_by_page,
        page_order=page_order,
        rotations=rotations,
        progress_callback=progress_callback,
        status_callback=status_callback
    )


# ──────────────────────────────────────────────────────────────────────────────
# 7. GENERACIÓN DE VISTA PREVIA TEMPORAL EN MEMORIA
# ──────────────────────────────────────────────────────────────────────────────

def generate_live_preview(
    input_path: str,
    page_index: int,
    watermark_text: Optional[str] = None,
    watermark_opacity: float = 0.3,
    watermark_angle: int = 45,
    watermark_color: tuple[int, int, int] = (6, 182, 212),
    watermark_fontsize: int = 48,
    stamp_img_path: Optional[str] = None,
    stamp_position: Optional[str] = None,
    numbering_format: Optional[str] = None,
    numbering_position: Optional[str] = None,
    rotation_offset: int = 0,
    annotations: Optional[list[dict]] = None,
    dpi: int = 150
) -> bytes:
    """
    Genera en memoria un renderizado HD (150 DPI) de la página con los efectos aplicados
    temporalmente para previsualización inmediata.
    """
    doc = fitz.open(input_path)
    if page_index < 0 or page_index >= doc.page_count:
        doc.close()
        raise ValueError("Índice de página fuera de rango")

    page = doc[page_index]
    if rotation_offset != 0:
        page.set_rotation((page.rotation + rotation_offset) % 360)

    pw, ph = int(page.rect.width), int(page.rect.height)

    if annotations:
        apply_annotations_to_page(page, annotations)

    if watermark_text and watermark_text.strip():
        wm_png = _make_text_watermark_png(
            watermark_text.strip(),
            pw, ph,
            angle=watermark_angle,
            opacity=watermark_opacity,
            color_rgb=watermark_color,
            fontsize=watermark_fontsize
        )
        page.insert_image(page.rect, stream=wm_png, overlay=True)

    if stamp_img_path and os.path.exists(stamp_img_path) and stamp_position:
        w_pt, h_pt = 160.0, 70.0
        margin_x, margin_y = 40.0, 40.0
        pos = stamp_position
        if pos == "bottom-right":
            x0 = pw - margin_x - w_pt; y0 = ph - margin_y - h_pt
        elif pos == "bottom-left":
            x0 = margin_x; y0 = ph - margin_y - h_pt
        elif pos == "bottom-center":
            x0 = (pw - w_pt) / 2; y0 = ph - margin_y - h_pt
        elif pos == "top-right":
            x0 = pw - margin_x - w_pt; y0 = margin_y
        elif pos == "top-left":
            x0 = margin_x; y0 = margin_y
        elif pos == "top-center":
            x0 = (pw - w_pt) / 2; y0 = margin_y
        else:
            x0 = (pw - w_pt) / 2; y0 = (ph - h_pt) / 2
        page.insert_image(fitz.Rect(x0, y0, x0 + w_pt, y0 + h_pt), filename=stamp_img_path, overlay=True)

    if numbering_format and numbering_position:
        label = numbering_format.format(page=page_index + 1, total=doc.page_count)
        align_map = {"left": fitz.TEXT_ALIGN_LEFT, "center": fitz.TEXT_ALIGN_CENTER, "right": fitz.TEXT_ALIGN_RIGHT}
        is_top = numbering_position.startswith("top")
        align = align_map.get(numbering_position.split("-")[-1], fitz.TEXT_ALIGN_CENTER)
        margin = 36.0
        box_h = 24.0
        y0 = margin if is_top else ph - margin - box_h
        y1 = margin + box_h if is_top else ph - margin
        rect = fitz.Rect(margin, y0, pw - margin, y1)
        page.insert_textbox(rect, label, fontsize=10, fontname="helv", color=(0.4, 0.4, 0.4), align=align)

    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    png_bytes = pix.tobytes("png")
    doc.close()
    return png_bytes
