"""
Pruebas unitarias para la prioridad de `get_default_open_dir()` y `SettingsManager.input_directory`.
"""

from __future__ import annotations

import os
from pathlib import Path

from core.settings_manager import settings_manager
import utils.helpers as helpers


def test_settings_manager_input_directory_default_and_validation(tmp_path):
    """`input_directory` inicia vacío, normaliza rutas válidas y limpia valores vacíos."""
    settings_manager.reset_defaults()
    assert settings_manager.input_directory == ""
    assert settings_manager.get("input_directory") == ""

    target = tmp_path / "mis_pdfs"
    target.mkdir()
    settings_manager.set_input_directory(f"  {target}  ", save_now=True)
    assert settings_manager.input_directory == os.path.normpath(str(target))

    # Recarga desde JSON conserva la ruta
    loaded = settings_manager.load()
    assert loaded["input_directory"] == os.path.normpath(str(target))

    # Limpieza mediante setter de propiedad
    settings_manager.input_directory = "   "
    assert settings_manager.input_directory == ""


def test_get_default_open_dir_priority_with_and_without_input_directory(tmp_path, monkeypatch):
    """
    Verifica el orden de prioridad:
      1. `_last_open_dir` en sesión (si existe)
      2. `settings_manager.input_directory` (si está definida y existe en disco)
      3. Fallback de `QStandardPaths`
    """
    session_dir = tmp_path / "session_dir"
    configured_dir = tmp_path / "configured_input"
    fallback_dl = tmp_path / "fake_downloads"
    session_dir.mkdir()
    configured_dir.mkdir()
    fallback_dl.mkdir()

    orig_last = helpers._last_open_dir
    orig_input = settings_manager.input_directory
    try:
        from PySide6.QtCore import QStandardPaths

        def fake_writable_location(loc):
            if loc == QStandardPaths.StandardLocation.DownloadLocation:
                return str(fallback_dl)
            return ""

        monkeypatch.setattr(QStandardPaths, "writableLocation", fake_writable_location)

        # Caso 1: Sin _last_open_dir y sin input_directory -> fallback QStandardPaths
        helpers._last_open_dir = None
        settings_manager.set_input_directory("", save_now=True)
        assert helpers.get_default_open_dir() == str(fallback_dl.resolve())

        # Caso 2: input_directory configurada y existente -> prioridad sobre fallback
        settings_manager.set_input_directory(str(configured_dir), save_now=True)
        assert helpers.get_default_open_dir() == str(configured_dir.resolve())

        # Caso 3: _last_open_dir en sesión -> prioridad sobre input_directory
        helpers.remember_last_open_dir(str(session_dir))
        assert helpers.get_default_open_dir() == str(session_dir.resolve())

        # Caso 4: input_directory inexistente sin _last_open_dir -> fallback QStandardPaths
        helpers._last_open_dir = None
        missing_dir = tmp_path / "does_not_exist"
        settings_manager.set_input_directory(str(missing_dir), save_now=True)
        assert helpers.get_default_open_dir() == str(fallback_dl.resolve())
    finally:
        helpers._last_open_dir = orig_last
        settings_manager.set_input_directory(orig_input, save_now=True)
