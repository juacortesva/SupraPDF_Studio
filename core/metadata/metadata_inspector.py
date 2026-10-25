"""
Motor de Inspección Forense, Edición y Sanitización de Metadatos PDF para SupraPDF Studio (v1.1.0 Onyx).
Implementa DEC-011 (Alternativa A: pikepdf nativo QPDF + PyMuPDF para lectura forense).
Permite auditar el diccionario /Info, flujos XML XMP, versión de especificación,
permisos, fuentes, imágenes y ejecutar una purga y sanitización 100% destructiva.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Set

import pikepdf

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None


STANDARD_INFO_KEYS = [
    "/Title", "/Author", "/Subject", "/Keywords",
    "/Creator", "/Producer", "/CreationDate", "/ModDate"
]


def _clean_str(val: Any) -> str:
    """Convierte un valor de objeto pikepdf (String, Name, etc.) a string limpio de Python."""
    if val is None:
        return ""
    s = str(val)
    # Si viene con comillas de representación tipo pikepdf.String("...")
    if s.startswith('pikepdf.String("') and s.endswith('")'):
        s = s[16:-2]
    return s.strip()


def inspect_metadata(pdf_path: str) -> Dict[str, Any]:
    """
    Realiza una auditoría forense exhaustiva de metadatos sobre un archivo PDF:
    - Diccionario estándar /Info (Título, Autor, Asunto, Productor, etc.)
    - Metadatos estructurados XML XMP
    - Especificaciones técnicas: versión PDF, cifrado, permisos, fuentes e imágenes.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Archivo PDF no encontrado: '{pdf_path}'")

    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")

    info_dict: Dict[str, str] = {}
    xmp_raw: Optional[str] = None
    xmp_fields: Dict[str, Any] = {}
    pdf_version: str = "1.4"
    is_encrypted: bool = False
    permissions: Dict[str, bool] = {
        "can_print": True,
        "can_copy": True,
        "can_modify": True,
        "can_annotate": True
    }

    # 1. Inspección de bajo nivel con pikepdf (QPDF)
    with pikepdf.Pdf.open(pdf_path) as pdf:
        pdf_version = str(pdf.pdf_version)
        is_encrypted = bool(pdf.is_encrypted)

        # Diccionario /Info
        if pdf.docinfo is not None:
            for k in STANDARD_INFO_KEYS:
                if k in pdf.docinfo:
                    clean_key = k.lstrip("/")
                    info_dict[clean_key] = _clean_str(pdf.docinfo[k])

            # Recoger claves adicionales no estándar en /Info
            for k, v in pdf.docinfo.items():
                clean_k = str(k).lstrip("/")
                if clean_k not in info_dict:
                    info_dict[clean_k] = _clean_str(v)

        # Permisos
        if hasattr(pdf, "allow") and pdf.allow is not None:
            try:
                permissions = {
                    "can_print": bool(pdf.allow.print_highres or pdf.allow.print_lowres),
                    "can_copy": bool(pdf.allow.extract),
                    "can_modify": bool(pdf.allow.modify_other),
                    "can_annotate": bool(pdf.allow.modify_annotation)
                }
            except Exception:
                pass

        # Metadatos XMP
        if "/Metadata" in pdf.Root:
            try:
                xmp_stream = pdf.Root["/Metadata"]
                xmp_raw = bytes(xmp_stream.read_bytes()).decode("utf-8", errors="replace")
                with pdf.open_metadata() as meta:
                    for k in meta.keys():
                        xmp_fields[str(k)] = str(meta[k])
            except Exception:
                pass

    # 2. Inspección de fuentes, imágenes y cajas de página con PyMuPDF
    doc = fitz.open(pdf_path)
    embedded_fonts: List[Dict[str, Any]] = []
    seen_fonts: Set[str] = set()
    unique_image_xrefs: Set[int] = set()
    pages_count = len(doc)
    page_boxes: List[Dict[str, float]] = []

    try:
        for p_idx in range(pages_count):
            page = doc.load_page(p_idx)

            # Cajas de página
            rect = page.rect
            page_boxes.append({
                "page": p_idx + 1,
                "width": round(rect.width, 2),
                "height": round(rect.height, 2)
            })

            # Fuentes de la página
            for font_item in page.get_fonts():
                # Formato: (xref, ext, type, basefont, name, encoding)
                basefont = font_item[3]
                ext = font_item[1]
                font_type = font_item[2]
                if basefont not in seen_fonts:
                    seen_fonts.add(basefont)
                    embedded_fonts.append({
                        "name": basefont,
                        "type": font_type,
                        "is_embedded": (ext != "n/a")
                    })

            # Imágenes de la página
            for img_item in page.get_images():
                xref = img_item[0]
                unique_image_xrefs.add(xref)

    finally:
        doc.close()

    return {
        "file_path": os.path.abspath(pdf_path),
        "file_size_bytes": os.path.getsize(pdf_path),
        "pdf_version": pdf_version,
        "is_encrypted": is_encrypted,
        "permissions": permissions,
        "info": info_dict,
        "has_xmp": bool(xmp_raw),
        "xmp_fields": xmp_fields,
        "pages_count": pages_count,
        "fonts_count": len(embedded_fonts),
        "fonts": embedded_fonts,
        "images_count": len(unique_image_xrefs),
        "page_boxes": page_boxes
    }


def update_metadata(
    pdf_path: str,
    output_pdf: str,
    new_metadata: Dict[str, Any]
) -> str:
    """
    Actualiza campos específicos en el diccionario /Info del PDF y sincroniza
    el paquete de metadatos XML XMP.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Archivo PDF no encontrado: '{pdf_path}'")

    out_dir = os.path.dirname(os.path.abspath(output_pdf))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with pikepdf.Pdf.open(pdf_path) as pdf:
        # Asegurar diccionario docinfo
        if pdf.docinfo is None:
            pdf.trailer["/Info"] = pdf.make_indirect({})

        for k, v in new_metadata.items():
            key = k if k.startswith("/") else f"/{k}"
            pdf.docinfo[key] = str(v)

        # Sincronización transparente con XMP
        try:
            with pdf.open_metadata() as xmp_meta:
                if "/Title" in pdf.docinfo:
                    xmp_meta["dc:title"] = str(pdf.docinfo["/Title"])
                if "/Author" in pdf.docinfo:
                    xmp_meta["dc:creator"] = [str(pdf.docinfo["/Author"])]
                if "/Subject" in pdf.docinfo:
                    xmp_meta["dc:description"] = str(pdf.docinfo["/Subject"])
        except Exception:
            pass

        pdf.save(output_pdf)

    return os.path.abspath(output_pdf)


def sanitize_metadata(
    pdf_path: str,
    output_pdf: str
) -> Dict[str, Any]:
    """
    Ejecuta una sanitización forense completa y destructiva:
    - Purga la totalidad del diccionario /Info (Título, Autor, Asunto, etc.).
    - Elimina flujos de metadatos XML XMP.
    - Elimina marcas de software productor (/Producer, /Creator) y piezas privadas de aplicación (/PieceInfo).
    - Elimina miniaturas embebidas (/Thumb).
    - Re-empaqueta con compresión de flujos de objetos QPDF.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Archivo PDF no encontrado: '{pdf_path}'")

    out_dir = os.path.dirname(os.path.abspath(output_pdf))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    removed_keys: List[str] = []
    xmp_purged: bool = False

    with pikepdf.Pdf.open(pdf_path) as pdf:
        # 1. Purgar diccionario /Info
        if pdf.docinfo is not None:
            for k in list(pdf.docinfo.keys()):
                clean_k = str(k).lstrip("/")
                removed_keys.append(clean_k)
                del pdf.docinfo[k]

        # 2. Eliminar flujo XML XMP de la raíz
        if "/Metadata" in pdf.Root:
            del pdf.Root["/Metadata"]
            xmp_purged = True

        # 3. Eliminar datos privados de aplicación (/PieceInfo)
        if "/PieceInfo" in pdf.Root:
            del pdf.Root["/PieceInfo"]

        # 4. Eliminar miniaturas y PieceInfo de cada página
        for page in pdf.pages:
            if "/Thumb" in page:
                del page["/Thumb"]
            if "/PieceInfo" in page:
                del page["/PieceInfo"]

        # 5. Guardar re-generando flujos limpios de objetos
        pdf.save(
            output_pdf,
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            linearize=False
        )

    return {
        "sanitized": True,
        "removed_fields": sorted(removed_keys),
        "xmp_purged": xmp_purged,
        "output_pdf": os.path.abspath(output_pdf)
    }
