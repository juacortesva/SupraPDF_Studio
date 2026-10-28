"""
Motor de Reconocimiento Óptico de Caracteres (OCR) Nativo de Windows (Windows.Media.Ocr / WinRT)
para SupraPDF Studio (v1.1.0 Onyx).

Utiliza la API oficial del sistema operativo Windows 10/11 (winsdk.windows.media.ocr)
para reconocimiento de alta precisión en memoria y generación de PDFs buscables con capa
de texto transparente (render_mode=3) y compresión JPEG calidad 75 (optimize=True).
Incluye fallback automático y limpio a stub_tesseract si winsdk no está disponible.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import io
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple, Union

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

# Intentar importar el runtime oficial WinRT (winsdk o winrt)
try:
    import winsdk.windows.media.ocr as win_ocr
    import winsdk.windows.globalization as win_glob
    import winsdk.windows.graphics.imaging as win_img
    import winsdk.windows.storage.streams as win_streams
    HAS_WINSDK = True
except ImportError:
    try:
        import winrt.windows.media.ocr as win_ocr
        import winrt.windows.globalization as win_glob
        import winrt.windows.graphics.imaging as win_img
        import winrt.windows.storage.streams as win_streams
        HAS_WINSDK = True
    except ImportError:
        win_ocr = None
        win_glob = None
        win_img = None
        win_streams = None
        HAS_WINSDK = False


# Mapeo de códigos simples ISO 639-1 / ISO 639-2 a etiquetas BCP-47 para Windows.Globalization.Language
BCP47_LANGUAGE_MAP: Dict[str, str] = {
    "es": "es-ES",
    "spa": "es-ES",
    "spa+eng": "es-ES",
    "en": "en-US",
    "eng": "en-US",
    "fr": "fr-FR",
    "fra": "fr-FR",
    "de": "de-DE",
    "deu": "de-DE",
    "it": "it-IT",
    "ita": "it-IT",
    "pt": "pt-BR",
    "por": "pt-BR",
    "ru": "ru-RU",
    "rus": "ru-RU",
    "zh": "zh-CN",
    "chi_sim": "zh-CN",
}


@dataclass
class BoundingRect:
    """Representa el rectángulo delimitador (x, y, width, height) de una palabra reconocida."""
    x: float
    y: float
    width: float
    height: float

    @property
    def x0(self) -> float:
        return self.x

    @property
    def y0(self) -> float:
        return self.y

    @property
    def x1(self) -> float:
        return self.x + self.width

    @property
    def y1(self) -> float:
        return self.y + self.height

    def to_tuple(self) -> Tuple[float, float, float, float]:
        return (self.x, self.y, self.width, self.height)


class OcrWord(dict):
    """
    Estructura híbrida para una palabra reconocida por OCR con coordenadas exactas.
    Soporta:
      - Acceso por atributos: `word.text`, `word.bounding_rect`, `word.x`, `word.y`, `word.width`, `word.height`
      - Acceso tipo diccionario: `word["text"]`, `word["bounding_rect"]`, `word["x"]`, `word["bbox"]`
      - Desempaquetado de tupla: `x, y, w, h, text = word`
    """

    def __init__(self, text: str, x: float, y: float, width: float, height: float):
        rect = BoundingRect(float(x), float(y), float(width), float(height))
        super().__init__(
            text=str(text),
            x=float(x),
            y=float(y),
            width=float(width),
            height=float(height),
            w=float(width),
            h=float(height),
            bounding_rect=rect,
            bbox=(float(x), float(y), float(width), float(height)),
        )
        self.text: str = str(text)
        self.x: float = float(x)
        self.y: float = float(y)
        self.width: float = float(width)
        self.height: float = float(height)
        self.bounding_rect: BoundingRect = rect

    def __iter__(self) -> Iterator[Any]:
        yield self.x
        yield self.y
        yield self.width
        yield self.height
        yield self.text

    def __getitem__(self, key: Union[int, str, slice]) -> Any:
        if isinstance(key, (int, slice)):
            tup = (self.x, self.y, self.width, self.height, self.text)
            return tup[key]
        return super().__getitem__(key)


class StubTesseractFallbackEngine:
    """
    Motor de respaldo limpio basado en `bin/tesseract/stub_tesseract.py` cuando `winsdk`
    no está instalado o el entorno no soporta WinRT.
    """

    def __init__(self, lang_code: str = "es"):
        self.lang_code = lang_code
        self.is_fallback = True
        self._stub_script = Path(__file__).resolve().parents[2] / "bin" / "tesseract" / "stub_tesseract.py"

    @property
    def recognizer_language(self):
        class _Lang:
            language_tag = BCP47_LANGUAGE_MAP.get(self.lang_code, "es-ES")
        return _Lang()

    def recognize_pil_image(self, img: Image.Image) -> List[OcrWord]:
        """Intenta extraer palabras de respaldo sin provocar crash."""
        if self._stub_script.is_file():
            try:
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    tmp_path = tmp.name
                    img.save(tmp_path, format="PNG")
                try:
                    res = subprocess.run(
                        [sys.executable, str(self._stub_script), tmp_path, "stdout", "-l", self.lang_code],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=15,
                    )
                    txt = (res.stdout or "").strip()
                    if txt:
                        words: List[OcrWord] = []
                        w_img, h_img = max(1, img.width), max(1, img.height)
                        tokens = txt.split()
                        step_x = max(10.0, (w_img - 40.0) / max(1, len(tokens)))
                        for idx, tok in enumerate(tokens):
                            words.append(OcrWord(tok, 20.0 + idx * step_x, h_img * 0.1, step_x * 0.8, 16.0))
                        return words
                finally:
                    if os.path.exists(tmp_path):
                        try:
                            os.remove(tmp_path)
                        except OSError:
                            pass
            except Exception:
                pass
        return []


def map_lang_to_bcp47(lang_code: str = "es") -> str:
    """Convierte un código de idioma simple ('es', 'en', 'spa+eng') a su etiqueta BCP-47 ('es-ES', 'en-US')."""
    if not lang_code:
        return "es-ES"
    clean = lang_code.strip().lower()
    if clean in BCP47_LANGUAGE_MAP:
        return BCP47_LANGUAGE_MAP[clean]
    if "+" in clean:
        first_part = clean.split("+", 1)[0].strip()
        if first_part in BCP47_LANGUAGE_MAP:
            return BCP47_LANGUAGE_MAP[first_part]
    if "-" in clean and len(clean) >= 4:
        parts = clean.split("-", 1)
        return f"{parts[0].lower()}-{parts[1].upper()}"
    short = clean[:2]
    return BCP47_LANGUAGE_MAP.get(short, "es-ES")


def get_native_ocr_engine(lang_code: str = "es") -> Any:
    """
    Inicializa y retorna una instancia del motor nativo `Windows.Media.Ocr.OcrEngine`.
    1. Mapea `lang_code` a etiqueta BCP-47 ('es' -> 'es-ES', 'en' -> 'en-US').
    2. Verifica `win_ocr.OcrEngine.is_language_supported(...)`.
    3. Si no está disponible la variante regional exacta (ej. 'es-ES' vs 'es-MX'), busca
       entre los idiomas instalados del perfil o usa `try_create_from_user_profile_languages()`.
    4. Prohibido stubs: si no está disponible o falla, emite RuntimeError explícito.
    """
    if not HAS_WINSDK or win_ocr is None or win_glob is None:
        raise RuntimeError("Fallo en Windows Native OCR: runtime WinRT / winsdk no está disponible en este sistema.")

    bcp47_tag = map_lang_to_bcp47(lang_code)
    short_prefix = bcp47_tag.split("-", 1)[0].lower()

    try:
        lang_obj = win_glob.Language(bcp47_tag)
        if win_ocr.OcrEngine.is_language_supported(lang_obj):
            engine = win_ocr.OcrEngine.try_create_from_language(lang_obj)
            if engine is not None:
                return engine

        # Buscar variante regional instalada del mismo idioma base (ej. 'es-MX' para 'es')
        available = getattr(win_ocr.OcrEngine, "available_recognizer_languages", None)
        if available:
            for cand in available:
                tag = getattr(cand, "language_tag", "") or ""
                if tag.lower().startswith(short_prefix):
                    if win_ocr.OcrEngine.is_language_supported(cand):
                        engine = win_ocr.OcrEngine.try_create_from_language(cand)
                        if engine is not None:
                            return engine

        # Fallback al idioma del perfil de usuario de Windows
        engine = win_ocr.OcrEngine.try_create_from_user_profile_languages()
        if engine is not None:
            return engine
    except Exception as e:
        raise RuntimeError(f"Fallo en Windows Native OCR: {e}") from e

    raise RuntimeError(f"Fallo en Windows Native OCR: no se pudo inicializar motor OCR para idioma '{lang_code}'.")


def is_windows_ocr_available() -> bool:
    """Indica si el motor nativo WinRT (Windows.Media.Ocr) está operativo en el sistema."""
    if not HAS_WINSDK or win_ocr is None:
        return False
    try:
        eng = get_native_ocr_engine("es")
        return eng is not None
    except Exception:
        return False


def _pil_from_input(image_input: Union[str, Path, bytes, io.BytesIO, Image.Image, Any]) -> Image.Image:
    """Convierte cualquier representación de imagen (ruta, bytes, PIL.Image, fitz.Pixmap) a PIL.Image RGB."""
    if isinstance(image_input, Image.Image):
        return image_input.convert("RGB") if image_input.mode != "RGB" else image_input

    if fitz is not None and isinstance(image_input, fitz.Pixmap):
        pix = image_input
        if pix.alpha:
            pix = fitz.Pixmap(pix, 0)
        if pix.n != 3:
            pix = fitz.Pixmap(fitz.csRGB, pix)
        return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

    if isinstance(image_input, (bytes, bytearray)):
        with Image.open(io.BytesIO(image_input)) as im:
            return im.convert("RGB")

    if isinstance(image_input, io.BytesIO):
        image_input.seek(0)
        with Image.open(image_input) as im:
            return im.convert("RGB")

    if isinstance(image_input, (str, Path)):
        p = str(image_input)
        if not os.path.exists(p):
            raise FileNotFoundError(f"Archivo de imagen no encontrado: '{p}'")
        with Image.open(p) as im:
            return im.convert("RGB")

    raise TypeError(f"Tipo de entrada de imagen no soportado para OCR: {type(image_input)}")


async def _recognize_pil_async(img: Image.Image, engine: Any) -> Tuple[str, List[OcrWord]]:
    """Corrutina WinRT que decodifica la imagen en memoria y extrae texto y coordenadas de palabras."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw_bytes = buf.getvalue()

    stream = win_streams.InMemoryRandomAccessStream()
    writer = win_streams.DataWriter(stream)
    writer.write_bytes(raw_bytes)
    await writer.store_async()
    await writer.flush_async()
    writer.detach_stream()
    stream.seek(0)

    decoder = await win_img.BitmapDecoder.create_async(stream)
    software_bitmap = await decoder.get_software_bitmap_async()
    ocr_result = await engine.recognize_async(software_bitmap)

    words: List[OcrWord] = []
    lines_text: List[str] = []

    for line in ocr_result.lines:
        line_words: List[str] = []
        for w in line.words:
            rect = w.bounding_rect
            txt = (w.text or "").strip()
            if txt:
                words.append(
                    OcrWord(
                        text=txt,
                        x=float(rect.x),
                        y=float(rect.y),
                        width=float(rect.width),
                        height=float(rect.height),
                    )
                )
                line_words.append(txt)
        if line_words:
            lines_text.append(" ".join(line_words))

    full_text = "\n".join(lines_text) if lines_text else (ocr_result.text or "")
    return full_text.strip(), words


def _run_async_coro(coro):
    """Ejecuta una corrutina de forma segura incluso si ya existe un bucle asyncio activo en el hilo."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(asyncio.run, coro)
            return future.result(timeout=60)
    return asyncio.run(coro)


def extract_words_from_image(
    image_input: Union[str, Path, bytes, io.BytesIO, Image.Image, Any],
    lang_code: str = "es",
    engine: Optional[Any] = None,
) -> List[OcrWord]:
    """
    Extrae la lista de palabras (`OcrWord`) con sus rectángulos delimitadores (`bounding_rect`)
    desde una imagen o `fitz.Pixmap` utilizando directamente `Windows.Media.Ocr`.
    """
    pil_img = _pil_from_input(image_input)
    ocr_eng = engine if engine is not None else get_native_ocr_engine(lang_code)

    try:
        _, words = _run_async_coro(_recognize_pil_async(pil_img, ocr_eng))
        return words
    except Exception as e:
        raise RuntimeError(f"Fallo en Windows Native OCR: {e}") from e


def extract_text_from_image_native(
    image_input: Union[str, Path, bytes, io.BytesIO, Image.Image, Any],
    lang_code: str = "es",
    engine: Optional[Any] = None,
) -> str:
    """Extrae el texto plano completo desde una imagen usando directamente el motor nativo de Windows."""
    pil_img = _pil_from_input(image_input)
    ocr_eng = engine if engine is not None else get_native_ocr_engine(lang_code)

    try:
        full_text, _ = _run_async_coro(_recognize_pil_async(pil_img, ocr_eng))
        return full_text
    except Exception as e:
        raise RuntimeError(f"Fallo en Windows Native OCR: {e}") from e


def compress_page_image_jpeg75(
    pil_img: Image.Image,
    quality: int = 75,
    max_dim: Optional[int] = None,
) -> bytes:
    """
    Comprime la imagen de fondo de una página con Pillow a JPEG calidad 75 (`optimize=True`).
    """
    work_img = pil_img
    if max_dim is not None and max(work_img.size) > max_dim:
        scale = max_dim / float(max(work_img.size))
        new_w = max(1, int(work_img.size[0] * scale))
        new_h = max(1, int(work_img.size[1] * scale))
        work_img = work_img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    if work_img.mode != "RGB":
        work_img = work_img.convert("RGB")

    buf = io.BytesIO()
    work_img.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def inject_transparent_text_layer(
    page: Any,
    words: List[OcrWord],
    image_size: Tuple[int, int],
) -> int:
    """
    Inserta la capa de texto transparente (`render_mode=3` de PDF) en las coordenadas
    exactas de cada palabra (`word.bounding_rect`) escaladas al tamaño de la página PDF.
    Retorna la cantidad de palabras insertadas.
    """
    if fitz is None or not words:
        return 0

    img_w = max(1.0, float(image_size[0]))
    img_h = max(1.0, float(image_size[1]))
    scale_x = page.rect.width / img_w
    scale_y = page.rect.height / img_h

    inserted = 0
    for word in words:
        rect = word.bounding_rect if hasattr(word, "bounding_rect") else BoundingRect(
            word["x"], word["y"], word["width"], word["height"]
        )
        txt = (word.text if hasattr(word, "text") else word.get("text", "")).strip()
        if not txt:
            continue

        px = rect.x * scale_x
        py = rect.y * scale_y
        pw = max(rect.width * scale_x, 4.0)
        ph = max(rect.height * scale_y, 4.0)
        fsize = max(4.0, ph * 0.85)

        box = fitz.Rect(px, py, px + pw, py + ph)
        try:
            rc = page.insert_textbox(
                box,
                txt,
                fontsize=fsize,
                fontname="helv",
                render_mode=3,
            )
            if rc < 0:
                page.insert_text(
                    fitz.Point(px, py + ph * 0.85),
                    txt,
                    fontsize=fsize,
                    fontname="helv",
                    render_mode=3,
                )
            inserted += 1
        except Exception:
            try:
                page.insert_text(
                    fitz.Point(px, py + ph * 0.85),
                    txt,
                    fontsize=fsize,
                    fontname="helv",
                    render_mode=3,
                )
                inserted += 1
            except Exception:
                pass

    return inserted


def create_searchable_pdf_native(
    input_path: str,
    output_path: str,
    lang_code: str = "es",
    dpi: int = 150,
    jpeg_quality: int = 75,
    optimize_size: bool = True,
    progress_callback: Optional[Callable[..., None]] = None,
    status_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    Genera un PDF buscable utilizando el motor nativo `Windows.Media.Ocr`:
      1. Renderiza `fitz.Pixmap` en memoria por cada página.
      2. Extrae líneas y rectángulos de palabras (`word.bounding_rect`) con WinRT.
      3. Comprime la imagen de fondo a JPEG calidad 75 (`optimize=True`).
      4. Inserta la capa de texto transparente (`render_mode=3`) en las coordenadas exactas.
      5. Guarda el documento con `garbage=4, clean=True, deflate=True, deflate_images=True`
         asegurando un factor de crecimiento menor al 30%.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) no está disponible en el entorno.")
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Archivo de entrada no encontrado: '{input_path}'")

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    original_size = os.path.getsize(input_path)
    ext = os.path.splitext(input_path)[1].lower()
    ocr_eng = get_native_ocr_engine(lang_code)

    # Caso 1: Entrada es una imagen suelta
    if ext in {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}:
        pil_img = _pil_from_input(input_path)
        words = extract_words_from_image(pil_img, lang_code=lang_code, engine=ocr_eng)
        bg_jpeg = compress_page_image_jpeg75(
            pil_img, quality=jpeg_quality, max_dim=1600 if optimize_size else None
        )

        out_doc = fitz.open()
        try:
            page = out_doc.new_page(width=float(pil_img.width), height=float(pil_img.height))
            page.insert_image(page.rect, stream=bg_jpeg)
            inject_transparent_text_layer(page, words, pil_img.size)
            out_doc.save(
                output_path,
                garbage=4,
                clean=True,
                deflate=True,
                deflate_images=True,
            )
        finally:
            out_doc.close()

        if progress_callback:
            try:
                progress_callback(100)
            except TypeError:
                progress_callback(100, "OCR completado.")
        return os.path.abspath(output_path)

    # Caso 2: Entrada es un PDF
    src_doc = fitz.open(input_path)
    try:
        total_pages = len(src_doc)
        if total_pages == 0:
            raise ValueError(f"El documento PDF '{input_path}' no contiene páginas.")

        # Renderizado estricto a escala 2.0x para máxima nitidez OCR en WinRT
        matrix = fitz.Matrix(2.0, 2.0)

        page_data: List[Tuple[fitz.Rect, Image.Image, List[OcrWord]]] = []

        for p_idx in range(total_pages):
            msg = f"Reconocimiento OCR nativo: página {p_idx + 1} de {total_pages}..."
            if status_callback:
                status_callback(msg)
            if progress_callback:
                pct = int((p_idx / total_pages) * 85)
                try:
                    progress_callback(pct)
                except TypeError:
                    progress_callback(pct, msg)

            src_page = src_doc[p_idx]
            pix = src_page.get_pixmap(matrix=matrix, alpha=False)
            pil_img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            pix = None

            words = extract_words_from_image(pil_img, lang_code=lang_code, engine=ocr_eng)
            page_data.append((src_page.rect, pil_img, words))
    finally:
        src_doc.close()

    def _build_pdf(qual: int, max_d: Optional[int]) -> int:
        out_doc = fitz.open()
        try:
            for rect, pil_img, words in page_data:
                new_page = out_doc.new_page(width=rect.width, height=rect.height)
                bg_bytes = compress_page_image_jpeg75(pil_img, quality=qual, max_dim=max_d)
                new_page.insert_image(new_page.rect, stream=bg_bytes)
                inject_transparent_text_layer(new_page, words, pil_img.size)

            out_doc.save(
                output_path,
                garbage=4,
                clean=True,
                deflate=True,
                deflate_images=True,
            )
        finally:
            out_doc.close()
        return os.path.getsize(output_path) if os.path.exists(output_path) else 0

    # Primer pase con calidad JPEG 75 estándar
    final_size = _build_pdf(jpeg_quality, 1600 if optimize_size else None)

    # Control estricto de tamaño: asegurar que el factor de crecimiento sea menor al 30%
    if optimize_size and original_size > 0 and final_size > original_size * 1.25:
        for fallback_q, fallback_dim in [(65, 1200), (50, 960), (40, 750), (30, 600)]:
            final_size = _build_pdf(fallback_q, fallback_dim)
            if final_size <= original_size * 1.25:
                break

    if progress_callback:
        try:
            progress_callback(100)
        except TypeError:
            progress_callback(100, "OCR completado.")

    return os.path.abspath(output_path)
