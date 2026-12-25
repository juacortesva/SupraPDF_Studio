# Third-Party Notices & Open-Source Licenses

**SupraPDF Studio v1.1.0 Onyx**  
Copyright (c) 2026 Juan David Cortés Vaca  
Licensed under the **GNU Affero General Public License v3.0 (`GNU AGPL-3.0-only`)** — see [`LICENSE`](LICENSE).

This document lists the third-party software libraries, native runtimes, icon fonts, and installer resources actually bundled or used in the Windows distribution (`dist/SupraPDF_Studio/`) of SupraPDF Studio v1.1.0 Onyx, with versions and license identifiers verified directly against their installed `.dist-info` metadata.

> **Scope clarification:** SupraPDF Studio v1.1.0 Onyx does **not** bundle `reportlab`, `pycryptodome`, `cryptography`, `pywin32`, or `Tesseract OCR`. OCR runs natively via Windows 10/11 WinRT (`Windows.Media.Ocr`) accessed through `winsdk`.

---

## 1. Core Python & Native Libraries Distributed in `dist/`

| Component | Verified Version | License (SPDX / Declared) | Source / Homepage | Notes |
| --- | --- | --- | --- | --- |
| **PyMuPDF** (`pymupdf` / `fitz`, MuPDF `1.28.2`) | `1.28.2` | `AGPL-3.0-only` (Artifex Dual AGPL-3.0 / Commercial; used under GNU AGPL-3.0) | https://github.com/pymupdf/pymupdf | Core PDF rendering, text/metadata inspection, and document manipulation (`mupdfcpp64.dll`). |
| **PySide6** (`PySide6`, `PySide6_Essentials`, `PySide6_Addons`) & **shiboken6** (Qt 6) | `6.12.0` | `LGPL-3.0-only` (also offered under GPL-2.0 / GPL-3.0; used under LGPL-3.0) | https://pyside.org | Desktop GUI framework (`QtCore`, `QtGui`, `QtWidgets`, `QtPdf`, `QtPdfWidgets`), dynamically linked. |
| **img2pdf** | `0.6.3` | `LGPL-3.0` | https://gitlab.mister-muffin.de/josch/img2pdf | Lossless image-to-PDF conversion. |
| **pikepdf** | `10.17.0` | `MPL-2.0` | https://github.com/pikepdf/pikepdf | Structural PDF inspection, AES-256 encryption, repair, and optimization. See Section 2 for vendored native libraries (`qpdf`, `OpenSSL`, etc.). |
| **pdf2docx** | `0.5.13` | `MIT` | https://github.com/ArtifexSoftware/pdf2docx | PDF-to-DOCX layout conversion. |
| **opencv-python-headless** | `5.0.0.93` | `Apache-2.0` (OpenCV binary) / `MIT` (packaging wrapper) | https://github.com/opencv/opencv-python | Headless image processing (`cv2`). Includes `opencv_videoio_ffmpeg500_64.dll` (FFmpeg, `LGPL-2.1-or-later`); see `cv2/LICENSE-3RD-PARTY.txt`. |
| **Pillow** (`pillow`) | `12.3.0` | `MIT-CMU` | https://github.com/python-pillow/Pillow | Image decoding, JPEG optimization, and raster processing. |
| **QtAwesome** | `1.4.2` | `MIT` | https://github.com/spyder-ide/qtawesome | Vector icon loader for Qt. See Section 3 for bundled icon font packs (`fa5s`, `fa5b`, etc.). |
| **NumPy** (`numpy`) | `2.4.6` | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | https://numpy.org | Numerical arrays used by image processing and visual PDF diffing. |
| **lxml** | `6.1.3` | `BSD-3-Clause` | https://lxml.de/ | XML/XMP parsing and Office Open XML support. |
| **Markdown** | `3.11.2` | `BSD-3-Clause` | https://Python-Markdown.github.io/ | Markdown-to-HTML/PDF conversion. |
| **python-docx** | `1.2.0` | `MIT` | https://github.com/python-openxml/python-docx | DOCX generation and reading. |
| **python-pptx** | `1.0.2` | `MIT` | https://github.com/scanny/python-pptx | PPTX reading and conversion support. |
| **openpyxl** | `3.1.5` | `MIT` | https://openpyxl.readthedocs.io | XLSX spreadsheet reading/writing (with `et_xmlfile 2.0.0`, `MIT`). |
| **XlsxWriter** (`xlsxwriter`) | `3.2.9` | `BSD-2-Clause` | https://github.com/jmcnamara/XlsxWriter | XLSX export support. |
| **fontTools** (`fonttools`) | `4.67.0` | `MIT` | https://github.com/fonttools/fonttools | Font inspection and subsetting utilities. |
| **Python Fire** (`fire`) | `0.7.1` | `Apache-2.0` | https://github.com/google/python-fire | Transitive dependency of `pdf2docx`. |
| **termcolor** | `3.3.0` | `MIT` | https://github.com/termcolor/termcolor | Transitive dependency of `fire`. |
| **comtypes** | `1.4.17` | `MIT` | https://github.com/enthought/comtypes | Windows COM automation (optional Office integration & JumpList). |
| **winsdk** | `1.0.0b10` | `MIT` | https://github.com/pywinrt/python-winsdk | Python bindings for Windows Runtime (WinRT) APIs (`Windows.Media.Ocr`). |
| **packaging** | `26.3` | `Apache-2.0 OR BSD-2-Clause` | https://github.com/pypa/packaging | Version parsing and metadata utilities. |
| **typing_extensions** | `4.16.0` | `PSF-2.0` | https://github.com/python/typing_extensions | Typing backports for Python. |
| **QtPy** | `2.4.3` | `MIT` | https://github.com/spyder-ide/qtpy | Qt abstraction layer used by `QtAwesome`. |
| **CPython Runtime** | Python 3.x | `PSF-2.0` | https://www.python.org/ | Embedded Python interpreter runtime packaged by PyInstaller. |

---

## 2. Vendored Native Libraries Inside `pikepdf` (Windows Wheel)

Per `pikepdf-10.17.0.dist-info/licenses/third-party-licenses/README.md`, the Windows wheel of `pikepdf 10.17.0` vendors the following third-party components in unmodified form:

| Component | Version / Details | License | Notes |
| --- | --- | --- | --- |
| **qpdf** | `12.4.2` (`pikepdf.__libqpdf_version__`) | `Apache-2.0` | Shared library (`qpdf30-*.dll`). |
| **OpenSSL** | `3.6.0` (statically linked into `qpdf30-*.dll`) | `Apache-2.0` | Provides qpdf's `QPDFCrypto_openssl` backend on Windows. |
| **libjpeg-turbo** | Statically linked into `qpdf30-*.dll` | `IJG AND BSD-3-Clause AND Zlib` | JPEG compression/decompression support. |
| **zlib** | `1.3.1` (statically linked into `qpdf30-*.dll`) | `Zlib` | Stream compression. |
| **Microsoft Visual C++ Runtime** | `14.x` (`msvcp140-*.dll`) | Microsoft Distributable Code terms | C++ runtime required by native extensions on Windows. |
| **pikepdf PDF/A Data Files** | `sRGB.icc`, `verapdf_rules.json`, `_latin_enc.py` | `Zlib` (sRGB ICC), `CC-BY-4.0` (veraPDF Consortium), `MIT` (`pdfminer.six`) | Embedded non-executable data/encoding tables shipped inside `pikepdf`. |

---

## 3. Icon Fonts Bundled via `QtAwesome 1.4.2`

SupraPDF Studio's user interface exclusively renders icons from the **Font Awesome 5 Free** subsets:
- **Font Awesome 5 Free Solid** (`fa5s`, `fontawesome5-solid-webfont-5.15.4.ttf`)
- **Font Awesome 5 Free Brands** (`fa5b`, `fontawesome5-brands-webfont-5.15.4.ttf`)

Because `QtAwesome 1.4.2` (`qtawesome._instance()`) validates MD5 checksums and loads every entry in its internal `_BUNDLED_FONTS` table at initialization time, its full `fonts/` directory is preserved in `dist/` to prevent runtime `FileNotFoundError` crashes. Accordingly, the following icon font packages are redistributed unmodified inside `qtawesome/fonts/`:

- **Font Awesome 5 Free (`5.15.4`) & Font Awesome 6 Free (`6.7.2`)** — Fonts: `SIL OFL-1.1`, Icons: `CC-BY-4.0`, Code: `MIT` (Fonticons, Inc., https://fontawesome.com)
- **Material Design Icons (`5.9.55` & `6.9.96`)** — `Apache-2.0` / `Pictogrammers Free License` (https://pictogrammers.com)
- **Elusive Icons (`2.0`)** — `SIL OFL-1.1` (https://elusiveicons.com)
- **Phosphor Icons (`1.3.0`)** — `MIT` (https://phosphoricons.com)
- **Remix Icon (`2.5.0`)** — `Apache-2.0` (https://remixicon.com)
- **VS Code Codicons (`0.0.36`)** — `CC-BY-4.0` (Microsoft Corporation, https://github.com/microsoft/vscode-codicons)

---

## 4. LGPL-3.0 Compliance Note (`PySide6` / `Qt 6` / `img2pdf`)

SupraPDF Studio links dynamically against `PySide6` / `Qt 6` (`.dll` / `.pyd` modules inside `_internal/PySide6/`) and `img2pdf` under the terms of the **GNU Lesser General Public License v3.0 (LGPL-3.0)**, and is itself distributed with full Corresponding Source Code under **GNU AGPL-3.0-only**. Users may inspect, modify, or replace the LGPL-3.0 components in accordance with LGPL-3.0 Section 4.

---

## 5. Project Assets & Installer Resources

- **`assets/` (Application Icons, Branding & JumpList Icons):** Original visual assets (`icon.ico`, `icon.png`, `installer_setup.ico`, and `assets/icons/*`) created for **SupraPDF Studio**. Copyright (c) 2026 Juan David Cortés Vaca. Distributed as part of SupraPDF Studio under **GNU AGPL-3.0-only**.
- **`installer/ChineseSimplified.isl`:** Community Chinese Simplified translation file for Inno Setup 6.5.0+, maintained by Zhenghan Yang (Kira), sourced from https://github.com/kira-96/Inno-Setup-Chinese-Simplified-Translation (Inno Setup translation repository: https://jrsoftware.org/files/istrans/). Used strictly at installer build time by Inno Setup to localize the Windows setup wizard UI.

---

## 6. Full License Texts & Package Metadata

- The verbatim **GNU AGPL-3.0** license text for SupraPDF Studio is located in [`LICENSE`](LICENSE) in the root of this distribution.
- Package `.dist-info` metadata and upstream license texts (`COPYING`, `LICENSE.txt`, `LICENSE-3RD-PARTY.txt`, etc.) for key third-party packages are preserved in the PyInstaller distribution directory (`_internal/`).
