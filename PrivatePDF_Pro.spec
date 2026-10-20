# -*- mode: python ; coding: utf-8 -*-
"""
Especificación PyInstaller para PrivatePDF Pro v1.2.0 Enterprise.
Empaquetado profesional en modo directorio / standalone para Windows (100% Offline).
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Recolectar datos y recursos estáticos
datas = [
    ('utils', 'utils'),
    ('ui', 'ui'),
    ('core', 'core'),
    ('docs', 'docs'),
    ('assets', 'assets'),
]

# Agregar datos y fuentes de qtawesome, pikepdf y pdf2docx
for pkg in ['qtawesome', 'pikepdf', 'pdf2docx']:
    try:
        datas += collect_data_files(pkg)
    except Exception:
        pass

hiddenimports = [
    # Interfaz gráfica Qt6
    'PySide6',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',

    # Iconos vectoriales
    'qtawesome',

    # Motores PDF de C++
    'pymupdf',
    'fitz',
    'pikepdf',

    # Imágenes y procesamiento visual
    'PIL',
    'PIL.Image',
    'PIL.ImageDraw',
    'PIL.ImageFont',
    'img2pdf',

    # Conversión y automatización Office
    'pdf2docx',
    'docx',
    'comtypes',
    'comtypes.client',
    'comtypes.stream',
    'win32com',
    'win32com.client',

    # Auditoría e Historial Local
    'sqlite3',

    # Módulos internos
    'core.config',
    'core.nlu_engine',
    'core.nlu_agent',
    'core.history_repository',
    'core.pipeline_manager',
    'core.editor',
    'core.converter',
    'core.compressor',
    'core.security',
    'core.splitter',
    'core.merger',
    'core.organizer',
    'core.worker',
] + collect_submodules('pdf2docx') + collect_submodules('comtypes') + collect_submodules('qtawesome')

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest', 'test', 'pytest'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PrivatePDF_Pro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,   # Modo ventana (sin consola de fondo en producción)
    icon='assets/icon.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='PrivatePDF_Pro',
)
