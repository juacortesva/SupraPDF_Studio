# Offline NLU, RAG & Tool Orchestration Pipeline Specification
## SupraPDF Studio — Deterministic Local Assistant Architecture

**Document Identifier:** `ARCH-NLU-1.1.2`  
**Version:** `v1.1.2 "Onyx"`  
**Publication Date:** December 26, 2026  
**Author / Chief Architect:** Juan David Cortés Vaca (`juacortesva`)  
**Related ADRs:** [`ADR-002`](../adr/ADR-002-offline-local-nlu.md), [`ADR-013`](../adr/ADR-013-asistente-rag-qa-local-citas.md), [`ADR-014`](../adr/ADR-014-catalogo-herramientas-orquestador.md), [`ADR-015`](../adr/ADR-015-persistencia-memoria-conversacional.md), [`ADR-016`](../adr/ADR-016-manipulacion-contenido-pdf.md), [`ADR-020`](../adr/ADR-020-optimizacion-arranque-lazy-loading.md), [`ADR-026`](../adr/ADR-026-deterministic-nlu-orchestrator.md)  
**Status:** Living Architecture Baseline  

---

## 1. Architectural Philosophy

SupraPDF Studio's conversational assistant (`AIChatPanel`) and global search (`Ctrl+K`) execute **100% locally on CPU** with zero cloud LLM calls, zero API keys, and zero document exfiltration. In `v1.1.2 Onyx`, the pipeline integrates five specialized local subsystems:

1. **Deterministic NLU (`core/nlu_engine.py`, `core/nlu_agent.py`):** Multilingual normalization, rule/regex intent matching, fuzzy tolerance, and interactive slot clarification across 6 languages (`es`, `en`, `fr`, `pt`, `ru`, `zh`).
2. **Unified Tool Registry (`core/tools/registry.py` — `ADR-014`):** Declarative execution layer dispatching `document_tools`, `analysis_tools`, `pdf_image_tools`, and `rag_tools`.
3. **Local Cited RAG (`core/rag/rag_engine.py` — `ADR-013`):** Chunked lexical/semantic scoring over attached PDFs producing answers with explicit page citations.
4. **Multilingual POS Tagger & Content Manipulator (`core/nlp/pos_tagger.py`, `core/pdf/content_manipulator.py` — `ADR-009`, `ADR-016`):** Grammatical analysis and physical PDF highlighting/redaction guided by parts of speech or patterns.
5. **Persistent Isolated Thread Memory (`core/history/chat_repository.py` — `ADR-015`):** Multi-thread conversation persistence and FTS5 search stored in `%APPDATA%\SupraPDF_Studio\history.db`, rendered in the collapsible left Chats sidebar of `AIChatPanel`.

---

## 2. Multi-Stage Local Pipeline Architecture

```mermaid
flowchart TD
    InputRaw["User Prompt & Cumulative Attachments\n(AIChatPanel with Gmail-style chips / Ctrl+K SearchBar)"]

    subgraph Stage1 ["Stage 1: Lexical Normalization & Context Hydration"]
        Normalize["Case Folding, Accent Handling & Fuzzy Tolerance\n(core/nlu_engine.py)"]
        ThreadCtx["Active Thread Context & Attached PDFs\n(ChatRepository in history.db + AttachmentDockWidget)"]
    end

    subgraph Stage2 ["Stage 2: Intent Classification & Slot Extraction"]
        IntentMatch["Intent Classifier & Multi-Action Parser\n(core/nlu_agent.py / core/nlu_engine.py)"]
        SlotExtract["Typed Slot Extraction\n(page ranges, colors, formats, compression, watermark, POS tags)"]
        Clarify["Interactive Clarification Check\n(prompts user if required slots are missing)"]
    end

    subgraph Stage3 ["Stage 3: Local Execution Engines"]
        ToolRegistry["ToolRegistry (core/tools/registry.py)\ndocument_tools | analysis_tools | pdf_image_tools | rag_tools"]
        RAGEngine["RAGEngine (core/rag/rag_engine.py)\nLocal Q&A with page citations"]
        POSManip["POSTagger + ContentManipulator\n(core/nlp/pos_tagger.py + core/pdf/content_manipulator.py)"]
        PanelNav["LazyPanelFactory Router (ui/lazy_panel_factory.py)\nNavigates to target tool panel 0..16 & pre-populates state"]
    end

    subgraph Stage4 ["Stage 4: Persistence & Response Rendering"]
        ChatPersist[("history.db (WAL + FTS5)\nchat_conversations / chat_messages / chat_messages_fts")]
        UICard["AIChatPanel Response Bubble + Action Card\n(Open File / Open Folder / Continue processing in...)"]
    end

    InputRaw --> Normalize & ThreadCtx
    Normalize & ThreadCtx --> IntentMatch --> SlotExtract --> Clarify
    Clarify -->|"Direct execution"| ToolRegistry
    Clarify -->|"Document Q&A"| RAGEngine
    Clarify -->|"Linguistic highlight/redact"| POSManip
    Clarify -->|"UI workflow handover"| PanelNav
    ToolRegistry & RAGEngine & POSManip & PanelNav --> ChatPersist & UICard
```

---

## 3. End-to-End Sequence Diagram (Prompt → Execution / Lazy Navigation)

```mermaid
sequenceDiagram
    autonumber
    actor User as Enterprise User
    participant ChatUI as AIChatPanel / Ctrl+K Search
    participant ChatRepo as ChatRepository (history.db FTS5)
    participant Agent as NLUAgent / NLUEngine
    participant Registry as ToolRegistry / RAGEngine / POSTagger
    participant MainWin as MainWindow + LazyPanelFactory
    participant Worker as PDFWorker (QThread)

    User->>ChatUI: Attaches PDF(s) & submits prompt
    ChatUI->>ChatRepo: save_message(conversation_id, role="user", content)
    ChatUI->>Agent: parse_and_plan(prompt, attached_files, active_context)

    activate Agent
    Agent->>Agent: Normalize, classify intent, extract slots & validate parameters
    Agent-->>ChatUI: ExecutionPlan / ToolCall or NavigationTarget
    deactivate Agent

    alt Direct Local Execution (ToolRegistry / RAG / ContentManipulator)
        ChatUI->>Worker: Run Registry/RAG task in background QThread
        activate Worker
        Worker->>Registry: execute_tool(name, params)
        Registry-->>Worker: Output artifact path or cited answer
        Worker-->>ChatUI: finished(success=True, result)
        deactivate Worker
        ChatUI->>ChatRepo: save_message(conversation_id, role="assistant", result)
        ChatUI-->>User: Render bubble / Action Card (Open, Folder, Continue in...)
    else Panel Navigation (Handover to Specialized Tool)
        ChatUI->>MainWin: navigate_to_tool(panel_id_or_index)
        activate MainWin
        MainWin->>MainWin: lazy_factory.get_or_create(panel_id) (ADR-020)
        MainWin->>MainWin: switch_panel(idx) & sync Sidebar active state
        deactivate MainWin
        MainWin-->>User: Display target panel pre-populated with active file
    end
```

---

## 4. Real Module & Stack Index Mapping (`ui/main_window.py`)

This table reflects the exact indices registered in [`MainWindow._register_lazy_panels()`](../../ui/main_window.py) (`v1.1.2 Onyx`):

| Stack Index | Canonical `panel_id` | Registered Aliases | Target Panel Class | Primary NLU / Search Intents |
| :---: | :--- | :--- | :--- | :--- |
| `0` | `home` | `inicio` | `HomePanel` | Dashboard, inicio, resumen |
| `1` | `ai_assistant` | `ai`, `chat` | `AIChatPanel` | Asistente IA, Q&A RAG, comandos complejos |
| `2` | `viewer` | `visor`, `reader` | `ViewerPanel` | Abrir, leer, visualizar, imprimir PDF |
| `3` | `merge` | — | `MergePanel` | Unir, combinar, fusionar PDFs |
| `4` | `split` | — | `SplitPanel` | Dividir, separar, extraer rangos/páginas |
| `5` | `compress` | — | `CompressPanel` | Comprimir, reducir peso, optimizar DPI |
| `6` | `security` | — | `SecurityPanel` | Cifrar AES-256, desbloquear, marca de agua |
| `7` | `repair` | `reparar`, `reparacion`, `reconstruir` | `RepairPanel` | Reparar XRef, rescatar PDF corrupto |
| `8` | `organize` | — | `OrganizePanel` | Rotar, reordenar, eliminar páginas, foliar |
| `9` | `convert` | — | `ConvertPanel` | PDF ↔ Word/Excel/PPTX/Imágenes/Markdown |
| `10` | `editor` | — | `EditorPanel` | Anotar, resaltar, redactar, firmar, sellar |
| `11` | `image_extractor` | `extraer_imagenes`, `extractor` | `ImageExtractorPanel` | Extraer imágenes lossless / ZIP |
| `12` | `history` | — | `HistoryPanel` | Historial de operaciones, auditoría local |
| `13` | `metadata` | `metadatos` | `MetadataPanel` | Inspeccionar y purgar metadatos `/Info` y XMP |
| `14` | `compare` | `comparar`, `comparator` | `ComparePanel` | Comparar PDFs visual y textualmente |
| `15` | `ocr` | `reconocimiento_ocr` | `OCRPanel` `[BETA]` | Reconocimiento óptico (`Windows.Media.Ocr`) |
| `16` | `settings` | `config` | `SettingsPanel` | Idioma, tema Claro/Oscuro, rutas, flag Beta |

---

## 5. Local Performance Profile

| Pipeline Stage | Complexity | Typical Latency (CPU) | Network Calls |
| :--- | :---: | :---: | :---: |
| Lexical normalization & tokenization | $\mathcal{O}(n)$ | `< 1 ms` | `0` |
| Intent matching & slot extraction | $\mathcal{O}(m \cdot k)$ | `2–6 ms` | `0` |
| SQLite FTS5 thread lookup (`history.db`) | Indexed FTS5 | `< 5 ms` | `0` |
| Local RAG passage retrieval (in-memory) | $\mathcal{O}(p \cdot t)$ | `15–80 ms` | `0` |
| `LazyPanelFactory` cached panel switch | $\mathcal{O}(1)$ | `< 5 ms` | `0` |
