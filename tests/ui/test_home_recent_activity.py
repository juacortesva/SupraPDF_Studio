"""
Pruebas unitarias de UI para Recent Activity en HomePanel y el catálogo compartido de herramientas.
"""

import os
import subprocess
from unittest.mock import MagicMock

from PySide6.QtWidgets import QMessageBox
from PySide6.QtGui import QDesktopServices

import ui.panels.home_panel as home_panel_module
from ui.panels.home_panel import HomePanel, RecentActivityItem
from utils.tool_catalog import (
    TOOL_ALIASES,
    resolve_tool_id,
    get_tool_meta,
    get_tool_label,
)
from core.i18n import i18n


class TestHomeRecentActivity:
    """Verifica el contrato de datos, apertura de archivos, alias e i18n de RecentActivityItem."""

    def test_compress_record_displays_real_basename_meta_and_opens_file_and_folder(
        self, qapp, tmp_path, monkeypatch
    ):
        i18n.set_language("es")
        out_pdf = tmp_path / "informe_comprimido.pdf"
        out_pdf.write_bytes(b"%PDF-1.4 compressed")

        record = {
            "id": 1,
            "timestamp": "2026-12-25 14:30:00",
            "tool_id": "compress",
            "input_path": str(tmp_path / "informe.pdf"),
            "output_path": str(out_pdf),
            "status": "SUCCESS",
        }

        item = RecentActivityItem(record)
        try:
            assert item.name_lbl.text() == "informe_comprimido.pdf"
            assert item.name_lbl.text() != "Documento"
            assert item.name_lbl.toolTip() == str(out_pdf)
            assert item.tool_id == "compress"
            assert item.tool_meta["icon"] == get_tool_meta("compress")["icon"]
            assert item.tool_meta["color"] == get_tool_meta("compress")["color"]

            assert item.btn_open_file is not None
            assert item.btn_open_folder is not None
            assert not item.btn_open_file.isHidden()
            assert not item.btn_open_folder.isHidden()

            opened_files = []
            opened_urls = []
            popen_calls = []

            if hasattr(os, "startfile"):
                monkeypatch.setattr(os, "startfile", lambda p: opened_files.append(p))
            monkeypatch.setattr(QDesktopServices, "openUrl", lambda u: opened_urls.append(u))
            monkeypatch.setattr(subprocess, "Popen", lambda cmd: popen_calls.append(cmd))

            item.btn_open_file.click()
            if os.name == "nt":
                assert opened_files == [os.path.normpath(str(out_pdf))]
            else:
                assert len(opened_urls) == 1

            item.btn_open_folder.click()
            if os.name == "nt":
                assert len(popen_calls) == 1
                assert os.path.normpath(str(out_pdf)) in popen_calls[0]
            else:
                assert len(opened_urls) >= 1
        finally:
            item.close()

    def test_ai_chat_record_with_empty_output_falls_back_to_input_path(self, qapp, tmp_path):
        i18n.set_language("es")
        in_pdf = tmp_path / "contrato_analizado.pdf"
        in_pdf.write_bytes(b"%PDF-1.4 input")

        record = {
            "id": 2,
            "timestamp": "2026-12-25 15:00:00",
            "tool_id": "ai_assistant",
            "input_path": str(in_pdf),
            "output_path": "",
            "status": "SUCCESS",
        }

        item = RecentActivityItem(record)
        try:
            assert item.resolved_path == str(in_pdf)
            assert item.name_lbl.text() == "contrato_analizado.pdf"
            assert item.name_lbl.text() != "Documento"
            assert item.name_lbl.toolTip() == str(in_pdf)
            assert item.btn_open_file is not None
            assert item.btn_open_folder is not None
        finally:
            item.close()

    def test_legacy_ai_chat_alias_resolves_to_ai_assistant_metadata(self, qapp, tmp_path):
        assert TOOL_ALIASES["ai_chat"] == "ai_assistant"
        assert resolve_tool_id("ai_chat") == "ai_assistant"
        assert get_tool_meta("ai_chat") == get_tool_meta("ai_assistant")
        assert get_tool_label("ai_chat") == get_tool_label("ai_assistant")

        # Fallback seguro para generic y desconocidos
        assert resolve_tool_id("generic") == "generic"
        assert resolve_tool_id("unknown_xyz") == "generic"
        assert resolve_tool_id(None) == "generic"
        assert "icon" in get_tool_meta("generic")
        assert "color" in get_tool_meta("unknown_xyz")

        pdf_file = tmp_path / "legacy_ai.pdf"
        pdf_file.write_bytes(b"%PDF-1.4")
        item = RecentActivityItem({
            "id": 3,
            "timestamp": "2026-12-25 15:10:00",
            "tool_id": "ai_chat",
            "input_path": "",
            "output_path": str(pdf_file),
            "status": "SUCCESS",
        })
        try:
            assert item.tool_id == "ai_assistant"
            assert item.tool_meta["icon"] == get_tool_meta("ai_assistant")["icon"]
            assert item.tool_meta["color"] == get_tool_meta("ai_assistant")["color"]
        finally:
            item.close()

    def test_deleted_file_shows_warning_instead_of_failing_silently(
        self, qapp, tmp_path, monkeypatch
    ):
        i18n.set_language("es")
        deleted_pdf = tmp_path / "borrado.pdf"
        # No se crea en disco para simular archivo eliminado

        record = {
            "id": 4,
            "timestamp": "2026-12-25 15:20:00",
            "tool_id": "merge",
            "input_path": "",
            "output_path": str(deleted_pdf),
            "status": "SUCCESS",
        }

        warning_mock = MagicMock()
        monkeypatch.setattr(QMessageBox, "warning", warning_mock)

        item = RecentActivityItem(record)
        try:
            assert item.file_exists is False
            assert item.name_lbl.text() == "borrado.pdf"
            assert str(deleted_pdf) in item.name_lbl.toolTip()
            assert item.btn_open_file is not None

            item.btn_open_file.click()
            assert warning_mock.call_count == 1
        finally:
            item.close()

    def test_retranslate_ui_updates_status_badge_and_tool_labels(
        self, qapp, tmp_path, monkeypatch
    ):
        out_pdf = tmp_path / "doc_i18n.pdf"
        out_pdf.write_bytes(b"%PDF-1.4")

        sample_records = [
            {
                "id": 10,
                "timestamp": "2026-12-25 16:00:00",
                "tool_id": "compress",
                "input_path": "",
                "output_path": str(out_pdf),
                "status": "SUCCESS",
            },
            {
                "id": 9,
                "timestamp": "2026-12-25 15:55:00",
                "tool_id": "repair",
                "input_path": "",
                "output_path": str(out_pdf),
                "status": "FAILED",
            },
        ]

        monkeypatch.setattr(
            home_panel_module.history_repo,
            "get_history",
            lambda limit=5: sample_records[:limit],
        )

        i18n.set_language("es")
        panel = HomePanel()
        try:
            items_es = [
                panel.recent_list_layout.itemAt(i).widget()
                for i in range(panel.recent_list_layout.count())
            ]
            assert len(items_es) == 2
            assert items_es[0].status_lbl.text() == "Éxito"
            assert items_es[1].status_lbl.text() == "Error"
            assert "Comprimir PDF" in items_es[0].ts_lbl.text()

            # Cambiar a inglés y verificar actualización dinámica
            i18n.set_language("en")
            items_en = [
                panel.recent_list_layout.itemAt(i).widget()
                for i in range(panel.recent_list_layout.count())
            ]
            assert len(items_en) == 2
            assert items_en[0].status_lbl.text() == "Success"
            assert items_en[1].status_lbl.text() == "Error"
            assert "Compress PDF" in items_en[0].ts_lbl.text()

            # Cambiar a francés para confirmar estado distinto en ambos casos
            i18n.set_language("fr")
            items_fr = [
                panel.recent_list_layout.itemAt(i).widget()
                for i in range(panel.recent_list_layout.count())
            ]
            assert items_fr[0].status_lbl.text() == "Succès"
            assert items_fr[1].status_lbl.text() == "Erreur"
        finally:
            i18n.set_language("es")
            panel.close()

    def test_qmessagebox_parented_to_recent_item_respects_light_and_dark_theme(self, qapp, tmp_path):
        from utils.theme import set_current_theme, get_theme_stylesheet

        light_qss = get_theme_stylesheet("light")
        dark_qss = get_theme_stylesheet("dark")
        assert "QMessageBox QPushButton" in light_qss
        assert "QMessageBox QPushButton" in dark_qss

        set_current_theme("light", qapp)
        panel = HomePanel()
        try:
            item = RecentActivityItem({
                "id": 99,
                "timestamp": "2026-12-25 16:30:00",
                "tool_id": "merge",
                "input_path": "",
                "output_path": str(tmp_path / "missing.pdf"),
                "status": "SUCCESS",
            })
            panel.recent_list_layout.addWidget(item)

            mb_light = QMessageBox(item)
            mb_light.setText("Archivo no encontrado")
            mb_light.setStandardButtons(QMessageBox.StandardButton.Ok)
            mb_light.ensurePolished()
            bg_light = mb_light.grab().toImage().pixelColor(2, 2)
            assert bg_light.red() > 240 and bg_light.green() > 240 and bg_light.blue() > 240, (
                f"QMessageBox en tema claro no debe tener fondo oscuro: {bg_light.name()}"
            )
            mb_light.close()
            mb_light.deleteLater()

            set_current_theme("dark", qapp)
            mb_dark = QMessageBox(item)
            mb_dark.setText("Archivo no encontrado")
            mb_dark.setStandardButtons(QMessageBox.StandardButton.Ok)
            mb_dark.ensurePolished()
            bg_dark = mb_dark.grab().toImage().pixelColor(2, 2)
            assert bg_dark.red() < 60 and bg_dark.green() < 60 and bg_dark.blue() < 60, (
                f"QMessageBox en tema oscuro debe tener fondo oscuro: {bg_dark.name()}"
            )
            mb_dark.close()
            mb_dark.deleteLater()
        finally:
            from tests.conftest import cleanup_qt_widgets

            panel.close()
            panel.deleteLater()
            cleanup_qt_widgets(qapp)
            set_current_theme("dark", qapp)
