"""
Motor de compresión de PDFs usando PyMuPDF (fitz).
Tres niveles de calidad: máxima compresión, recomendada y alta calidad.
"""
import pymupdf as fitz
import os


# Perfiles de compresión
COMPRESSION_PROFILES = {
    "max": {
        "label": "Máxima compresión",
        "description": "Menor tamaño. Ideal para envío por email.",
        "image_quality": 30,
        "image_dpi": 72,
        "deflate": True,
        "garbage": 4,
    },
    "balanced": {
        "label": "Recomendada",
        "description": "Balance óptimo entre tamaño y calidad.",
        "image_quality": 65,
        "image_dpi": 120,
        "deflate": True,
        "garbage": 4,
    },
    "quality": {
        "label": "Alta calidad",
        "description": "Máxima calidad visual. Compresión moderada.",
        "image_quality": 90,
        "image_dpi": 200,
        "deflate": True,
        "garbage": 3,
    },
}


def compress_pdf(
    input_path: str,
    output_path: str,
    profile: str = "balanced",
    progress_callback=None,
    status_callback=None
) -> str:
    """
    Comprime un PDF con el perfil indicado.

    Args:
        input_path: Ruta del PDF original.
        output_path: Ruta de salida.
        profile: 'max', 'balanced' o 'quality'.

    Returns:
        Ruta del archivo comprimido.
    """
    config = COMPRESSION_PROFILES.get(profile, COMPRESSION_PROFILES["balanced"])

    if status_callback:
        status_callback(f"Comprimiendo con perfil: {config['label']}...")

    original_size = os.path.getsize(input_path)
    src_doc = fitz.open(input_path)
    total_pages = src_doc.page_count

    # Crear nuevo documento para re-renderizar imágenes
    out_doc = fitz.open()

    for i in range(total_pages):
        if status_callback and i % 5 == 0:
            status_callback(f"Procesando página {i+1}/{total_pages}...")

        page = src_doc[i]

        # Re-renderizar a un zoom reducido para comprimir imágenes
        dpi = config["image_dpi"]
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        # Crear nueva página con las dimensiones originales
        new_page = out_doc.new_page(width=page.rect.width, height=page.rect.height)

        # Insertar imagen comprimida
        img_rect = new_page.rect
        new_page.insert_image(
            img_rect,
            pixmap=pix,
        )

        pix = None  # Liberar memoria

        if progress_callback:
            progress_callback(int((i + 1) / total_pages * 85))

    src_doc.close()

    if status_callback:
        status_callback("Guardando PDF comprimido...")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    out_doc.save(
        output_path,
        garbage=config["garbage"],
        deflate=config["deflate"],
        deflate_images=True,
        deflate_fonts=True,
    )
    out_doc.close()

    # Calcular reducción
    compressed_size = os.path.getsize(output_path)
    reduction = (1 - compressed_size / original_size) * 100 if original_size > 0 else 0

    if progress_callback:
        progress_callback(100)
    if status_callback:
        status_callback(
            f"✓ Compresión completada. Reducción: {reduction:.1f}% "
            f"({_fmt_size(original_size)} → {_fmt_size(compressed_size)})"
        )

    return output_path


def _fmt_size(size: int) -> str:
    if size < 1024 * 1024:
        return f"{size/1024:.1f} KB"
    return f"{size/(1024*1024):.1f} MB"
