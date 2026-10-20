"""
Motor de edición y visor interactivo de PDFs para PrivatePDF Pro.
Funcionalidades:
  - Renderizado de miniaturas y vistas HD (PyMuPDF + Pillow)
  - Marca de agua (texto rotado con opacidad o imagen PNG transparente)
  - Estampado de firma (imagen o texto en posiciones predefinidas o coordenadas)
  - Numeración de páginas configurable (formatos, alineaciones y márgenes)
  - Manipulación y guardado de páginas (reordenar, eliminar, rotar)
"""

import io
import os
from pathlib import Path
from typing import Callable, Optional
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont


# ──────────────────────────────────────────────────────────────────────────────
# 1. RENDERIZADO DE MINIATURAS Y PÁGINAS HD
# ──────────────────────────────────────────────────────────────────────────────

def render_page_pixmap_bytes(doc: fitz.Document, page_index: int, dpi: int = 72) -> bytes:
    """Renderiza una página de fitz.Document a bytes PNG."""
    if page_index < 0 or page_index >= doc.page_count:
        raise ValueError(f"Índice de página {page_index} fuera de rango.")
    
    page = doc[page_index]
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    return pix.tobytes("png")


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


def render_page_hd(input_path_or_doc, page_index: int, zoom: float = 1.6) -> bytes:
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
    color_rgb: tuple[int, int, int] = (110, 106, 232),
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

    # Buscar fuente disponible en el sistema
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

    # Rotar imagen con antialiasing
    rotated = canvas.rotate(angle, resample=Image.Resampling.BICUBIC)

    # Recortar al tamaño exacto de la página centrado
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
    
    # Escalar según porcentaje del ancho o alto de la página
    max_w = int(page_w * scale)
    max_h = int(page_h * scale)
    src_img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

    # Ajustar opacidad en el canal alfa
    alpha = max(0.0, min(1.0, opacity))
    r, g, b, a = src_img.split()
    a = a.point(lambda p: int(p * alpha))
    src_img.putalpha(a)

    # Crear lienzo transparente del tamaño de página y pegar centrado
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
    color_rgb: tuple[int, int, int] = (110, 106, 232),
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
        status_callback(f"✓ Marca de agua aplicada en {os.path.basename(output_path)}")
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
        status_callback(f"✓ Marca de agua con imagen aplicada: {os.path.basename(output_path)}")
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
    """
    Estampa una imagen de firma o texto en una posición específica de una página.
    Posiciones posibles:
      'bottom-right', 'bottom-left', 'bottom-center',
      'top-right', 'top-left', 'top-center', 'center'
    """
    if status_callback:
        status_callback("Abriendo documento...")
    doc = fitz.open(input_path)
    if target_page < 0 or target_page >= doc.page_count:
        doc.close()
        raise ValueError(f"Página destino {target_page + 1} no válida.")

    page = doc[target_page]
    pw, ph = page.rect.width, page.rect.height

    # Calcular rect de destino según posición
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

    # Insertar imagen si está provista
    if sig_image_path and os.path.exists(sig_image_path):
        if status_callback:
            status_callback("Insertando firma de imagen...")
        page.insert_image(stamp_rect, filename=sig_image_path, overlay=True)

    # Insertar texto si está provisto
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
        status_callback(f"✓ Firma estampada en página {target_page + 1}")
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
    """
    Inserta numeración de páginas en el encabezado o pie de página.
    Alineaciones:
      'bottom-center', 'bottom-right', 'bottom-left',
      'top-center', 'top-right', 'top-left'
    """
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

        # Definir el rectángulo donde se escribirá el texto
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
        status_callback(f"✓ Numeración agregada: {os.path.basename(output_path)}")
    return output_path


# ──────────────────────────────────────────────────────────────────────────────
# 6. ANOTACIONES INTERACTIVAS (Trazos, Formas, Textos)
# ──────────────────────────────────────────────────────────────────────────────

def apply_annotations_to_page(page: fitz.Page, annotations: list[dict]):
    """
    Aplica una lista de anotaciones a una página de PyMuPDF.
    Las coordenadas están normalizadas (0.0 a 1.0) respecto al ancho y alto de la página.
    """
    if not annotations:
        return

    pw = page.rect.width
    ph = page.rect.height

    for ann in annotations:
        ann_type = ann.get("type")
        if ann_type == "pen":
            # Dibujo libre (polyline)
            points = ann.get("points", [])
            color = ann.get("color", (0.43, 0.41, 0.91))
            width = float(ann.get("width", 2.0))
            if len(points) >= 2:
                fitz_pts = [fitz.Point(x * pw, y * ph) for x, y in points]
                page.draw_polyline(fitz_pts, color=color, width=width)
            elif len(points) == 1:
                pt = points[0]
                radius = max(1.0, width / 2.0)
                page.draw_circle(fitz.Point(pt[0] * pw, pt[1] * ph), radius, color=color, fill=color)

        elif ann_type == "line":
            # Línea recta
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            color = ann.get("stroke_color", (0.43, 0.41, 0.91))
            width = float(ann.get("stroke_width", 2.0))
            page.draw_line(fitz.Point(x0 * pw, y0 * ph), fitz.Point(x1 * pw, y1 * ph), color=color, width=width)

        elif ann_type == "rect":
            # Rectángulo
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            rx0, rx1 = min(x0, x1) * pw, max(x0, x1) * pw
            ry0, ry1 = min(y0, y1) * ph, max(y0, y1) * ph
            rect = fitz.Rect(rx0, ry0, rx1, ry1)
            stroke_color = ann.get("stroke_color", (0.43, 0.41, 0.91))
            fill_color = ann.get("fill_color", None)
            width = float(ann.get("stroke_width", 2.0))
            page.draw_rect(rect, color=stroke_color, fill=fill_color, width=width)

        elif ann_type == "circle":
            # Círculo
            x0, y0 = ann.get("start", (0, 0))
            x1, y1 = ann.get("end", (0, 0))
            cx = (x0 + x1) / 2.0 * pw
            cy = (y0 + y1) / 2.0 * ph
            dx = abs(x1 - x0) * pw / 2.0
            dy = abs(y1 - y0) * ph / 2.0
            radius = max(dx, dy)
            stroke_color = ann.get("stroke_color", (0.43, 0.41, 0.91))
            fill_color = ann.get("fill_color", None)
            width = float(ann.get("stroke_width", 2.0))
            page.draw_circle(fitz.Point(cx, cy), radius, color=stroke_color, fill=fill_color, width=width)

        elif ann_type == "text":
            # Cuadro de texto
            x, y = ann.get("pos", (0.1, 0.1))
            text = ann.get("text", "")
            fontsize = float(ann.get("fontsize", 14.0))
            color = ann.get("color", (0.1, 0.1, 0.1))

            w = ann.get("width_norm", 0.4) * pw
            h = ann.get("height_norm", 0.12) * ph
            if w <= 0: w = 220
            if h <= 0: h = fontsize * 3.5

            rect = fitz.Rect(x * pw, y * ph, x * pw + w, y * ph + h)
            page.insert_textbox(rect, text, fontsize=fontsize, color=color, fontname="helv", align=fitz.TEXT_ALIGN_LEFT)


# ──────────────────────────────────────────────────────────────────────────────
# 7. GUARDAR DOCUMENTO REORDENADO / CON PÁGINAS ELIMINADAS, ROTADAS Y ANOTACIONES
# ──────────────────────────────────────────────────────────────────────────────

def save_reordered_document(
    input_path: str,
    output_path: str,
    page_order: list[int],
    rotations: Optional[dict[int, int]] = None,
    annotations_by_page: Optional[dict[int, list[dict]]] = None,
    progress_callback: Optional[Callable] = None,
    status_callback: Optional[Callable] = None
) -> str:
    """
    Crea un nuevo PDF con las páginas en el orden especificado, con rotaciones
    y anotaciones consolidadas permanentemente en el archivo.
    `page_order`: lista de índices originales en el nuevo orden.
    `rotations`: dict con {nuevo_indice: angulo_rotacion_acumulado}
    `annotations_by_page`: dict con {nuevo_indice: [lista_de_anotaciones]}
    """
    if not page_order:
        raise ValueError("El documento debe contener al menos una página.")

    if status_callback:
        status_callback("Reorganizando páginas...")

    src_doc = fitz.open(input_path)
    out_doc = fitz.open()

    total = len(page_order)
    for new_idx, orig_idx in enumerate(page_order):
        out_doc.insert_pdf(src_doc, from_page=orig_idx, to_page=orig_idx)
        page = out_doc[new_idx]

        # Aplicar rotación adicional si existe
        if rotations and new_idx in rotations:
            rot = rotations[new_idx]
            page.set_rotation((page.rotation + rot) % 360)

        # Aplicar anotaciones interactivas si existen
        if annotations_by_page and new_idx in annotations_by_page:
            apply_annotations_to_page(page, annotations_by_page[new_idx])

        if progress_callback:
            progress_callback(int((new_idx + 1) / total * 85))

    src_doc.close()

    if status_callback:
        status_callback("Guardando nuevo documento...")
    out_doc.save(output_path, garbage=4, deflate=True)
    out_doc.close()

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(f"Documento guardado con éxito: {os.path.basename(output_path)}")
    return output_path


# ──────────────────────────────────────────────────────────────────────────────
# 8. GENERACIÓN DE VISTA PREVIA TEMPORAL EN MEMORIA (Para la UI en tiempo real)
# ──────────────────────────────────────────────────────────────────────────────

def generate_live_preview(
    input_path: str,
    page_index: int,
    watermark_text: Optional[str] = None,
    watermark_opacity: float = 0.3,
    watermark_angle: int = 45,
    watermark_color: tuple[int, int, int] = (110, 106, 232),
    watermark_fontsize: int = 48,
    stamp_img_path: Optional[str] = None,
    stamp_position: Optional[str] = None,
    numbering_format: Optional[str] = None,
    numbering_position: Optional[str] = None,
    rotation_offset: int = 0,
    annotations: Optional[list[dict]] = None
) -> bytes:
    """
    Genera en memoria un renderizado HD de la página con los efectos aplicados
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

    # 1. Anotaciones interactivas
    if annotations:
        apply_annotations_to_page(page, annotations)

    # 2. Marca de agua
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

    # 3. Firma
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

    # 4. Numeración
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

    mat = fitz.Matrix(1.5, 1.5)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    png_bytes = pix.tobytes("png")
    doc.close()
    return png_bytes

