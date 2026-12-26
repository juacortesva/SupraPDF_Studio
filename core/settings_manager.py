"""
Gestor de Configuración Persistente (Singleton) para SupraPDF Studio (v1.0.2 Verdant).
Carga y almacena las preferencias del usuario en 'config/user_settings.json':
  - input_directory: Ruta predeterminada de entrada para diálogos de apertura (vacía por defecto)
  - output_directory: Ruta general de salida (por defecto Downloads)
  - output_mode: Modo de guardado ('single' o 'by_category')
  - category_pdf_dir: Ruta específica para PDFs (por defecto Downloads/PDFs)
  - category_conversion_dir: Ruta para conversiones a Office (por defecto Downloads/Conversiones)
  - category_image_dir: Ruta para imágenes extraídas/convertidas (por defecto Downloads/Imagenes)
  - auto_open_output: Booleano (por defecto True)
  - image_to_pdf_margin: Opción de márgenes ('none' / 0mm, 'small' / 10mm, 'large' / 20mm)
  - default_page_size: Tamaño de página ('Letter', 'A4', 'Fit_Image')
  - auto_scrub_metadata: Booleano para limpiar datos personales al exportar (por defecto False)
  - default_compression_ratio: Nivel de compresión ('medium', 'high', 'lossless')
"""
import os
import json
from pathlib import Path
from typing import Any, Optional
import pymupdf as fitz

from core.config import (
    get_default_output_dir,
    get_default_category_dirs,
    get_config_file_path,
)


class SettingsManager:
    """Singleton que gestiona las preferencias persistentes del usuario en JSON."""

    _instance: Optional["SettingsManager"] = None

    VALID_MARGINS = ("none", "small", "large")
    VALID_PAGE_SIZES = ("Letter", "A4", "Fit_Image")
    VALID_COMPRESSION = ("medium", "high", "lossless")
    VALID_OUTPUT_MODES = ("single", "by_category")
    VALID_LANGUAGES = ("es", "en", "fr", "pt", "zh", "ru")
    VALID_THEMES = ("dark", "light", "system")

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, config_path: Optional[str] = None):
        if getattr(self, "_initialized", False) and config_path is None:
            return
        self._config_path = config_path or get_config_file_path()
        self._settings: dict[str, Any] = self._default_schema()
        self.load()
        self._initialized = True

    @staticmethod
    def _default_schema() -> dict[str, Any]:
        default_dl = get_default_output_dir()
        cat_defaults = get_default_category_dirs()
        return {
            "language": "es",
            "input_directory": "",
            "output_directory": default_dl,
            "output_mode": "single",                      # 'single' o 'by_category'
            "category_pdf_dir": cat_defaults["pdf"],       # Downloads/PDFs
            "category_conversion_dir": cat_defaults["conversion"],  # Downloads/Conversiones
            "category_image_dir": cat_defaults["image"],   # Downloads/Imagenes
            "auto_open_output": True,
            "image_to_pdf_margin": "none",          # 'none' (0mm), 'small' (10mm), 'large' (20mm)
            "default_page_size": "A4",              # 'Letter', 'A4', 'Fit_Image'
            "auto_scrub_metadata": False,           # Limpiar metadatos personales al exportar
            "default_compression_ratio": "medium",  # 'medium', 'high', 'lossless'
            "theme": "dark",                        # 'dark', 'light', 'system'
            "user_nickname": "",                    # Nombre o apodo para saludo personalizado
            "enable_beta_features": False,           # Funciones experimentales (Beta: OCR, etc.)
        }

    @property
    def config_path(self) -> str:
        return self._config_path

    def load(self) -> dict[str, Any]:
        """Carga las preferencias desde 'config/user_settings.json' o inicializa el archivo con valores por defecto."""
        defaults = self._default_schema()
        cat_defaults = get_default_category_dirs()
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    defaults.update(loaded)
            except Exception:
                pass

        # Validar valores e integridad
        if defaults.get("language") not in self.VALID_LANGUAGES:
            defaults["language"] = "es"
        raw_input_dir = defaults.get("input_directory")
        if isinstance(raw_input_dir, str) and raw_input_dir.strip():
            defaults["input_directory"] = os.path.normpath(raw_input_dir.strip())
        else:
            defaults["input_directory"] = ""
        if not defaults.get("output_directory"):
            defaults["output_directory"] = get_default_output_dir()
        if defaults.get("output_mode") not in self.VALID_OUTPUT_MODES:
            defaults["output_mode"] = "single"
        if not defaults.get("category_pdf_dir"):
            defaults["category_pdf_dir"] = cat_defaults["pdf"]
        if not defaults.get("category_conversion_dir"):
            defaults["category_conversion_dir"] = cat_defaults["conversion"]
        if not defaults.get("category_image_dir"):
            defaults["category_image_dir"] = cat_defaults["image"]

        if defaults.get("image_to_pdf_margin") not in self.VALID_MARGINS:
            defaults["image_to_pdf_margin"] = "none"
        if defaults.get("default_page_size") not in self.VALID_PAGE_SIZES:
            defaults["default_page_size"] = "A4"
        if defaults.get("default_compression_ratio") not in self.VALID_COMPRESSION:
            defaults["default_compression_ratio"] = "medium"
        if defaults.get("theme") not in self.VALID_THEMES:
            defaults["theme"] = "dark"
        defaults["user_nickname"] = str(defaults.get("user_nickname", "")).strip()
        defaults["auto_open_output"] = bool(defaults.get("auto_open_output", True))
        defaults["auto_scrub_metadata"] = bool(defaults.get("auto_scrub_metadata", False))
        defaults["enable_beta_features"] = bool(defaults.get("enable_beta_features", False))

        self._settings = defaults
        if not os.path.exists(self._config_path):
            self.save()
        return dict(self._settings)

    def save(self) -> bool:
        """Persiste el diccionario actual de preferencias en 'config/user_settings.json'."""
        try:
            os.makedirs(os.path.dirname(self._config_path) or ".", exist_ok=True)
            with open(self._config_path, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=4, ensure_ascii=False)
            return True
        except Exception:
            return False

    def get(self, key: str, default: Any = None) -> Any:
        return self._settings.get(key, default)

    def set(self, key: str, value: Any, save_now: bool = True) -> None:
        self._settings[key] = value
        if save_now:
            self.save()

    def update(self, new_values: dict[str, Any], save_now: bool = True) -> None:
        self._settings.update(new_values)
        if save_now:
            self.save()

    def reset_defaults(self) -> dict[str, Any]:
        self._settings = self._default_schema()
        self.save()
        return dict(self._settings)

    def get_all(self) -> dict[str, Any]:
        return dict(self._settings)

    # ── Propiedades tipadas de acceso rápido ──

    @property
    def language(self) -> str:
        lang = self._settings.get("language", "es")
        return lang if lang in self.VALID_LANGUAGES else "es"

    @property
    def input_directory(self) -> str:
        raw = self._settings.get("input_directory", "")
        if isinstance(raw, str) and raw.strip():
            return os.path.normpath(raw.strip())
        return ""

    @input_directory.setter
    def input_directory(self, path: Optional[str]) -> None:
        self.set_input_directory(path, save_now=True)

    def set_input_directory(self, path: Optional[str], save_now: bool = True) -> None:
        cleaned = os.path.normpath(path.strip()) if isinstance(path, str) and path.strip() else ""
        self._settings["input_directory"] = cleaned
        if save_now:
            self.save()

    @property
    def output_directory(self) -> str:
        out_dir = self._settings.get("output_directory") or get_default_output_dir()
        try:
            os.makedirs(out_dir, exist_ok=True)
            return out_dir
        except Exception:
            return get_default_output_dir()

    @property
    def output_mode(self) -> str:
        mode = self._settings.get("output_mode", "single")
        return mode if mode in self.VALID_OUTPUT_MODES else "single"

    @property
    def category_pdf_dir(self) -> str:
        d = self._settings.get("category_pdf_dir") or get_default_category_dirs()["pdf"]
        try:
            os.makedirs(d, exist_ok=True)
            return d
        except Exception:
            return self.output_directory

    @property
    def category_conversion_dir(self) -> str:
        d = self._settings.get("category_conversion_dir") or get_default_category_dirs()["conversion"]
        try:
            os.makedirs(d, exist_ok=True)
            return d
        except Exception:
            return self.output_directory

    @property
    def category_image_dir(self) -> str:
        d = self._settings.get("category_image_dir") or get_default_category_dirs()["image"]
        try:
            os.makedirs(d, exist_ok=True)
            return d
        except Exception:
            return self.output_directory

    def get_output_dir_for_category(self, category: str = "pdf") -> str:
        """
        Retorna la carpeta de salida configurada.
        Si 'output_mode' == 'by_category', retorna la ruta correspondiente según:
          - 'pdf': category_pdf_dir
          - 'conversion' / 'office' / 'word' / 'excel' / 'pptx': category_conversion_dir
          - 'image' / 'images': category_image_dir
        Si el modo es 'single' o la categoría no se especifica, retorna 'output_directory'.
        Crea la carpeta si no existe.
        """
        if self.output_mode == "by_category":
            cat_norm = (category or "pdf").lower().strip()
            if cat_norm in ("conversion", "office", "word", "excel", "pptx", "convert"):
                target = self.category_conversion_dir
            elif cat_norm in ("image", "images", "img"):
                target = self.category_image_dir
            else:
                target = self.category_pdf_dir
        else:
            target = self.output_directory

        try:
            os.makedirs(target, exist_ok=True)
            return target
        except Exception:
            return self.output_directory

    @property
    def auto_open_output(self) -> bool:
        return bool(self._settings.get("auto_open_output", True))

    @property
    def image_to_pdf_margin(self) -> str:
        val = self._settings.get("image_to_pdf_margin", "none")
        return val if val in self.VALID_MARGINS else "none"

    @property
    def default_page_size(self) -> str:
        val = self._settings.get("default_page_size", "A4")
        return val if val in self.VALID_PAGE_SIZES else "A4"

    @property
    def auto_scrub_metadata(self) -> bool:
        return bool(self._settings.get("auto_scrub_metadata", False))

    @property
    def default_compression_ratio(self) -> str:
        val = self._settings.get("default_compression_ratio", "medium")
        return val if val in self.VALID_COMPRESSION else "medium"

    @property
    def theme(self) -> str:
        val = self._settings.get("theme", "dark")
        return val if val in self.VALID_THEMES else "dark"

    def get_theme(self) -> str:
        return self.theme

    def set_theme(self, theme_val: str, save_now: bool = True) -> None:
        if theme_val in self.VALID_THEMES:
            self._settings["theme"] = theme_val
            if save_now:
                self.save()

    @property
    def user_nickname(self) -> str:
        return str(self._settings.get("user_nickname", "")).strip()

    def set_user_nickname(self, name: str, save_now: bool = True) -> None:
        self._settings["user_nickname"] = str(name).strip()
        if save_now:
            self.save()

    @property
    def enable_beta_features(self) -> bool:
        return bool(self._settings.get("enable_beta_features", False))

    def set_enable_beta_features(self, enabled: bool, save_now: bool = True) -> None:
        self._settings["enable_beta_features"] = bool(enabled)
        if save_now:
            self.save()

    # ── Helpers de traducción para motores de conversión y compresión ──

    def get_margin_points(self) -> float:
        """Retorna el margen en puntos PDF (1 mm = 2.83465 pt)."""
        margin_key = self.image_to_pdf_margin
        if margin_key == "small":
            return 28.35  # 10 mm
        elif margin_key == "large":
            return 56.69  # 20 mm
        return 0.0        # 0 mm ('none')

    def get_page_size_points(self) -> Optional[tuple[float, float]]:
        """
        Retorna (ancho_pt, alto_pt) según 'default_page_size',
        o None si es 'Fit_Image' (ajustar al tamaño de la imagen).
        """
        ps = self.default_page_size
        if ps == "Letter":
            return (612.0, 792.0)  # 8.5 x 11 in
        elif ps == "A4":
            return (595.28, 841.89)  # 210 x 297 mm
        return None  # 'Fit_Image'

    def get_compressor_profile_key(self) -> str:
        """Mapea 'default_compression_ratio' ('medium', 'high', 'lossless') al perfil de core/compressor.py."""
        ratio = self.default_compression_ratio
        if ratio == "high":
            return "max"
        elif ratio == "lossless":
            return "quality"
        return "balanced"

    def scrub_metadata_if_enabled(self, pdf_path: str) -> None:
        """
        Si 'auto_scrub_metadata' está activo y pdf_path es un archivo PDF válido,
        elimina todos los metadatos personales (Autor, Creador, Productor, Fechas, XMP).
        """
        if not self.auto_scrub_metadata:
            return
        if not pdf_path or not os.path.isfile(pdf_path) or not pdf_path.lower().endswith(".pdf"):
            return
        try:
            doc = fitz.open(pdf_path)
            doc.set_metadata({})
            try:
                doc.del_xml_metadata()
            except Exception:
                pass
            tmp_path = pdf_path + ".scrub.tmp.pdf"
            doc.save(tmp_path, garbage=3, deflate=True)
            doc.close()
            os.replace(tmp_path, pdf_path)
        except Exception:
            pass


# Instancia global singleton
settings_manager = SettingsManager()
