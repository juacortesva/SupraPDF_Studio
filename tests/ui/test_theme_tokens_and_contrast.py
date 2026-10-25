"""
Pruebas automatizadas de arquitectura de tokens semánticos, tooltips globales y contraste.
Verifica:
1. Tooltips con esquinas redondeadas (border-radius: 6px) y contraste garantizado en temas claro y oscuro.
2. Ausencia de fondos oscuros quemados y colores estáticos en llamadas setStyleSheet en ui/panels/*.
3. Soporte e instanciación de todos los paneles en modo claro con BasePanel y LazyPanelFactory.
"""

import os
import re
import pytest
from PySide6.QtWidgets import QApplication

from utils.theme import (
    ThemeTokens,
    get_theme_tokens,
    get_theme_stylesheet,
    theme_manager,
    DARK_TOKENS,
    LIGHT_TOKENS,
)
from ui.panels.base_panel import BasePanel
from ui.lazy_panel_factory import LazyPanelFactory


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_tooltips_have_rounded_corners_and_theme_styles(qapp):
    """Verifica que el QSS generado para QToolTip contiene border-radius: 6px y estilos acordes al tema."""
    # 1. Modo Oscuro
    dark_qss = get_theme_stylesheet("dark")
    match_dark = re.search(r"QToolTip\s*\{([^}]+)\}", dark_qss)
    assert match_dark is not None, "QToolTip rule not found in dark stylesheet!"
    dark_block = match_dark.group(1)
    assert "border-radius: 6px" in dark_block
    assert "background-color: #1E293B" in dark_block
    assert "color: #F8FAFC" in dark_block
    assert "border: 1px solid #334155" in dark_block
    assert "font-size: 11px" in dark_block
    assert "font-weight: 500" in dark_block

    # 2. Modo Claro
    light_qss = get_theme_stylesheet("light")
    match_light = re.search(r"QToolTip\s*\{([^}]+)\}", light_qss)
    assert match_light is not None, "QToolTip rule not found in light stylesheet!"
    light_block = match_light.group(1)
    assert "border-radius: 6px" in light_block
    assert "background-color: #FFFFFF" in light_block
    assert "color: #0F172A" in light_block
    assert "border: 1px solid #CBD5E1" in light_block
    assert "font-size: 11px" in light_block
    assert "font-weight: 500" in light_block

    # 3. Tokens semánticos
    tokens_dark = get_theme_tokens("dark")
    tokens_light = get_theme_tokens("light")

    assert tokens_dark.bg_app == "#0B0F17"
    assert tokens_light.bg_app == "#F8FAFC"
    assert tokens_dark.bg_card == "#111827"
    assert tokens_light.bg_card == "#FFFFFF"
    assert tokens_dark.bg_input == "#1F2937"
    assert tokens_light.bg_input == "#FFFFFF"
    assert tokens_dark.bg_table == "#111827"
    assert tokens_light.bg_table == "#FFFFFF"
    assert tokens_dark.bg_table_alt == "#172033"
    assert tokens_light.bg_table_alt == "#F1F5F9"
    assert tokens_dark.bg_table_header == "#1F2937"
    assert tokens_light.bg_table_header == "#E2E8F0"
    assert tokens_dark.text_primary == "#F8FAFC"
    assert tokens_light.text_primary == "#0F172A"
    assert tokens_dark.text_secondary == "#94A3B8"
    assert tokens_light.text_secondary == "#475569"
    assert tokens_dark.text_muted == "#64748B"
    assert tokens_light.text_muted == "#94A3B8"
    assert tokens_dark.border_subtle == "#1F2937"
    assert tokens_light.border_subtle == "#E2E8F0"
    assert tokens_dark.accent == "#22C55E"
    assert tokens_light.accent == "#16A34A"


def test_no_hardcoded_dark_hex_in_panels():
    """Test estático que recorre ui/panels/*.py y comprueba que no existen cadenas de color oscuro quemadas."""
    panels_dir = os.path.join(os.path.dirname(__file__), "..", "..", "ui", "panels")
    panels_dir = os.path.abspath(panels_dir)

    # 1. Auditoría estricta de metadata_panel.py
    metadata_path = os.path.join(panels_dir, "metadata_panel.py")
    with open(metadata_path, encoding="utf-8") as f:
        meta_content = f.read()

    forbidden_meta = ["#111827", "#000000", "#1F2937", "#121215", "#18181B", "#1E1E22"]
    for hex_code in forbidden_meta:
        assert hex_code.lower() not in meta_content.lower(), (
            f"Encontrado hex oscuro estático '{hex_code}' en metadata_panel.py!"
        )

    # 2. Auditoría en todos los paneles para fondos de contenedor estáticos oscuros sin condicionales
    burned_dark_patterns = [
        re.compile(r"background-color\s*:\s*#121215\s*;", re.IGNORECASE),
        re.compile(r"background-color\s*:\s*#18181B\s*;", re.IGNORECASE),
        re.compile(r"background-color\s*:\s*#1E1E22\s*;", re.IGNORECASE),
        re.compile(r"background-color\s*:\s*#111827\s*;", re.IGNORECASE),
        re.compile(r"background-color\s*:\s*#0B0F17\s*;", re.IGNORECASE),
        re.compile(r"background-color\s*:\s*#000000\s*;", re.IGNORECASE),
    ]

    violations = []
    for fname in sorted(os.listdir(panels_dir)):
        if not fname.endswith(".py") or fname in ("__init__.py", "base_panel.py"):
            continue
        fpath = os.path.join(panels_dir, fname)
        with open(fpath, encoding="utf-8") as f:
            lines = f.readlines()

        for lineno, line in enumerate(lines, 1):
            for pat in burned_dark_patterns:
                if pat.search(line):
                    # Permitir si está condicionado por tema (ej. `if is_dark`, `if mode == "dark"`)
                    if "if " not in line and "tokens." not in line:
                        violations.append((fname, lineno, line.strip()))

    assert len(violations) == 0, f"Se encontraron {len(violations)} estilos oscuros quemados: {violations}"


def test_all_panels_support_light_mode(qapp):
    """Instancia todos los paneles en LazyPanelFactory, conmuta a modo light y valida su consistencia visual."""
    from ui.panels.home_panel import HomePanel
    from ui.panels.ai_chat_panel import AIChatPanel
    from ui.panels.viewer_panel import ViewerPanel
    from ui.panels.merge_panel import MergePanel
    from ui.panels.split_panel import SplitPanel
    from ui.panels.compress_panel import CompressPanel
    from ui.panels.security_panel import SecurityPanel
    from ui.panels.organize_panel import OrganizePanel
    from ui.panels.convert_panel import ConvertPanel
    from ui.panels.editor_panel import EditorPanel
    from ui.panels.history_panel import HistoryPanel
    from ui.panels.metadata_panel import MetadataPanel
    from ui.panels.compare_panel import ComparePanel
    from ui.panels.settings_panel import SettingsPanel

    factory = LazyPanelFactory()
    factory.register_panel("home", HomePanel, index=0)
    factory.register_panel("ai_assistant", AIChatPanel, index=1)
    factory.register_panel("viewer", ViewerPanel, index=2)
    factory.register_panel("merge", MergePanel, index=3)
    factory.register_panel("split", SplitPanel, index=4)
    factory.register_panel("compress", CompressPanel, index=5)
    factory.register_panel("security", SecurityPanel, index=6)
    factory.register_panel("organize", OrganizePanel, index=7)
    factory.register_panel("convert", ConvertPanel, index=8)
    factory.register_panel("editor", EditorPanel, index=9)
    factory.register_panel("history", HistoryPanel, index=10)
    factory.register_panel("metadata", MetadataPanel, index=11)
    factory.register_panel("compare", ComparePanel, index=12)
    factory.register_panel("settings", SettingsPanel, index=13)

    try:
        # Conmutar dinámicamente a modo claro
        theme_manager.set_theme("light")
        assert not theme_manager.is_dark

        for i in range(len(factory)):
            panel = factory.get_or_create(i)
            assert isinstance(panel, BasePanel), f"El panel {panel.__class__.__name__} no hereda de BasePanel!"

            # Verificar que no conserva estilos oscuros en su stylesheet principal
            sheet = panel.styleSheet() or ""
            assert "background-color: #121215" not in sheet
            assert "background-color: #18181B" not in sheet
            assert "background-color: #1E1E22" not in sheet
            assert "background-color: #111827" not in sheet

        # Comprobar componentes específicos de MetadataPanel en modo claro
        meta_panel = factory.get_or_create("metadata")
        assert "#FFFFFF" in meta_panel.summary_card.styleSheet()
        assert "#FFFFFF" in meta_panel.txt_filter.styleSheet()
        assert "#FFFFFF" in meta_panel.table.styleSheet()
        assert "#0F172A" in meta_panel.table.styleSheet()

        # Comprobar ComparePanel en modo claro
        comp_panel = factory.get_or_create("compare")
        assert "#F8FAFC" in comp_panel.col_a_widget.styleSheet()
        assert "#F1F5F9" in comp_panel.info_frame_a.styleSheet()
        assert "#0F172A" in comp_panel.table_diff.styleSheet()

    finally:
        # Restaurar tema oscuro predeterminado
        theme_manager.set_theme("dark")
