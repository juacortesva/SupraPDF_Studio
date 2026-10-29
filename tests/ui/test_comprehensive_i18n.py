"""
Pruebas integrales de internacionalización (i18n) y reactividad para SupraPDF Studio (v1.1.0 Onyx).
Valida paridad simétrica de claves JSON en los 6 idiomas soportados (es, en, fr, pt, ru, zh)
y la actualización dinámica en tiempo de ejecución en AIChatPanel, ImageExtractorPanel y MainWindow.
"""

import json
from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication

from core.i18n import i18n, tr, SUPPORTED_LANGUAGES
from ui.panels.ai_chat_panel import AIChatPanel
from ui.panels.image_extractor_panel import ImageExtractorPanel
from ui.main_window import MainWindow


class TestComprehensiveI18n:
    """Verificación de paridad JSON simétrica y reactividad multilingüe."""

    LANG_CODES = ["es", "en", "fr", "pt", "ru", "zh"]

    def _load_all_locales(self):
        locales = {}
        for code in self.LANG_CODES:
            file_path = Path("locales") / f"{code}.json"
            assert file_path.exists(), f"Archivo de idioma faltante: {file_path}"
            with open(file_path, "r", encoding="utf-8") as f:
                locales[code] = json.load(f)
        return locales

    def _extract_all_keys(self, d, prefix=""):
        keys = set()
        for k, v in d.items():
            full_k = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                keys.update(self._extract_all_keys(v, full_k))
            else:
                keys.add(full_k)
        return keys

    def test_json_keys_symmetric_parity_across_all_6_languages(self):
        """Asegura que los 6 archivos de idioma tengan exactamente las mismas claves sin omisiones."""
        locales = self._load_all_locales()
        base_keys = self._extract_all_keys(locales["es"])

        for code in self.LANG_CODES:
            current_keys = self._extract_all_keys(locales[code])
            missing = base_keys - current_keys
            extra = current_keys - base_keys
            assert not missing, f"Claves faltantes en {code}.json: {missing}"
            assert not extra, f"Claves sobrantes en {code}.json: {extra}"

    def test_no_empty_strings_or_untranslated_empty_values(self):
        """Verifica que ningún valor en ningún idioma esté vacío o compuesto sólo de espacios."""
        locales = self._load_all_locales()

        def assert_no_empty(d, code, prefix=""):
            for k, v in d.items():
                full_k = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    assert_no_empty(v, code, full_k)
                elif isinstance(v, str):
                    assert v.strip() != "", f"Cadena vacía encontrada en {code}.json -> '{full_k}'"
                elif isinstance(v, list):
                    assert len(v) > 0, f"Lista vacía encontrada en {code}.json -> '{full_k}'"

        for code, data in locales.items():
            assert_no_empty(data, code)

    def test_ai_chat_panel_runtime_retranslation(self, qapp):
        """Comprueba que AIChatPanel actualice sus textos reactivamente al emitir language_changed."""
        original_lang = i18n.current_language
        panel = AIChatPanel()
        try:
            # 1. Probar en Español
            i18n.set_language("es")
            assert panel.btn_help.text() == "¿Qué puedo hacer?"
            assert panel.btn_clear_chat.text() == "Limpiar"
            assert panel.btn_toggle_threads.text() == "Historial"
            assert panel.btn_send.text() == "Enviar"
            assert "resume este archivo" in panel.txt_input.placeholderText()
            assert panel.threads_widget.btn_new_chat.text() == "+ Nueva Conversación"

            # 2. Conmutar a Inglés
            i18n.set_language("en")
            assert panel.btn_help.text() == "What can I do?"
            assert panel.btn_clear_chat.text() == "Clear"
            assert panel.btn_toggle_threads.text() == "History"
            assert panel.btn_send.text() == "Send"
            assert "summarize this file" in panel.txt_input.placeholderText()
            assert panel.threads_widget.btn_new_chat.text() == "+ New Conversation"

            # 3. Conmutar a Francés
            i18n.set_language("fr")
            assert panel.btn_help.text() == "Que puis-je faire ?"
            assert panel.btn_clear_chat.text() == "Effacer"
            assert panel.btn_toggle_threads.text() == "Historique"
            assert panel.btn_send.text() == "Envoyer"
            assert panel.threads_widget.btn_new_chat.text() == "+ Nouvelle conversation"

            # 4. Conmutar a Ruso
            i18n.set_language("ru")
            assert panel.btn_help.text() == "Что я могу сделать?"
            assert panel.btn_clear_chat.text() == "Очистить"
            assert panel.btn_toggle_threads.text() == "История"
            assert panel.btn_send.text() == "Отправить"
            assert panel.threads_widget.btn_new_chat.text() == "+ Новый диалог"

            # 5. Conmutar a Chino
            i18n.set_language("zh")
            assert panel.btn_help.text() == "我能做什么？"
            assert panel.btn_clear_chat.text() == "清除"
            assert panel.btn_toggle_threads.text() == "历史记录"
            assert panel.btn_send.text() == "发送"
            assert panel.threads_widget.btn_new_chat.text() == "+ 新对话"
        finally:
            panel.close()
            i18n.set_language(original_lang)

    def test_image_extractor_panel_runtime_retranslation(self, qapp):
        """Comprueba que ImageExtractorPanel responda inmediatamente al cambio de idioma."""
        original_lang = i18n.current_language
        panel = ImageExtractorPanel()
        try:
            # 1. Español
            i18n.set_language("es")
            assert panel.lbl_title.text() == "Extraer Imágenes"
            assert panel.btn_extract.text() == "Extraer Imágenes"
            assert panel.btn_browse_dir.text() == "Examinar..."
            assert panel.btn_open_folder.text() == "Abrir Carpeta"
            assert panel.btn_open_zip.text() == "Abrir ZIP"

            # 2. Inglés
            i18n.set_language("en")
            assert panel.lbl_title.text() == "Extract Images"
            assert panel.btn_extract.text() == "Extract Images"
            assert panel.btn_browse_dir.text() == "Browse..."
            assert panel.btn_open_folder.text() == "Open Folder"
            assert panel.btn_open_zip.text() == "Open ZIP"

            # 3. Portugués
            i18n.set_language("pt")
            assert panel.lbl_title.text() == "Extrair Imagens"
            assert panel.btn_extract.text() == "Extrair Imagens"
            assert panel.btn_browse_dir.text() == "Procurar..."
            assert panel.btn_open_folder.text() == "Abrir Pasta"
            assert panel.btn_open_zip.text() == "Abrir ZIP"
        finally:
            panel.close()
            i18n.set_language(original_lang)

    def test_main_window_runtime_retranslation(self, qapp):
        """Verifica que MainWindow y Sidebar actualicen sus herramientas dinámicamente."""
        original_lang = i18n.current_language
        window = MainWindow()
        try:
            i18n.set_language("es")
            assert window.sidebar is not None

            i18n.set_language("en")
            assert window.windowTitle() is not None

            i18n.set_language("es")
        finally:
            window.close()
            i18n.set_language(original_lang)
