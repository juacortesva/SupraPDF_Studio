# -*- mode: python ; coding: utf-8 -*-
"""
Especificación PyInstaller para SupraPDF Studio v1.1.2 Onyx (2026).
Empaquetado profesional en modo directorio / standalone para Windows (100% Offline).
Autor: Juan David Cortés Vaca
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

block_cipher = None

# Recolectar datos y recursos estáticos
datas = [
    ('utils', 'utils'),
    ('ui', 'ui'),
    ('core', 'core'),
    ('docs', 'docs'),
    ('assets', 'assets'),
    ('locales', 'locales'),
    ('LICENSE', '.'),
    ('LICENSE_*.txt', '.'),
    ('THIRD_PARTY_NOTICES.md', '.'),
    ('PRIVACY.md', '.'),
    ('TERMS_AND_PRIVACY*.md', '.'),
]

# Agregar datos y fuentes de qtawesome, pikepdf y pdf2docx.
# NOTA (QtAwesome 1.4.2): qtawesome._instance() verifica hashes MD5 y carga
# todas las entradas de _BUNDLED_FONTS al inicializar; eliminar subconjuntos no
# usados (la app solo renderiza fa5s y fa5b) provoca FileNotFoundError en tiempo
# de ejecución. Se conserva collect_data_files('qtawesome') intacto y se documenta
# en THIRD_PARTY_NOTICES.md.
for pkg in ['qtawesome', 'pikepdf', 'pdf2docx']:
    try:
        datas += collect_data_files(pkg)
    except Exception:
        pass

# Preservar metadatos .dist-info y archivos de licencia embebidos de paquetes clave
for pkg in [
    'pymupdf',
    'PySide6',
    'shiboken6',
    'img2pdf',
    'pikepdf',
    'pdf2docx',
    'opencv-python-headless',
    'pillow',
    'QtAwesome',
    'numpy',
    'lxml',
    'Markdown',
    'python-docx',
    'python-pptx',
    'openpyxl',
    'xlsxwriter',
    'fonttools',
    'fire',
    'termcolor',
    'comtypes',
    'winsdk',
    'packaging',
    'typing_extensions',
    'QtPy',
]:
    try:
        datas += copy_metadata(pkg)
    except Exception:
        pass

hiddenimports = [
    # Interfaz gráfica Qt6
    'PySide6',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtPdf',
    'PySide6.QtPdfWidgets',
    'PySide6.QtPrintSupport',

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

    # Conversión y automatización Office, Markdown y Windows COM
    'pdf2docx',
    'docx',
    'markdown',
    'openpyxl',
    'pptx',
    'comtypes',
    'comtypes.client',
    'comtypes.stream',

    # Auditoría e Historial Local
    'sqlite3',

    # Módulos internos consolidados v1.1.2
    'core.config',
    'core.i18n',
    'core.settings_manager',
    'core.jumplist',
    'core.nlu_engine',
    'core.nlu_agent',
    'core.history_repository',
    'core.history.chat_repository',
    'core.database.chat_repository',
    'core.pipeline_manager',
    'core.editor',
    'core.converter',
    'core.compressor',
    'core.security',
    'core.splitter',
    'core.merger',
    'core.organizer',
    'core.worker',
    'core.image_extractor',
    'core.pdf_repair',
] + collect_submodules('pdf2docx') + collect_submodules('comtypes') + collect_submodules('qtawesome') + collect_submodules('markdown')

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
    name='SupraPDF_Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,   # Modo ventana (sin consola de fondo en producción)
    icon='assets/icon.ico',
    version='version_info.txt',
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
    name='SupraPDF_Studio',
)
