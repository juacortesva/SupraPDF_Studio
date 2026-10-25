"""
Módulo de Geometría de Página Unificada para SupraPDF Studio (v1.1.0).
Proporciona modelos canónicos de tamaño, orientación, márgenes y áreas imprimibles,
garantizando compatibilidad bidireccional con PyMuPDF y img2pdf.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Union

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

try:
    import img2pdf
except ImportError:
    img2pdf = None


# Constantes de conversión tipográfica estándar
POINTS_PER_INCH = 72.0
MM_PER_INCH = 25.4
POINTS_PER_MM = POINTS_PER_INCH / MM_PER_INCH  # ~2.834645669 pt por mm


def mm_to_pt(mm: float) -> float:
    """Convierte milímetros a puntos tipográficos (PostScript/PDF pt)."""
    return mm * POINTS_PER_MM


def pt_to_mm(pt: float) -> float:
    """Convierte puntos tipográficos a milímetros."""
    return pt / POINTS_PER_MM


def in_to_pt(inches: float) -> float:
    """Convierte pulgadas a puntos tipográficos."""
    return inches * POINTS_PER_INCH


def pt_to_in(pt: float) -> float:
    """Convierte puntos tipográficos a pulgadas."""
    return pt / POINTS_PER_INCH


class PageSize(str, Enum):
    """Enumeración canónica de tamaños estándar de página."""
    A4 = "A4"
    LETTER = "LETTER"
    LEGAL = "LEGAL"
    A3 = "A3"
    A5 = "A5"
    ORIGINAL = "ORIGINAL"
    CUSTOM = "CUSTOM"


class PageOrientation(str, Enum):
    """Enumeración de orientaciones de página."""
    PORTRAIT = "PORTRAIT"
    LANDSCAPE = "LANDSCAPE"
    AUTO = "AUTO"


# Dimensiones canónicas estándar en puntos tipográficos (ancho, alto en PORTRAIT)
STANDARD_PAGE_SIZES_PT: Dict[PageSize, Tuple[float, float]] = {
    PageSize.A4: (mm_to_pt(210.0), mm_to_pt(297.0)),       # ~595.28 x 841.89 pt
    PageSize.LETTER: (in_to_pt(8.5), in_to_pt(11.0)),     # 612.0 x 792.0 pt
    PageSize.LEGAL: (in_to_pt(8.5), in_to_pt(14.0)),      # 612.0 x 1008.0 pt
    PageSize.A3: (mm_to_pt(297.0), mm_to_pt(420.0)),       # ~841.89 x 1190.55 pt
    PageSize.A5: (mm_to_pt(148.0), mm_to_pt(210.0)),       # ~419.53 x 595.28 pt
}


@dataclass
class Margins:
    """
    Representa márgenes de página en puntos tipográficos (pt).
    Proporciona constructores y convertidores para milímetros y tuplas.
    """
    top: float = 0.0
    bottom: float = 0.0
    left: float = 0.0
    right: float = 0.0

    @classmethod
    def from_mm(
        cls,
        top: float = 0.0,
        bottom: float = 0.0,
        left: float = 0.0,
        right: float = 0.0
    ) -> Margins:
        """Crea una instancia de Margins a partir de valores en milímetros."""
        return cls(
            top=mm_to_pt(top),
            bottom=mm_to_pt(bottom),
            left=mm_to_pt(left),
            right=mm_to_pt(right)
        )

    @classmethod
    def from_pt(
        cls,
        top: float = 0.0,
        bottom: float = 0.0,
        left: float = 0.0,
        right: float = 0.0
    ) -> Margins:
        """Crea una instancia de Margins a partir de valores en puntos tipográficos."""
        return cls(top=top, bottom=bottom, left=left, right=right)

    @classmethod
    def uniform(cls, pt: float) -> Margins:
        """Crea márgenes uniformes en puntos para los cuatro lados."""
        return cls(top=pt, bottom=pt, left=pt, right=pt)

    @classmethod
    def uniform_mm(cls, mm: float) -> Margins:
        """Crea márgenes uniformes en milímetros para los cuatro lados."""
        val = mm_to_pt(mm)
        return cls(top=val, bottom=val, left=val, right=val)

    def to_pt_tuple(self) -> Tuple[float, float, float, float]:
        """Retorna la tupla de márgenes en pt en formato (left, top, right, bottom)."""
        return (self.left, self.top, self.right, self.bottom)

    def to_mm_tuple(self) -> Tuple[float, float, float, float]:
        """Retorna la tupla de márgenes en mm en formato (left, top, right, bottom)."""
        return (
            pt_to_mm(self.left),
            pt_to_mm(self.top),
            pt_to_mm(self.right),
            pt_to_mm(self.bottom)
        )

    def to_dict_pt(self) -> Dict[str, float]:
        """Retorna diccionario con los márgenes en pt."""
        return {
            "top": self.top,
            "bottom": self.bottom,
            "left": self.left,
            "right": self.right
        }

    def to_dict_mm(self) -> Dict[str, float]:
        """Retorna diccionario con los márgenes en mm."""
        return {
            "top": pt_to_mm(self.top),
            "bottom": pt_to_mm(self.bottom),
            "left": pt_to_mm(self.left),
            "right": pt_to_mm(self.right)
        }


@dataclass
class PageGeometryConfig:
    """
    Configuración transversal de geometría de página.
    Define tamaño, orientación, márgenes y calcula dimensiones y rectángulos imprimibles.
    """
    size: PageSize = PageSize.A4
    orientation: PageOrientation = PageOrientation.PORTRAIT
    margins: Margins = field(default_factory=Margins)
    custom_width_pt: Optional[float] = None
    custom_height_pt: Optional[float] = None

    def get_dimensions_pt(
        self,
        original_width: Optional[float] = None,
        original_height: Optional[float] = None
    ) -> Tuple[float, float]:
        """
        Calcula las dimensiones finales en puntos tipográficos (width, height)
        respetando el tamaño configurado y la orientación requerida.
        """
        # 1. Determinar dimensiones base
        if self.size == PageSize.ORIGINAL:
            if original_width is not None and original_height is not None:
                base_w, base_h = float(original_width), float(original_height)
            else:
                base_w, base_h = STANDARD_PAGE_SIZES_PT[PageSize.A4]
        elif self.size == PageSize.CUSTOM:
            if self.custom_width_pt is not None and self.custom_height_pt is not None:
                base_w = float(self.custom_width_pt)
                base_h = float(self.custom_height_pt)
            else:
                base_w, base_h = STANDARD_PAGE_SIZES_PT[PageSize.A4]
        else:
            base_w, base_h = STANDARD_PAGE_SIZES_PT.get(
                self.size,
                STANDARD_PAGE_SIZES_PT[PageSize.A4]
            )

        # 2. Normalizar a orientación portrait canónica de referencia (w <= h)
        portrait_w = min(base_w, base_h)
        portrait_h = max(base_w, base_h)

        # 3. Aplicar orientación deseada
        if self.orientation == PageOrientation.AUTO:
            if original_width is not None and original_height is not None:
                if original_width > original_height:
                    return (portrait_h, portrait_w)
                else:
                    return (portrait_w, portrait_h)
            # Si no hay documento original, se asume portrait
            return (portrait_w, portrait_h)
        elif self.orientation == PageOrientation.LANDSCAPE:
            return (portrait_h, portrait_w)
        else:  # PORTRAIT
            return (portrait_w, portrait_h)

    def get_dimensions_mm(
        self,
        original_width: Optional[float] = None,
        original_height: Optional[float] = None
    ) -> Tuple[float, float]:
        """Calcula dimensiones finales en milímetros (width_mm, height_mm)."""
        w_pt, h_pt = self.get_dimensions_pt(original_width, original_height)
        return (pt_to_mm(w_pt), pt_to_mm(h_pt))

    def get_printable_rect_pt(
        self,
        original_width: Optional[float] = None,
        original_height: Optional[float] = None
    ) -> Tuple[float, float, float, float]:
        """
        Retorna el rectángulo imprimible en puntos (x0, y0, x1, y1)
        descontando los márgenes configurados.
        Lanza ValueError si los márgenes superan las dimensiones de página.
        """
        page_w, page_h = self.get_dimensions_pt(original_width, original_height)
        x0 = self.margins.left
        y0 = self.margins.top
        x1 = page_w - self.margins.right
        y1 = page_h - self.margins.bottom

        if x1 <= x0 or y1 <= y0:
            raise ValueError(
                f"Márgenes inválidos ({self.margins.left}, {self.margins.top}, "
                f"{self.margins.right}, {self.margins.bottom}) exceden las dimensiones "
                f"de la página ({page_w:.2f} x {page_h:.2f} pt)."
            )

        return (x0, y0, x1, y1)

    def get_printable_dimensions_pt(
        self,
        original_width: Optional[float] = None,
        original_height: Optional[float] = None
    ) -> Tuple[float, float]:
        """Retorna el ancho y alto útiles disponibles dentro de los márgenes."""
        x0, y0, x1, y1 = self.get_printable_rect_pt(original_width, original_height)
        return (x1 - x0, y1 - y0)

    def to_fitz_rect(
        self,
        original_width: Optional[float] = None,
        original_height: Optional[float] = None
    ) -> Any:
        """
        Retorna un fitz.Rect que representa los límites de la página completa.
        Requiere PyMuPDF instalado.
        """
        w, h = self.get_dimensions_pt(original_width, original_height)
        if fitz is not None:
            return fitz.Rect(0.0, 0.0, w, h)
        # Fallback si fitz no está presente
        return (0.0, 0.0, w, h)

    def to_fitz_printable_rect(
        self,
        original_width: Optional[float] = None,
        original_height: Optional[float] = None
    ) -> Any:
        """
        Retorna un fitz.Rect con el área imprimible útil dentro de los márgenes.
        """
        x0, y0, x1, y1 = self.get_printable_rect_pt(original_width, original_height)
        if fitz is not None:
            return fitz.Rect(x0, y0, x1, y1)
        return (x0, y0, x1, y1)

    @classmethod
    def from_page(cls, page: Any, tolerance_pt: float = 2.0) -> PageGeometryConfig:
        """
        Inspecciona una página de PyMuPDF (fitz.Page u objeto con atributo .rect)
        e infiere automáticamente el tamaño estándar más próximo y su orientación.
        """
        if hasattr(page, "rect"):
            rect = page.rect
            w = float(rect.width)
            h = float(rect.height)
        elif isinstance(page, (tuple, list)) and len(page) == 2:
            w, h = float(page[0]), float(page[1])
        elif isinstance(page, (tuple, list)) and len(page) == 4:
            w = float(page[2] - page[0])
            h = float(page[3] - page[1])
        else:
            raise TypeError("El objeto suministrado no es una página válida ni tupla de dimensiones.")

        # Orientación
        if w > h:
            orientation = PageOrientation.LANDSCAPE
            portrait_w, portrait_h = h, w
        else:
            orientation = PageOrientation.PORTRAIT
            portrait_w, portrait_h = w, h

        # Comparar con tamaños estándar
        matched_size: PageSize = PageSize.CUSTOM
        for std_size, (std_w, std_h) in STANDARD_PAGE_SIZES_PT.items():
            if (
                abs(portrait_w - std_w) <= tolerance_pt
                and abs(portrait_h - std_h) <= tolerance_pt
            ):
                matched_size = std_size
                break

        if matched_size != PageSize.CUSTOM:
            return cls(size=matched_size, orientation=orientation)
        else:
            return cls(
                size=PageSize.CUSTOM,
                orientation=orientation,
                custom_width_pt=w,
                custom_height_pt=h
            )

    def to_img2pdf_layout(
        self,
        fit_mode: Optional[Any] = None,
        auto_orient: bool = False
    ) -> Any:
        """
        Construye y retorna una función de diseño compatible con img2pdf.
        Aplica las dimensiones de página calculadas y los márgenes en puntos.
        """
        if img2pdf is None:
            raise RuntimeError("img2pdf no está disponible en el entorno.")

        w, h = self.get_dimensions_pt()
        pagesize = (w, h)
        border = (self.margins.left, self.margins.top, self.margins.right, self.margins.bottom)
        fit = fit_mode or img2pdf.FitMode.into

        return img2pdf.get_layout_fun(
            pagesize=pagesize,
            border=border,
            fit=fit,
            auto_orient=auto_orient
        )
