"""
Módulo de Internacionalización y Localización (i18n) para SupraPDF Studio (v1.0.2 Verdant).
Proporciona soporte permanente para 6 idiomas:
  - Español (es) [Predeterminado]
  - Inglés (en)
  - Francés (fr)
  - Portugués (pt)
  - Chino Simplificado (zh)
  - Ruso (ru)

Carga dinámicamente archivos JSON desde 'locales/' con fallback automático al español (es)
y emite señales Qt en tiempo real para actualización instantánea de la interfaz
(incluyendo soporte bidireccional Markdown .md, conversiones Office e IA offline).
"""

import os
import json
from typing import Any, Optional, Dict
from PySide6.QtCore import QObject, Signal

from core.config import get_locales_dir


SUPPORTED_LANGUAGES: Dict[str, str] = {
    "es": "Español (Predeterminado)",
    "en": "English",
    "fr": "Français",
    "pt": "Português",
    "zh": "简体中文",
    "ru": "Русский",
}

DEFAULT_LANGUAGE = "es"


class I18nManager(QObject):
    """Gestor singleton reactivo de internacionalización (i18n)."""

    language_changed = Signal(str)

    _instance: Optional["I18nManager"] = None

    @classmethod
    def get_instance(cls) -> "I18nManager":
        """Retorna la instancia singleton de I18nManager."""
        if cls._instance is None:
            cls._instance = I18nManager()
        return cls._instance

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        super().__init__()
        self._locales_dir = get_locales_dir()
        self._current_lang = DEFAULT_LANGUAGE
        self._translations: Dict[str, dict] = {}

        # Precargar diccionario base de español (fallback)
        self.load_language(DEFAULT_LANGUAGE)

        # Cargar preferencia de idioma si settings_manager está listo
        try:
            from core.settings_manager import settings_manager
            saved_lang = settings_manager.language
            if saved_lang in SUPPORTED_LANGUAGES and saved_lang != DEFAULT_LANGUAGE:
                self.set_language(saved_lang)
        except Exception:
            pass

        self._initialized = True

    @property
    def current_language(self) -> str:
        """Código ISO de dos letras del idioma activo (es, en, fr, pt, zh, ru)."""
        return self._current_lang

    def get_current_language(self) -> str:
        """Retorna el código ISO del idioma activo."""
        return self._current_lang

    def get_supported_languages(self) -> Dict[str, str]:
        """Retorna diccionario con códigos y nombres legibles con bandera."""
        return dict(SUPPORTED_LANGUAGES)

    def load_language(self, lang_code: str) -> dict:
        """
        Carga el diccionario JSON de traducción para el idioma solicitado.
        Retorna el diccionario y lo almacena en caché en memoria.
        """
        if lang_code in self._translations:
            return self._translations[lang_code]

        locale_file = os.path.join(self._locales_dir, f"{lang_code}.json")
        loaded_data = {}

        if os.path.isfile(locale_file):
            try:
                with open(locale_file, "r", encoding="utf-8") as f:
                    loaded_data = json.load(f)
            except Exception as e:
                print(f"[i18n] Error al cargar locale {lang_code} desde {locale_file}: {e}")

        self._translations[lang_code] = loaded_data
        return loaded_data

    def set_language(self, lang_code: str) -> bool:
        """
        Establece el idioma activo, asegura su carga y emite 'language_changed'.
        """
        if lang_code not in SUPPORTED_LANGUAGES:
            return False

        # Asegurar carga del idioma y del fallback español
        self.load_language(DEFAULT_LANGUAGE)
        self.load_language(lang_code)

        old_lang = self._current_lang
        self._current_lang = lang_code

        if old_lang != lang_code:
            self.language_changed.emit(lang_code)
        return True

    def _resolve_key(self, data: dict, key: str) -> Any:
        """Busca claves anidadas usando notación de puntos (ej. 'sidebar.merge')."""
        if not data or not isinstance(data, dict):
            return None
        parts = key.split(".")
        current = data
        for part in parts:
            if not isinstance(current, dict) or part not in current:
                return None
            current = current[part]
        return current

    def tr(self, key: str, default: Optional[str] = None, **kwargs) -> str:
        """
        Traduce una clave usando el idioma activo con fallback automático a español.
        Soporta interpolación segura de parámetros formateados con kwargs.
        """
        # 1. Búsqueda en idioma actual
        active_dict = self._translations.get(self._current_lang, {})
        val = self._resolve_key(active_dict, key)

        # 2. Fallback automático al español si falta la clave
        if val is None and self._current_lang != DEFAULT_LANGUAGE:
            fallback_dict = self._translations.get(DEFAULT_LANGUAGE, {})
            val = self._resolve_key(fallback_dict, key)

        # 3. Fallback al valor por defecto o clave original
        if val is None:
            val = default if default is not None else key

        # 4. Formateo de variables dinámicas si corresponde
        if isinstance(val, str) and kwargs:
            try:
                val = val.format(**kwargs)
            except (KeyError, IndexError, ValueError):
                pass

        return str(val)

    def tr_list(self, key: str, default: Optional[list] = None) -> list:
        """
        Retorna una lista de cadenas traduciendo la clave especificada,
        con fallback automático al español si no existe.
        """
        active_dict = self._translations.get(self._current_lang, {})
        val = self._resolve_key(active_dict, key)

        if (val is None or not isinstance(val, list)) and self._current_lang != DEFAULT_LANGUAGE:
            fallback_dict = self._translations.get(DEFAULT_LANGUAGE, {})
            val = self._resolve_key(fallback_dict, key)

        if val is None or not isinstance(val, list):
            val = default if default is not None else []

        return list(val)


# Instancia global singleton
i18n = I18nManager()


def tr(key: str, default: Optional[str] = None, **kwargs) -> str:
    """Función de acceso directo global para traducción i18n."""
    return i18n.tr(key, default=default, **kwargs)


def tr_list(key: str, default: Optional[list] = None) -> list:
    """Función de acceso directo global para obtener listas i18n."""
    return i18n.tr_list(key, default=default)
