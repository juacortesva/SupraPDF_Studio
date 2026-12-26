# Catálogo de Decisiones Atómicas de Arquitectura — SupraPDF Studio 1.1.0
**Documento:** Entregable 3 — Registro Maestro de Decisiones de Ingeniería  
**Versión de Destino:** 1.1.0  
**Estado General de Decisiones:** `Propuesto` (Pendiente de elección por el usuario)  
**Línea Base Técnica:** v1.0.3 Verdant Mainline  
**Principio Fundamental:** Atomicidad e Independencia (Permite elegir cada alternativa técnica sin forzar paquetes mezclados)  

---

## 1. Estructura y Reglas del Catálogo

Cada decisión atómica (`DEC-XXX`) representa un dilema de diseño arquitectónico, de dependencias o de interfaz que admite múltiples caminos técnicos viables. Cada decisión se formula de manera desacoplada para que el usuario pueda evaluarla y seleccionarla de forma independiente.

Todas las decisiones que involucran trade-offs de rendimiento, empaquetado, dependencias o experiencia de usuario cuentan con su correspondiente **Architecture Decision Record (ADR)** formalizado en `docs/adr/ADR-008-*.md` a `ADR-022-*.md`, todos en estado **`Propuesto`**.

---

## 2. Matriz de Decisiones Atómicas

| Código DEC | Título de la Decisión Atómica | ADR Asociado | Requisitos Impactados | Dependencias Cruzadas | Estado de Bloqueo |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **DEC-001** | Selección del Motor de OCR 100% Offline | [ADR-008](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-008-motor-ocr-offline.md) | `F08`, `F17`, `F20`, `TEC02`, `REL01` | Ninguna | **Bloqueante Fase 4** |
| **DEC-002** | Motor de Análisis Morfosintáctico (POS) en 6 Idiomas | [ADR-009](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-009-motor-analisis-linguistico-6-idiomas.md) | `F01`, `F10`, `UX04`, `TEC02`, `CAL03` | Ninguna | **Bloqueante Fase 5** |
| **DEC-003** | Motor de Traducción Documental 100% Offline | [ADR-010](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-010-motor-traduccion-offline.md) | `F07`, `F19`, `UX04`, `TEC02`, `CAL03` | Ninguna | **Bloqueante Fase 5** |
| **DEC-004** | Arquitectura del Visor PDF Nativo Integrado | [ADR-011](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-011-arquitectura-visor-pdf-nativo.md) | `F21`, `UX01`, `TEC04`, `REL01` | Ninguna | **Bloqueante Fase 9** |
| **DEC-005** | Motor de Comparación Visual y Textual de PDFs | [ADR-012](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-012-motor-comparacion-pdf.md) | `F17`, `TEC01`, `CAL02` | `DEC-001` (para escaneados) | No bloqueante |
| **DEC-006** | Arquitectura RAG Local y QA Documental con Citas | [ADR-013](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-013-asistente-rag-qa-local-citas.md) | `F20`, `F11`, `TEC02`, `TEC04` | `DEC-008` (memoria chat) | **Bloqueante Fase 10** |
| **DEC-007** | Arquitectura del Catálogo Unificado y Orquestador | [ADR-014](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-014-catalogo-herramientas-orquestador.md) | `F09`, `F12`, `F13`, `F19`, `TEC01` | Ninguna | **Bloqueante Fase 3** |
| **DEC-008** | Persistencia y Aislamiento de Memoria de Chat | [ADR-015](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-015-persistencia-memoria-conversacional.md) | `F11`, `F20`, `TEC07` | Ninguna | **Bloqueante Fase 7** |
| **DEC-009** | Manipulación y Operaciones sobre Contenido PDF | [ADR-016](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-016-manipulacion-contenido-pdf.md) | `F10`, `TEC01`, `CAL02` | Ninguna | **Bloqueante Fase 6** |
| **DEC-010** | Ampliación del Editor Visual, Firmas y Formas | [ADR-017](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-017-ampliacion-editor-visual-firmas.md) | `F04`, `F05`, `F06`, `F09`, `UX01` | Ninguna | **Bloqueante Fase 8** |
| **DEC-011** | Arquitectura de la Pestaña de Metadatos PDF | [ADR-018](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-018-arquitectura-pestana-metadatos.md) | `F18`, `TEC01`, `REL03` | Ninguna | **Bloqueante Fase 9** |
| **DEC-012** | Conversor Imágenes-PDF y Geometría Transversal | [ADR-019](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-019-conversion-imagenes-geometria-pagina.md) | `F02`, `F03`, `TEC03` | Ninguna | **Bloqueante Fase 4** |
| **DEC-013** | Optimización de Arranque y Lazy Loading | [ADR-020](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-020-optimizacion-arranque-lazy-loading.md) | `F14`, `TEC04`, `CAL04` | Ninguna | **Bloqueante Fase 12** |
| **DEC-014** | Selección de Tema en Instalador y Primer Inicio | [ADR-021](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-021-seleccion-tema-instalador.md) | `F15`, `UX03`, `REL02` | Ninguna | **Bloqueante Fase 11** |
| **DEC-015** | Gestión Estratégica del Alcance e Integración v1.1.0 | [ADR-022](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-022-estrategia-alcance-integracion-v110.md) | `REL04`, `CAL01`, `DOC04` | Todas las decisiones | **Bloqueante Global** |

---

## 3. Resumen Ejecutivo de Opciones por Decisión

### DEC-001: Motor de OCR Offline (ADR-008)
- **Alternativa A:** Tesseract OCR C++ Embebido (Tessdata Fast multilingüe vía `pytesseract` o binario Win32 nativo).
- **Alternativa B:** PaddleOCR Local (Arquitectura basada en ONNX Runtime multilingüe).
- **Alternativa C:** PyMuPDF-OCR Integrado (Módulo nativo `fitz.Page.get_textpage_ocr()` con soporte Tesseract enlazado en la DLL de PyMuPDF).

### DEC-002: Motor de Análisis Morfosintáctico (POS) en 6 Idiomas (ADR-009)
- **Alternativa A:** Modelos spaCy Ligeros (`floret` / `sm` en ONNX o subconjuntos empaquetados para los 6 idiomas).
- **Alternativa B:** Pipeline Lingüístico con NLTK + Diccionarios Morfológicos Léxicos Estructurados 100% en CPU.
- **Alternativa C:** Motor Heurístico Híbrido Basado en Reglas Flexivas, Tablas de Desinencias y Diccionarios de Lemas Precompilados.

### DEC-003: Motor de Traducción Documental 100% Offline (ADR-010)
- **Alternativa A:** Argos Translate Empaquetado en la Distribución (Modelos OPUS-MT empaquetados en `assets/models/`).
- **Alternativa B:** CTranslate2 Nativo con Modelos Cuantizados INT8 de MarianMT (Inferencia ultra-rápida en CPU).
- **Alternativa C:** Motor Híbrido: CTranslate2 para oraciones complejas con fallback a Diccionario de Dominio Técnico Extendido.

### DEC-004: Arquitectura del Visor PDF Nativo Integrado (ADR-011)
- **Alternativa A:** `PySide6.QtPdf` / `QPdfView` nativo de Qt6 (Componente C++ oficial de PySide6).
- **Alternativa B:** Viewport Virtualizado con `PyMuPDF` + `QGraphicsView` / `QScrollArea` con renderizado asíncrono en mosaico (*tiling*).
- **Alternativa C:** Visor Embebido con `PySide6.QtWebEngine` + PDF.js de Mozilla.

### DEC-005: Motor de Comparación de Documentos PDF (ADR-012)
- **Alternativa A:** Comparador Híbrido: `difflib` para texto estructurado + OpenCV Headless para mapas de bits y diferencias visuales de píxeles.
- **Alternativa B:** Comparador Nativo PyMuPDF Puro (Extracción de bloques con `get_text("blocks")` y diff vectorial en `fitz.Pixmap`).
- **Alternativa C:** Comparador Semántico por Párrafos + Informe Gráfico generado con `ReportLab`.

### DEC-006: Asistente RAG Local y QA Documental con Citas (ADR-013)
- **Alternativa A:** Pipeline RAG con Embeddings Ligeros ONNX (`all-MiniLM-L6-v2` / `BGE-micro`) + Búsqueda Vectorial SQLite / Cosine Sim en NumPy.
- **Alternativa B:** Motor de Búsqueda Léxica y Re-ranking BM25 + Extractor Sintáctico de Oraciones con Cita de Página (Cero modelos pesados).
- **Alternativa C:** SLM Local Cuantizado (Small Language Model 1B-1.5B en formato GGUF con `llama-cpp-python` en CPU).

### DEC-007: Catálogo Unificado y Orquestador Multitarea (ADR-014)
- **Alternativa A:** `ToolRegistry` Centralizado con Decorador `@register_tool` + Orquestador de Grafo Acíclico (`ExecutionPlan` DAG).
- **Alternativa B:** Extensión de `PipelineManager` con Cola de Tareas Lineales y Serialización JSON.
- **Alternativa C:** Patrón Command de Gang of Four con Señales y Slots Qt (`QActionCommand`).

### DEC-008: Persistencia y Aislamiento de Memoria Conversacional (ADR-015)
- **Alternativa A:** Base de Datos Relacional Dedicada `chat_history.db` (SQLite con FTS5 para búsqueda rápida de mensajes).
- **Alternativa B:** Almacenamiento Transaccional en Archivos JSON por Hilo (`data/chats/{uuid}.json`).
- **Alternativa C:** Esquema Unificado en `history.db` existente (Añadiendo tablas `chat_threads` y `chat_messages`).

### DEC-009: Manipulación y Operaciones sobre Contenido PDF (ADR-016)
- **Alternativa A:** Enfoque Basado en Anotaciones Oficiales PDF (ISO 32000-1) y Redacciones Seguras con `doc.apply_redactions()`.
- **Alternativa B:** Manipulación de Bajo Nivel de Flujos de Contenido (*Content Streams*) con `pikepdf` y reescritura de operadores de texto.
- **Alternativa C:** Enfoque Híbrido: Capa de Anotación para Resaltado/Subrayado y Redacción Criptográfica Permanente para Eliminación.

### DEC-010: Ampliación del Editor Visual, Firmas y Formas (ADR-017)
- **Alternativa A:** Ampliación Vectorial de `PDFGraphicsScene` con clases derivadas de `QGraphicsItem` y `SignaturePadWidget` nativo de Qt.
- **Alternativa B:** Desacople Completo del Canvas en Componentes Independientes con Capa Flotante de Controles Modernos.
- **Alternativa C:** Motor Híbrido: Lienzo Interactivo en Qt con Exportación Directa a Comandos Vectoriales PyMuPDF sin Aplanamiento Raster.

### DEC-011: Arquitectura de la Pestaña de Metadatos PDF (ADR-018)
- **Alternativa A:** Parser Nativo con `pikepdf` (Acceso completo a Diccionario `/Info` y flujos XMP) + `QTableView` con modelo `QAbstractTableModel`.
- **Alternativa B:** Editor de Metadatos Basado en `PyMuPDF` (`doc.metadata`) con formulario de campos predefinidos.
- **Alternativa C:** Enfoque Híbrido: `PyMuPDF` para lectura rápida y vista previa + `pikepdf` para edición profunda y sanitización forense.

### DEC-012: Conversor Imágenes-PDF y Geometría Transversal (ADR-019)
- **Alternativa A:** Servicio Transversal Unificado combinando `img2pdf` (para JPG/PNG sin pérdidas) + `Pillow` (para WEBP/TIFF/BMP) + `PyMuPDF`.
- **Alternativa B:** Pipeline Exclusivo con `PyMuPDF` (`doc.new_page()`, `page.insert_image()`) controlando escala y DPI nativamente.
- **Alternativa C:** Motor Basado en `ReportLab` Canvas para Composición de Páginas Complejas.

### DEC-013: Optimización de Arranque y Lazy Loading (ADR-020)
- **Alternativa A:** Factoría Perezosa de Paneles (`LazyPanelFactory`): Creación exclusiva del panel solicitado en el primer evento de navegación.
- **Alternativa B:** Precarga en Hilos Secundarios en Segundo Plano (`QThreadPool`) mientras el usuario interactúa con `HomePanel`.
- **Alternativa C:** Inicialización con Widgets Proxy Ligeros que se sustituyen dinámicamente al recibir foco.

### DEC-014: Selección de Tema en Instalador y Primer Inicio (ADR-021)
- **Alternativa A:** Tareas Personalizadas en Inno Setup (`[Tasks]`) que escriben la preferencia en Registro Windows `HKCU` + Sincronización en `SettingsManager`.
- **Alternativa B:** Asistente Gráfico de Primer Inicio (*First-Run Setup Wizard*) en PySide6 que se abre únicamente la primera vez que se ejecuta la app.
- **Alternativa C:** Inno Setup escribe directamente el archivo `%APPDATA%/SupraPDF_Studio/config/user_settings.json` inicial.

### DEC-015: Gestión Estratégica del Alcance e Integración de la Versión 1.1.0 (ADR-022)
- **Alternativa A:** Publicación Integral Única mediante Integración por Fases en Ramas Temáticas con Pasarelas de Calidad (Gateways QA) hacia `v1.1.0`.
- **Alternativa B:** Desarrollo Directo sobre Rama Única `plan/v1.1.0-architecture` hasta la congelación final y pruebas globales.
- **Alternativa C:** Estrategia Core-First: Implementación y certificación de la capa de dominio/servicios en Fase I, seguida de la integración de interfaz en Fase II.

---
*Este catálogo vincula cada dilema técnico con su ADR correspondiente, asegurando que las decisiones sean atómicas, transparentes y directamente seleccionables por el usuario.*
