# Hoja Ejecutiva de Votación y Registro de Decisiones Pendientes — SupraPDF Studio 1.1.0
**Documento:** Entregable 10 — Índice Priorizado de Decisiones Atómicas de Arquitectura  
**Versión de Destino:** 1.1.0 (Lanzamiento Integral Unificado)  
**Estado General:** `Propuesto — Pendiente de Selección por el Usuario`  
**Instrucciones para el Usuario:** Cada decisión atómica es independiente. Para desbloquear la ejecución técnica de cada fase, responde indicando tu elección por código (por ejemplo: `DEC-001: C`, `DEC-002: A`, `DEC-003: B`, `DEC-004: A`, `DEC-005: A`, `DEC-006: A`, `DEC-007: A`, `DEC-008: A`, `DEC-009: A`, `DEC-010: A`, `DEC-011: A`, `DEC-012: A`, `DEC-013: A`, `DEC-014: A`, `DEC-015: A`).

---

## 1. Guía Rápida de Votación (Plantilla de Respuesta)

```yaml
# Copia y pega este bloque en tu respuesta con tus elecciones deseadas:
DEC-001: C   # Motor OCR (A: Tesseract C++, B: PaddleOCR, C: PyMuPDF-OCR Integrado [Recomendado])
DEC-002: A   # Análisis Lingüístico 6 Idiomas (A: spaCy Ligeros [Recomendado], B: NLTK Reglas, C: SQLite Léxico)
DEC-003: B   # Motor Traducción Offline (A: Argos Pivote, B: CTranslate2 Directo [Recomendado], C: Híbrido ES-EN)
DEC-004: A   # Arquitectura Visor PDF Nativo (A: PySide6.QtPdf C++ [Recomendado], B: Viewport PyMuPDF, C: WebEngine PDF.js)
DEC-005: A   # Motor Comparación PDF (A: Híbrido OpenCV + Difflib [Recomendado], B: PyMuPDF Puro, C: Solo Texto)
DEC-006: A   # Asistente RAG Local con Citas (A: ONNX MiniLM Embeddings [Recomendado], B: BM25 Léxico, C: SLM Generativo 1.5B)
DEC-007: A   # Catálogo y Orquestador Multitarea (A: ToolRegistry + DAG [Recomendado], B: PipelineManager extendido, C: Qt Command)
DEC-008: A   # Persistencia Memoria Chat (A: chat_history.db FTS5 [Recomendado], B: JSON por Hilo, C: history.db Unificado)
DEC-009: A   # Manipulación Contenido PDF (A: Anotaciones + Redacción PyMuPDF [Recomendado], B: QPDF Streams, C: DOCX Intermedio)
DEC-010: A   # Editor Visual y Firmas (A: QGraphicsScene Vectorial + Pad Splines [Recomendado], B: QWidget Paint, C: Web Fabric.js)
DEC-011: A   # Pestaña Metadatos PDF (A: pikepdf QPDF + XMP Nativo [Recomendado], B: PyMuPDF Básico, C: ExifTool Wrapper)
DEC-012: A   # Conversión Imágenes y Geometría (A: img2pdf + Pillow + PageGeometry [Recomendado], B: PyMuPDF Puro, C: ReportLab)
DEC-013: A   # Rendimiento y Lazy Loading (A: LazyPanelFactory Diferida [Recomendado], B: QThreadPool Hilos, C: Splash Screen)
DEC-014: A   # Selección Tema Instalador (A: Inno Setup Tasks + HKCU [Recomendado], B: Wizard Primer Inicio Qt, C: Pascal Script JSON)
DEC-015: A   # Gestión Alcance e Integración (A: Fases Temáticas + QA Gateways [Recomendado], B: Monolítico en Rama Única, C: Core-First)
```

---

## 2. Detalle Ejecutivo de las 15 Decisiones Atómicas

### [DEC-001] Selección del Motor de Reconocimiento Óptico de Caracteres (OCR) 100% Offline
- **ADR Vinculado:** [ADR-008](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-008-motor-ocr-offline.md) | **Requisitos:** `F08`, `F17`, `F20`, `TEC02`, `REL01`.
- **Fase del Roadmap:** Fase 4 (Procesamiento y OCR). **Estado:** `Bloqueante para Fase 4`.
- **Alternativa A:** Tesseract OCR 5.x C++ embebido vía `pytesseract` con modelos `tessdata_fast` (+18 MiB comprimidos).
- **Alternativa B:** PaddleOCR local ejecutado mediante ONNX Runtime en CPU (+60 MiB comprimidos, consumo alto de RAM).
- **Alternativa C:** PyMuPDF-OCR Integrado utilizando la API C nativa de MuPDF `page.get_textpage_ocr()` (+12 MiB en tessdata, máxima velocidad en memoria sin archivos temporales).
- **Recomendación Técnica:** **Alternativa C** (como primaria de máxima ligereza) con fallback a **Alternativa A**.

---

### [DEC-002] Motor de Análisis Morfosintáctico y Clasificación Gramatical en 6 Idiomas
- **ADR Vinculado:** [ADR-009](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-009-motor-analisis-linguistico-6-idiomas.md) | **Requisitos:** `F01`, `F10`, `UX04`, `TEC02`, `CAL03`.
- **Fase del Roadmap:** Fase 5 (NLP y Traducción). **Estado:** `Bloqueante para Fase 5`.
- **Alternativa A:** Modelos spaCy Ligeros (`sm`/`floret` en CPU) preentrenados para ES, EN, FR, PT, RU, ZH (+45 MiB comprimidos, F1-Score > 94%, desambiguación contextual real).
- **Alternativa B:** Pipeline NLTK + Diccionarios flexivos y reglas morfológicas (+8 MiB comprimidos, F1-Score ~84%, reglas rígidas).
- **Alternativa C:** Base de datos léxica SQLite compacta (`pos_lexicon.db`) con Trigram Tagger de secuencias universales (+10 MiB, F1-Score ~89%, Python puro).
- **Recomendación Técnica:** **Alternativa A** para máxima precisión profesional, o **Alternativa C** para instalador ultra-ligero.

---

### [DEC-003] Motor de Traducción Documental 100% Offline y Segmentación Inteligente
- **ADR Vinculado:** [ADR-010](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-010-motor-traduccion-offline.md) | **Requisitos:** `F07`, `F19`, `UX04`, `TEC02`, `CAL03`.
- **Fase del Roadmap:** Fase 5 (NLP y Traducción). **Estado:** `Bloqueante para Fase 5`.
- **Alternativa A:** Argos Translate empaquetado con pivote central en Inglés para 10 combinaciones de idiomas (+160 MiB comprimidos).
- **Alternativa B:** Inferencia directa con `ctranslate2` nativo en C++ y modelos INT8 de MarianMT con segmentador de oraciones (+130 MiB comprimidos, 40% más rápido que Argos).
- **Alternativa C:** Motor Híbrido: CTranslate2 de alta fidelidad exclusivo para Español <-> Inglés + Diccionario estructurado SQLite de 25.000 términos con reporte visual de palabras omitidas para los otros idiomas (+40 MiB comprimidos).
- **Recomendación Técnica:** **Alternativa B** si se aprueba un instalador de ~200-240 MiB; o **Alternativa C** para mantener el instalador en ~150 MiB.

---

### [DEC-004] Arquitectura del Visor PDF Nativo Integrado
- **ADR Vinculado:** [ADR-011](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-011-arquitectura-visor-pdf-nativo.md) | **Requisitos:** `F21`, `UX01`, `TEC04`, `REL01`.
- **Fase del Roadmap:** Fase 9 (Visor y Metadatos). **Estado:** `Bloqueante para Fase 9`.
- **Alternativa A:** `PySide6.QtPdf` / `QPdfView` nativo de Qt6 C++ (Aceleración hardware, 60 FPS, selección nativa de texto, bookmarks automáticos, 0 MiB adicionales ya presente en el venv).
- **Alternativa B:** Viewport Virtualizado con `PyMuPDF` + `QGraphicsView` / `QScrollArea` con renderizado en mosaico (Desarrollo complejo desde cero, riesgo de stuttering).
- **Alternativa C:** Visor Embebido con `PySide6.QtWebEngine` + PDF.js de Mozilla (+90 MiB de Chromium, +1.5 s en arranque, +250 MiB de RAM).
- **Recomendación Técnica:** **Alternativa A (`PySide6.QtPdf`) de forma unánime**.

---

### [DEC-005] Motor de Comparación de Documentos PDF (Visual, Textual y Estructural)
- **ADR Vinculado:** [ADR-012](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-012-motor-comparacion-pdf.md) | **Requisitos:** `F17`, `TEC01`, `CAL02`.
- **Fase del Roadmap:** Fase 10 (Comparador y RAG). **Estado:** `No bloqueante hasta Fase 10`.
- **Alternativa A:** Comparador Híbrido Multicapa: `difflib` para bloques de texto + `opencv-python-headless` para diff visual de píxeles con máscara morfológica (0 MiB nuevos, ya en el venv).
- **Alternativa B:** Comparador Nativo Exclusivo PyMuPDF + NumPy (Sin OpenCV, propenso a falsos positivos por anti-aliasing de fuentes).
- **Alternativa C:** Comparador Puramente Textual y Estructural (Sin visión por computador, incapaz de detectar firmas o imágenes cambiadas).
- **Recomendación Técnica:** **Alternativa A (Híbrido OpenCV + Difflib)**.

---

### [DEC-006] Arquitectura RAG Local y Asistente Documental con Citas de Página
- **ADR Vinculado:** [ADR-013](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-013-asistente-rag-qa-local-citas.md) | **Requisitos:** `F20`, `F11`, `TEC02`, `TEC04`.
- **Fase del Roadmap:** Fase 10 (Comparador y RAG). **Estado:** `Bloqueante para Fase 10`.
- **Alternativa A:** Pipeline RAG con Embeddings Ligeros ONNX (`all-MiniLM-L6-v2`) + Similitud Coseno en NumPy + Citas de Página Estrictas (+30 MiB comprimidos, respuestas en < 300 ms).
- **Alternativa B:** Motor de Búsqueda Léxica BM25 + Resumen Extractivo TextRank con Citas (0 MiB adicionales, 0 modelos neuronales, fragmentos literales sin paráfrasis).
- **Alternativa C:** Small Language Model (SLM) Generativo Local (GGUF 1.5B con `llama-cpp-python` en CPU: +600 MiB a +1 GiB, 15 s por respuesta, alto consumo RAM).
- **Recomendación Técnica:** **Alternativa A (Embeddings ONNX)**; o **Alternativa B (BM25)** si se exige cero peso adicional.

---

### [DEC-007] Arquitectura del Catálogo Unificado (`ToolRegistry`) y Orquestador Multitarea (`ExecutionPlan`)
- **ADR Vinculado:** [ADR-014](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-014-catalogo-herramientas-orquestador.md) | **Requisitos:** `F09`, `F12`, `F13`, `F19`, `TEC01`.
- **Fase del Roadmap:** Fase 3 (Infraestructura). **Estado:** `Bloqueante Crítico para Fase 3`.
- **Alternativa A:** `ToolRegistry` Tipado con Decorador `@register_tool` + Orquestador de Grafo Acíclico (`ExecutionPlan` DAG con rollback y validación estricta de schemas).
- **Alternativa B:** Extensión Lineal del `PipelineManager` existente con cola simple FIFO (Sin DAG ni validación de esquemas).
- **Alternativa C:** Patrón Command con Integración Profunda de Señales y Slots Qt (Acopla la lógica de negocio a la GUI).
- **Recomendación Técnica:** **Alternativa A (`ToolRegistry` Tipado + DAG)**.

---

### [DEC-008] Persistencia y Aislamiento de Memoria Conversacional del Asistente
- **ADR Vinculado:** [ADR-015](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-015-persistencia-memoria-conversacional.md) | **Requisitos:** `F11`, `F20`, `TEC07`.
- **Fase del Roadmap:** Fase 7 (Memoria y Chat). **Estado:** `Bloqueante para Fase 7`.
- **Alternativa A:** Base de Datos Relacional Dedicada `chat_history.db` en SQLite con FTS5 para búsqueda instantánea y aislamiento total frente a purgas de auditoría.
- **Alternativa B:** Archivos JSON individuales por hilo en `%APPDATA%/chats/{uuid}.json` (Riesgo de corrupción y búsqueda lenta).
- **Alternativa C:** Esquema unificado en la base de datos existente `history.db` (Riesgo de borrar chats si el usuario purga el historial de archivos).
- **Recomendación Técnica:** **Alternativa A (`chat_history.db` Dedicada)**.

---

### [DEC-009] Manipulación, Redacción y Operaciones Nativas sobre Contenido PDF
- **ADR Vinculado:** [ADR-016](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-016-manipulacion-contenido-pdf.md) | **Requisitos:** `F10`, `F01`, `TEC01`, `CAL02`.
- **Fase del Roadmap:** Fase 6 (NLU y Contenido). **Estado:** `Bloqueante para Fase 6`.
- **Alternativa A:** Anotaciones estándar ISO 32000 para resaltado + Redacción Criptográfica Permanente con PyMuPDF (`apply_redactions`) para eliminación destructiva garantizada.
- **Alternativa B:** Manipulación de bajo nivel de operadores PostScript en *Content Streams* con `pikepdf` (Alto riesgo de corrupción de fuentes y tablas XREF).
- **Alternativa C:** Conversión intermedia a formato Word/HTML y re-compilación a PDF (Pérdida de diseño, márgenes y tipografías originales).
- **Recomendación Técnica:** **Alternativa A (Anotaciones Oficiales + Redacciones PyMuPDF)**.

---

### [DEC-010] Ampliación del Editor Visual, Formas Geométricas Avanzadas y Gestión de Firmas
- **ADR Vinculado:** [ADR-017](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-017-ampliacion-editor-visual-firmas.md) | **Requisitos:** `F04`, `F05`, `F06`, `F09`, `UX01`.
- **Fase del Roadmap:** Fase 8 (Editor y Firmas). **Estado:** `Bloqueante para Fase 8`.
- **Alternativa A:** Ampliación Vectorial de `PDFGraphicsScene` con clases derivadas de `QGraphicsItem` (flechas, elipses, estrellas, opacidad) + `SignaturePadWidget` con suavizado Catmull-Rom y remoción de fondo transparente.
- **Alternativa B:** Reescritura del lienzo sobre un `QWidget` plano con repintado manual de `QPainter` (Pésimo rendimiento y destrucción de código probado).
- **Alternativa C:** Lienzo Web Embebido con Fabric.js en WebEngine (+90 MiB de Chromium, alto consumo de RAM).
- **Recomendación Técnica:** **Alternativa A (Ampliación Vectorial Nativa)**.

---

### [DEC-011] Arquitectura de la Pestaña Dedicada de Metadatos PDF e Inspección Forense
- **ADR Vinculado:** [ADR-018](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-018-arquitectura-pestana-metadatos.md) | **Requisitos:** `F18`, `TEC01`, `REL03`.
- **Fase del Roadmap:** Fase 9 (Visor y Metadatos). **Estado:** `Bloqueante para Fase 9`.
- **Alternativa A:** Parser Forense Nativo con `pikepdf` (QPDF) + Sincronización bidireccional `/Info` y flujos XMP + `QTableView` y botón de sanitización 100% destructiva.
- **Alternativa B:** Editor de Metadatos Básico con `PyMuPDF` (`doc.metadata`) limitado a 6 campos básicos sin soporte XMP profundo.
- **Alternativa C:** Wrapper por subproceso de ExifTool CLI (+15 MiB de binarios de Perl, lentitud y falsos positivos antivirus).
- **Recomendación Técnica:** **Alternativa A (`pikepdf` QPDF + XMP Nativo)**.

---

### [DEC-012] Conversión Bidireccional de Imágenes a PDF y Servicio Transversal de Geometría
- **ADR Vinculado:** [ADR-019](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-019-conversion-imagenes-geometria-pagina.md) | **Requisitos:** `F02`, `F03`, `TEC03`, `UX01`.
- **Fase del Roadmap:** Fase 4 (Procesamiento y OCR). **Estado:** `Bloqueante para Fase 4`.
- **Alternativa A:** Pipeline Híbrido Optimizado: `img2pdf` (para JPEG sin pérdida de calidad ni re-compresión) + `Pillow` (para WEBP/TIFF/BMP) + Modelo unificado `PageGeometryConfig` (A4, Carta, Legal, Márgenes).
- **Alternativa B:** Conversión Exclusiva con PyMuPDF (`page.insert_image()`), generando archivos PDF ligeramente más pesados.
- **Alternativa C:** Motor Basado en ReportLab Canvas (Redundante y más lento).
- **Recomendación Técnica:** **Alternativa A (Híbrido `img2pdf` + `Pillow` + Geometría)**.

---

### [DEC-013] Optimización de Rendimiento, Tiempo de Arranque y Carga Perezosa (*Lazy Loading*)
- **ADR Vinculado:** [ADR-020](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-020-optimizacion-arranque-lazy-loading.md) | **Requisitos:** `F14`, `TEC04`, `CAL04`.
- **Fase del Roadmap:** Fase 12 (Rendimiento y QA). **Estado:** `Bloqueante para Fase 12`.
- **Alternativa A:** Factoría Perezosa de Paneles (`LazyPanelFactory`): Instancia exclusivamente `HomePanel` al iniciar; los otros 12 paneles se crean solo en su primer clic de navegación (Arranque < 1.2 s, -40% RAM).
- **Alternativa B:** Precarga en Hilos Secundarios con `QThreadPool` (Prohibido por Qt: genera violaciones de acceso al crear QWidgets fuera del GUI Thread).
- **Alternativa C:** SplashScreen con Barra de Progreso de 5 segundos (Maquilla la lentitud sin resolver el problema de fondo).
- **Recomendación Técnica:** **Alternativa A (`LazyPanelFactory`) de forma contundente**.

---

### [DEC-014] Mecanismo de Selección de Tema Visual en el Instalador y Primer Inicio
- **ADR Vinculado:** [ADR-021](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-021-seleccion-tema-instalador.md) | **Requisitos:** `F15`, `UX03`, `REL02`.
- **Fase del Roadmap:** Fase 11 (UX y Temas). **Estado:** `Bloqueante para Fase 11`.
- **Alternativa A:** Tareas Personalizadas en Inno Setup (`[Tasks]`) escribiendo la selección en Registro Windows `HKCU\Software\SupraPDF Studio` + Sincronización nativa en `SettingsManager`.
- **Alternativa B:** Diálogo Modal de Bienvenida en PySide6 en el primer inicio de la app (*First-Run Wizard*).
- **Alternativa C:** Script Pascal en Inno Setup que genera y escribe directamente el JSON en AppData (Complejo y propenso a errores de rutas).
- **Recomendación Técnica:** **Alternativa A (Inno Setup Tasks + HKCU)**.

---

### [DEC-015] Gestión Estratégica del Alcance, Integración y Lanzamiento Unificado de la Versión 1.1.0
- **ADR Vinculado:** [ADR-022](file:///c:/Projects/SupraPDF_Studio/docs/adr/ADR-022-estrategia-alcance-integracion-v110.md) | **Requisitos:** `REL04`, `CAL01`, `DOC04`.
- **Fase del Roadmap:** Global (Abarca Fases 1 a 13). **Estado:** `Bloqueante Estratégico`.
- **Alternativa A:** Integración Continua por Fases en Ramas Temáticas con Pasarelas de Calidad (*Feature Branches + QA Gateways*) hacia `release/v1.1.0`, con fusión final Fast-Forward en `master` y publicación oficial de la versión canónica `v1.1.0`.
- **Alternativa B:** Desarrollo Monolítico Directo en una sola rama de trabajo (Alto riesgo de acumulación de errores e inestabilidad).
- **Alternativa C:** Estrategia Core-First (Construcción del 100% de la lógica de dominio antes de crear cualquier interfaz).
- **Recomendación Técnica:** **Alternativa A (Ramas Temáticas + QA Gateways hacia Release 1.1.0)**.

---
*Este índice priorizado permite al usuario revisar y aprobar con un solo mensaje la dirección técnica definitiva de cada subsistema de SupraPDF Studio 1.1.0.*
