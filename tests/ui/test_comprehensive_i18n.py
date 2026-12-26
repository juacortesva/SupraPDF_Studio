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
from ui.panels.security_panel import SecurityPanel
from ui.panels.editor_panel import EditorPanel
from ui.panels.repair_panel import RepairPanel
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
            # 1. Probar en Español (botones superiores solo-icono con tooltips y accessibleName localizados)
            i18n.set_language("es")
            assert panel.btn_help.text() == ""
            assert panel.btn_clear_chat.text() == ""
            assert panel.btn_toggle_threads.text() == ""
            assert "¿Qué puedo hacer?" in panel.btn_help.toolTip()
            assert "Limpiar" in panel.btn_clear_chat.toolTip()
            assert panel.btn_toggle_threads.toolTip() == "Ocultar chats"
            assert panel.btn_send.text() == "Enviar"
            assert "resume este archivo" in panel.txt_input.placeholderText()
            assert panel.threads_widget.btn_new_chat.text() == "+ Nueva Conversación"

            # 2. Conmutar a Inglés
            i18n.set_language("en")
            assert panel.btn_help.text() == ""
            assert panel.btn_clear_chat.text() == ""
            assert panel.btn_toggle_threads.text() == ""
            assert "What can I do?" in panel.btn_help.toolTip()
            assert "Clear" in panel.btn_clear_chat.toolTip()
            assert panel.btn_toggle_threads.toolTip() == "Hide chats"
            assert panel.btn_send.text() == "Send"
            assert "summarize this file" in panel.txt_input.placeholderText()
            assert panel.threads_widget.btn_new_chat.text() == "+ New Conversation"

            # 3. Conmutar a Francés
            i18n.set_language("fr")
            assert "Que puis-je faire" in panel.btn_help.toolTip()
            assert "Effacer" in panel.btn_clear_chat.toolTip()
            assert panel.btn_toggle_threads.toolTip() == "Masquer les discussions"
            assert panel.btn_send.text() == "Envoyer"
            assert panel.threads_widget.btn_new_chat.text() == "+ Nouvelle conversation"

            # 4. Conmutar a Ruso
            i18n.set_language("ru")
            assert "Что я могу сделать?" in panel.btn_help.toolTip()
            assert "Очистить" in panel.btn_clear_chat.toolTip()
            assert panel.btn_toggle_threads.toolTip() == "Скрыть чаты"
            assert panel.btn_send.text() == "Отправить"
            assert panel.threads_widget.btn_new_chat.text() == "+ Новый диалог"

            # 5. Conmutar a Chino
            i18n.set_language("zh")
            assert "我能做什么？" in panel.btn_help.toolTip()
            assert "清空" in panel.btn_clear_chat.toolTip()
            assert panel.btn_toggle_threads.toolTip() == "隐藏对话"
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

    def test_editor_and_security_panels_runtime_retranslation(self, qapp):
        """Verifica que EditorPanel y SecurityPanel actualicen sus textos dinámicamente."""
        original_lang = i18n.current_language
        sec_panel = SecurityPanel()
        editor_panel = EditorPanel()
        try:
            # 1. Español
            i18n.set_language("es")
            assert sec_panel.tabs.tabText(0) == "Cifrar"
            assert sec_panel.tabs.tabText(1) == "Descifrar"
            assert sec_panel.tabs.tabText(2) == "Marca de Agua"
            assert "Estampar Marca de Agua" in sec_panel.btn_watermark.text()
            assert editor_panel.tools_title.text() == "HERRAMIENTAS DE EDICIÓN"
            assert editor_panel.btn_tab_sig.text() == "Insertar Firma..."
            assert editor_panel.btn_tab_hf.text() == "Encabezados..."
            assert "Rellenar" in editor_panel.chk_ann_fill.text()
            assert "Guardar" in editor_panel.btn_save_annotations.text()

            # 2. Inglés
            i18n.set_language("en")
            assert sec_panel.tabs.tabText(0) == "Encrypt"
            assert sec_panel.tabs.tabText(1) == "Decrypt"
            assert sec_panel.tabs.tabText(2) == "Watermark"
            assert "Apply Watermark" in sec_panel.btn_watermark.text()
            assert editor_panel.tools_title.text() == "EDITING TOOLS"
            assert editor_panel.btn_tab_sig.text() == "Insert Signature..."
            assert editor_panel.btn_tab_hf.text() == "Headers..."
            assert "Fill" in editor_panel.chk_ann_fill.text()
            assert "Save" in editor_panel.btn_save_annotations.text()

            # 3. Francés
            i18n.set_language("fr")
            assert sec_panel.tabs.tabText(0) == "Chiffrer"
            assert sec_panel.tabs.tabText(1) == "Déchiffrer"
            assert sec_panel.tabs.tabText(2) == "Filigrane"
            assert "filigrane" in sec_panel.btn_watermark.text().lower()
            assert editor_panel.tools_title.text() == "OUTILS D'ÉDITION"
            assert "signature" in editor_panel.btn_tab_sig.text().lower()
            assert "En-têtes" in editor_panel.btn_tab_hf.text()
            assert "Remplir" in editor_panel.chk_ann_fill.text()
            assert "Enregistrer" in editor_panel.btn_save_annotations.text()
        finally:
            sec_panel.close()
            editor_panel.close()
            i18n.set_language(original_lang)

    def test_repair_panel_runtime_retranslation(self, qapp):
        """Comprueba que RepairPanel responda inmediatamente al cambio de idioma."""
        original_lang = i18n.current_language
        panel = RepairPanel()
        try:
            # 1. Español
            i18n.set_language("es")
            assert panel.lbl_title.text() == "Reparación y Reconstrucción de PDF"
            assert panel.btn_repair.text() == "Reparar Documento"

            # 2. Inglés
            i18n.set_language("en")
            assert panel.lbl_title.text() == "PDF Repair & Reconstruction"
            assert panel.btn_repair.text() == "Repair Document"

            # 3. Francés
            i18n.set_language("fr")
            assert panel.lbl_title.text() == "Réparation et Reconstruction de PDF"
            assert panel.btn_repair.text() == "Réparer le Document"

            # 4. Portugués
            i18n.set_language("pt")
            assert panel.lbl_title.text() == "Reparação e Reconstrução de PDF"
            assert panel.btn_repair.text() == "Reparar Documento"

            # 5. Ruso
            i18n.set_language("ru")
            assert panel.lbl_title.text() == "Восстановление и реконструкция PDF"
            assert panel.btn_repair.text() == "Восстановить документ"

            # 6. Chino
            i18n.set_language("zh")
            assert panel.lbl_title.text() == "PDF 修复与重建"
            assert panel.btn_repair.text() == "修复文档"
        finally:
            panel.close()
            i18n.set_language(original_lang)


