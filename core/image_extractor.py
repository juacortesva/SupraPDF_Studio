"""
Módulo de Extracción de Imágenes Embebidas para SupraPDF Studio (v1.1.0 Onyx).
Extrae todas las fotos, figuras y gráficos incrustados en su calidad original sin
rasterizar el documento PDF, con soporte para normalización cromática y compresión opcional en ZIP.
"""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from PIL import Image, ImageOps

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None


def normalize_image_colors(
    image_bytes: bytes,
    ext: str,
    doc: Optional[fitz.Document] = None,
    xref: int = 0
) -> Tuple[bytes, str]:
    """
    Normaliza el espacio de color de la imagen extraída:
      - Convierte espacios CMYK a RGB estándar.
      - Corrige inversiones de paleta o máscaras con '/Decode [1 0]'.
    Retorna la tupla (bytes_normalizados, extensión_final).
    """
    clean_ext = ext.lower().lstrip(".")
    try:
        with Image.open(io.BytesIO(image_bytes)) as pil_img:
            needs_conversion = False

            # 1. Corrección de CMYK -> RGB
            if pil_img.mode == "CMYK":
                pil_img = pil_img.convert("RGB")
                clean_ext = "png"
                needs_conversion = True

            # 2. Corrección de inversión de bits / paleta (/Decode [1 0])
            if doc is not None and xref > 0:
                try:
                    decode_key = doc.xref_get_key(xref, "Decode")
                    if decode_key and len(decode_key) > 1 and ("[1 0]" in decode_key[1] or "[1, 0]" in decode_key[1]):
                        if pil_img.mode in ("1", "L", "RGB"):
                            pil_img = ImageOps.invert(pil_img)
                            needs_conversion = True
                except Exception:
                    pass

            if needs_conversion:
                buf = io.BytesIO()
                fmt = "PNG" if clean_ext in ("png", "webp") else "JPEG"
                pil_img.save(buf, format=fmt)
                return buf.getvalue(), clean_ext
    except Exception:
        pass

    return image_bytes, clean_ext


def extract_images_from_pdf(
    input_path: str,
    output_dir: str,
    create_zip: bool = False,
    progress_callback: Optional[Callable[[int], None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
) -> List[str]:
    """
    Extrae todas las imágenes embebidas de un PDF a una carpeta de destino.

    Parámetros:
      - input_path: Ruta del documento PDF de origen.
      - output_dir: Carpeta donde se guardarán las imágenes extraídas.
      - create_zip: Si es True, comprime todas las imágenes extraídas en un .zip en output_dir.
      - progress_callback: Función para reportar porcentaje de avance (0-100).
      - status_callback: Función para reportar mensajes descriptivos de estado.

    Retorna:
      Lista de rutas absolutas de las imágenes extraídas.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) no está disponible en el entorno.")

    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Archivo de entrada no encontrado: '{input_path}'")

    os.makedirs(output_dir, exist_ok=True)
    stem = Path(input_path).stem
    saved_images: List[str] = []

    doc = fitz.open(input_path)
    try:
        total_pages = len(doc)
        if total_pages == 0:
            if status_callback:
                status_callback("El documento PDF está vacío (0 páginas).")
            return []

        if status_callback:
            status_callback(f"Inspeccionando {total_pages} página(s) para extraer imágenes...")

        for p_idx in range(total_pages):
            page_num = p_idx + 1
            if status_callback:
                status_callback(f"Extrayendo imágenes: página {page_num} de {total_pages}...")

            if progress_callback:
                pct = int((p_idx / total_pages) * 85)
                try:
                    progress_callback(pct)
                except TypeError:
                    progress_callback(pct, f"Página {page_num}/{total_pages}")

            page = doc[p_idx]
            image_list = page.get_images(full=True)

            img_idx_in_page = 0
            for img_info in image_list:
                xref = img_info[0]
                try:
                    base_img = doc.extract_image(xref)
                    if not base_img:
                        continue

                    raw_bytes = base_img.get("image")
                    raw_ext = base_img.get("ext", "png")
                    if not raw_bytes:
                        continue

                    # Normalización segura de espacio de color
                    clean_bytes, clean_ext = normalize_image_colors(raw_bytes, raw_ext, doc=doc, xref=xref)

                    img_idx_in_page += 1
                    file_name = f"{stem}_p{page_num}_{img_idx_in_page}.{clean_ext}"
                    out_path = os.path.join(output_dir, file_name)

                    # Si el archivo ya existe por duplicidad de nombre, usar sufijo
                    dup_counter = 1
                    while os.path.exists(out_path):
                        file_name = f"{stem}_p{page_num}_{img_idx_in_page}_{dup_counter}.{clean_ext}"
                        out_path = os.path.join(output_dir, file_name)
                        dup_counter += 1

                    with open(out_path, "wb") as f_out:
                        f_out.write(clean_bytes)

                    saved_images.append(os.path.abspath(out_path))
                except Exception:
                    continue

        # Generar archivo ZIP opcional si se solicitaron y se encontraron imágenes
        if create_zip and saved_images:
            zip_filename = f"{stem}_imagenes.zip"
            zip_path = os.path.join(output_dir, zip_filename)
            try:
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for img_p in saved_images:
                        zf.write(img_p, arcname=os.path.basename(img_p))
            except Exception:
                pass

        if progress_callback:
            try:
                progress_callback(100)
            except TypeError:
                progress_callback(100, "Extracción completada.")

        if status_callback:
            if saved_images:
                zip_note = " (y comprimidas en .zip)" if create_zip else ""
                status_callback(f"Extracción finalizada: {len(saved_images)} imágenes extraídas{zip_note} en {output_dir}")
            else:
                status_callback("No se encontraron imágenes incrustadas en este documento.")

        return saved_images

    finally:
        doc.close()
