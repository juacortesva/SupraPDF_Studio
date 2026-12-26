"""
Pruebas UI y de integración para Lote B3:
  1. ConvertPanel (AnyToPdfView): botón × por archivo, contador y selector inline de modo
     único vs. PDFs individuales (sin ZIP, usando get_unique_output_path()).
  2. Menú unificado 'Continue processing in...' (máx. 5 recientes + submenú ...more,
     exclusión de herramienta actual / history / settings y respeto a enable_beta_features).
  3. HistoryPanel: verticalHeader oculto, sin QScrollArea anidado, contraste de título Onyx
     y re-traducción completa de cabeceras, estados y herramientas (incl. alias ai_chat).
  4. EditorPanel: QScrollArea en las 4 pestañas, sincronización bidireccional segura
     slider_ann_width <-> spin_ann_width y herencia de flechas PNG globales.
  5. SplitPanel & ProgressPanel: textos localizados dinámicos y flechas globales en pages_per_part.
"""

from __future__ import annotations

import os
from unittest.mock import MagicMock

import pymupdf as fitz
from PySide6.QtCore import QRect
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QGroupBox, QHeaderView, QMessageBox, QPushButton, QScrollArea, QStyleOptionViewItem

from core.converter import convert_files_to_separate_pdfs
from core.i18n import i18n
from core.settings_manager import settings_manager
from ui.panels.convert_panel import ConvertPanel, QueueFileRowWidget
from ui.panels.editor_panel import EditorPanel, ROLE_THUMB_RAW, ThumbnailItemDelegate
import ui.panels.history_panel as history_panel_module
from ui.panels.history_panel import HistoryPanel
from ui.panels.merge_panel import MergePanel
from ui.panels.split_panel import SplitPanel
from ui.progress_panel import ProgressPanel
from utils.theme import get_theme_tokens, set_current_theme
from utils.tool_catalog import build_continue_menu, get_continue_tool_groups


def _make_sample_pdf(path, pages: int = 2) -> str:
    doc = fitz.open()
    for i in range(pages):
        p = doc.new_page(width=400, height=400)
        p.insert_text((40, 60), f"Sample page {i + 1}")
    doc.save(str(path))
    doc.close()
    return str(path)


# ──────────────────────────────────────────────────────────────────────────────
# 1. ConvertPanel: Botón × individual y modo consolidado vs. PDFs individuales
# ──────────────────────────────────────────────────────────────────────────────

def test_convert_panel_individual_remove_and_multi_mode_visibility(qapp, tmp_path):
    """Cada fila tiene botón × individual y el selector de modo múltiple solo se muestra con >=2 archivos."""
    f1 = tmp_path / "uno.md"
    f2 = tmp_path / "dos.md"
    f3 = tmp_path / "tres.md"
    f1.write_text("# Uno\nContenido 1", encoding="utf-8")
    f2.write_text("# Dos\nContenido 2", encoding="utf-8")
    f3.write_text("# Tres\nContenido 3", encoding="utf-8")

    orig_lang = i18n.current_language
    panel = ConvertPanel()
    try:
        i18n.set_language("es")
        view = panel.view_to_pdf

        # Inicialmente (0 archivos): modo múltiple oculto y deshabilitado
        assert view.file_list.count() == 0
        assert view.multi_mode_container.isHidden() is True
        assert view.combo_output_mode.isEnabled() is False

        # Añadir 3 archivos
        view._add_files([str(f1), str(f2), str(f3)])
        assert view.file_list.count() == 3
        assert "3" in view.count_lbl.text()
        assert view.multi_mode_container.isHidden() is False
        assert view.combo_output_mode.isEnabled() is True

        # Cada fila tiene un QueueFileRowWidget con botón ×
        row1 = view.file_list.itemWidget(view.file_list.item(1))
        assert isinstance(row1, QueueFileRowWidget)
        assert row1.btn_remove.text() == "×"

        # Eliminar el archivo del medio (dos.md) usando su botón ×
        row1.btn_remove.click()
        assert view.file_list.count() == 2
        remaining = [
            view.file_list.item(i).data(0x0100)  # Qt.ItemDataRole.UserRole
            for i in range(view.file_list.count())
        ]
        assert remaining == [str(f1), str(f3)]
        assert "2" in view.count_lbl.text()
        assert view.multi_mode_container.isHidden() is False
        assert view.combo_output_mode.isEnabled() is True

        # Seleccionar modo "separate" deshabilita el campo de nombre único
        idx_sep = view.combo_output_mode.findData("separate")
        assert idx_sep >= 0
        view.combo_output_mode.setCurrentIndex(idx_sep)
        assert view.output_name_bar.name_input.isEnabled() is False

        # Eliminar otro archivo -> baja a 1 archivo -> oculta/deshabilita modo múltiple y rehabilita nombre
        row0 = view.file_list.itemWidget(view.file_list.item(0))
        row0.btn_remove.click()
        assert view.file_list.count() == 1
        assert "1" in view.count_lbl.text()
        assert view.multi_mode_container.isHidden() is True
        assert view.combo_output_mode.isEnabled() is False
        assert view.output_name_bar.name_input.isEnabled() is True

        # Tema claro y oscuro no deben fallar con filas activas
        panel.update_theme("light")
        panel.update_theme("dark")

        # Retraducción actualiza labels y opciones del modo de salida
        i18n.set_language("en")
        assert view.lbl_output_mode.text() == "Output mode:"
        assert view.combo_output_mode.itemText(0) == "Single consolidated PDF"
        assert view.combo_output_mode.itemText(1) == "Individual PDFs"
    finally:
        panel.close()
        i18n.set_language(orig_lang)


def test_convert_panel_single_vs_separate_pdf_execution(qapp, tmp_path, monkeypatch):
    """Modo 'single' invoca convert_any_to_pdf y modo 'separate' invoca convert_files_to_separate_pdfs sin ZIP."""
    f1 = tmp_path / "alpha.md"
    f2 = tmp_path / "beta.md"
    f1.write_text("# Alpha\nTexto A", encoding="utf-8")
    f2.write_text("# Beta\nTexto B", encoding="utf-8")
    out_dir = tmp_path / "salidas"
    out_dir.mkdir()

    # 1. Prueba directa del motor separado con protección anti-sobrescritura (get_unique_output_path)
    res_dir = convert_files_to_separate_pdfs([str(f1), str(f2)], str(out_dir))
    assert res_dir == str(out_dir)
    assert (out_dir / "alpha.pdf").is_file()
    assert (out_dir / "beta.pdf").is_file()
    assert list(out_dir.glob("*.zip")) == []

    # Segunda ejecución no sobrescribe: crea alpha (1).pdf y beta (1).pdf
    convert_files_to_separate_pdfs([str(f1), str(f2)], str(out_dir))
    assert (out_dir / "alpha (1).pdf").is_file()
    assert (out_dir / "beta (1).pdf").is_file()

    # 2. Prueba de dispatch desde AnyToPdfView._start_convert en ambos modos
    panel = ConvertPanel()
    try:
        view = panel.view_to_pdf
        view.output_name_bar._custom_dir = str(out_dir)
        view._add_files([str(f1), str(f2)])

        captured = []

        class DummySignal:
            def connect(self, _slot):
                pass

        class DummyWorker:
            def __init__(self, fn, *args, **kwargs):
                captured.append((fn, args, kwargs))
                self.progress = DummySignal()
                self.status_message = DummySignal()
                self.finished = DummySignal()

            def start(self):
                pass

            def isRunning(self):
                return False

        monkeypatch.setattr("ui.panels.convert_panel.PDFWorker", DummyWorker)

        # Modo single
        idx_single = view.combo_output_mode.findData("single")
        view.combo_output_mode.setCurrentIndex(idx_single)
        view._start_convert()
        assert captured[-1][0].__name__ == "convert_any_to_pdf"

        # Modo separate
        idx_sep = view.combo_output_mode.findData("separate")
        view.combo_output_mode.setCurrentIndex(idx_sep)
        view._start_convert()
        assert captured[-1][0].__name__ == "convert_files_to_separate_pdfs"
        assert captured[-1][1][1] == str(out_dir)
    finally:
        panel.close()


# ──────────────────────────────────────────────────────────────────────────────
# 2. Menú unificado 'Continue processing in...' (recientes + ...more)
# ──────────────────────────────────────────────────────────────────────────────

def test_unified_continue_menu_recent_cap_exclusions_and_beta(qapp):
    """build_continue_menu respeta máx. 5 recientes, excluye actual/history/settings, maneja beta OCR y ...more."""
    orig_lang = i18n.current_language
    orig_recent = settings_manager.get("general/recent_tools", None)
    orig_beta = settings_manager.enable_beta_features
    try:
        i18n.set_language("en")
        # Lista reciente con alias legado ai_chat, excluidos (history, settings, compress actual) y >5 válidos
        recent = ["history", "compress", "ai_chat", "editor", "split", "security", "convert", "merge", "ocr"]
        settings_manager.set("general/recent_tools", recent, save_now=False)
        settings_manager.set("enable_beta_features", False, save_now=False)

        primary, more = get_continue_tool_groups(current_tool_id="compress")
        assert len(primary) == 5
        assert primary == ["ai_assistant", "editor", "split", "security", "convert"]
        assert "compress" not in primary and "compress" not in more
        assert "history" not in primary and "history" not in more
        assert "settings" not in primary and "settings" not in more
        assert "ocr" not in primary and "ocr" not in more
        assert "merge" in more

        selected = []
        menu = build_continue_menu(None, selected.append, current_tool_id="compress")
        top_tool_actions = [a for a in menu.actions() if not a.isSeparator() and a.menu() is None]
        assert [a.data() for a in top_tool_actions] == primary
        assert menu.more_menu is not None
        assert menu.more_menu.title() == "...more"
        more_ids = [a.data() for a in menu.more_menu.actions()]
        assert "merge" in more_ids
        assert "ocr" not in more_ids

        # Disparar una acción del submenú ...more
        merge_act = next(a for a in menu.more_menu.actions() if a.data() == "merge")
        merge_act.trigger()
        assert selected == ["merge"]

        # Con enable_beta_features=True, OCR aparece en el menú
        settings_manager.set("enable_beta_features", True, save_now=False)
        primary_b, more_b = get_continue_tool_groups(current_tool_id="compress")
        assert "ocr" in primary_b or "ocr" in more_b

        # Retraducción en ProgressPanel reconstruye el menú con título localizado
        pp = ProgressPanel(tool_id="compress")
        try:
            assert pp.continue_menu.more_menu.title() == "...more"
            i18n.set_language("es")
            assert pp.continue_menu.more_menu.title() == "...más"
            top_ids = [a.data() for a in pp.continue_menu.actions() if not a.isSeparator() and a.menu() is None]
            assert "compress" not in top_ids
            assert len(top_ids) <= 5
        finally:
            pp.close()
    finally:
        settings_manager.set("enable_beta_features", orig_beta, save_now=False)
        if orig_recent is not None:
            settings_manager.set("general/recent_tools", orig_recent, save_now=False)
        i18n.set_language(orig_lang)


def test_progress_panel_unavailable_warning_localized(qapp, monkeypatch):
    """ProgressPanel localiza el aviso 'Archivo no disponible' al cambiar idioma."""
    orig_lang = i18n.current_language
    warn_calls = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, msg: warn_calls.append((title, msg)))

    pp = ProgressPanel(tool_id="split")
    try:
        i18n.set_language("en")
        pp._output_path = None
        pp._trigger_pipeline_transfer("editor")
        assert warn_calls[-1] == ("File unavailable", "There is no file available to transfer.")

        i18n.set_language("fr")
        pp._trigger_pipeline_transfer("editor")
        assert warn_calls[-1] == ("Fichier indisponible", "Aucun fichier disponible pour le transfert.")
    finally:
        pp.close()
        i18n.set_language(orig_lang)


# ──────────────────────────────────────────────────────────────────────────────
# 3. HistoryPanel: verticalHeader oculto, sin scroll anidado, contraste e i18n
# ──────────────────────────────────────────────────────────────────────────────

def test_history_panel_no_vertical_header_no_nested_scroll_and_i18n(qapp, tmp_path, monkeypatch):
    """HistoryPanel oculta verticalHeader, elimina QScrollArea anidado, usa tokens Onyx y retraduce todo."""
    orig_lang = i18n.current_language
    pdf_ok = _make_sample_pdf(tmp_path / "reporte.pdf", pages=1)
    sample_records = [
        {
            "id": 1,
            "timestamp": "2026-12-25 18:00:00",
            "tool_id": "ai_chat",  # alias legado debe resolverse a ai_assistant
            "input_path": pdf_ok,
            "output_path": pdf_ok,
            "file_size_before": 4096,
            "file_size_after": 2048,
            "status": "SUCCESS",
        },
        {
            "id": 2,
            "timestamp": "2026-12-25 18:05:00",
            "tool_id": "compress",
            "input_path": "",
            "output_path": "",
            "file_size_before": 1024,
            "file_size_after": 0,
            "status": "FAILED",
        },
    ]
    monkeypatch.setattr(history_panel_module.history_repo, "get_history", lambda limit=100: sample_records)

    panel = HistoryPanel()
    try:
        # 1. Sin columna numérica izquierda ni QScrollArea anidado destructivo
        assert panel.table.verticalHeader().isVisible() is False
        assert panel.findChildren(QScrollArea) == []

        # 2. Contraste de título alineado con tokens Onyx (sin #64748B)
        panel.update_theme("dark")
        assert "#64748B" not in panel.lbl_title.styleSheet().upper()
        assert get_theme_tokens("dark").text_primary in panel.lbl_title.styleSheet()
        panel.update_theme("light")
        assert "#64748B" not in panel.lbl_title.styleSheet().upper()
        assert get_theme_tokens("light").text_primary in panel.lbl_title.styleSheet()

        # 3. Español
        i18n.set_language("es")
        headers_es = [panel.table.horizontalHeaderItem(c).text() for c in range(6)]
        assert headers_es == ["Fecha y Hora", "Herramienta", "Archivo Resultado", "Tamaño / Ahorro", "Estado", "Acciones"]
        assert panel.lbl_stats.text() == "Operaciones registradas: 2"
        assert panel.btn_refresh.text() == "Actualizar"
        assert panel.btn_clear.text() == "Limpiar Historial"
        assert "Asistente IA" in panel.table.item(0, 1).text()
        assert panel.table.item(0, 4).text() == "Completado"
        assert panel.table.item(1, 4).text() == "Fallo"

        # 4. Inglés (incl. botón de continuidad unificado con submenú ...more)
        i18n.set_language("en")
        headers_en = [panel.table.horizontalHeaderItem(c).text() for c in range(6)]
        assert headers_en == ["Date & Time", "Tool", "Output File", "Size / Savings", "Status", "Actions"]
        assert panel.lbl_stats.text() == "Recorded operations: 2"
        assert panel.btn_refresh.text() == "Refresh"
        assert panel.btn_clear.text() == "Clear History"
        assert "AI Assistant" in panel.table.item(0, 1).text()
        assert panel.table.item(0, 4).text() == "Completed"
        assert panel.table.item(1, 4).text() == "Failed"

        # Verificar que el botón de continuidad en la fila 0 usa el menú unificado con ...more
        actions_cell = panel.table.cellWidget(0, 5)
        cont_btns = [b for b in actions_cell.findChildren(QPushButton) if b.menu() is not None]
        assert len(cont_btns) == 1
        cont_menu = cont_btns[0].menu()
        assert getattr(cont_menu, "more_menu", None) is not None
        assert cont_menu.more_menu.title() == "...more"

        # 5. Lote B3.5 / B3.6 / B3.7: Columna Acciones con ancho fijo y alineación simétrica exacta
        assert panel.table.horizontalHeader().sectionResizeMode(5) == QHeaderView.ResizeMode.Fixed
        assert panel.table.columnWidth(5) >= 100
        assert panel.table.verticalHeader().defaultSectionSize() >= 46
        assert panel.table.rowHeight(0) == 48
        panel.resize(900, 500)
        panel.show()
        qapp.processEvents()
        actions_cell = panel.table.cellWidget(0, 5)
        cm = actions_cell.layout().contentsMargins()
        assert (cm.left(), cm.top(), cm.right(), cm.bottom()) == (0, 0, 0, 0)
        assert actions_cell.layout().spacing() == 6
        action_btns = actions_cell.findChildren(QPushButton)
        assert len(action_btns) == 2
        for btn in action_btns:
            assert btn.width() == 30 and btn.height() == 30
        assert action_btns[0].y() == action_btns[1].y()
    finally:
        panel.close()
        i18n.set_language(orig_lang)


# ──────────────────────────────────────────────────────────────────────────────
# 4. EditorPanel: QScrollArea en pestañas + sync bidireccional slider <-> spin
# ──────────────────────────────────────────────────────────────────────────────

def test_editor_panel_tabs_scroll_and_bidirectional_width_sync(qapp):
    """Las 4 pestañas de herramientas viven en QScrollArea resizable y slider/spin se sincronizan sin bucles."""
    panel = EditorPanel()
    try:
        # 1. Las 4 pestañas están envueltas en QScrollArea con setWidgetResizable(True)
        assert panel.tool_tabs.count() == 4
        for idx in range(4):
            tab_w = panel.tool_tabs.widget(idx)
            assert isinstance(tab_w, QScrollArea), f"La pestaña {idx} debe ser QScrollArea"
            assert tab_w.widgetResizable() is True

        # 2. Sincronización bidireccional segura sin bucles (blockSignals)
        slider_emissions: list[int] = []
        spin_emissions: list[int] = []
        panel.slider_ann_width.valueChanged.connect(slider_emissions.append)
        panel.spin_ann_width.valueChanged.connect(spin_emissions.append)

        panel.slider_ann_width.setValue(12)
        assert panel.spin_ann_width.value() == 12
        assert panel.canvas_scene.stroke_width == 12
        # El slider emitió 1 vez y spin no re-emitió por blockSignals(True)
        assert slider_emissions == [12]
        assert spin_emissions == []

        panel.spin_ann_width.setValue(7)
        assert panel.slider_ann_width.value() == 7
        assert panel.canvas_scene.stroke_width == 7
        # El spin emitió 1 vez y slider no re-emitió por blockSignals(True)
        assert spin_emissions == [7]
        assert slider_emissions == [12]

        # 3. Ningún QSpinBox ni QSlider tiene override local que rompa las flechas PNG globales
        for w in (
            panel.spin_ann_width,
            panel.spin_ann_fontsize,
            panel.spin_num_start,
            panel.slider_ann_width,
            panel.slider_ann_opacity,
            panel.slider_wm_angle,
            panel.slider_wm_opacity,
        ):
            assert w.styleSheet() == ""
    finally:
        panel.close()


# ──────────────────────────────────────────────────────────────────────────────
# 5. SplitPanel: i18n dinámico en _load_file y flechas globales en pages_per_part
# ──────────────────────────────────────────────────────────────────────────────

def test_split_panel_i18n_and_spinbox_global_arrows(qapp, tmp_path):
    """SplitPanel localiza el resumen de páginas al cambiar idioma y hereda flechas PNG globales en pages_per_part."""
    orig_lang = i18n.current_language
    sample_pdf = _make_sample_pdf(tmp_path / "contrato.pdf", pages=4)
    panel = SplitPanel()
    try:
        i18n.set_language("es")
        panel._load_file([sample_pdf])
        assert "4 páginas" in panel.file_info_label.text()

        i18n.set_language("en")
        assert "4 pages" in panel.file_info_label.text()

        i18n.set_language("zh")
        assert "4 页" in panel.file_info_label.text()

        # Lote B3.6: mode_group es un QFrame limpio con título QLabel interno (sin QGroupBox::title flotante)
        assert isinstance(panel.mode_group, QFrame) and not isinstance(panel.mode_group, QGroupBox)
        assert hasattr(panel, "lbl_mode_title")
        assert panel.lbl_mode_title.text() != ""

        # Sin override local que rompa flechas globales de utils/theme.py
        assert panel.pages_per_part.styleSheet() == ""

        # Verificación visual de píxeles de flechas en modo oscuro y claro
        for mode in ("dark", "light"):
            set_current_theme(mode, qapp)
            assert "background-color: transparent;" in panel.mode_group.styleSheet()
            is_dark = mode == "dark"
            panel.resize(800, 600)
            panel.show()
            qapp.processEvents()
            im = panel.pages_per_part.grab().toImage()
            x0 = max(0, im.width() - 18)
            arrow_px = 0
            for x in range(x0, im.width() - 1):
                for y in range(2, im.height() - 2):
                    c = im.pixelColor(x, y)
                    lum = (c.red() + c.green() + c.blue()) / 3.0
                    if (is_dark and lum > 140) or ((not is_dark) and lum < 100):
                        arrow_px += 1
            assert arrow_px >= 10, f"Flechas no visibles en pages_per_part ({mode}): {arrow_px} px"
    finally:
        panel.close()
        set_current_theme("dark", qapp)
        i18n.set_language(orig_lang)


# ──────────────────────────────────────────────────────────────────────────────
# 6. Lote B3.5: MergePanel (× por fila + escoba global) y EditorPanel (splitter/tabs Onyx)
# ──────────────────────────────────────────────────────────────────────────────

def test_merge_panel_per_row_remove_broom_clear_and_reorder(qapp, tmp_path):
    """MergePanel usa QueueFileRowWidget con × individual, quita btn_remove redundante y conserva reordenamiento."""
    p1 = _make_sample_pdf(tmp_path / "doc_a.pdf", pages=1)
    p2 = _make_sample_pdf(tmp_path / "doc_b.pdf", pages=1)
    p3 = _make_sample_pdf(tmp_path / "doc_c.pdf", pages=1)

    orig_lang = i18n.current_language
    panel = MergePanel()
    try:
        i18n.set_language("es")
        # Sin caneca roja redundante; conserva ↑, ↓ y limpiar global (escoba)
        assert not hasattr(panel, "btn_remove")
        assert hasattr(panel, "btn_up")
        assert hasattr(panel, "btn_down")
        assert hasattr(panel, "btn_clear")
        assert panel.btn_clear.toolTip() == "Limpiar lista"

        panel._add_files([p1, p2, p3])
        assert panel.file_list.count() == 3

        # Cada fila tiene QueueFileRowWidget con botón ×
        row1 = panel.file_list.itemWidget(panel.file_list.item(1))
        assert isinstance(row1, QueueFileRowWidget)
        assert row1.btn_remove.text() == "×"

        # Mover hacia arriba preserva el widget de fila
        panel.file_list.setCurrentRow(2)
        panel._move_up()
        assert panel.file_list.item(1).data(0x0100) == p3
        moved_row = panel.file_list.itemWidget(panel.file_list.item(1))
        assert isinstance(moved_row, QueueFileRowWidget)

        # Eliminar individualmente con el botón × de la fila (sin seleccionar)
        moved_row.btn_remove.click()
        assert panel.file_list.count() == 2
        remaining = [panel.file_list.item(i).data(0x0100) for i in range(panel.file_list.count())]
        assert remaining == [p1, p2]

        # Cambio de tema e idioma no fallan y actualizan tooltips
        panel.update_theme("light")
        panel.update_theme("dark")
        i18n.set_language("en")
        assert panel.btn_clear.toolTip() == "Clear list"

        # Limpiar lista global vacía todo
        panel.btn_clear.click()
        assert panel.file_list.count() == 0
    finally:
        panel.close()
        i18n.set_language(orig_lang)


def test_editor_panel_b35_splitter_tabs_and_onyx_scrollbars(qapp, tmp_path):
    """EditorPanel: cinta responsiva (estrecho vs amplio), miniaturas proporcionales/escalables/colapsables y tabs Onyx."""
    orig_lang = i18n.current_language
    sample_pdf = _make_sample_pdf(tmp_path / "editor_sample.pdf", pages=2)
    panel = EditorPanel()
    try:
        i18n.set_language("es")
        assert panel.left_pane.minimumWidth() <= 40
        assert panel.center_pane.minimumWidth() >= 350
        assert panel.tools_pane.minimumWidth() >= 360
        assert panel.tools_pane.maximumWidth() >= 440

        for mode in ("dark", "light"):
            panel.update_theme(mode)
            tabs_qss = panel.tool_tabs.styleSheet()
            assert "QTabBar::tab" in tabs_qss
            assert "QTabBar::scroller" in tabs_qss
            assert "QTabBar QToolButton" in tabs_qss
            assert "QScrollBar:vertical" in panel.thumb_list.styleSheet()
            assert "QScrollBar:vertical" in panel.canvas_view.styleSheet()

        # Cargar PDF: miniaturas sin texto "Página N" al costado (solo icono/delegado con badge numérico)
        panel._load_file([sample_pdf])
        panel.view_stack.setCurrentIndex(1)
        panel.resize(1100, 680)
        panel.show()
        qapp.processEvents()

        assert panel.thumb_list.count() == 2
        for i in range(2):
            it = panel.thumb_list.item(i)
            assert it.text() == ""
            assert not it.icon().isNull()
        assert panel.lbl_current_page.text() == "1 / 2"

        # 1. Cinta responsiva real: ancho estrecho muestra ⋯ solo con desbordados; ancho amplio muestra las 14 en línea
        assert len(panel._ribbon_entries) == 14
        panel._update_responsive_ribbon(available_width=320)
        qapp.processEvents()
        vis_narrow = sum(1 for e in panel._ribbon_entries if not e["widget"].isHidden())
        ov_narrow = len(panel.tools_overflow_menu.actions())
        assert not panel.btn_tools_overflow.isHidden()
        assert vis_narrow < 14
        assert ov_narrow > 0
        assert vis_narrow + ov_narrow == 14

        panel._update_responsive_ribbon(available_width=520)
        qapp.processEvents()
        vis_wide = sum(1 for e in panel._ribbon_entries if not e["widget"].isHidden())
        assert vis_wide == 14
        assert panel.btn_tools_overflow.isHidden()
        assert len(panel.tools_overflow_menu.actions()) == 0

        # 2. Miniaturas centradas y proporcionales (landscape vs portrait)
        item_rect = QRect(0, 0, 160, 140)
        land_pix = QPixmap(200, 100)
        port_pix = QPixmap(100, 180)
        r_land = ThumbnailItemDelegate.compute_thumb_rect(item_rect, land_pix)
        r_port = ThumbnailItemDelegate.compute_thumb_rect(item_rect, port_pix)
        assert r_land.width() > r_land.height()
        assert r_port.height() > r_port.width()
        # Simetría izquierda/derecha exacta (tolerancia máx 1px por redondeo entero)
        assert abs((r_land.left() - item_rect.left()) - (item_rect.right() - r_land.right())) <= 1
        assert abs((r_port.left() - item_rect.left()) - (item_rect.right() - r_port.right())) <= 1

        # 3. Escalado dinámico de miniaturas al ensanchar left_pane
        panel.thumb_list.item(0).setData(ROLE_THUMB_RAW, port_pix)
        panel.editor_splitter.setSizes([130, 560, 365])
        panel._on_splitter_moved()
        qapp.processEvents()
        opt = QStyleOptionViewItem()
        opt.widget = panel.thumb_list
        h_small = panel.thumb_delegate.sizeHint(opt, panel.thumb_list.model().index(0, 0)).height()

        panel.editor_splitter.setSizes([240, 450, 365])
        panel._on_splitter_moved()
        qapp.processEvents()
        h_large = panel.thumb_delegate.sizeHint(opt, panel.thumb_list.model().index(0, 0)).height()
        assert h_large > h_small

        # 4. Colapsado tipo PowerPoint (< 95px) a listón vertical + clic para re-expandir
        panel._sync_thumbnails_collapse_state(70)
        qapp.processEvents()
        assert panel._thumbs_collapsed is True
        assert panel.thumbs_expanded_widget.isHidden() is True
        assert panel.thumbs_collapsed_strip.isHidden() is False
        assert panel.editor_splitter.sizes()[0] == 34

        panel.thumbs_collapsed_strip.click()
        qapp.processEvents()
        assert panel._thumbs_collapsed is False
        assert panel.thumbs_collapsed_strip.isHidden() is True
        assert panel.thumbs_expanded_widget.isHidden() is False
        assert panel.editor_splitter.sizes()[0] >= 145

        # 5. En una ventana estándar, las 4 pestañas no desbordan el ancho del panel derecho
        tb = panel.tool_tabs.tabBar()
        total_tabs_w = sum(tb.tabRect(i).width() for i in range(tb.count()))
        assert total_tabs_w <= panel.tool_tabs.width() + 4, (
            f"Las 4 pestañas ({total_tabs_w}px) desbordan el ancho de tool_tabs ({panel.tool_tabs.width()}px)"
        )
    finally:
        panel.close()
        i18n.set_language(orig_lang)


def test_history_repository_isolated_during_pytest():
    """Verifica que pytest aísle history_repo fuera de %APPDATA%/SupraPDF_Studio/history.db."""
    from core.history_repository import history_repo
    appdata = os.getenv("APPDATA") or ""
    if appdata:
        real_db = os.path.normcase(os.path.abspath(os.path.join(appdata, "SupraPDF_Studio", "history.db")))
        assert os.path.normcase(os.path.abspath(history_repo.db_path)) != real_db
