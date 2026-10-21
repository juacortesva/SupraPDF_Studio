# Offline NLU Engine & Pipeline Specification
## SupraPDF Studio — Local Natural Language Processing & Orchestration
### Deterministic Local Intent Classification, Slot Extraction & Sequence Architecture

**Document Identifier:** ARCH-NLU-1.0.0  
**Version:** 1.0.0 "Verdant"  
**Publication Date:** October 2026  
**Author / Chief Architect:** Juan Cortés  
**Status:** Architecture Baseline  

---

## 1. Architectural Philosophy: The Zero-Exfiltration NLU

Traditional AI assistants and conversational interfaces rely heavily on remote Large Language Model (LLM) APIs (e.g., OpenAI GPT-4, Anthropic Claude, Google Gemini). In corporate legal, healthcare, and enterprise financial contexts, transmitting document contents, filenames, or user instructions across public cloud endpoints introduces unacceptable exposure vectors:
1. **Breach of Confidentiality & Non-Disclosure Agreements:** Transmitting sensitive document names or excerpts violates NDA clauses, attorney-client privilege, and corporate intellectual property covenants.
2. **Regulatory Non-Compliance:** Uncontrolled cloud exfiltration conflicts directly with GDPR, HIPAA, and SOC 2 Type II strict air-gapped guidelines.
3. **Latency & External Dependency:** Public cloud APIs incur 500 ms to 3000 ms round-trip network latency and cease functioning during internet outages or within secure corporate firewalls.

**SupraPDF Studio eliminates this vector by employing a 100% offline, deterministic, multi-stage Natural Language Understanding (NLU) pipeline.** The engine requires no remote API keys, no network sockets, and no GPU accelerators. It runs in under **15 milliseconds** on standard corporate desktop CPUs while maintaining deterministic accuracy and zero data leakage.

---

## 2. Multi-Stage Pipeline Architecture

The local NLU engine transforms raw, unstructured user input into typed, actionable commands through four decoupled stages:

```mermaid
flowchart TD
    InputRaw["Raw User Input (Text / Speech-to-Text Transcription)\n(e.g., 'Resalta todos los montos en verde y comprime el archivo')"]
    
    subgraph Stage1 ["Stage 1: Lexical Normalization & Tokenization"]
        LowerStripping["Case folding & whitespace collapsing"]
        DiacriticMap["Diacritic & accent preservation / normalization"]
        TokenStream["Token Stream Extraction\n['resalta', 'todos', 'los', 'montos', 'en', 'verde', 'y', 'comprime', 'el', 'archivo']"]
    end

    subgraph Stage2 ["Stage 2: Intent Classification & Rule Matching"]
        PatternLexicon["Grammar Rules & Pre-compiled Regex Lexicon"]
        MultiIntentScanner["Multi-Intent Scanner\n(Detects compound actions: HIGHLIGHT + COMPRESS)"]
        ScoredIntents["Scored Intent Candidates\n[INTENT: HIGHLIGHT (conf: 0.96), INTENT: COMPRESS (conf: 0.94)]"]
    end

    subgraph Stage3 ["Stage 3: Entity & Slot Extraction"]
        RegexExtractors["Regex Pattern & Semantic Slot Extractors"]
        SlotFilling["Typed Slot Population:\n• Target Formats: [.docx, .pptx, .xlsx, .png]\n• Color Entities: ['verde' -> RGB(0.13, 0.77, 0.37) #22C55E]\n• Page Ranges: [1-5, 'pares', 'impares', 'todas']\n• Compression Profiles: ['extrema', 'equilibrada', 'lossless']"]
    end

    subgraph Stage4 ["Stage 4: Command Dispatcher & Tool Orchestration"]
        ActionPlan["Synthesized Action Plan (Chained Execution)"]
        TargetPanel["Target Tool Resolution\n(Panel 7: Editor / Panel 3: Compress)"]
        ParamInjection["Pre-populate Parameters & Configure UI State"]
        TriggerExec["Emit Progress Notification or Interactive Confirmation"]
    end

    InputRaw --> LowerStripping --> DiacriticMap --> TokenStream
    TokenStream --> PatternLexicon --> MultiIntentScanner --> ScoredIntents
    ScoredIntents --> RegexExtractors --> SlotFilling
    SlotFilling --> ActionPlan --> TargetPanel --> ParamInjection --> TriggerExec
```

---

## 3. End-to-End Sequence Diagram: Prompt to PDF Engine Execution

The sequence diagram below details the entire flow: from the user entering a text prompt or transcribed voice command in the **AI Chat Assistant** (`AIChatPanel`) or **Universal Search Bar** (`Ctrl+K`), through lexical parsing, intent classification, parameter extraction, worker delegation, and UI notification.

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 Enterprise User
    participant SearchChat as 💬 AIChatPanel / SearchBar (Ctrl+K)
    participant NLUAgent as 🧠 NLUAgent (core.nlu_agent)
    participant NLUEngine as ⚙️ NLUEngine (core.nlu_engine)
    participant MainWindow as 🪟 MainWindow Coordinator
    participant TargetTool as 📑 Target Panel (e.g. ConvertPanel / Editor)
    participant QWorker as ⚡ QThread Processing Worker
    participant Notifier as 🔔 Chat / Toast UI Notifier

    User->>SearchChat: Inputs command: "Exportar este archivo a PowerPoint (.pptx)"
    SearchChat->>NLUAgent: parse_query("Exportar este archivo a PowerPoint (.pptx)")
    
    activate NLUAgent
    NLUAgent->>NLUEngine: analyze_text(text)
    activate NLUEngine
    Note over NLUEngine: 1. Normalize case & accents<br/>2. Match Rule: CONVERT_FROM_PDF<br/>3. Extract Slot: format="pptx"
    NLUEngine-->>NLUAgent: IntentResult(intent=CONVERT_FROM, slots={"format": "pptx"})
    deactivate NLUEngine
    
    NLUAgent-->>SearchChat: NLUAction(tool="convert", flow=1, format="pptx", confidence=0.98)
    deactivate NLUAgent

    SearchChat->>MainWindow: navigate_to_tool(6) [ConvertPanel]
    activate MainWindow
    MainWindow->>MainWindow: switch_panel(6) & update_sidebar(6)
    MainWindow->>TargetTool: configure_action(flow=1, format="pptx")
    deactivate MainWindow

    activate TargetTool
    TargetTool->>TargetTool: Highlight PPTX card & prepare converter state
    
    alt Active Document Loaded
        TargetTool->>QWorker: start_task(file_path, target_format="pptx")
        activate QWorker
        QWorker-->>TargetTool: progress_changed(percent=35, message="Extrayendo diapositivas...")
        TargetTool-->>Notifier: update_progress_bubble("Procesando diapositivas... 35%")
        
        QWorker-->>TargetTool: task_finished(output_path="C:/.../Doc_Converted.pptx")
        deactivate QWorker
        
        TargetTool->>Notifier: display_action_card(output_path, actions=["Abrir Archivo", "Abrir Carpeta", "Continuar en..."])
        TargetTool->>MainWindow: pipeline_manager.set_active_file(output_path)
    else No Document Loaded
        TargetTool-->>Notifier: prompt_file_drop("Por favor selecciona o arrastra el PDF que deseas exportar.")
    end
    deactivate TargetTool
```

---

## 4. Supported Intent Vocabulary & Slot Mapping

The table below maps user natural language intents to corresponding trigger lexicons, extracted slots, and target tool panel indices:

| Intent Key | Lexical Trigger Synonyms (ES / EN) | Extracted Slots | Target Module / Stack Index |
| :--- | :--- | :--- | :--- |
| **HOME** | `inicio`, `home`, `dashboard`, `volver al inicio`, `pantalla principal` | N/A | **Panel 0: HomePanel** |
| **MERGE** | `unir`, `combinar`, `merge`, `consolidar`, `juntar`, `concatenar` | File queue order | **Panel 1: MergePanel** |
| **SPLIT** | `dividir`, `separar`, `extraer páginas`, `split`, `partir` | Page intervals (`1-5`, `pares`, `impares`) | **Panel 2: SplitPanel** |
| **COMPRESS** | `comprimir`, `reducir tamaño`, `optimizar peso`, `achicar`, `bajar mb` | Profile (`extrema`, `equilibrada`, `lossless`) | **Panel 3: CompressPanel** |
| **SECURITY** | `proteger`, `cifrar`, `encriptar`, `desbloquear`, `quitar clave`, `aes` | Passwords, permissions | **Panel 4: SecurityPanel** |
| **ORGANIZE** | `rotar`, `girar`, `eliminar páginas`, `reordenar`, `imposición`, `folleto` | Angles (`90°`, `180°`), page numbers | **Panel 5: OrganizePanel** |
| **CONVERT_TO** | `a pdf`, `convertir a pdf`, `word a pdf`, `excel a pdf`, `imagen a pdf` | Source format detection | **Panel 6: ConvertPanel (Flow 0)** |
| **CONVERT_FROM**| `a word`, `a powerpoint`, `a excel`, `a imágenes`, `docx`, `pptx`, `xlsx` | Target format (`docx`, `pptx`, `xlsx`, `png`) | **Panel 6: ConvertPanel (Flow 1)** |
| **EDITOR** | `resaltar`, `anotar`, `firmar`, `dibujar`, `tachar`, `recuadro`, `censurar` | Color hex, terms, annotation tool mode | **Panel 7: EditorPanel** |
| **AUDIT** | `auditar`, `analizar copy paste`, `integridad`, `metadatos`, `fuentes` | Document analysis scope | **Panel 8: HistoryPanel / AIChat** |
| **AI_ASSISTANT**| `asistente`, `ia`, `inteligencia`, `analizar`, `chat`, `nlu` | Conversational query text | **Panel 9: AIChatPanel** |
| **SETTINGS** | `configurar`, `preferencias`, `idioma`, `cambiar carpeta`, `descargas` | Output directory, language code | **Panel 10: SettingsPanel** |

---

## 5. Architectural Performance Benchmark

The NLU engine operates deterministically through compiled regular expressions (`re.compile`) and lexical dictionaries. Below is the empirical benchmark across execution stages:

| Pipeline Stage | Algorithmic Complexity | Execution Time (Average) | Memory Overhead |
| :--- | :---: | :---: | :---: |
| **1. Tokenization & Normalization** | $\mathcal{O}(n)$ | $0.85\text{ ms}$ | $< 50\text{ KB}$ |
| **2. Multi-Intent Scanning** | $\mathcal{O}(m \cdot k)$ | $2.10\text{ ms}$ | $< 120\text{ KB}$ |
| **3. Regex Slot Extraction** | $\mathcal{O}(s)$ | $3.40\text{ ms}$ | $< 200\text{ KB}$ |
| **4. Action Plan Construction** | $\mathcal{O}(1)$ | $0.20\text{ ms}$ | $< 20\text{ KB}$ |
| **Total End-to-End Pipeline** | **Linear** | **$< 7.0\text{ ms}$** | **$< 400\text{ KB}$** |

*Note: Benchmarked on Intel Core i5-1135G7 @ 2.40GHz running Windows 11 x64.*
