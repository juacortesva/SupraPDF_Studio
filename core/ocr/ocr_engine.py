"""
Motor de OCR Offline para SupraPDF Studio (v1.1.0).
Implementa DEC-001 (Alternativa A: Tesseract OCR empaquetado/embebido) con detección
automática de rutas en Windows, extracción de texto y generación de PDFs buscables (Sandwich PDF).
"""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, List, Optional, Tuple, Union

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

from core.settings_manager import settings_manager


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"}


class OCREngine:
    """
    Servicio de reconocimiento óptico de caracteres 100% offline basado en Tesseract.
    """

    def __init__(self, tesseract_path: Optional[str] = None):
        self._custom_path = tesseract_path

    def get_tesseract_path(self) -> Optional[str]:
        """
        Resuelve la ruta absoluta del ejecutable de Tesseract priorizando runtime portable:
        1. Ruta explícita personalizada o configurada en SettingsManager.
        2. Ruta 1 (Modo Desarrollo / Portable en el repositorio):
           Path(__file__).resolve().parents[2] / "bin" / "tesseract" / "tesseract.exe"
        3. Ruta 2 (Modo Binario PyInstaller / Frozen):
           Path(sys.executable).parent / "bin" / "tesseract" / "tesseract.exe"
           o Path(sys._MEIPASS) / "bin" / "tesseract" / "tesseract.exe"
        4. Rutas relativas del bundle legacy.
        5. Ruta 3 (Fallback del sistema):
           C:\Program Files\Tesseract-OCR\tesseract.exe, C:\Program Files (x86)\Tesseract-OCR\tesseract.exe,
           %LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe y búsqueda en PATH.
        """
        resolved: Optional[Path] = None

        # 1. Ruta personalizada explícita
        if self._custom_path is not None:
            if os.path.isfile(self._custom_path):
                p = Path(self._custom_path).resolve()
                self._ensure_tessdata_env(p)
                return str(p)
            return None

        # Configuración persistida en SettingsManager
        setting_path = settings_manager.get("ocr.tesseract_path") or settings_manager.get("tesseract_path")
        if setting_path and os.path.isfile(setting_path):
            p = Path(setting_path).resolve()
            self._ensure_tessdata_env(p)
            return str(p)

        # 2. Ruta 1 (Modo Desarrollo / Portable en repositorio)
        dev_portable = Path(__file__).resolve().parents[2] / "bin" / "tesseract" / "tesseract.exe"
        if dev_portable.is_file():
            resolved = dev_portable

        # 3. Ruta 2 (Modo Binario PyInstaller / Frozen)
        if resolved is None:
            frozen_candidates = []
            if getattr(sys, "frozen", False):
                frozen_candidates.append(Path(sys.executable).resolve().parent / "bin" / "tesseract" / "tesseract.exe")
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass:
                frozen_candidates.append(Path(meipass) / "bin" / "tesseract" / "tesseract.exe")
                frozen_candidates.append(Path(meipass) / "tesseract" / "tesseract.exe")
            frozen_candidates.append(Path(sys.executable).resolve().parent / "bin" / "tesseract" / "tesseract.exe")

            for c in frozen_candidates:
                if c.is_file():
                    resolved = c
                    break

        # 4. Rutas relativas legacy
        if resolved is None:
            app_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
            candidate_bundle_paths = [
                app_root / "tesseract" / "tesseract.exe",
                app_root / "installer" / "tesseract" / "tesseract.exe",
                app_root / "utils" / "tesseract" / "tesseract.exe",
                app_root / "core" / "ocr" / "tesseract.exe",
            ]
            for c in candidate_bundle_paths:
                if c.is_file():
                    resolved = c
                    break

        # 5. Ruta 3 (Fallback del sistema)
        if resolved is None:
            which_path = shutil.which("tesseract")
            if which_path and Path(which_path).is_file():
                resolved = Path(which_path).resolve()

        if resolved is None:
            common_windows_paths = [
                Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
                Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
                Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")),
            ]
            for p in common_windows_paths:
                if p.is_file():
                    resolved = p.resolve()
                    break

        if resolved is not None:
            self._ensure_tessdata_env(resolved)
            return str(resolved)

        return None

    def _ensure_tessdata_env(self, tesseract_path: Path):
        """Configura automáticamente TESSDATA_PREFIX apuntando a la subcarpeta tessdata si existe."""
        candidate = tesseract_path.parent / "tessdata"
        if candidate.is_dir():
            os.environ["TESSDATA_PREFIX"] = str(candidate.resolve())
        elif "TESSDATA_PREFIX" not in os.environ:
            repo_tessdata = Path(__file__).resolve().parents[2] / "bin" / "tesseract" / "tessdata"
            if repo_tessdata.is_dir():
                os.environ["TESSDATA_PREFIX"] = str(repo_tessdata.resolve())

    def is_available(self) -> bool:
        """Determina si el ejecutable de Tesseract está instalado y accesible."""
        path = self.get_tesseract_path()
        return path is not None and os.path.isfile(path)

    def is_tesseract_available(self) -> bool:
        """Alias para is_available() asegurando compatibilidad."""
        return self.is_available()

    def _get_subprocess_flags(self) -> Tuple[Optional[subprocess.STARTUPINFO], int]:
        """Configura flags de subproceso en Windows para ocultar ventanas de consola emergentes."""
        startupinfo = None
        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 0
        return startupinfo, creationflags

    def _get_env_with_tessdata(self, tesseract_path: str) -> dict:
        """Configura variable de entorno TESSDATA_PREFIX si se encuentra carpeta tessdata."""
        env = os.environ.copy()
        bin_dir = Path(tesseract_path).resolve().parent
        candidate_tessdata = bin_dir / "tessdata"
        if candidate_tessdata.is_dir():
            env["TESSDATA_PREFIX"] = str(candidate_tessdata.resolve())
        elif "TESSDATA_PREFIX" in os.environ:
            env["TESSDATA_PREFIX"] = os.environ["TESSDATA_PREFIX"]
        else:
            repo_tessdata = Path(__file__).resolve().parents[2] / "bin" / "tesseract" / "tessdata"
            if repo_tessdata.is_dir():
                env["TESSDATA_PREFIX"] = str(repo_tessdata.resolve())
        return env

    def get_tesseract_version(self) -> str:
        """Retorna la versión de Tesseract (ej. '5.3.4') o lanza FileNotFoundError si no existe."""
        tess_path = self.get_tesseract_path()
        if not tess_path:
            raise FileNotFoundError("Binario de Tesseract OCR no encontrado en el sistema.")

        startupinfo, creationflags = self._get_subprocess_flags()
        res = subprocess.run(
            [tess_path, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            startupinfo=startupinfo,
            creationflags=creationflags,
            timeout=10
        )
        output = res.stdout or res.stderr
        match = re.search(r"tesseract\s+v?([\d\.]+)", output, re.IGNORECASE)
        if match:
            return match.group(1)
        return output.splitlines()[0] if output else "unknown"

    def get_available_languages(self) -> List[str]:
        """
        Lista los códigos de idioma instalados en Tesseract (`tesseract --list-langs`), sin 'osd'.
        Retorna [] si Tesseract no está disponible o la consulta falla.
        """
        tess_path = self.get_tesseract_path()
        if not tess_path:
            return []
        startupinfo, creationflags = self._get_subprocess_flags()
        try:
            res = subprocess.run(
                [tess_path, "--list-langs"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=self._get_env_with_tessdata(tess_path),
                startupinfo=startupinfo,
                creationflags=creationflags,
                timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            return []
        langs: List[str] = []
        for line in (res.stdout or "").splitlines():
            code = line.strip()
            # La primera línea es una cabecera ("List of available languages ...")
            if not code or " " in code or code.lower() == "osd":
                continue
            langs.append(code)
        return langs

    def extract_text_from_image(
        self,
        image_input: Union[str, bytes, io.BytesIO],
        lang: str = "spa+eng"
    ) -> str:
        """
        Extrae texto plano desde una imagen o bytes mediante el CLI de Tesseract.
        """
        tess_path = self.get_tesseract_path()
        if not tess_path:
            raise FileNotFoundError("Binario de Tesseract OCR no disponible.")

        startupinfo, creationflags = self._get_subprocess_flags()
        env = self._get_env_with_tessdata(tess_path)

        temp_img = None
        try:
            if isinstance(image_input, (bytes, io.BytesIO)):
                data = image_input if isinstance(image_input, bytes) else image_input.getvalue()
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                    f.write(data)
                    temp_img = f.name
                target_path = temp_img
            elif isinstance(image_input, str):
                if not os.path.exists(image_input):
                    raise FileNotFoundError(f"Archivo de imagen no encontrado: '{image_input}'")
                target_path = image_input
            else:
                raise TypeError("image_input debe ser una ruta de archivo (str), bytes o io.BytesIO.")

            cmd = [tess_path, target_path, "stdout", "-l", lang]
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                startupinfo=startupinfo,
                creationflags=creationflags,
                timeout=60
            )

            if res.returncode != 0:
                raise RuntimeError(f"Error de Tesseract OCR (código {res.returncode}): {res.stderr.strip()}")

            return res.stdout.strip()

        finally:
            if temp_img and os.path.exists(temp_img):
                try:
                    os.remove(temp_img)
                except OSError:
                    pass

    def create_searchable_pdf(
        self,
        input_path: str,
        output_pdf: str,
        lang: str = "spa+eng",
        dpi: int = 200,
        progress_callback: Optional[Callable[[int], None]] = None,
        status_callback: Optional[Callable[[str], None]] = None,
    ) -> str:
        """
        Genera un PDF buscable (Sandwich PDF con capa de texto OCR invisible)
        a partir de una imagen o de un documento PDF escaneado.

        `progress_callback(0-100)` y `status_callback(str)` son opcionales y se invocan por página;
        si lanzan una excepción (p. ej. InterruptedError para cancelar) el proceso se aborta.
        """
        tess_path = self.get_tesseract_path()
        if not tess_path:
            raise FileNotFoundError(
                "Binario de Tesseract OCR no disponible. Configure la ruta en SettingsManager "
                "o instale Tesseract en el sistema."
            )

        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Archivo de entrada no encontrado: '{input_path}'")

        if fitz is None:
            raise RuntimeError("PyMuPDF no está disponible en el entorno.")

        startupinfo, creationflags = self._get_subprocess_flags()
        env = self._get_env_with_tessdata(tess_path)

        ext = os.path.splitext(input_path)[1].lower()
        out_dir = os.path.dirname(os.path.abspath(output_pdf))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        with tempfile.TemporaryDirectory(prefix="supra_ocr_") as temp_dir:
            # Caso 1: Entrada es una imagen directa
            if ext in IMAGE_EXTENSIONS:
                out_base = os.path.join(temp_dir, "ocr_result")
                cmd = [tess_path, input_path, out_base, "-l", lang, "pdf"]
                res = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                    startupinfo=startupinfo,
                    creationflags=creationflags,
                    timeout=120
                )
                if res.returncode != 0:
                    raise RuntimeError(f"Fallo de Tesseract al generar PDF: {res.stderr.strip()}")

                gen_pdf = out_base + ".pdf"
                if not os.path.exists(gen_pdf):
                    raise FileNotFoundError(f"Tesseract no generó el archivo esperado '{gen_pdf}'.")

                shutil.copy2(gen_pdf, output_pdf)
                if progress_callback:
                    progress_callback(100)
                return os.path.abspath(output_pdf)

            # Caso 2: Entrada es un documento PDF
            elif ext == ".pdf":
                doc = fitz.open(input_path)
                try:
                    total_pages = len(doc)
                    if total_pages == 0:
                        raise ValueError(f"El documento PDF '{input_path}' no contiene páginas.")

                    zoom = dpi / 72.0
                    matrix = fitz.Matrix(zoom, zoom)
                    page_pdf_paths: List[str] = []

                    for p_num in range(total_pages):
                        if status_callback:
                            status_callback(f"OCR: página {p_num + 1} de {total_pages}...")
                        if progress_callback:
                            progress_callback(int(p_num * 90 / total_pages))
                        page = doc.load_page(p_num)
                        pix = page.get_pixmap(matrix=matrix, alpha=False)
                        page_img_path = os.path.join(temp_dir, f"page_{p_num:04d}.png")
                        pix.save(page_img_path)

                        page_out_base = os.path.join(temp_dir, f"page_ocr_{p_num:04d}")
                        cmd = [tess_path, page_img_path, page_out_base, "-l", lang, "pdf"]
                        res = subprocess.run(
                            cmd,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                            encoding="utf-8",
                            errors="replace",
                            env=env,
                            startupinfo=startupinfo,
                            creationflags=creationflags,
                            timeout=180
                        )
                        if res.returncode != 0:
                            raise RuntimeError(
                                f"Fallo en OCR de la página {p_num + 1} de '{input_path}': {res.stderr.strip()}"
                            )

                        single_pdf = page_out_base + ".pdf"
                        if not os.path.exists(single_pdf):
                            raise FileNotFoundError(f"No se generó el PDF para la página {p_num + 1}.")
                        page_pdf_paths.append(single_pdf)

                    # Combinar todas las páginas en el PDF resultante
                    merged_doc = fitz.open()
                    try:
                        for sp_path in page_pdf_paths:
                            sp_doc = fitz.open(sp_path)
                            merged_doc.insert_pdf(sp_doc)
                            sp_doc.close()
                        merged_doc.save(output_pdf)
                    finally:
                        merged_doc.close()

                    if progress_callback:
                        progress_callback(100)

                    return os.path.abspath(output_pdf)

                finally:
                    doc.close()

            else:
                raise ValueError(
                    f"Formato no soportado para OCR: '{ext}'. Se aceptan imágenes ({', '.join(sorted(IMAGE_EXTENSIONS))}) o .pdf."
                )


# Instancia singleton predeterminada
ocr_engine = OCREngine()
