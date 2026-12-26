"""
Pruebas automatizadas para la auditoría de Tema Claro en ViewerPanel.
Verifica contraste, hojas de estilo reactivas, lienzo de QPdfView y paletas Qt.
"""

import pytest
from PySide6.QtGui import QPalette, QColor
from ui.panels.viewer_panel import ViewerPanel


def test_viewer_panel_light_theme(qapp):
    panel = ViewerPanel()
    panel.update_theme("light")

    # 1. Canvas QPdfView
    sheet_view = panel.pdf_view.styleSheet()
    assert "#E2E8F0" in sheet_view
    pal = panel.pdf_view.palette()
    assert pal.color(QPalette.ColorRole.Window).name().upper() == "#E2E8F0"
    assert pal.color(QPalette.ColorRole.Base).name().upper() == "#E2E8F0"

    # 2. Barra de herramientas
    tb_sheet = panel.toolbar_widget.styleSheet()
    assert "#F8FAFC" in tb_sheet
    assert "#E2E8F0" in tb_sheet

    # 3. Panel lateral y pestañas
    side_sheet = panel.side_panel.styleSheet()
    assert "#F8FAFC" in side_sheet
    assert "#E2E8F0" in side_sheet

    tabs_sheet = panel.tabs_side.styleSheet()
    assert "#FFFFFF" in tabs_sheet
    assert "#F1F5F9" in tabs_sheet
    assert "#334155" in tabs_sheet
    assert "#16A34A" in tabs_sheet

    tree_sheet = panel.tree_bookmarks.styleSheet()
    assert "#FFFFFF" in tree_sheet
    assert "#0F172A" in tree_sheet
    assert "#DCFCE7" in tree_sheet
    assert "#166534" in tree_sheet

    thumb_sheet = panel.list_thumbnails.styleSheet()
    assert "#FFFFFF" in thumb_sheet
    assert "#DCFCE7" in thumb_sheet
    assert "#16A34A" in thumb_sheet

    # 4. Sin fondos oscuros estáticos en componentes clave
    assert "#121215" not in tree_sheet
    assert "#18181B" not in tree_sheet
    assert "#121215" not in thumb_sheet

    # 5. Inputs y barra de búsqueda
    spin_sheet = panel.spin_page.styleSheet()
    assert "#FFFFFF" in spin_sheet
    assert "#0F172A" in spin_sheet

    search_sheet = panel.search_bar_frame.styleSheet()
    assert "#F1F5F9" in search_sheet

    txt_sheet = panel.txt_search.styleSheet()
    assert "#FFFFFF" in txt_sheet
    assert "#0F172A" in txt_sheet

    # 6. Puentes
    editor_sheet = panel.btn_bridge_editor.styleSheet()
    assert "#CBD5E1" in editor_sheet
    assert "#0F172A" in editor_sheet

    meta_sheet = panel.btn_bridge_meta.styleSheet()
    assert "#CBD5E1" in meta_sheet
    assert "#0F172A" in meta_sheet


def test_viewer_panel_dark_theme(qapp):
    panel = ViewerPanel()
    panel.update_theme("dark")

    # 1. Canvas QPdfView (grafito Onyx neutro, sin azulado residual)
    sheet_view = panel.pdf_view.styleSheet()
    assert "#121215" in sheet_view
    pal = panel.pdf_view.palette()
    assert pal.color(QPalette.ColorRole.Window).name().upper() == "#121215"

    # 2. Barra de herramientas y selector de página
    tb_sheet = panel.toolbar_widget.styleSheet()
    assert "#18181B" in tb_sheet
    assert "#27272A" in tb_sheet
    spin_sheet = panel.spin_page.styleSheet()
    assert "#18181B" in spin_sheet
    assert "#27272A" in spin_sheet

    # 3. Panel lateral y pestañas (grafito Onyx neutro)
    side_sheet = panel.side_panel.styleSheet()
    assert "#18181B" in side_sheet

    tabs_sheet = panel.tabs_side.styleSheet()
    assert "#18181B" in tabs_sheet
    assert "#121215" in tabs_sheet

    tree_sheet = panel.tree_bookmarks.styleSheet()
    assert "#18181B" in tree_sheet
    assert "#F8FAFC" in tree_sheet
    assert "#064E3B" in tree_sheet

    thumb_sheet = panel.list_thumbnails.styleSheet()
    assert "#18181B" in thumb_sheet
    assert "#064E3B" in thumb_sheet

    # 4. Sin hexes azulados residuales en dark mode
    for qss in (sheet_view, tb_sheet, spin_sheet, side_sheet, tabs_sheet, tree_sheet, thumb_sheet):
        for bad in ("#0F172A", "#1E293B", "#111827", "#0B0F17", "#18202A", "#222C38"):
            assert bad not in qss.upper(), f"Hex azulado residual {bad} encontrado en ViewerPanel dark theme"


def test_viewer_panel_load_pdf_method(qapp, tmp_path):
    # Generar un archivo PDF dummy válido con fitz
    import pymupdf as fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((100, 100), "SupraPDF Studio Test")
    pdf_path = str(tmp_path / "sample.pdf")
    doc.save(pdf_path)
    doc.close()

    panel = ViewerPanel()
    assert hasattr(panel, "load_pdf")
    panel.load_pdf(pdf_path)

    assert panel._current_file is not None
    assert panel._current_file.endswith("sample.pdf")
    assert panel.pdf_document.pageCount() == 1
    panel.close_document()
