# C4 Architecture Model
## SupraPDF Studio — Architecture & Structural Blueprint

**Document Version:** 1.0.0  
**Target Release:** v1.0.0 "Verdant"  
**Author / Chief Architect:** Juan Cortés  
**Status:** Architecture Baseline  

---

### Introduction to the C4 Model
The C4 model (Context, Containers, Components, and Code) is an industry-standard framework for visualizing software architecture at multiple levels of abstraction. This document models **SupraPDF Studio** across Level 1 (System Context), Level 2 (Container Architecture), and Level 3 (Component Architecture), demonstrating its completely offline, decoupled, and high-performance design.

---

### Level 1: System Context Diagram

The System Context diagram illustrates how SupraPDF Studio interacts with the human user, the operating system host, and the local file system. It explicitly highlights the complete absence of external cloud dependencies or telemetry networks.

```mermaid
flowchart TD
    User(["👤 Enterprise User / Legal & Corporate Analyst\n[Person]"])
    
    subgraph HostOS ["Host Machine (Windows 10 / 11 x64)"]
        SupraPDFApp["🔒 SupraPDF Studio Suite\nv1.0.0 Verdant [Desktop Application]\nExecutes all document manipulation, conversion, encryption, and NLU in-situ."]
        LocalFS[("📁 Local File System\n[NTFS / ReFS]\nInput documents, temporary workfiles, user settings, and destination exports.")]
        WinSubsystem["🖥️ Windows Shell & Desktop Manager\n[OS Subsystem]\nTaskbar, JumpList COM API, Aero Snap, WM_NCHITTEST, Explorer integration."]
    end

    User -->|"Interacts via Frameless UI\nand Natural Language prompts"| SupraPDFApp
    SupraPDFApp -->|"Reads input documents & writes transformed outputs"| LocalFS
    SupraPDFApp -->|"Integrates with JumpList, Aero Snap, native dragging & icon"| WinSubsystem

    %% Zero Network Footprint Boundary
    CloudBoundary[/"🚫 External Internet / Cloud APIs\n(OpenAI, Anthropic, AWS, Telemetry Sockets)\n[STRICTLY BLOCKED / ZERO NETWORK FOOTPRINT]"/]
    SupraPDFApp -.->|NO NETWORK CALLS| CloudBoundary
```

---

### Level 2: Container Diagram (Logical Containers)

The Container diagram shows the high-level software containers comprising the SupraPDF Studio desktop architecture: the Presentation Container (PySide6 UI), the Core Orchestration Engine, the Offline NLU Agent, and the Persistent Configuration Store.

```mermaid
flowchart TD
    subgraph SupraPDFSuite ["SupraPDF Studio Suite [Desktop Process]"]
        subgraph UIContainer ["1. Presentation Container (PySide6 / Qt6)"]
            FramelessWindow["MainWindow\n(Frameless Fluent Antigravity)"]
            Sidebar["Sidebar Navigation\n(10 Specialized Tools)"]
            DualHeader["AntigravityDualHeader\n(System Bar + Search + Nav)"]
            PanelStack["QStackedWidget\n(Tool Panels 0-9)"]
            AIChatView["AIChatPanel\n(Conversational Bubble Interface)"]
        end

        subgraph CoreContainer ["2. Core Processing Container (Python 3.11+)"]
            PipelineMgr["PipelineManager\n(Inter-tool Workflow Chaining)"]
            ThreadWorkers["QThread Workers\n(Non-blocking Task Delegation)"]
            CoreEngines["Document Engines\n(Merge, Split, Compress, Security, Convert, Organize, Edit)"]
        end

        subgraph NLUContainer ["3. Offline NLU Intelligence Container"]
            Lexer["Tokenizer & Lexical Analyzer"]
            PatternMatcher["Rule & Regex Matcher"]
            EntityExtractor["Entity & Slot Extractor\n(Formats, Pages, Colors, Levels)"]
            CommandDispatcher["Command Dispatcher & Router"]
        end

        subgraph StorageContainer ["4. Storage & Configuration Container"]
            SettingsMgr["SettingsManager (Singleton)\nOutput dirs, naming templates, compression defaults"]
            HistoryStorage["Local History DB / JSON Log\nAudit trail, hashes, timestamps"]
            UserSettingsFile[("user_settings.json\n[Config File]")]
        end
    end

    %% Container Interconnections
    DualHeader -->|"Direct query text"| Lexer
    AIChatView -->|"Natural Language prompt"| Lexer
    Lexer --> PatternMatcher --> EntityExtractor --> CommandDispatcher
    CommandDispatcher -->|"Orchestrates panel navigation & execution"| PipelineMgr
    Sidebar -->|"Tool selection signal"| PanelStack
    PanelStack -->|"Dispatches processing task"| ThreadWorkers
    ThreadWorkers --> CoreEngines
    CoreEngines --> PipelineMgr
    SettingsMgr <-->|"Loads and saves preferences"| UserSettingsFile
    CoreEngines -->|"Reads path & templates"| SettingsMgr
    CoreEngines -->|"Appends transaction log"| HistoryStorage
```

---

### Level 3: Component Diagram (Document Processing Engine)

The Component diagram decomposes the Core Processing Container into its underlying modular libraries, showcasing the separation between Python glue logic and optimized C/C++ native backend libraries.

```mermaid
flowchart LR
    subgraph InputFiles ["Input Documents"]
        PDFIn["PDF Documents (.pdf)"]
        OfficeIn["Office Files (.docx, .xlsx, .pptx)"]
        ImageIn["Images (.png, .jpg, .webp, .tiff)"]
    end

    subgraph ProcessingComponents ["Core Processing Components"]
        PyMuPDFComp["fitz (PyMuPDF - C++ Engine)\nFast rendering, rasterization, page extraction, geometry analysis"]
        PikePDFComp["pikepdf (QPDF - C++ Engine)\nLow-level PDF tree manipulation, linearizing, object stream compression"]
        PyPDFComp["pypdf Component\nStructural bookmarking, page merging, metadata reading"]
        DocxComp["python-docx Component\nWord document synthesis and structured paragraph reconstruction"]
        OpenPyXLComp["openpyxl Component\nExcel workbook creation, cell grid generation from extracted tables"]
        PptxComp["python-pptx Component\nPowerPoint presentation layout generation and slide projection"]
        CryptoComp["cryptography / pikepdf Security\nAES-256 document cipher, permission masking, key derivation"]
        ReportLabComp["reportlab Component\nCanvas layout generation, watermarking, dynamic PDF assembly"]
        PillowComp["Pillow (PIL) Component\nColor space normalization, downsampling, EXIF orientation handling"]
    end

    subgraph OutputFiles ["Generated Artifacts"]
        PDFOut["Optimized / Merged / Secured PDF"]
        OfficeOut["Office Files (.docx, .xlsx, .pptx)"]
        ImageOut["Rendered Images (.png, .jpg)"]
    end

    %% Ingestion Routing
    PDFIn --> PyMuPDFComp
    PDFIn --> PikePDFComp
    PDFIn --> PyPDFComp
    OfficeIn --> DocxComp & OpenPyXLComp & PptxComp
    ImageIn --> PillowComp

    %% Internal Processing Flows
    PikePDFComp --> CryptoComp
    PyMuPDFComp --> ReportLabComp
    PyMuPDFComp --> PillowComp

    %% Output Generation
    CryptoComp --> PDFOut
    PikePDFComp --> PDFOut
    PyPDFComp --> PDFOut
    ReportLabComp --> PDFOut
    DocxComp --> OfficeOut
    OpenPyXLComp --> OfficeOut
    PptxComp --> OfficeOut
    PillowComp --> ImageOut
```
