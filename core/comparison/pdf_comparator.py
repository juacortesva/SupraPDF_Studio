"""
Motor de Comparación de Documentos PDF para SupraPDF Studio (v1.1.0 Onyx).
Implementa DEC-005 (Alternativa B: PyMuPDF nativo + NumPy/pixmaps, sin dependencia de OpenCV).
Compara documentos a nivel estructural, textual (difflib) y visual de píxeles (NumPy),
generando opcionalmente un informe visual de diferencias.
"""

from __future__ import annotations

import difflib
import io
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None


def compare_pdfs(
    pdf_path_a: str,
    pdf_path_b: str,
    output_diff_pdf: Optional[str] = None,
    dpi: int = 150
) -> Dict[str, Any]:
    """
    Compara dos documentos PDF a nivel estructural, textual y visual.
    
    Parámetros:
      - pdf_path_a: Ruta del primer PDF (documento base/original).
      - pdf_path_b: Ruta del segundo PDF (documento modificado/revisado).
      - output_diff_pdf: Ruta opcional donde guardar el PDF con diferencias visuales resaltadas.
      - dpi: Resolución en puntos por pulgada para la comparación visual (predeterminado 150 DPI).
      
    Retorna un diccionario estructurado con métricas de similitud y resumen página por página.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF no está disponible en el entorno.")

    if not os.path.exists(pdf_path_a):
        raise FileNotFoundError(f"No se encontró el documento A: '{pdf_path_a}'")
    if not os.path.exists(pdf_path_b):
        raise FileNotFoundError(f"No se encontró el documento B: '{pdf_path_b}'")

    doc_a = fitz.open(pdf_path_a)
    doc_b = fitz.open(pdf_path_b)

    try:
        pages_a = len(doc_a)
        pages_b = len(doc_b)

        if pages_a == 0 or pages_b == 0:
            raise ValueError("Uno o ambos documentos PDF no contienen páginas.")

        max_pages = max(pages_a, pages_b)
        min_pages = min(pages_a, pages_b)

        # 1. Comparación estructural
        structural_match = (pages_a == pages_b)
        for i in range(min_pages):
            rect_a = doc_a[i].rect
            rect_b = doc_b[i].rect
            if abs(rect_a.width - rect_b.width) > 1.0 or abs(rect_a.height - rect_b.height) > 1.0:
                structural_match = False
            if doc_a[i].rotation != doc_b[i].rotation:
                structural_match = False

        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)

        page_diffs: List[Dict[str, Any]] = []
        diff_doc = fitz.open() if output_diff_pdf else None

        # 2. Comparación página a página
        for i in range(max_pages):
            page_num = i + 1
            has_a = i < pages_a
            has_b = i < pages_b

            if has_a and has_b:
                page_a = doc_a[i]
                page_b = doc_b[i]

                # Comparación textual
                text_a = page_a.get_text()
                text_b = page_b.get_text()

                sm = difflib.SequenceMatcher(None, text_a, text_b)
                text_similarity = round(sm.ratio(), 4)
                text_differs = (text_similarity < 0.999)

                # Comparación visual con pixmaps y NumPy
                pix_a = page_a.get_pixmap(matrix=matrix, alpha=False)
                pix_b = page_b.get_pixmap(matrix=matrix, alpha=False)

                if pix_a.width == pix_b.width and pix_a.height == pix_b.height:
                    arr_a = np.frombuffer(pix_a.samples, dtype=np.uint8).reshape((pix_a.height, pix_a.width, 3))
                    arr_b = np.frombuffer(pix_b.samples, dtype=np.uint8).reshape((pix_b.height, pix_b.width, 3))

                    # Diferencia absoluta con tolerancia de 10 niveles para evitar falsos positivos
                    abs_diff = np.abs(arr_a.astype(np.int16) - arr_b.astype(np.int16))
                    diff_mask = np.any(abs_diff > 10, axis=-1)

                    divergent_pixels = int(np.count_nonzero(diff_mask))
                    total_pixels = int(pix_a.width * pix_a.height)
                    vis_diff_pct = round((divergent_pixels / total_pixels) * 100.0, 2)

                    if output_diff_pdf and diff_doc is not None:
                        # Generar imagen de diff visual
                        diff_rgb = np.copy(arr_a)
                        # Atenuar píxeles idénticos
                        diff_rgb[~diff_mask] = (arr_a[~diff_mask].astype(np.uint16) * 3 // 4).astype(np.uint8)
                        # Destacar píxeles divergentes en magenta/rojo brillante
                        diff_rgb[diff_mask] = [255, 0, 100]

                        pil_diff = Image.fromarray(diff_rgb, "RGB")
                        img_buf = io.BytesIO()
                        pil_diff.save(img_buf, format="PNG")
                        img_bytes = img_buf.getvalue()

                        dp = diff_doc.new_page(width=page_a.rect.width, height=page_a.rect.height)
                        dp.insert_image(dp.rect, stream=img_bytes)

                else:
                    vis_diff_pct = 100.0
                    if output_diff_pdf and diff_doc is not None:
                        diff_doc.insert_pdf(doc_b, from_page=i, to_page=i)

                # Resumen de discrepancia
                if not text_differs and vis_diff_pct == 0.0:
                    summary = "Páginas idénticas (sin cambios textuales ni visuales)."
                elif text_differs and vis_diff_pct > 0.0:
                    summary = f"Diferencias textuales (similitud {text_similarity*100:.1f}%) y visuales ({vis_diff_pct}% alterado)."
                elif text_differs:
                    summary = f"Diferencias de texto (similitud {text_similarity*100:.1f}%), apariencia gráfica similar."
                else:
                    summary = f"Texto idéntico, pero con modificaciones gráficas o de diseño ({vis_diff_pct}% alterado)."

            elif has_a and not has_b:
                text_differs = True
                text_similarity = 0.0
                vis_diff_pct = 100.0
                summary = "Página existente en Documento A pero ausente en Documento B (página eliminada)."
                if output_diff_pdf and diff_doc is not None:
                    diff_doc.insert_pdf(doc_a, from_page=i, to_page=i)

            else:  # has_b and not has_a
                text_differs = True
                text_similarity = 0.0
                vis_diff_pct = 100.0
                summary = "Página nueva agregada en Documento B (no existe en Documento A)."
                if output_diff_pdf and diff_doc is not None:
                    diff_doc.insert_pdf(doc_b, from_page=i, to_page=i)

            page_diffs.append({
                "page": page_num,
                "text_differs": text_differs,
                "text_similarity": text_similarity,
                "visual_diff_pct": vis_diff_pct,
                "diff_summary": summary
            })

        # 3. Métricas agregadas
        overall_text_sim = round(sum(p["text_similarity"] for p in page_diffs) / max_pages, 4)
        overall_vis_diff = round(sum(p["visual_diff_pct"] for p in page_diffs) / max_pages, 2)

        # 4. Guardar archivo de diff si fue solicitado
        saved_diff_path = None
        if output_diff_pdf and diff_doc is not None:
            out_dir = os.path.dirname(os.path.abspath(output_diff_pdf))
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            diff_doc.save(output_diff_pdf)
            diff_doc.close()
            saved_diff_path = os.path.abspath(output_diff_pdf)

        return {
            "structural_match": structural_match,
            "pages_doc_a": pages_a,
            "pages_doc_b": pages_b,
            "text_similarity_ratio": overall_text_sim,
            "visual_difference_pct": overall_vis_diff,
            "page_differences": page_diffs,
            "output_diff_pdf": saved_diff_path
        }

    finally:
        doc_a.close()
        doc_b.close()
