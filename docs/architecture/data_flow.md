# Data Flow, Persistence & In-Memory Pipeline Specification
## SupraPDF Studio — Zero-Exfiltration Runtime & Unified Local Storage

**Document Identifier:** `ARCH-DATA-1.1.2`  
**Version:** `v1.1.2 "Onyx"`  
**Publication Date:** December 26, 2026  
**Author / Chief Architect:** Juan David Cortés Vaca (`juacortesva`)  
**License:** `GNU AGPL-3.0-only` ([`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))  
**Status:** Living Architecture Baseline  

---

## 1. Core Data Sovereignty & Persistence Principles

1. **Zero-Exfiltration Runtime (`SupraPDF_Studio.exe`):** All document parsing, transformation, OCR (`Windows.Media.Ocr`), comparison, RAG retrieval, and cryptographic operations execute strictly in local RAM/CPU. No document byte, prompt, filename, or telemetry metric leaves the host. *(The sole network event in the entire distribution lifecycle is the optional, anonymous, non-blocking `installer_completed` counter emitted by `installer/setup.iss` during installation; see [`ADR-023`](../adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) and [`PRIVACY.md`](../../PRIVACY.md)).*
2. **Safe Output Lifecycle (Anti-Overwrite + Atomic Commit):** Exported files pass through global anti-overwrite resolution (`file.pdf` → `file (1).pdf` → `file (2).pdf`) and atomic sibling-file replacement (`os.replace()`) after explicitly closing Windows file handles.
3. **Unified Local SQLite Database (`history.db` — [`ADR-015`](../adr/ADR-015-persistencia-memoria-conversacional.md)):** Both operational audit history and AI Assistant conversational threads live inside a single local database `%APPDATA%\SupraPDF_Studio\history.db` with isolated schemas (`operations` vs. `chat_conversations` / `chat_messages` / `chat_messages_fts`). **There is no separate `conversations.db` file.**

---

## 2. End-to-End Document & Data Flow Diagram

```mermaid
flowchart TD
    subgraph Ingestion ["1. Local Ingestion Layer"]
        InputFiles["Local Documents (*.pdf, *.docx, *.xlsx, *.pptx, *.md, *.png, *.jpg)\nSelected via safe picker cascade (default input dir -> Downloads -> Desktop -> Docs)"]
    end

    subgraph RuntimeRAM ["2. Volatile RAM Processing Layer (QThread / PDFWorker)"]
        HandleGuard["Deterministic Handle Management\nwith / fitz.open / pikepdf.open / _close_and_release_document()"]

        subgraph CoreEngines ["Specialized Transformation & Analysis Engines"]
            StructOps["Merge / Split / Organize / PageNumberer / Watermark\n(core/merger.py, splitter.py, organizer.py, page_numberer.py, watermark_engine.py)"]
            OptSecOps["Compress / AES-256 Security / XRef PDFRepair\n(core/compressor.py, security.py, pdf_repair.py)"]
            ConvEditOps["Bi-directional Convert / ImageConverter / Visual Editor\n(core/converter.py, core/converters/, core/editor.py, core/pdf/content_manipulator.py)"]
            ForensicOps["MetadataInspector / ImageExtractor Lossless / PDFComparator\n(core/metadata/, core/image_extractor.py, core/comparison/)"]
            BetaOCR["WindowsOCR [BETA] (core/ocr/windows_ocr.py)\nGated by enable_beta_features — local WinRT API"]
        end

        ScrubLayer["Optional Forensic Sanitization\nMetadataInspector & auto_scrub_metadata\n(/Info purge, XMP removal, orphan stream cleanup)"]
    end

    subgraph Persistence ["3. Safe Output & Unified Persistence Layer"]
        AntiOverwrite["Global Anti-Overwrite Guard\nGenerates incremental suffixes (1), (2), ..."]
        AtomicCommit["Atomic Writer -> os.replace()\nZero partial files on crash or power loss"]
        FinalOut[("Clean Local Artifact\n(Configured Output Directory)")]
        UnifiedDB[("Unified SQLite (WAL + FTS5)\n%APPDATA%/SupraPDF_Studio/history.db\n• operations (HistoryRepository)\n• chat_conversations, chat_messages, chat_messages_fts (ChatRepository)")]
        SettingsJSON[("Preferences JSON\nconfig/user_settings.json\n(SettingsManager Singleton)")]
    end

    InputFiles --> HandleGuard
    HandleGuard --> StructOps & OptSecOps & ConvEditOps & ForensicOps & BetaOCR
    StructOps & OptSecOps & ConvEditOps & ForensicOps & BetaOCR --> ScrubLayer
    ScrubLayer --> AntiOverwrite --> AtomicCommit --> FinalOut
    AtomicCommit -->|"Append operation audit row\n(no passwords / no content)"| UnifiedDB
    SettingsJSON <-->|"Input/output dirs, theme, language, beta flag"| RuntimeRAM
```

---

## 3. Unified SQLite Schema (`%APPDATA%\SupraPDF_Studio\history.db`)

Per [`ADR-015`](../adr/ADR-015-persistencia-memoria-conversacional.md), `HistoryRepository` (`core/history_repository.py`) and `ChatRepository` (`core/history/chat_repository.py`, re-exported at `core/database/chat_repository.py`) share `history.db` under `WAL` mode with `PRAGMA foreign_keys = ON` and strict logical isolation:

```mermaid
erDiagram
    operations {
        INTEGER id PK
        TEXT timestamp
        TEXT tool_id
        TEXT input_path
        TEXT output_path
        INTEGER file_size_before
        INTEGER file_size_after
        TEXT status
    }

    chat_conversations {
        TEXT id PK
        TEXT title
        TEXT created_at
        TEXT updated_at
        INTEGER is_pinned
    }

    chat_messages {
        TEXT id PK
        TEXT conversation_id FK
        TEXT role
        TEXT content
        TEXT metadata_json
        TEXT created_at
    }

    chat_messages_fts {
        TEXT content "FTS5 virtual full-text index"
    }

    chat_conversations ||--o{ chat_messages : "ON DELETE CASCADE"
    chat_messages ||--|| chat_messages_fts : "synchronized via SQLite triggers"
```

### Operational Guarantees
- **Clear History Safety (`HistoryPanel`):** Clicking *Limpiar Historial* executes `DELETE FROM operations` in SQLite and immediately refreshes `HistoryPanel` and `HomePanel` recent activity, **leaving `chat_conversations` and `chat_messages` completely intact**.
- **Test Isolation (`tests/conftest.py`):** Session-scoped `autouse=True` fixtures (`_isolate_settings_manager` and `_isolate_history_repository`) redirect both `config/user_settings.json` and `history.db` to temporary paths so `pytest` never mutates real developer data.

---

## 4. Document Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Ingested: File dropped, picked, or opened via CLI/JumpList

    state Ingested {
        [*] --> Validating
        Validating --> OpenInRAM: Valid PDF / Office / Image header
        Validating --> Rejected: Corrupt or unsupported format
    }

    state Processing {
        [*] --> WorkerRunning: PDFWorker (QThread) started
        WorkerRunning --> Sanitizing: auto_scrub_metadata / MetadataInspector
        WorkerRunning --> ReadyToCommit: Scrubbing disabled
        Sanitizing --> ReadyToCommit
    }

    state Persistence {
        [*] --> ResolveFreePath: Anti-overwrite (1), (2)
        ResolveFreePath --> ReleaseWinHandles: Close QPdfDocument / fitz / pikepdf handles
        ReleaseWinHandles --> AtomicReplace: Write .tmp -> os.replace()
        AtomicReplace --> AuditLogged: Insert row into history.db (operations)
    }

    Ingested --> Processing: User submits action or NLU tool executes
    Processing --> Persistence: Transformation succeeded
    Persistence --> PipelineHandoff: Continue processing in... (ToolCatalog)
    Persistence --> Disposed: Completed or panel cleared
    PipelineHandoff --> Ingested: Active file transferred via PipelineManager
    Disposed --> [*]: Handles closed & buffers released
    Rejected --> [*]: Localized error feedback
```

---

## 5. Network Boundary Summary (`ADR-023`)

| Component | Network Access | Payload / Purpose | Behavior Offline |
| :--- | :---: | :--- | :--- |
| **`SupraPDF_Studio.exe` (Runtime App)** | **None (0 bytes)** | Strictly offline; external links open only when the user clicks GitHub/Website buttons in `AboutDialog` or Header. | 100% full functionality. |
| **`SupraPDF_Studio_Setup_v1.1.2_Onyx.exe` (Installer)** | Optional single HTTPS `POST` (`ssPostInstall`) | `installer_completed` via GA4 Measurement Protocol (`client_id` ephemeral UUIDv4, `app_version`, `app_codename`, `os_platform`). Zero PII. | Async, `1.5 s` max timeout, silent failure, zero impact on installation. |
