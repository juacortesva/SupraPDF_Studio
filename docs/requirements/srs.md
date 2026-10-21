# Software Requirements Specification (SRS)
## SupraPDF Studio — Enterprise Document Intelligence & PDF Manipulation Suite
### Compliant with ISO/IEC/IEEE 29148:2018 Standards

**Document Identifier:** SRS-SUPRAPDF-1.0.0  
**Version:** 1.0.0 "Verdant"  
**Publication Date:** October 2026  
**Author / Chief Architect:** Juan Cortés  
**Status:** Approved / Enterprise Baseline  
**Security Classification:** Restricted / Enterprise Engineering Standard  

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the complete functional, non-functional, behavioral, and architectural requirements for **SupraPDF Studio v1.0.0 "Verdant"**. It establishes the authoritative technical baseline for engineering, validation, compliance verification, and maintenance of the offline desktop document engineering suite.

### 1.2 Document Conventions
- **Requirement Tagging:**
  - `FR-xx`: Functional Requirement.
  - `NFR-xx`: Non-Functional Requirement.
  - `US-xx`: User Story.
  - `UC-xx`: Use Case.
- **Priority Classifications (MoSCoW):**
  - **MUST (M):** Mandatory requirement essential for v1.0.0 release.
  - **SHOULD (S):** High priority capability with significant user impact.
  - **COULD (C):** Desirable enhancement implemented where feasible.
- **Typographic Conventions:** Bold text indicates UI elements, system constants, or critical constraints. Code blocks denote JSON keys, configuration variables, and API signatures.

### 1.3 Intended Audience
This document is prepared for:
1. **Core Software Engineers & Maintainers:** Guiding subsystem implementation, modular refactoring, and integration testing.
2. **Enterprise Security & Compliance Auditors:** Validating Zero-Exfiltration assertions, offline encapsulation, and regulatory conformity (GDPR, HIPAA, SOC 2 Type II air-gapped guidelines).
3. **QA & Validation Teams:** Deriving verification test plans, regression suites, and acceptance test cases.

### 1.4 Product Scope
SupraPDF Studio is a high-performance, native Windows desktop application engineered for comprehensive PDF manipulation, multi-format Office/Image conversion, AES-256 cryptographic enforcement, visual annotation, and deterministic offline Natural Language Understanding (NLU). 

The product executes strictly within the host operating system's local memory and processor boundaries. **No document content, structural stream, user keystroke, telemetry metric, or forensic trace is ever transmitted across an external network interface.**

### 1.5 Applicable Standards & References
- **ISO/IEC/IEEE 29148:2018:** Systems and software engineering — Life cycle processes — Requirements engineering.
- **ISO 32000-1:2008 / ISO 32000-2:2020:** Document management — Portable document format (PDF 1.7 / PDF 2.0).
- **NIST FIPS 197 / SP 800-38A:** Advanced Encryption Standard (AES) Specification.
- **Microsoft Windows App Development:** Fluent Design System & Desktop Window Manager (DWM) Guidelines.

---

## 2. Overall Description

### 2.1 Product Perspective
SupraPDF Studio functions as an autonomous, self-contained desktop system running on Microsoft Windows 10 and Windows 11 (64-bit). It operates in direct substitution of cloud-based Software-as-a-Service (SaaS) PDF editors, eliminating external exfiltration vectors:

```mermaid
flowchart TD
    User([👤 Enterprise User / Legal Analyst]) --> UI["🖥️ SupraPDF Studio (Fluent Win32 UI)"]
    UI <--> Pipeline["⚙️ Core Pipeline & Worker Threads (QThread)"]
    Pipeline <--> CEngines["⚡ C++ Accelerated Engines (PyMuPDF / pikepdf)"]
    Pipeline <--> NLU["🧠 Local Deterministic NLU Engine"]
    Pipeline <--> Storage["💾 Local Storage (NTFS / AppData SQLite)"]
    
    subgraph IsolatedBoundary ["🛡️ Host Machine Isolated Execution Boundary (Air-Gapped)"]
        UI
        Pipeline
        CEngines
        NLU
        Storage
    end
    
    ExtNet[/"🚫 External Internet / Public Cloud APIs\n(Zero Network Footprint - Strictly Severed)"/]
    IsolatedBoundary -.->|NO NETWORK CALLS| ExtNet
```

### 2.2 Product Functions Overview
1. **Home Dashboard:** Dynamic contextual greeting, randomized motivational splash quotes, interactive quick-action cards, 1-click recent file access, and privacy health badge.
2. **Merge Module:** Multi-document concatenation with visual ordering, bookmark preservation, and stream deduplication.
3. **Split Module:** Flexible page extraction, custom intervals (`1-4, 7, 10-12`), and single-page bursting.
4. **Compress Module:** Adaptive multi-profile file size reduction (Extreme, Recommended, Lossless) using DCT recompression and font subsetting.
5. **Security Module:** Military-grade AES-256 document encryption, user/owner password governance, and permission restrictions.
6. **Organize Module:** Visual page grid with real-time thumbnail rendering, selective rotation, deletion, and 2-up booklet imposition.
7. **Conversion Module:** Bidirectional ingestion and synthesis across PDF, Microsoft Office (Word `.docx`, Excel `.xlsx`, PowerPoint `.pptx`), and raster images (PNG, JPEG, WebP).
8. **Visual Editor Module:** High-precision canvas for freehand drawing, vector shapes, geometric redactions, text stamps, and digital signature placement.
9. **AI Assistant & Universal Search:** Sub-millisecond deterministic natural language orchestration via local regex-grammar parsing and fuzzy slot filling.
10. **History & Audit Repository:** Thread-safe SQLite audit trail with WAL journaling, storing local timestamps, operation parameters, and file deltas.
11. **Settings & i18n Management:** Persistent JSON configuration and dynamic 6-language reactive localization (ES, EN, FR, PT, ZH, RU).

### 2.3 User Classes and Characteristics
- **Legal & Compliance Counsel:** Requires guaranteed non-exfiltration of discovery documents, NDAs, and litigation materials. Utilizes encryption, redaction, and audit trail features.
- **Financial & Corporate Analysts:** Manages high-volume financial statements, invoices, and audit filings. Heavily relies on tabular Excel extraction and compression.
- **Executive & Administrative Assistants:** Requires streamlined document merging, booklet imposition, and signature stamping under tight deadlines.
- **Technical Document Engineers:** Utilizes universal search shortcuts (`Ctrl+K`), JumpList quick tasks, and multi-format conversions.

### 2.4 Operating Environment
- **Operating System:** Microsoft Windows 10 (Version 1903+) or Windows 11 (64-bit architecture).
- **Hardware Minimum:** Dual-core x86_64 CPU, 4 GB RAM, 250 MB free disk space.
- **Hardware Recommended:** Quad-core x86_64 CPU, 8 GB+ RAM, Solid State Drive (NVMe/SATA SSD).
- **Network Interface:** None required; operates completely air-gapped without network connectivity.

### 2.5 Design & Implementation Constraints
- **Zero Cloud Policy:** Strict architectural ban on external network sockets, HTTP/WebSocket transports, and cloud analytics.
- **UI Framework:** PySide6 (Qt 6.7+ for Python) utilizing custom Frameless Window hints, Win32 `WM_NCHITTEST` handling, and Qt Style Sheets (QSS).
- **Design System:** Antigravity Fluent palette (Root `#121215`, Card `#18181B`, Border `#27272A`, Accent `#22C55E`).
- **Iconography Standard:** Vector iconography via `qtawesome` (FontAwesome 5 Solid/Brands). Strict ban on raw text emoji characters in UI controls.
- **Packaging:** PyInstaller single-directory collection packaged into an Inno Setup installer executable (`PrivilegesRequired=lowest`).

---

## 3. User Stories by Module

### US-01: Home Dashboard
- **US-01.1:** *As a daily corporate user*, I want the application to greet me dynamically based on the current time of day (*"¡Buenos días!"*, *"¡Buenas tardes!"*, *"¡Buenas noches!"*) with a fresh splash quote, so that my work session starts with an engaging and personalized experience.
- **US-01.2:** *As an enterprise analyst*, I want immediate visual confirmation of the application's offline status via an encapsulated privacy indicator, so that I have continuous confidence that sensitive data is secure.
- **US-01.3:** *As a busy professional*, I want interactive quick-action cards for the primary tools and a recent activity list with 1-click file opening, so that I can resume previous work immediately without navigating deep menus.

### US-02: Merge Module
- **US-02.1:** *As a legal paralegal*, I want to drag and drop multiple PDF briefs, reorder them visually in a queue, and merge them into a single coherent file while retaining original bookmarks and internal hyperlinks.

### US-03: Split Module
- **US-03.1:** *As a contract reviewer*, I want to extract specific page intervals (e.g., `2-5, 9, 14-20`) or burst an entire document into individual pages, so that I can isolate relevant addenda quickly.

### US-04: Compress Module
- **US-04.1:** *As an administrative officer*, I want to choose between preconfigured compression profiles (*Extreme*, *Balanced*, *Lossless*) to reduce email attachment sizes below 10 MB without degrading text legibility.

### US-05: Security & Forensics Module
- **US-05.1:** *As a compliance auditor*, I want to protect confidential agreements with AES-256 encryption, specifying distinct read and print/copy passwords.
- **US-05.2:** *As an authorized recipient*, I want to remove security restrictions from a PDF by providing the valid password, creating an unencumbered working copy.

### US-06: Organize & Imposition Module
- **US-06.1:** *As a print coordinator*, I want a visual thumbnail grid where I can rotate skewed pages (90°/180°/270°), reorder pages, and assemble 2-up booklets.

### US-07: Multiformat Conversions Module
- **US-07.1:** *As an office worker*, I want to convert Microsoft Office files (`.docx`, `.xlsx`, `.pptx`) and raster images to standard PDF format offline without requiring Microsoft Office to be installed.
- **US-07.2:** *As a data analyst*, I want to export complex PDF tables into editable Microsoft Excel spreadsheets (`.xlsx`) with automated cell boundary detection.

### US-08: Visual Interactive Editor Module
- **US-08.1:** *As a signatory*, I want to open a PDF in an interactive canvas, apply highlight annotations in configurable colors, draw vector callouts, stamp my saved digital signature, and permanently redact sensitive personal data.

### US-09: Offline AI Assistant & Search
- **US-09.1:** *As a keyboard-centric user*, I want to press `Ctrl+K` and type natural language queries (e.g., *"unir archivos y comprimir"*, *"exportar a powerpoint"*), having the application interpret my intent and route directly to the pre-configured tool.

### US-10: Local History & Audit
- **US-10.1:** *As an internal auditor*, I want a chronological audit log of all processed files with input/output file sizes, status timestamps, and quick directory access, persisted locally without remote telemetry.

### US-11: Settings & Internationalization
- **US-11.1:** *As a multinational enterprise employee*, I want to switch the application interface between 6 supported languages (Spanish, English, French, Portuguese, Simplified Chinese, Russian) in real time without restarting the suite.

---

## 4. Structured Use Cases

### UC-01: Quick Action Execution from Home Dashboard
- **Primary Actor:** Enterprise End User.
- **Preconditions:** Application launched and initialized at Home Dashboard (`index = 0`).
- **Trigger:** User clicks on a Quick Action Card (e.g., "Comprimir PDF") or a Recent Activity item.
- **Main Success Scenario:**
  1. User selects a Quick Action Card or clicks "Abrir" on a recent activity row.
  2. The system triggers `navigate_requested` with target index `3` (`CompressPanel`).
  3. `MainWindow` switches `QStackedWidget` to index `3` and syncs the active `Sidebar` button.
  4. The selected tool presents its drop zone, ready for immediate file ingestion.
- **Alternative Flow (File Missing):**
  - If a recent file was moved or deleted from disk, the system displays a non-blocking toast warning and remains on the Home Dashboard.

### UC-02: Offline Multi-PDF Consolidation & Compression
- **Primary Actor:** Legal Analyst.
- **Preconditions:** Source PDF documents exist on local disk.
- **Trigger:** User drops files into `MergePanel`.
- **Main Success Scenario:**
  1. User adds 5 PDF files via the Drag & Drop zone.
  2. System reads metadata, calculates total page count, and displays reorderable item cards.
  3. User clicks **"Unir Documentos"**.
  4. Background `QThread` merges page trees using `pikepdf`, scrubbing redundant metadata.
  5. System outputs consolidated PDF and offers continuous pipeline handoff to `CompressPanel`.
  6. User accepts handoff; `CompressPanel` loads the merged file automatically.
  7. User selects "Equilibrada (150 DPI)" and clicks **"Comprimir Documento"**.
  8. Output file is saved in the configured output directory (`Downloads/PDFs`).
  9. Transaction record is committed to `history.db`.
- **Exception Flow (Corrupted PDF Stream):**
  - If a PDF file has broken cross-reference tables (XREF), `pikepdf` attempts stream recovery; if unrecoverable, an error dialog reports the specific page offset without crashing.

### UC-03: Natural Language Automated Redaction & Highlighting
- **Primary Actor:** Compliance Officer.
- **Preconditions:** Sensitive PDF loaded into `AIChatPanel`.
- **Trigger:** User inputs command: *"Resalta montos en verde y censura números de identificación"*.
- **Main Success Scenario:**
  1. `AIChatPanel` submits prompt to `nlu_engine`.
  2. NLU normalizer strips punctuation and scans for multi-intent keywords.
  3. Intent parser extracts two intents: `HIGHLIGHT` (slot: `color=#22C55E`, target: `amounts`) and `REDACT` (target: `id_numbers`).
  4. Regex patterns locate monetary amounts (`$`, `€`, `COP`, numeric values) and ID numbers.
  5. Vector engine applies `HighlightAnnot` on monetary coordinates and `RedactAnnot` on ID blocks.
  6. Redactions are burned into the document destructively (`apply_redactions()`).
  7. System displays conversational summary with match counts and an action button to inspect the result.

---

## 5. Functional Requirements (FR-01 to FR-25)

| ID | Module / Subsystem | Requirement Description | MoSCoW | Verification Method |
| :--- | :--- | :--- | :---: | :--- |
| **FR-01** | Core Manipulation | The system **MUST** merge multiple PDF documents in user-specified order, preserving font subsets, outlines, and internal links. | M | Automated Test |
| **FR-02** | Core Manipulation | The system **MUST** split PDF files by specific page ranges (`X-Y, Z`), individual page bursting, or odd/even page filters. | M | Automated Test |
| **FR-03** | Core Manipulation | The system **MUST** provide three discrete compression profiles (*Extreme*, *Balanced*, *Lossless*) with configurable DPI downsampling. | M | Test & Inspection |
| **FR-04** | Security Engine | The system **MUST** encrypt PDF files using standard **AES-256** with separate user (read) and owner (modify/print) credentials. | M | Cryptographic Audit |
| **FR-05** | Security Engine | The system **MUST** decrypt password-protected PDFs upon offline provision of the authorized password, producing an unencrypted file. | M | Automated Test |
| **FR-06** | Visual Organization | The system **MUST** display asynchronous vector page thumbnails allowing clockwise/counter-clockwise 90° rotation and deletion. | M | Visual Inspection |
| **FR-07** | Visual Organization | The system **SHOULD** compose 2-up booklet impositions, scaling pairs of logical pages onto single physical sheets with proportional margins. | S | Automated Test |
| **FR-08** | Ingestion Engine | The system **MUST** convert raster image formats (PNG, JPG, BMP, WebP, TIFF) into single or multi-page PDFs with configurable sheet sizing. | M | Automated Test |
| **FR-09** | Office Converter | The system **MUST** convert Word (`.docx`), Excel (`.xlsx`), and PowerPoint (`.pptx`) documents to PDF offline using native format parsers. | M | Integration Test |
| **FR-10** | Office Extraction | The system **MUST** export PDF text and layout into editable Microsoft Word (`.docx`) documents maintaining paragraph flow. | M | Automated Test |
| **FR-11** | Office Extraction | The system **MUST** detect tabular structures in PDFs and export them into structured Microsoft Excel (`.xlsx`) workbooks. | M | Automated Test |
| **FR-12** | Office Extraction | The system **MUST** render PDF pages as high-fidelity slide presentations in Microsoft PowerPoint (`.pptx`) format. | M | Automated Test |
| **FR-13** | Image Export | The system **MUST** render PDF pages into raster image files (PNG, JPEG) at 150, 200, or 300 DPI resolutions. | M | Automated Test |
| **FR-14** | Visual Editor | The system **MUST** provide an interactive canvas supporting freehand drawing, geometric vector shapes, and customizable text stamps. | M | User Test |
| **FR-15** | Visual Editor | The system **MUST** execute permanent, destructive redaction (`RedactAnnot`), purging underlying text streams and image pixels. | M | Byte Inspection |
| **FR-16** | Visual Editor | The system **SHOULD** support loading, scaling, and stamping digital user signatures with transparent alpha blending. | S | User Test |
| **FR-17** | NLU Engine | The system **MUST** parse natural language prompts in Spanish and English using deterministic local grammars in `< 50 ms`. | M | Benchmark Test |
| **FR-18** | NLU Engine | The system **MUST** classify compound multi-intent commands and extract typed slots (formats, colors, page ranges, compression levels). | M | Automated Test |
| **FR-19** | Universal Search | The system **MUST** bind `Ctrl+K` to a global search bar providing instant fuzzy autocompletion across all tools and document actions. | M | Keyboard Test |
| **FR-20** | Pipeline Manager | The system **MUST** offer an inter-tool continuity pipeline, passing output files into subsequent tool panels without disk re-navigation. | M | Integration Test |
| **FR-21** | Storage & Naming | The system **MUST** format generated file names using dynamic templates (`{original}`, `{action}`, `{date}`, `{time}`, `{random}`). | M | Automated Test |
| **FR-22** | Audit Repository | The system **MUST** log every operation to a local SQLite database (`history.db`) in `%APPDATA%/SupraPDF_Studio/` with timestamps and byte deltas. | M | Database Test |
| **FR-23** | Home Dashboard | The system **MUST** initialize on `HomePanel` (index 0) displaying dynamic time greetings, randomized splash quotes, and quick-action cards. | M | UI Test |
| **FR-24** | Localization (i18n) | The system **MUST** support 6 languages (ES, EN, FR, PT, ZH, RU) with real-time UI text update upon selection without app restart. | M | UI Test |
| **FR-25** | Windows Shell | The system **MUST** register an `AppUserModelID` and configure Windows JumpList quick tasks with custom `.ico` iconography. | M | OS Shell Test |

---

## 6. Non-Functional Requirements (NFR)

### NFR-01: Performance & Resource Efficiency
- **NFR-01.1 (Sub-millisecond NLU Latency):** Intent classification and entity extraction must execute in less than **50 ms** on standard quad-core x86_64 CPUs.
- **NFR-01.2 (Non-Blocking UI Concurrency):** All disk I/O, cryptographic transforms, rendering, and conversions must execute on dedicated `QThread` workers, maintaining a responsive GUI at 60 FPS.
- **NFR-01.3 (Memory Bounding):** RAM consumption during processing of documents up to 500 pages must remain below **350 MB** via streaming pipelines.

### NFR-02: Cryptographic Security & Zero-Exfiltration
- **NFR-02.1 (Zero Network Footprint):** The application binary must not contain outbound network socket connections, telemetry collectors, or remote API endpoints.
- **NFR-02.2 (Cryptographic Conformance):** PDF encryption must strictly implement **AES-256** with FIPS-compliant key derivation.
- **NFR-02.3 (Metadata Sanitization):** When configured, the system must scrub Author, Creator, Producer, and XMP metadata trees on export.

### NFR-03: Fluent Win32 UX/UI Usability
- **NFR-03.1 (Frameless Window Handling):** Window frame must implement native `WM_NCHITTEST` handling, providing Aero Snap support, title bar drag, double-click maximization, and 8px border resizing.
- **NFR-03.2 (Visual Continuity):** Dark Slate Fluent theme (`#121215`, `#18181B`, `#27272A`) with Verdant Green (`#22C55E`) executive accenting.
- **NFR-03.3 (Iconography):** All icons must be rendered using vector paths (`qtawesome`). No emoji glyphs permitted in functional buttons.

### NFR-04: OS Compatibility & High-DPI Scaling
- **NFR-04.1 (Windows Compatibility):** Full operational support on Microsoft Windows 10 (Version 1903+) and Windows 11 (64-bit).
- **NFR-04.2 (High-DPI Adaptation):** Pixel-perfect rendering across standard, 125%, 150%, and 200% High-DPI display scales.
- **NFR-04.3 (Unprivileged Installation):** The installer must support `PrivilegesRequired=lowest`, installing safely into user-space `AppData` without requiring Administrator privileges.

---

## 7. Requirements Traceability Matrix (RTM)

| Requirement | Module | Component Implementation | Verification Test Case |
| :--- | :--- | :--- | :--- |
| **FR-01** | Merge | `ui.panels.merge_panel.MergePanel` + `core.merger` | `test_merge_preserves_bookmarks` |
| **FR-02** | Split | `ui.panels.split_panel.SplitPanel` + `core.splitter` | `test_split_page_intervals` |
| **FR-03** | Compress | `ui.panels.compress_panel.CompressPanel` + `core.compressor` | `test_compression_profiles` |
| **FR-04** | Security | `ui.panels.security_panel.SecurityPanel` + `core.security` | `test_aes256_encryption` |
| **FR-05** | Security | `ui.panels.security_panel.SecurityPanel` + `core.security` | `test_document_decryption` |
| **FR-08** | Ingestion | `ui.panels.convert_panel.ConvertPanel` + `core.converter` | `test_images_to_pdf_conversion` |
| **FR-09** | Conversion | `ui.panels.convert_panel.ConvertPanel` + `core.converter` | `test_office_to_pdf_conversion` |
| **FR-15** | Editor | `ui.panels.editor_panel.EditorPanel` + `core.editor` | `test_destructive_redaction` |
| **FR-17** | NLU | `core.nlu_agent.NLUAgent` + `core.nlu_engine` | `test_nlu_latency_benchmark` |
| **FR-22** | History | `core.history_repository.HistoryRepository` | `test_sqlite_wal_persistence` |
| **FR-23** | Home | `ui.panels.home_panel.HomePanel` | `test_home_greeting_and_splash` |
| **FR-24** | i18n | `core.i18n.I18nManager` | `test_multilang_switch_runtime` |
| **FR-25** | Shell | `core.jumplist.init_jumplist` | `test_win32_jumplist_registry` |
