"""
Motor de compresión quirúrgica de PDFs usando PyMuPDF (fitz) y Pillow.
Recomprime selectivamente imágenes XObject rasterizadas sin destruir trazados vectoriales,
tablas ni texto seleccionable.
Incluye guardarraíl irrompible de tamaño: el archivo de salida nunca superará el original.
"""
from __future__ import annotations

import io
import os
import shutil
import tempfile
from typing import Callable, Optional

from PIL import Image, ImageOps
import pymupdf as fitz


def _extract_safe_pil_image(doc: fitz.Document, xref: int, extracted: dict) -> tuple[Image.Image, bool]:
    """
    Extrae un XObject de imagen respetando espacios de color en escala de grises,
    imágenes monocromáticas de 1 bit y la matriz /Decode [1 0] para evitar
    inversión de colores (efecto negativo).

    Retorna:
        (pil_image_rgb, is_monochrome_1bit)
    """
    bpc = int(extracted.get("bpc") or 8)
    bpc_key = doc.xref_get_key(xref, "BitsPerComponent")
    if bpc_key and bpc_key[0] == "int":
        try:
            bpc = int(bpc_key[1])
        except ValueError:
            pass
    is_mono_1bit = bpc == 1

    pix = fitz.Pixmap(doc, xref)
    if pix.alpha:
        pix = fitz.Pixmap(pix, 0)

    is_gray = (pix.n == 1) or (
        pix.colorspace is not None and pix.colorspace.name == fitz.csGRAY.name
    )
    if is_gray or pix.n != 3:
        pix_rgb = fitz.Pixmap(fitz.csRGB, pix)
    else:
        pix_rgb = pix

    pil_img = Image.frombytes("RGB", [pix_rgb.width, pix_rgb.height], pix_rgb.samples)

    # Verificar matriz /Decode [1 0] en el diccionario del XObject
    _, decode_val = doc.xref_get_key(xref, "Decode")
    if decode_val and "1" in decode_val and "0" in decode_val:
        tokens = [
            t for t in decode_val.replace("[", " ").replace("]", " ").split() if t
        ]
        try:
            if len(tokens) >= 2 and float(tokens[0]) > float(tokens[1]):
                w, h = pil_img.size
                if w > 0 and h > 0:
                    corners = [
                        pil_img.getpixel((0, 0)),
                        pil_img.getpixel((w - 1, 0)),
                        pil_img.getpixel((0, h - 1)),
                        pil_img.getpixel((w - 1, h - 1)),
                    ]
                    avg_lum = sum((c[0] + c[1] + c[2]) / 3.0 for c in corners) / 4.0
                    if avg_lum < 128.0:
                        pil_img = ImageOps.invert(pil_img)
        except ValueError:
            pass

    return pil_img, is_mono_1bit


# Perfiles de compresión configurables
COMPRESSION_PROFILES = {
    "max": {
        "label": "Máxima compresión",
        "description": "Menor tamaño. Ideal para envío por email.",
        "image_quality": 45,
        "image_dpi": 72,
        "max_dim": 800,
        "deflate": True,
        "garbage": 4,
    },
    "balanced": {
        "label": "Recomendada",
        "description": "Balance óptimo entre tamaño y calidad.",
        "image_quality": 65,
        "image_dpi": 110,
        "max_dim": 1250,
        "deflate": True,
        "garbage": 4,
    },
    "quality": {
        "label": "Alta calidad",
        "description": "Máxima calidad visual. Compresión moderada.",
        "image_quality": 80,
        "image_dpi": 150,
        "max_dim": 1800,
        "deflate": True,
        "garbage": 4,
    },
}

# Alias para flexibilidad con NLU y distintas interfaces
_PROFILE_ALIASES = {
    "high": "max",
    "extreme": "max",
    "medium": "balanced",
    "normal": "balanced",
    "low": "quality",
    "lossless": "quality",
}


def _resolve_profile(profile_name: str) -> dict:
    key = profile_name.lower().strip()
    key = _PROFILE_ALIASES.get(key, key)
    return COMPRESSION_PROFILES.get(key, COMPRESSION_PROFILES["balanced"])


def compress_pdf(
    input_path: str,
    output_path: str,
    profile: str = "balanced",
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    Comprime un PDF optimizando streams de imágenes XObject y aplicando deflación.
    
    Preserva intactos: texto seleccionable, fuentes incrustadas, vectores, formularios y marcas.
    Si el resultado comprimido no reduce el tamaño original, el guardarraíl preserva el
    archivo original sin provocar inflación jamás.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta del archivo resultante.
        profile: 'max'/'high', 'balanced'/'medium', o 'quality'/'low'.
        progress_callback: Función receptora de porcentaje (0-100).
        status_callback: Función receptora de mensajes de estado.

    Returns:
        Ruta del archivo comprimido garantizado.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Archivo de entrada no encontrado: '{input_path}'")

    config = _resolve_profile(profile)
    original_size = os.path.getsize(input_path)

    if status_callback:
        status_callback(f"Iniciando compresión con perfil '{config['label']}'...")

    doc = fitz.open(input_path)
    total_pages = doc.page_count

    # 1. Mapear todas las imágenes XObject únicas del documento
    xref_to_page = {}
    for p_idx in range(total_pages):
        page = doc[p_idx]
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            if xref > 0 and xref not in xref_to_page:
                xref_to_page[xref] = page

    total_images = len(xref_to_page)
    img_idx = 0

    # 2. Recomprimir selectivamente cada XObject
    for xref, page in xref_to_page.items():
        img_idx += 1
        if status_callback and total_images > 0:
            status_callback(f"Optimizando imagen {img_idx}/{total_images}...")

        try:
            extracted = doc.extract_image(xref)
            if not extracted or "image" not in extracted:
                continue

            raw_bytes = extracted["image"]
            orig_len = len(raw_bytes)

            # Omitir imágenes minúsculas o máscaras decorativas (< 1 KB)
            if orig_len < 1024:
                continue

            pil_img, is_mono_1bit = _extract_safe_pil_image(doc, xref, extracted)

            # Downsampling con filtro Lanczos si supera la dimensión máxima del perfil
            max_dim = config["max_dim"]
            orig_w, orig_h = pil_img.size
            if max(orig_w, orig_h) > max_dim:
                scale = max_dim / float(max(orig_w, orig_h))
                new_w = max(1, int(orig_w * scale))
                new_h = max(1, int(orig_h * scale))
                pil_img = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)

            buf = io.BytesIO()
            if is_mono_1bit:
                # Regla estricta: conservar imágenes de línea pura monocromática (1-bit)
                # en formato FlateDecode / PNG sin pérdida y sin invertir su paleta.
                mono_out = pil_img.convert("L").point(lambda p: 255 if p >= 128 else 0, mode="1")
                mono_out.save(buf, format="PNG", optimize=True)
            else:
                # Codificación JPEG en memoria con espacio RGB normalizado
                pil_img.save(
                    buf,
                    format="JPEG",
                    quality=config["image_quality"],
                    optimize=True,
                    progressive=True,
                )
            new_bytes = buf.getvalue()

            # REGLA DE ORO: Solo reemplazar si los bytes nuevos son estrictamente menores
            if len(new_bytes) < orig_len:
                page.replace_image(xref, stream=new_bytes)

        except Exception:
            # Si una imagen particular falla al decodificar, continuar con las demás
            pass

        if progress_callback and total_images > 0:
            progress_callback(int((img_idx / total_images) * 70))

    if status_callback:
        status_callback("Aplicando deflación de streams y depuración de objetos...")

    # 3. Guardar en archivo temporal para verificar el guardarraíl de tamaño
    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)

    temp_fd, temp_file_path = tempfile.mkstemp(suffix=".pdf", dir=out_dir)
    os.close(temp_fd)

    try:
        doc.save(
            temp_file_path,
            garbage=config["garbage"],
            clean=True,
            deflate=config["deflate"],
            deflate_images=True,
            deflate_fonts=True,
        )
    finally:
        doc.close()

    if progress_callback:
        progress_callback(90)

    # 4. GUARDARRAÍL IRROMPIBLE: El archivo de salida NUNCA debe ser mayor que el original
    compressed_size = os.path.getsize(temp_file_path)
    final_size = compressed_size

    if compressed_size >= original_size:
        # La compresión o deflación aumentó el tamaño (ej. PDF previamente hiper-optimizado):
        # Descartar temporal y copiar el archivo original directamente
        try:
            os.remove(temp_file_path)
        except OSError:
            pass
        if os.path.abspath(input_path) != os.path.abspath(output_path):
            shutil.copy2(input_path, output_path)
        final_size = original_size
        reduction = 0.0
    else:
        # El archivo comprimido es menor: sustituir de forma atómica
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except OSError:
                pass
        shutil.move(temp_file_path, output_path)
        reduction = (1 - final_size / original_size) * 100 if original_size > 0 else 0.0

    if progress_callback:
        progress_callback(100)

    if status_callback:
        status_callback(
            f"✓ Compresión completada. Reducción: {reduction:.1f}% "
            f"({_fmt_size(original_size)} → {_fmt_size(final_size)})"
        )

    return output_path


def _fmt_size(size: int) -> str:
    if size < 1024 * 1024:
        return f"{size/1024:.1f} KB"
    return f"{size/(1024*1024):.1f} MB"
