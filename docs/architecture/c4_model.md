# C4 Architecture Model Specification
## SupraPDF Studio — Comprehensive Structural & Systems Architecture
### Visualized with Mermaid Diagram Standards

**Document Identifier:** ARCH-C4-1.0.0  
**Version:** 1.0.0 "Verdant"  
**Publication Date:** October 2026  
**Author / Chief Architect:** Juan Cortés  
**Status:** Architecture Baseline  

---

## 1. Introduction to the C4 Architectural Model
The C4 model (Context, Containers, Components, and Code) is an industry-standard framework for communicating software architecture across progressive levels of abstraction. This document articulates **SupraPDF Studio** across:
- **Level 1: System Context Diagram:** System boundaries, human actors, host operating system subsystems, and external zero-trust air-gapped network barriers.
- **Level 2: Container Diagram:** Logical executable containers, UI presentation layer, core concurrency workers, offline NLU pipeline, and isolated storage/i18n subsystems.
- **Level 3: Component Diagram:** Internal Python components, decoupled orchestration abstractions, and compiled C/C++ native backend engines (`fitz` / `QPDF`).

---

## 2. Level 1: System Context Diagram

The System Context diagram models the deployment environment of SupraPDF Studio on the user's local operating system. It demonstrates how all document processing, natural language understanding, and cryptographic controls execute strictly within the host machine, while the external network boundary remains severed.

```mermaid
flowchart TD
    User(["👤 Enterprise User / Legal & Corporate Analyst\n[Person]\nInteracts via Frameless Fluent UI, Drag-and-Drop,\nKeyboard Shortcuts (Ctrl+K), and Natural Language prompts."])
    
    subgraph HostOS ["Host Machine (Windows 10 / Windows 11 x64)"]
        SupraPDFApp["🔒 SupraPDF Studio v1.0.0 'Verdant'\n[Desktop Application — PySide6 & Python 3.11+]\nAutonomous document processing, C++ accelerated manipulation,\nAES-256 encryption, local NLU parsing, and offline i18n."]
        
        LocalFS[("📁 Local Host File System\n[NTFS / ReFS Storage]\nInput documents, output artifacts, local config\n(config/user_settings.json), and audit DB (history.db).")]
        
        WinSubsystem["🖥️ Windows Shell Subsystem\n[OS Desktop Window Manager & Shell]\nAero Snap, WM_NCHITTEST drag/resize, JumpList COM API,\nAppUserModelID taskbar grouping, and Explorer shell hooks."]
    end

    User -->|"Launches operations, drags files,\nsubmits NLU prompts & edits PDFs"| SupraPDFApp
    SupraPDFApp -->|"Reads source files & writes\ntransformed output documents"| LocalFS
    SupraPDFApp -->|"Integrates with JumpList COM API,\nAero Snap & DWM frame styling"| WinSubsystem

    %% Zero Network Footprint Security Boundary
    CloudBoundary[/"🚫 External Internet / Public Cloud APIs\n(OpenAI, Anthropic, AWS, Telemetry Sockets)\n[STRICTLY SEVERED — ZERO NETWORK FOOTPRINT]"/]
    SupraPDFApp -.->|NO NETWORK CALLS / AIR-GAPPED| CloudBoundary
```

---

## 3. Level 2: Container Diagram (Logical Process Containers)

The Container diagram illustrates the high-level architecture within the single desktop application process. The system is partitioned into four distinct logical containers:
1. **Presentation Container (PySide6 / Qt6):** Window framing, responsive dual header, sidebar navigation, stacked tool panels (0 to 10), and dialogs.
2. **Core Processing Container:** Non-blocking `QThread` workers, inter-tool pipeline manager, and multi-format document manipulation engines.
3. **Offline NLU Intelligence Container:** Deterministic tokenization, multi-intent classification, regex slot extraction, and action routing.
4. **Storage & Localization Container:** Reactive multi-language manager (`core.i18n`), singleton configuration persistence (`core.settings_manager`), and thread-safe SQLite WAL audit repository (`core.history_repository`).

```mermaid
flowchart TD
    subgraph SupraPDFAppProcess ["SupraPDF Studio Process [Desktop Application]"]
        
        %% 1. PRESENTATION CONTAINER
        subgraph PresentationContainer ["1. Presentation Container (PySide6 / Qt6 Fluent)"]
            MainWindow["MainWindow\n(Frameless Fluent Antigravity Window)\nWM_NCHITTEST & Aero Snap Coordinator"]
            DualHeader["AntigravityDualHeader\n(Dual Row System Bar + Quick Search Ctrl+K +\nWeb & Feedback Buttons)"]
            Sidebar["Sidebar Navigation\n(11 Specialized Modules: Home 0 to Settings 10)"]
            PanelStack["QStackedWidget (Tool Panels 0-10)\n0: HomePanel | 1: Merge | 2: Split | 3: Compress\n4: Security | 5: Organize | 6: Convert | 7: Editor\n8: History | 9: AIChat | 10: Settings"]
            Dialogs["Modal Dialogs\n(AboutDialog with License/Terms Viewer,\nFeedbackDialog with Local Star Rating)"]
        end

        %% 2. CORE PROCESSING CONTAINER
        subgraph CoreContainer ["2. Core Processing Container (Python 3.11+)"]
            PipelineMgr["PipelineManager (Singleton)\nInter-tool Workflow Chaining & Transient State"]
            ThreadWorkers["QThread Workers\n(Non-blocking Task Delegation & Progress Signals)"]
            DocumentEngines["Document Processing Engines\n(Merger, Splitter, Compressor, SecurityAES,\nOrganizeEngine, ConverterEngine, VisualEditorEngine)"]
        end

        %% 3. NLU INTELLIGENCE CONTAINER
        subgraph NLUContainer ["3. Offline NLU Intelligence Container"]
            Lexer["Tokenizer & Lexical Normalizer\n(Case-folding, diacritics, punctuation stripping)"]
            IntentScanner["Multi-Intent Scanner\n(Deterministic keyword & rule grammar matcher)"]
            SlotExtractor["Slot & Entity Extractor\n(Formats, colors, page ranges, compression levels)"]
            ActionDispatcher["Action Dispatcher & Router\n(Translates intents to tool navigation & execution)"]
        end

        %% 4. STORAGE & LOCALIZATION CONTAINER
        subgraph StorageContainer ["4. Storage & Localization Container"]
            I18nMgr["I18nManager (Singleton)\nReactive 6-language engine (ES, EN, FR, PT, ZH, RU)\nDynamic locale loading & translation fallback"]
            SettingsMgr["SettingsManager (Singleton)\nPersistent JSON preferences (paths, margins, scrub)"]
            HistoryRepo["HistoryRepository (Singleton)\nThread-safe SQLite DB with WAL journaling (%APPDATA%)"]
        end
    end

    %% Presentations interconnections
    MainWindow --> DualHeader
    MainWindow --> Sidebar
    MainWindow --> PanelStack
    MainWindow --> Dialogs
    Sidebar -->|"tool_changed(int)"| PanelStack

    %% Header / Search to NLU
    DualHeader -->|"Query text (Ctrl+K)"| Lexer
    PanelStack -->|"Conversational prompt (AIChat)"| Lexer

    %% NLU Flow
    Lexer --> IntentScanner --> SlotExtractor --> ActionDispatcher
    ActionDispatcher -->|"navigate_to_tool(idx) & pre-populate"| MainWindow

    %% Presentation to Core
    PanelStack -->|"Dispatches processing parameters"| ThreadWorkers
    ThreadWorkers --> DocumentEngines
    DocumentEngines -->|"Reports progress & outputs"| PipelineMgr
    PipelineMgr -->|"file_transferred signal"| MainWindow

    %% Storage & i18n Interconnections
    I18nMgr -->|"language_changed signal"| MainWindow
    I18nMgr -->|"retranslate_ui()"| PanelStack
    SettingsMgr <-->|"Reads/writes config/user_settings.json"| DocumentEngines
    DocumentEngines -->|"Appends transaction log"| HistoryRepo
    PanelStack -->|"Queries recent activity (get_history)"| HistoryRepo
```

---

## 4. Level 3: Component Diagram (Document Processing Engine)

The Component diagram decomposes the Document Processing Container into its underlying modular libraries, highlighting the boundary between high-level Python coordination logic and optimized, native C/C++ compiled binaries.

```mermaid
flowchart LR
    subgraph InputArtifacts ["Input Documents & Streams"]
        InPDF["PDF Documents\n(*.pdf)"]
        InOffice["Microsoft Office Files\n(*.docx, *.xlsx, *.pptx)"]
        InImage["Raster Image Files\n(*.png, *.jpg, *.webp, *.tiff)"]
    end

    subgraph CoreComponentArchitecture ["Core Processing Components"]
        PyMuPDFComp["fitz (PyMuPDF - C++ MuPDF Engine)\n• Ultra-fast page rendering & rasterization\n• Vector highlight, redact & shape annotations\n• Geometric text search & layout analysis"]
        
        PikePDFComp["pikepdf (QPDF - C++ Engine)\n• Low-level PDF object tree restructuring\n• Stream re-compression & linearizing\n• Object stream deduplication"]
        
        PyPDFComp["pypdf Component\n• Outline & bookmark tree preservation\n• Page extraction & rotation merging"]
        
        OfficeSynthComp["Office Synthesis Components\n• python-docx: Word document reconstruction\n• openpyxl: Grid table & spreadsheet assembly\n• python-pptx: Slide layout projection"]
        
        CryptoComp["Cryptographic Component (AES-256)\n• pikepdf / cryptography security handlers\n• User (read) & Owner (permissions) ciphering\n• FIPS-compliant key derivation"]
        
        PillowComp["Pillow (PIL) Component\n• Color-space normalization & downsampling\n• Multi-resolution .ico generation\n• Image margin bounding & format transcoding"]
        
        ReportLabComp["reportlab Component\n• Canvas layout generation & watermarking\n• Dynamic 2-up booklet imposition assembly"]
    end

    subgraph OutputArtifacts ["Generated Artifacts"]
        OutPDF["Optimized / Secured / Merged PDF\n(100% ISO 32000 Conforming)"]
        OutOffice["Editable Office Files\n(*.docx, *.xlsx, *.pptx)"]
        OutImage["Extracted / Rendered Images\n(*.png, *.jpg)"]
    end

    %% Ingestion Routing
    InPDF --> PyMuPDFComp & PikePDFComp & PyPDFComp
    InOffice --> OfficeSynthComp
    InImage --> PillowComp

    %% Component Interconnections
    PikePDFComp --> CryptoComp
    PyMuPDFComp --> ReportLabComp
    PyMuPDFComp --> PillowComp
    PyMuPDFComp --> OfficeSynthComp

    %% Output Generation
    CryptoComp --> OutPDF
    PikePDFComp --> OutPDF
    PyPDFComp --> OutPDF
    ReportLabComp --> OutPDF
    OfficeSynthComp --> OutOffice
    PillowComp --> OutImage
```

---

## 5. Architectural Quality Attributes Summary

| Attribute | Architectural Strategy | Conformance Verification |
| :--- | :--- | :--- |
| **Confidentiality** | Strict Zero-Network boundary; local RAM buffers; automatic metadata scrubbing (`auto_scrub_metadata`). | Network packet sniffing shows 0 egress bytes. |
| **Performance** | C++ compiled backends (`MuPDF`, `QPDF`); asynchronous `QThread` workers; sub-50ms NLU parsing. | Benchmark suite: merge 100 pages < 1.2s; NLU parse < 15ms. |
| **Reliability** | Atomic file writes; fallback to default config upon JSON corruption; SQLite WAL mode preventing lock collisions. | Fault-injection test: corrupted settings file auto-heals. |
| **Usability** | Fluent dark theme (`#121215`, `#18181B`, `#22C55E`); native Aero Snap; 1-click home navigation; JumpList shortcuts. | DWM window hit-testing passes all resize/snap checks. |
| **Portability** | Unprivileged installation (`PrivilegesRequired=lowest`); self-contained PyInstaller build; dynamic locale externalization. | Clean install on fresh Windows 10/11 sandbox. |
