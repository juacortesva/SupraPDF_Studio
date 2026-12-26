# C4 Architecture Model Specification
## SupraPDF Studio — Comprehensive Structural & Systems Architecture

**Document Identifier:** `ARCH-C4-1.1.2`  
**Version:** `v1.1.2 "Onyx"`  
**Publication Date:** December 26, 2026  
**Author / Chief Architect:** Juan David Cortés Vaca (`juacortesva`)  
**License:** `GNU AGPL-3.0-only` ([`LICENSE`](../../LICENSE), [`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))  
**Status:** Living Architecture Baseline (`master` `9f73775`, tag `v1.1.2`)  

---

## 1. Introduction to the C4 Architectural Model

This document describes the live software architecture of **SupraPDF Studio `v1.1.2 Onyx`** across three progressive C4 levels:

- **Level 1 — System Context:** Host Windows 10/11 x64 environment, local storage, Win32/WinRT subsystems, strict air-gapped boundary of `SupraPDF_Studio.exe`, and the separate distribution/installer boundary documented in [`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md).
- **Level 2 — Container Diagram:** Presentation layer (`PySide6` + `LazyPanelFactory` + `OnyxComboPopup`), Core processing layer (15 consolidated modules + 1 `[BETA]` module), Offline NLU/RAG/POS intelligence layer, and unified local storage/i18n layer (`history.db` + `user_settings.json` + 6-language `I18nManager`).
- **Level 3 — Component Diagram:** Actual Python orchestration modules and native compiled C/C++/WinRT backends shipped in [`requirements.txt`](../../requirements.txt) and [`SupraPDF_Studio.spec`](../../SupraPDF_Studio.spec).

---

## 2. Level 1: System Context Diagram

All document manipulation, NLU/RAG analysis, cryptography, OCR (`Windows.Media.Ocr`), and storage execute strictly inside the user's host machine. `SupraPDF_Studio.exe` maintains **zero outbound network traffic** during runtime. Only the separate Windows installer (`SupraPDF_Studio_Setup_v1.1.2_Onyx.exe` built via Inno Setup) emits a single non-blocking, anonymous `installer_completed` install counter ping via GA4 Measurement Protocol with zero PII ([`PRIVACY.md`](../../PRIVACY.md), [`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md)).

```mermaid
flowchart TD
    User(["Enterprise / Legal / Independent User\n[Person]\nInteracts via Frameless Fluent UI (Light/Dark Onyx),\nDrag-and-Drop, Ctrl+K Search, JumpList and Offline NLU"])

    subgraph HostOS ["Host Machine (Windows 10 / Windows 11 x64)"]
        SupraPDFApp["SupraPDF Studio v1.1.2 Onyx\n[SupraPDF_Studio.exe — PySide6 + Python 3.11+ | GNU AGPL-3.0-only]\n15 consolidated modules + 1 BETA (OCR)\n100% offline runtime, zero telemetry, C++ native engines"]

        LocalFS[("Local File System (NTFS / ReFS)\nUser PDFs/Office/Images, config/user_settings.json,\nUnified SQLite %APPDATA%/SupraPDF_Studio/history.db (WAL + FTS5)")]

        WinSubsystem["Windows OS Subsystems\nDWM & Win32 WM_NCHITTEST (Aero Snap), JumpList COM API,\nSecur32 (User Name), Windows.Media.Ocr (WinRT BETA),\nQtPrintSupport & optional MS Office COM"]

        Installer["Windows Installer (Separate Distribution Artifact)\nSupraPDF_Studio_Setup_v1.1.2_Onyx.exe\nPyInstaller onedir + Inno Setup 6 (LZMA2 Ultra)"]
    end

    CloudBoundary[/"External Network / Cloud APIs\n[STRICTLY SEVERED FOR SupraPDF_Studio.exe]"/]
    InstallCounter["GA4 Measurement Protocol\nSingle anonymous installer_completed event\n(ephemeral UUID, version, OS — zero PII, non-blocking)"]

    User -->|"Drops documents, edits PDFs,\nqueries local NLU/RAG assistant"| SupraPDFApp
    User -->|"Installs or updates via\nGitHub Releases / WinGet"| Installer
    Installer -->|"Deploys standalone app +\nregistry associations + JumpList icons"| SupraPDFApp
    SupraPDFApp -->|"Atomic read/write & unified SQLite"| LocalFS
    SupraPDFApp -->|"Win32, COM, WinRT OCR & Print"| WinSubsystem
    SupraPDFApp -.->|"ZERO NETWORK CALLS (AIR-GAPPED)"| CloudBoundary
    Installer -.->|"Optional post-install ping (ADR-023)\nFails silently offline (< 1.5s timeout)"| InstallCounter
```

---

## 3. Level 2: Container Diagram (Logical Runtime Containers)

SupraPDF Studio runs as a single desktop process partitioned into four decoupled containers:

1. **Presentation Container (`ui/` + `utils/theme.py` + `utils/wheel_guard.py`):** Frameless `MainWindow`, scrollable `Sidebar` (16 tool entries: 15 consolidated + 1 `[BETA]` OCR, plus Settings button in the footer), `LazyPanelFactory` (`ADR-020`) mounting slots `0–16` on demand, `OnyxComboPopup` + `ComboBoxWheelGuard` (`ADR-024`), `ToolCatalog`, and modal dialogs (`AboutDialog`, `FirstRunDialog`, `AIHelpDialog`, `SignatureDialog`, `HeaderFooterDialog`, `RepairDialog`).
2. **Core Processing Container (`core/`):** Non-blocking `QThread` / `PDFWorker` execution, `PipelineManager` handover chaining, anti-overwrite `(1)/(2)` helpers, and modular document engines.
3. **Offline Intelligence Container (`core/nlu_*`, `core/tools/`, `core/rag/`, `core/nlp/`):** Deterministic multilingual NLU (`NLUEngine` + `NLUAgent`), unified `ToolRegistry` (`ADR-014`), local cited `RAGEngine` (`ADR-013`), 6-language `POSTagger` (`ADR-009`), and forensic `ContentManipulator` (`ADR-016`).
4. **Storage, Theme & Localization Container:** Unified SQLite database `%APPDATA%\SupraPDF_Studio\history.db` shared by `HistoryRepository` (`operations`) and `ChatRepository` (`chat_conversations`, `chat_messages`, `chat_messages_fts` FTS5 — `ADR-015`, no separate `conversations.db`), `SettingsManager` (`config/user_settings.json`), `ThemeManager` (`Onyx` Dark/Light/System with `BasePanel._theme_dirty`), and `I18nManager` (6 languages).

```mermaid
flowchart TD
    subgraph SupraPDFProcess ["SupraPDF Studio v1.1.2 Onyx Process"]

        subgraph PresentationContainer ["1. Presentation Container (PySide6 / Qt 6 Fluent Onyx)"]
            MainWindow["MainWindow (ui/main_window.py)\nFrameless Win32 Aero Snap, Global Search Ctrl+K, CLI/JumpList Router"]
            Sidebar["Sidebar (ui/sidebar.py)\n15 Consolidated Tools + 1 BETA (OCR) + Footer Settings & Brand Card"]
            LazyFactory["LazyPanelFactory (ui/lazy_panel_factory.py — ADR-020)\nQStackedWidget slots 0..16 instantiated on demand"]
            UIServices["UI Services & Custom Controls\nThemeManager + BasePanel._theme_dirty (utils/theme.py)\nOnyxComboPopup + ComboBoxWheelGuard (ADR-024)\nToolCatalog (utils/tool_catalog.py)"]
            Dialogs["Modal Dialogs\nAboutDialog (docs/legal/ + THIRD_PARTY_NOTICES.md)\nFirstRunDialog | AIHelpDialog | SignatureDialog | HeaderFooterDialog"]
        end

        subgraph CoreContainer ["2. Core Processing Container (core/)"]
            PipelineMgr["PipelineManager (core/pipeline_manager.py)\nInter-tool handover & Continue Processing In menu"]
            Workers["PDFWorker / QThread Workers (core/worker.py)\nNon-blocking tasks, progress/finished signals, handle cleanup"]
            DocEngines["Document Engines\nMerger, Splitter, Compressor, Security AES-256, PDFRepair,\nOrganizer, PageNumberer, WatermarkEngine, Converter, ImageConverter,\nGeometry, Editor, ImageExtractor, MetadataInspector, PDFComparator, WindowsOCR BETA"]
        end

        subgraph IntelligenceContainer ["3. Offline NLU, RAG & NLP Container"]
            NLUCore["NLUAgent & NLUEngine\n(core/nlu_agent.py, core/nlu_engine.py)\nLexical normalization, intent matching & slot extraction"]
            ToolReg["ToolRegistry (core/tools/registry.py — ADR-014)\ndocument_tools, analysis_tools, pdf_image_tools, rag_tools"]
            RAGAndNLP["RAGEngine & POSTagger & ContentManipulator\n(core/rag/, core/nlp/pos_tagger.py, core/pdf/content_manipulator.py)"]
        end

        subgraph StorageContainer ["4. Unified Storage & Localization Container"]
            I18nMgr["I18nManager (core/i18n.py — ADR-006/ADR-033)\n6 languages (es, en, fr, pt, ru, zh) + live retranslate_ui"]
            SettingsMgr["SettingsManager (core/settings_manager.py)\nconfig/user_settings.json (theme, lang, input/output dirs, beta flag)"]
            HistoryDB[("Unified SQLite: %APPDATA%/SupraPDF_Studio/history.db\nHistoryRepository -> operations\nChatRepository -> chat_conversations, chat_messages, chat_messages_fts (FTS5)\nNo separate conversations.db (ADR-015)")]
        end
    end

    MainWindow --> Sidebar
    MainWindow --> LazyFactory
    MainWindow --> Dialogs
    MainWindow --> UIServices
    Sidebar -->|"tool_changed(idx)"| MainWindow
    UIServices -->|"theme_changed / popup events"| LazyFactory

    MainWindow -->|"Ctrl+K search"| NLUCore
    LazyFactory -->|"AIChatPanel prompts"| NLUCore
    NLUCore --> ToolReg
    ToolReg --> RAGAndNLP
    ToolReg --> DocEngines
    NLUCore -->|"navigate_to_tool + prefill"| MainWindow

    LazyFactory -->|"Dispatches task params"| Workers
    Workers --> DocEngines
    DocEngines -->|"Updates active artifact"| PipelineMgr
    PipelineMgr -->|"Continue processing in..."| MainWindow

    I18nMgr -->|"language_changed"| MainWindow
    I18nMgr -->|"retranslate_ui()"| LazyFactory
    SettingsMgr <-->|"Reads/writes preferences"| DocEngines
    DocEngines -->|"Audit operations"| HistoryDB
    LazyFactory <-->|"HistoryPanel & AIChatPanel threads"| HistoryDB
```

---

## 4. Level 3: Component Diagram (Real v1.1.2 Native Backends)

Only the real dependencies declared in [`requirements.txt`](../../requirements.txt) and bundled by [`SupraPDF_Studio.spec`](../../SupraPDF_Studio.spec) are included below (legacy references to `pypdf`, `reportlab`, and `cryptography` have been removed):

```mermaid
flowchart LR
    subgraph Inputs ["Input Artifacts"]
        InPDF["PDF Files (*.pdf)"]
        InOffice["Office & Markdown\n(*.docx, *.xlsx, *.pptx, *.md)"]
        InImg["Raster Images\n(*.png, *.jpg, *.webp, *.bmp, *.tiff)"]
    end

    subgraph Backends ["Compiled C++ / Qt6 / WinRT Native Backends"]
        PyMuPDF["PyMuPDF / fitz (C++ MuPDF — AGPL-3.0)\nRendering, vector editor, redaction, XObject extraction,\ncomparison, metadata inspection, watermarks, Bates numbering"]
        PikePDF["pikepdf / QPDF + OpenSSL (C++ — MPL-2.0)\nAES-256 encryption/decryption, XRef structural repair,\nlossless stream optimization, linearization"]
        QtPdf["PySide6 QtPdf & QtPrintSupport (Qt 6 — LGPL-3.0)\nQPdfDocument, QPdfView, QPdfSearchModel,\nQPrinter & QPrintDialog native printing"]
        OfficeConv["Office & Markdown Engines\npdf2docx (MIT), python-docx, openpyxl,\npython-pptx, Markdown, comtypes (MS Office COM)"]
        ImgEngine["Imaging Backends\nPillow (PIL), img2pdf, opencv-python-headless, numpy"]
        WinOCR["Windows.Media.Ocr via winsdk [BETA]\nOS-native offline OCR (confined by enable_beta_features)"]
    end

    subgraph Outputs ["Generated Artifacts"]
        OutPDF["Processed / Secured / Repaired / Searchable PDF\n(ISO 32000 + anti-overwrite (1)/(2) + atomic os.replace)"]
        OutOffice["Editable Documents\n(*.docx, *.xlsx, *.pptx, *.md)"]
        OutImages["Lossless Extracted Images / ZIP\n(*.png, *.jpg, *.tiff, *.zip)"]
        OutPrint["Physical / Virtual Windows Printer Output"]
    end

    InPDF --> PyMuPDF & PikePDF & QtPdf & OfficeConv & WinOCR
    InOffice --> OfficeConv
    InImg --> ImgEngine

    PyMuPDF --> OutPDF & OutImages & OutOffice
    PikePDF --> OutPDF
    QtPdf --> OutPrint
    OfficeConv --> OutPDF & OutOffice
    ImgEngine --> OutPDF & OutImages
    WinOCR --> OutPDF
```

---

## 5. Module Inventory (`ui/main_window.py` Stack Indices `0–16`)

| Stack Index | Canonical ID | Panel Class | Category |
| :---: | :--- | :--- | :--- |
| `0` | `home` | `HomePanel` | Consolidated (1) |
| `1` | `ai_assistant` | `AIChatPanel` | Consolidated (2) |
| `2` | `viewer` | `ViewerPanel` | Consolidated (3) |
| `3` | `merge` | `MergePanel` | Consolidated (4) |
| `4` | `split` | `SplitPanel` | Consolidated (5) |
| `5` | `compress` | `CompressPanel` | Consolidated (6) |
| `6` | `security` | `SecurityPanel` | Consolidated (7) |
| `7` | `repair` | `RepairPanel` | Consolidated (8) |
| `8` | `organize` | `OrganizePanel` | Consolidated (9) |
| `9` | `convert` | `ConvertPanel` | Consolidated (10) |
| `10` | `editor` | `EditorPanel` | Consolidated (11) |
| `11` | `image_extractor` | `ImageExtractorPanel` | Consolidated (12) |
| `12` | `history` | `HistoryPanel` | Consolidated (13) |
| `13` | `metadata` | `MetadataPanel` | Consolidated (14) |
| `14` | `compare` | `ComparePanel` | Consolidated (15) |
| `15` | `ocr` | `OCRPanel` | Experimental `[BETA]` (`enable_beta_features`) |
| `16` | `settings` | `SettingsPanel` | App Preferences (Sidebar Footer Gear) |

---

## 6. Architectural Quality Attributes Summary

| Attribute | Architectural Strategy in `v1.1.2 Onyx` | Verification |
| :--- | :--- | :--- |
| **Confidentiality** | 100% air-gapped runtime (`SupraPDF_Studio.exe`); volatile RAM buffers; forensic metadata scrubber; transparent installer ping (`ADR-023`). | Zero egress from `SupraPDF_Studio.exe`; `RNF-001`. |
| **Performance** | `LazyPanelFactory` startup (`ADR-020`), `BasePanel._theme_dirty` + QSS/icon cache (`~1.2 s` with 7 panels / `~0.4 s` fresh), C++ `PyMuPDF`/`pikepdf`, `QThread` workers. | Theme latency benchmarks & `334+` pytest suite. |
| **Reliability** | Atomic `os.replace()` writes, incremental `(1)/(2)` anti-overwrite guard, deterministic handle release on Windows (`_close_and_release_document`), SQLite WAL mode. | `tests/conftest.py` isolated session fixtures. |
| **Usability** | Fluent Onyx Dark/Light themes, `OnyxComboPopup` antialiased vector dropdown (`ADR-024`), `ComboBoxWheelGuard`, responsive Editor ribbon + collapsible PowerPoint thumbnails, 6-language live i18n. | `test_wave_b2`, `test_wave_b3`, `test_wave_b4_final_polish`. |
| **Portability & Licensing** | `PrivilegesRequired=lowest` Inno Setup installer, `PyInstaller onedir`, WinGet package (`JuanCortes.SupraPDFStudio`), `GNU AGPL-3.0-only` with `THIRD_PARTY_NOTICES.md`. | CI workflow + `AboutDialog` legal tests in 6 locales. |
