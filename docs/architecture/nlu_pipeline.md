# Offline NLU Engine & Pipeline Specification
## SupraPDF Studio — Local Natural Language Processing & Orchestration

**Document Version:** 1.0.0  
**Target Release:** v1.0.0 "Verdant"  
**Author / Chief Architect:** Juan Cortés  
**Status:** Architecture Specification  

---

### 1. Architectural Philosophy: The Zero-Exfiltration NLU
Traditional AI assistants and natural language frontends rely on remote Large Language Model APIs (e.g., OpenAI ChatGPT, Anthropic Claude, Google Gemini). For enterprise legal, financial, and confidential document workflows, transmitting prompt contents, file names, or extracted text across public cloud endpoints introduces severe compliance, GDPR, and data confidentiality risks.

**SupraPDF Studio solves this by implementing a 100% offline, deterministic, multi-stage Natural Language Understanding (NLU) pipeline.** The engine operates with **zero network footprint**, running in under **10 milliseconds** on commodity CPU architectures without requiring GPU hardware or multi-gigabyte neural weight downloads.

---

### 2. Multi-Stage Pipeline Architecture

The NLU engine transforms raw, unstructured user input into typed, actionable commands through four decoupled stages:

```mermaid
flowchart TD
    InputRaw["Raw User Prompt / Universal Search Input\n(e.g., 'Resalta montos en verde y comprime el archivo')"]
    
    subgraph Stage1 ["Stage 1: Lexical Normalization & Tokenization"]
        LowerStripping["Case folding & Whitespace normalization"]
        AccentMapping["Diacritics & accent preservation / mapping"]
        TokenStream["Token Stream Generation\n['resalta', 'montos', 'en', 'verde', 'y', 'comprime', 'el', 'archivo']"]
    end

    subgraph Stage2 ["Stage 2: Intent Classification & Rule Matching"]
        PatternGrammar["Grammar & Phrase Pattern Lexicon"]
        MultiIntentScanner["Multi-Intent Scanner\n(Detects compound actions: HIGHLIGHT + COMPRESS)"]
        ScoredIntents["Scored Intent Candidates\n[INTENT: HIGHLIGHT (confidence: 0.95), INTENT: COMPRESS (confidence: 0.92)]"]
    end

    subgraph Stage3 ["Stage 3: Entity & Slot Extraction"]
        RegexExtractors["Regex & Lexical Entity Extractors"]
        SlotFilling["Slot Extraction:\n• Target Formats: [.docx, .pptx, .xlsx, .png]\n• Color Entities: [verde -> #10B981, azul -> #0EA5E9]\n• Page Ranges: [1-5, pares, impares]\n• Compression Level: [extrema, recomendada, ligera]"]
    end

    subgraph Stage4 ["Stage 4: Command Dispatcher & Tool Orchestration"]
        ActionPlan["Execution Action Plan"]
        TargetPanel["Route to Target Panel / Tool Tab\n(Panel 6: Editor / Panel 2: Compress)"]
        ParamInjection["Pre-populate Parameters & Configure UI State"]
        TriggerExec["Emit Progress Notification or Interactive Confirmation"]
    end

    InputRaw --> LowerStripping --> AccentMapping --> TokenStream
    TokenStream --> PatternGrammar --> MultiIntentScanner --> ScoredIntents
    ScoredIntents --> RegexExtractors --> SlotFilling
    SlotFilling --> ActionPlan --> TargetPanel --> ParamInjection --> TriggerExec
```

---

### 3. End-to-End Sequence Diagram

The following Mermaid sequence diagram outlines the entire lifecycle: from the moment a user submits a prompt in either the **Universal Search Bar** (`Ctrl+K`) or the **AI Chat Panel**, through parsing, parameter resolution, worker thread delegation, and UI notification.

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 User / Analyst
    participant SearchBar as 🔍 SearchBar / AIChatInput
    participant NLUParser as 🧠 NLU Engine (Local)
    participant MainWindow as 🪟 MainWindow Coordinator
    participant TargetPanel as 📑 Target Tool Panel (e.g. ConvertPanel)
    participant WorkerThread as ⚙️ QThread Processing Worker
    participant Notifier as 💬 AIChatBubble / Status Notifier

    User->>SearchBar: Types: "exportar este archivo a powerpoint"
    SearchBar->>NLUParser: parse_query("exportar este archivo a powerpoint")
    
    activate NLUParser
    Note over NLUParser: 1. Tokenize & Normalize<br/>2. Match Intent: CONVERT_FROM_PDF<br/>3. Extract Slot: format="pptx"
    NLUParser-->>MainWindow: Return Action(Tool="convert", Flow=1, Format="pptx")
    deactivate NLUParser

    MainWindow->>MainWindow: navigate_to_tool(5) [ConvertPanel]
    MainWindow->>TargetPanel: configure_flow(flow=1, target="pptx")
    TargetPanel->>TargetPanel: Highlight PPTX Card & update UI state
    
    alt Auto-Execute with Active File
        TargetPanel->>WorkerThread: start_conversion(file_path, "pptx")
        activate WorkerThread
        WorkerThread-->>TargetPanel: progress_updated(percent=45)
        TargetPanel-->>Notifier: show_progress("Convirtiendo diapositivas...")
        WorkerThread-->>TargetPanel: conversion_finished(output_path)
        deactivate WorkerThread
        TargetPanel->>Notifier: display_completion_card(output_path, actions=["Abrir", "En Explorador", "Continuar en..."])
    else No File Loaded
        TargetPanel-->>Notifier: prompt_file_drop("Por favor selecciona o arrastra el PDF a convertir.")
    end
```

---

### 4. Supported Intent Vocabulary & Slot Mapping

| User Intent | Trigger Keywords / Patterns | Extracted Slots | Target Tool |
| :--- | :--- | :--- | :--- |
| **MERGE** | `unir`, `combinar`, `merge`, `consolidar`, `juntar` | Files in queue | Panel 0 (Merge) |
| **SPLIT** | `dividir`, `separar`, `extraer`, `split`, `páginas` | Page ranges (`1-4`, `pares`, `impares`) | Panel 1 (Split) |
| **COMPRESS** | `comprimir`, `reducir peso`, `optimizar`, `achicar` | Profile (`extrema`, `recomendada`, `ligera`) | Panel 2 (Compress) |
| **SECURITY** | `proteger`, `cifrar`, `desbloquear`, `contraseña`, `quitar clave` | Passwords, permissions | Panel 3 (Security) |
| **ORGANIZE** | `rotar`, `girar`, `eliminar páginas`, `reordenar` | Angle (`90`, `180`, `270`), page numbers | Panel 4 (Organize) |
| **CONVERT_TO** | `a pdf`, `convertir a pdf`, `word a pdf`, `excel a pdf` | Source format detection | Panel 5 (Convert Flow 0) |
| **CONVERT_FROM** | `a word`, `a powerpoint`, `a excel`, `a imágenes`, `docx`, `pptx`, `xlsx` | Target format (`docx`, `pptx`, `xlsx`, `png`, `jpg`) | Panel 5 (Convert Flow 1) |
| **EDITOR** | `resaltar`, `anotar`, `firmar`, `dibujar`, `tachar`, `recuadro` | Color, target terms, tool mode | Panel 6 (Editor) |
| **AUDIT** | `auditar`, `analizar copy paste`, `integridad`, `metadatos`, `fuentes` | Document analysis scope | Panel 8 (AI Chat Audit) |
| **SETTINGS** | `configurar`, `preferencias`, `cambiar carpeta`, `descargas`, `nombramiento` | Output directory, template tags | Panel 9 (Settings) |
