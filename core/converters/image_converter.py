"""
Módulo de Conversión Bidireccional entre Imágenes y PDF para SupraPDF Studio (v1.1.0).
Aprovecha PageGeometryConfig para dimensiones canónicas y márgenes, utiliza img2pdf para
conversión directa sin pérdida de JPEG y Pillow para normalización multiformato (PNG, WEBP, TIFF, BMP).
"""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import List, Optional, Tuple, Union

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

import img2pdf
from PIL import Image, ImageOps

from core.geometry import PageGeometryConfig, PageOrientation, PageSize
from utils.helpers import get_unique_output_path


SUPPORTED_INPUT_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif", ".gif"
}

SUPPORTED_OUTPUT_FORMATS = {"png", "jpg", "jpeg", "webp"}


def is_pure_jpeg(image_path: str) -> bool:
    """
    Determina si un archivo de imagen es un JPEG estándar válido que no requiere
    transposición EXIF ni normalización de canal alfa.
    """
    ext = os.path.splitext(image_path)[1].lower()
    if ext not in {".jpg", ".jpeg"}:
        return False

    try:
        with Image.open(image_path) as img:
            if img.format != "JPEG":
                return False
            # Modos válidos directos en JPEG
            if img.mode not in ("RGB", "L"):
                return False
            # Verificar si requiere rotación EXIF
            exif = img.getexif()
            orientation = exif.get(0x0112)  # Orientation tag
            if orientation and orientation != 1:
                return False
            # Validar dimensiones
            if img.width <= 0 or img.height <= 0:
                return False
            return True
    except Exception:
        return False


def normalize_image_to_jpeg_bytes(image_path: str, quality: int = 90) -> bytes:
    """
    Abre cualquier imagen soportada (PNG con canal alfa, WEBP, TIFF, BMP),
    aplica corrección de orientación EXIF, compone sobre lienzo blanco si tiene transparencia
    y retorna los bytes serializados en formato JPEG optimizado.
    """
    try:
        with Image.open(image_path) as raw_img:
            # 1. Validar dimensiones reales
            if raw_img.width <= 0 or raw_img.height <= 0:
                raise ValueError(f"La imagen '{image_path}' tiene dimensiones inválidas (0 píxeles).")

            # 2. Corregir rotación EXIF
            img = ImageOps.exif_transpose(raw_img)

            # 3. Normalizar canal alfa y espacio de color
            if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                if img.mode != "RGBA":
                    img = img.convert("RGBA")
                # Crear lienzo de fondo blanco sólido
                background = Image.new("RGB", img.size, (255, 255, 255))
                # Componer utilizando el canal alfa como máscara
                background.paste(img, mask=img.split()[3])
                final_img = background
            elif img.mode != "RGB":
                final_img = img.convert("RGB")
            else:
                final_img = img

            # 4. Guardar en buffer en memoria como JPEG
            buffer = io.BytesIO()
            final_img.save(buffer, format="JPEG", quality=quality, optimize=True)
            return buffer.getvalue()

    except (IOError, SyntaxError) as e:
        raise ValueError(f"Archivo de imagen corrupto o ilegible '{image_path}': {e}") from e


def images_to_pdf(
    image_paths: List[str],
    output_pdf: str,
    geometry: Optional[PageGeometryConfig] = None,
    quality: int = 90
) -> str:
    """
    Convierte una secuencia de imágenes en un documento PDF consolidado.
    - Para secuencias de imágenes puramente JPEG sin rotación, utiliza img2pdf directamente
      (passthrough byte a byte a máxima velocidad sin recompresión).
    - Para imágenes mixtas o con transparencia (PNG, WEBP, TIFF, BMP), las normaliza mediante Pillow.
    - Respeta estrictamente el tamaño de página, orientación y márgenes de PageGeometryConfig.
    """
    if not image_paths:
        raise ValueError("La lista de imágenes a convertir no puede estar vacía.")

    # 1. Validar existencia y tamaño de cada archivo
    for path in image_paths:
        if not os.path.exists(path):
            raise FileNotFoundError(f"No se encontró el archivo de imagen: '{path}'")
        if os.path.getsize(path) == 0:
            raise ValueError(f"El archivo de imagen está vacío (0 bytes): '{path}'")

    # 2. Configurar geometría de página (por defecto A4 Portrait)
    geom = geometry or PageGeometryConfig(size=PageSize.A4, orientation=PageOrientation.PORTRAIT)
    layout_fun = geom.to_img2pdf_layout()

    # 3. Detectar si todos los archivos son JPEG puros
    all_pure = all(is_pure_jpeg(p) for p in image_paths)

    if all_pure:
        # Passthrough directo con img2pdf
        pdf_bytes = img2pdf.convert(image_paths, layout_fun=layout_fun)
    else:
        # Normalizar imágenes heterogéneas a secuencias de bytes JPEG compatibles
        normalized_inputs: List[bytes] = []
        for path in image_paths:
            if is_pure_jpeg(path):
                with open(path, "rb") as f:
                    normalized_inputs.append(f.read())
            else:
                normalized_inputs.append(normalize_image_to_jpeg_bytes(path, quality=quality))

        pdf_bytes = img2pdf.convert(normalized_inputs, layout_fun=layout_fun)

    # 4. Escribir archivo PDF en disco (evitando sobrescritura accidental)
    final_output_pdf = get_unique_output_path(output_pdf)
    out_dir = os.path.dirname(os.path.abspath(final_output_pdf))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with open(final_output_pdf, "wb") as f:
        f.write(pdf_bytes)

    return os.path.abspath(final_output_pdf)


def pdf_to_images(
    pdf_path: str,
    output_dir: str,
    base_name: str = "page",
    dpi: int = 150,
    image_format: str = "png",
    page_range: Optional[List[int]] = None
) -> List[str]:
    """
    Renderiza páginas de un documento PDF a archivos de imagen individuales.
    - Utiliza PyMuPDF para rasterización de alto rendimiento según el factor de zoom DPI.
    - Soporta formatos 'png', 'jpg'/'jpeg' y 'webp'.
    - Permite filtrar un subconjunto de páginas mediante page_range (soporta índices 1-based y 0-based).
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"No se encontró el archivo PDF: '{pdf_path}'")

    if dpi <= 0:
        raise ValueError(f"El DPI debe ser mayor a 0, recibido: {dpi}")

    fmt = image_format.lower().lstrip(".")
    if fmt == "jpeg":
        fmt = "jpg"
    if fmt not in {"png", "jpg", "webp"}:
        raise ValueError(
            f"Formato de imagen '{image_format}' no soportado. Formatos válidos: {', '.join(sorted(SUPPORTED_OUTPUT_FORMATS))}"
        )

    os.makedirs(output_dir, exist_ok=True)

    doc = fitz.open(pdf_path)
    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError(f"El documento PDF '{pdf_path}' no contiene páginas.")

        # Resolver índices de páginas a procesar
        if page_range is None:
            indices = list(range(total_pages))
        else:
            # Si el rango es 1-based (mínimo >= 1 y no contiene 0), convertir a 0-based
            if all(p >= 1 for p in page_range) and 0 not in page_range:
                indices = [p - 1 for p in page_range if 1 <= p <= total_pages]
            else:
                indices = [p for p in page_range if 0 <= p < total_pages]

        if not indices:
            raise ValueError("El rango de páginas especificado no contiene páginas válidas en este documento.")

        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        generated_files: List[str] = []

        for p_idx in indices:
            page = doc.load_page(p_idx)
            out_filename = f"{base_name}_{p_idx + 1:03d}.{fmt}"
            out_path = get_unique_output_path(os.path.join(output_dir, out_filename))

            if fmt == "png":
                # Renderizar con canal alfa
                pix = page.get_pixmap(matrix=matrix, alpha=True)
                pix.save(out_path)
            elif fmt == "jpg":
                # Renderizar sin canal alfa para compatibilidad JPEG
                pix = page.get_pixmap(matrix=matrix, alpha=False)
                pix.save(out_path)
            elif fmt == "webp":
                # Renderizar pixmap y guardar a través de Pillow
                pix = page.get_pixmap(matrix=matrix, alpha=True)
                mode = "RGBA" if pix.alpha else "RGB"
                pil_img = Image.frombytes(mode, (pix.width, pix.height), pix.samples)
                pil_img.save(out_path, format="WEBP")

            generated_files.append(os.path.abspath(out_path))

        return generated_files

    finally:
        doc.close()
