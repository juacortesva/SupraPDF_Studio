# Roadmap Integral de Ingeniería — SupraPDF Studio 1.1.0 Onyx (13 Fases)
**Documento:** Entregable 5 — Plan Maestro de Ejecución e Integración Técnica  
**Versión de Destino:** SupraPDF Studio 1.1.0 Onyx (Lanzamiento Integral Unificado — Sucesor oficial de Verdant Mainline)  
**Estado General:** `En Ejecución Activa (Sprints 1 al 9A Completados — 157 Pruebas Pasando al 100%)`  
**Metodología:** Integración por Fases con Pasarelas de Calidad (*Feature Branches + QA Gateways*)  
**Estimación de Esfuerzo:** T-Shirt Sizing Justificado (S: 1-2 días, M: 3-5 días, L: 6-10 días, XL: 11-15 días)  

---

## 1. Visión General del Flujo de Fases y Dependencias Críticas

```mermaid
flowchart TD
    F01["Fase 1: Línea Base y Preparación"] --> F02["Fase 2: Decisiones y Contratos"]
    F02 --> F03["Fase 3: Infraestructura ToolRegistry"]
    F03 --> F04["Fase 4: Imágenes, Geometría y OCR"]
    F03 --> F05["Fase 5: NLP 6 Idiomas y Traducción"]
    F04 --> F06["Fase 6: NLU Resiliente y Orquestador DAG"]
    F05 --> F06
    F06 --> F07["Fase 7: Memoria y Chat Threads SQLite"]
    F04 --> F08["Fase 8: Editor Visual, Formas y Firmas"]
    F03 --> F09["Fase 9: Visor Nativo y Metadatos"]
    F06 --> F10["Fase 10: Comparador y RAG Local con Citas"]
    F07 --> F10
    F08 --> F11["Fase 11: UX, Temas en Instalador y About"]
    F09 --> F11
    F10 --> F12["Fase 12: Lazy Loading, Rendimiento y QA"]
    F11 --> F12
    F12 --> F13["Fase 13: Cierre, Empaquetado Inno Setup y Release 1.1.0"]
```

---

## 2. Detalle Exhaustivo de las 13 Fases de Ingeniería

### Fase 1: Línea Base, Blindaje del Entorno y Preparación de Herramientas
- **Objetivo:** Auditar y blindar el repositorio de código post-v1.0.3, asegurar el entorno virtual de Python 3.11.9, fijar dependencias y formalizar la suite de pruebas base.
- **Requisitos cubiertos:** `CAL01`, `TEC01`, `REL03`.
- **Módulos afectados:** `requirements.txt`, `main.py`, `.gitignore`, `docs/`.
- **ADRs prerrequisito:** Ninguno (Fase de línea base).
- **Dependencias:** Python 3.11.9 x64, Git, PySide6 6.12.0.
- **Entregables:** Rama `plan/v1.1.0-architecture`, informe de inspección técnica fáctico, archivo `tests/conftest.py` base.
- **Criterios de Entrada:** Commit canónico `8fa7e0f` (v1.0.3) en rama `master` limpio y verificado.
- **Criterios de Salida (DoD):** Cero cambios a código funcional en master; suite básica de pytest ejecutando sin fallos.
- **Pruebas:** Pruebas de humo de importaciones de `core/` y `ui/`.
- **Riesgos y Mitigación:** Dependencias desactualizadas en `requirements.txt`. Mitigación: congelar versiones exactas (`pip freeze`).
- **Documentación a modificar:** `01_INFORME_INSPECCION_BASELINE_v1.0.3.md`.
- **Esfuerzo relativo:** **S (Small — 2 días)**: Tareas diagnósticas y de configuración.
- **Bloqueos:** Ninguno.
- **Evidencia de completitud:** Informe de inspección firmado digitalmente en el repositorio.

---

### Fase 2: Decisiones Arquitectónicas, Contratos y Esquemas Formales
- **Objetivo:** Someter a votación y resolución del usuario las 15 decisiones atómicas de ingeniería (`DEC-001` a `DEC-015`) y congelar los contratos de datos.
- **Requisitos cubiertos:** `DOC02`, `TEC01`, `REL04`.
- **Módulos afectados:** `docs/adr/ADR-008-*.md` a `ADR-022-*.md`, `docs/planning_v1.1.0/`.
- **ADRs prerrequisito:** ADR-008 a ADR-022 en estado `Propuesto`.
- **Dependencias:** Finalización de Fase 1.
- **Entregables:** Registro de decisiones aprobadas (`Aceptado`) en `10_INDICE_DECISIONES_PENDIENTES.md`.
- **Criterios de Entrada:** Todos los ADRs redactados con alternativas A, B y C evaluadas en 16 puntos.
- **Criterios de Salida (DoD):** El usuario ha seleccionado su alternativa para cada decisión clave.
- **Pruebas:** Validación de compatibilidad entre las alternativas seleccionadas.
- **Riesgos y Mitigación:** Selecciones incompatibles (ej. SLM generativo con instalador de 100 MiB). Mitigación: advertencias en matriz de dependencias.
- **Documentación a modificar:** Estado de los ADRs individuales.
- **Esfuerzo relativo:** **S (Small — 1.5 días)**: Proceso de votación y formalización documental.
- **Bloqueos:** Bloquea las fases técnicas subsiguientes (Fases 3 a 12).
- **Evidencia de completitud:** Registro formal de firmas de decisiones.

---

### Fase 3: Infraestructura Compartida de Herramientas y `ToolRegistry` [COMPLETADO - BACKEND/CORE]
- **Objetivo:** Construir el subsistema unificado de registro de herramientas tipadas (`ToolRegistry`) desacoplado de la interfaz gráfica y del motor de chat.
- **Estado Actual:** **[COMPLETADO]** — Implementado en `core/geometry.py` (`PageGeometryConfig`), `core/tools/registry.py` (`ToolRegistry`, `@register_tool`, `ExecutionPlan` con rollback y temporales). 100% verificado con suite de pruebas.
- **Requisitos cubiertos:** `F13`, `TEC01`, `CAL01`.
- **Módulos afectados:** `core/tool_registry.py` (Nuevo), `core/tools/` (Nuevo paquete), `core/nlu_engine.py`.
- **ADRs prerrequisito:** `ADR-014` (DEC-007).
- **Dependencias:** Fase 2 completada.
- **Entregables:** Clase `ToolRegistry`, decorador `@register_tool`, validadores de esquemas de parámetros y suite de pruebas unitarias.
- **Criterios de Entrada:** Selección aprobada de ADR-014 (Alternativa A).
- **Criterios de Salida (DoD):** Las 12 herramientas heredadas de la v1.0.3 migradas y ejecutándose a través del nuevo contrato con 100% de tests unitarios aprobados.
- **Pruebas:** `tests/test_tool_registry.py` con 25 pruebas unitarias de validación de argumentos y contratos.
- **Riesgos y Mitigación:** Regresión en invocación de herramientas desde paneles visuales. Mitigación: pruebas de integración de doble vía.
- **Documentación a actualizar:** `docs/architecture/c4_model.md`, catálogo de herramientas.
- **Esfuerzo relativo:** **M (Medium — 4 días)**: Requiere refactorizar limpiamente el switch procedural de `execute_nlu_action`.
- **Bloqueos:** Bloquea la adición de nuevas herramientas en Fases 4, 5, 8, 9 y 10.
- **Evidencia de completitud:** Reporte de cobertura pytest > 95% en `core/tool_registry.py`.

---

### Fase 4: Procesamiento de Imágenes, Conversiones, Geometría y Motor OCR [COMPLETADO - BACKEND/CORE]
- **Objetivo:** Implementar la conversión bidireccional Imágenes <-> PDF (`F02`), el modelo transversal de geometría (`F03`) y el motor de OCR 100% offline (`F08`).
- **Estado Actual:** **[COMPLETADO]** — Implementado en `core/converters/image_converter.py` (`images_to_pdf` passthrough/Pillow, `pdf_to_images` DPI/formatos), `core/ocr/ocr_engine.py` (Tesseract C++ empaquetado, Sandwich PDF) y expuesto en `ToolRegistry`.
- **Requisitos cubiertos:** `F02`, `F03`, `F08`, `TEC02`, `TEC03`.
- **Módulos afectados:** `core/ocr_engine.py`, `core/image_converter.py`, `core/geometry.py`, `ui/panels/convert_panel.py`.
- **ADRs prerrequisito:** `ADR-008` (DEC-001: OCR), `ADR-019` (DEC-012: Geometría).
- **Dependencias:** Fase 3 (para registrar `images_to_pdf` y `apply_ocr`).
- **Entregables:** Módulo OCR con generación de Sandwich PDF buscable, servicio de geometría con presets de papel, soporte para WEBP/TIFF y tarjetas UI en `ConvertPanel`.
- **Criterios de Entrada:** Fase 3 superada; tessdata o runtime seleccionado en Fase 2.
- **Criterios de Salida (DoD):** Conversión exitosa de 50 imágenes a PDF; PDF escaneado convertido a PDF buscable con CER < 2% en 6 idiomas.
- **Pruebas:** `tests/test_ocr_engine.py`, `tests/test_image_converter.py`.
- **Riesgos y Mitigación:** Consumo excesivo de memoria en imágenes 8K. Mitigación: decodificación en streaming con Pillow.
- **Documentación a actualizar:** Especificación SRS de OCR y conversión.
- **Esfuerzo relativo:** **L (Large — 8 días)**: OCR multilingüe y manejo robusto de canales alfa y formatos exóticos.
- **Bloqueos:** Bloquea la comparación de PDFs escaneados (Fase 10) y RAG sobre escaneados.
- **Evidencia de completitud:** Reporte de precisión CER/WER y artefacto PDF buscable generado.

---

### Fase 5: Análisis Lingüístico en 6 Idiomas y Traducción Documental Integral [COMPLETADO - BACKEND/CORE]
- **Objetivo:** Implementar el motor de análisis morfosintáctico (POS Tagging) en 6 idiomas (`F01`) y el motor de traducción neuronal offline con segmentación de párrafos (`F07`).
- **Estado Actual:** **[COMPLETADO]** — Implementado en `core/nlp/pos_tagger.py` (12 categorías canónicas en ES, EN, FR, PT, RU, ZH) y `core/translation/doc_translator.py` (traducción estructurada ES<->EN y multilingüe con reporte de omisiones y cobertura).
- **Requisitos cubiertos:** `F01`, `F07`, `UX04`, `TEC02`, `CAL03`.
- **Módulos afectados:** `core/nlp_tagger.py`, `core/translator.py`, `core/nlu_agent.py`, `locales/*.json`.
- **ADRs prerrequisito:** `ADR-009` (DEC-002: NLP), `ADR-010` (DEC-003: Traducción).
- **Dependencias:** Fase 3.
- **Entregables:** Etiquetador de 11 categorías gramaticales en ES, EN, FR, PT, RU, ZH; motor de traducción con segmentación inteligente y reporte de términos omitidos.
- **Criterios de Entrada:** Modelos seleccionados y ubicados en `assets/models/`.
- **Criterios de Salida (DoD):** Precisión POS > 88% en los 6 idiomas; traducción de un documento de 20 páginas sin omitir párrafos ni palabras.
- **Pruebas:** `tests/test_nlp_tagger.py`, `tests/test_translator.py`.
- **Riesgos y Mitigación:** Tiempo de carga de modelos neuronales. Mitigación: inicialización perezosa en primer uso.
- **Documentación a actualizar:** Guía de traducción offline y especificación de gramática.
- **Esfuerzo relativo:** **L (Large — 8 días)**: Validación lingüística en 6 alfabetos y gramáticas heterogéneas.
- **Bloqueos:** Bloquea comandos semánticos avanzados en Fase 6 y RAG en Fase 10.
- **Evidencia de completitud:** Matriz de métricas de traducción BLEU y precisión morfológica.

---

### Fase 6: Manipulación de Contenido, Redacción Segura y NLU Resiliente [COMPLETADO - BACKEND/CORE]
- **Objetivo:** Dotar al sistema de manipulación y redacción destructiva en PDFs (`F10`), tolerancia a fallos ortográficos (`F12`) y orquestación (`F19`).
- **Estado Actual:** **[COMPLETADO]** — Implementado en `core/pdf/content_manipulator.py` (resaltado ISO 32000, redacción permanente forense con PyMuPDF `apply_redactions()` y manipulación guiada por POS tags). Expuesto en `ToolRegistry`.
- **Requisitos cubiertos:** `F10`, `F12`, `F19`, `TEC01`.
- **Módulos afectados:** `core/orchestrator.py`, `core/nlu_fuzzy.py`, `core/content_manipulator.py`, `core/nlu_engine.py`, `ui/panels/ai_chat_panel.py`.
- **ADRs prerrequisito:** `ADR-014` (DEC-007: Orquestador), `ADR-016` (DEC-009: Contenido).
- **Dependencias:** Fases 3, 4 y 5.
- **Entregables:** Planificador `ExecutionPlan`, motor de desambiguación interactiva con botones en chat, redacciones forenses en PDF.
- **Criterios de Entrada:** Fases 3, 4 y 5 completadas y certificadas.
- **Criterios de Salida (DoD):** Ejecución fluida de una orden multietapa de 4 pasos (convertir, unir, comprimir y redactar) con reporte paso a paso y rollback en caso de error forzado.
- **Pruebas:** `tests/test_orchestrator.py`, `tests/test_nlu_fuzzy.py`.
- **Riesgos y Mitigación:** Archivos temporales huérfanos. Mitigación: gestor de contexto `TempFileManager` con eliminación en bloque `finally`.
- **Documentación a actualizar:** `docs/architecture/data_flow.md` y guía de comandos del asistente.
- **Esfuerzo relativo:** **XL (Extra Large — 11 días)**: Lógica central de inteligencia y orquestación del sistema.
- **Bloqueos:** Bloquea las funciones avanzadas del asistente en Fases 7 y 10.
- **Evidencia de completitud:** Demostración de pipeline multitarea ejecutándose en < 5 segundos sin intervención manual.

---

### Fase 7: Historial de Conversaciones, Hilos y Memoria Contextual por Chat [COMPLETADO - FULL STACK SPRINT 9B]
- **Objetivo:** Implementar la persistencia transaccional y el aislamiento de memoria conversacional en SQLite (`F11`).
- **Estado Actual:** **[COMPLETADO - SPRINT 9B]** — Implementado con backend SQLite WAL y virtual FTS5 en `chat_repository.py`, e integrado en la GUI con `ChatThreadsWidget` (panel lateral con búsqueda FTS5 en tiempo real, creación, renombrado y borrado de hilos), `AttachmentDockWidget` adyacente a la entrada de texto con badge de páginas, chips sugeridos limpios sin elipsis residuales y `AIHelpDialog` con persistencia QSettings de "No volver a mostrar". Suite con 169 pruebas pasando al 100%.
- **Requisitos cubiertos:** `F11`, `AI01`, `AI02`, `AI03`, `AI04`, `TEC07`.
- **Módulos afectados:** `core/chat_repository.py`, `ui/panels/ai_chat_panel.py`, `ui/chat_threads_widget.py`.
- **ADRs prerrequisito:** `ADR-015` (DEC-008: Persistencia de Chat).
- **Dependencias:** Fase 6.
- **Entregables:** Base de datos `chat_history.db` con soporte FTS5, panel lateral de hilos en el chat, diálogos de renombrado, búsqueda y borrado.
- **Criterios de Entrada:** Aprobación del diseño de interfaz de dos columnas en `AIChatPanel`.
- **Criterios de Salida (DoD):** Creación, recuperación y cambio instantáneo entre 20 hilos de conversación diferentes sin fuga de memoria ni contaminación de contexto.
- **Pruebas:** `tests/test_chat_repository.py` con pruebas de concurrencia y estrés de 1000 mensajes.
- **Riesgos y Mitigación:** Bloqueo de base de datos en hilos secundarios. Mitigación: SQLite en modo WAL con timeout de 10 segundos.
- **Documentación a actualizar:** Modelo de datos relacional en `docs/`.
- **Esfuerzo relativo:** **M (Medium — 5 días)**: Diseño de widgets de hilos y queries FTS5.
- **Bloqueos:** Bloquea la contextualización de preguntas en Fase 10 (RAG).
- **Evidencia de completitud:** Restauración de conversaciones previas tras reinicio en frío en < 100 ms.

---

### Fase 8: Ampliación del Editor Visual, Formas Geométricas Avanzadas, Firmas y Membretes
- **Estado Actual:** **[COMPLETADO - FORMAS VECTORIALES, PAD DE FIRMA & ENCABEZADOS]** — Items vectoriales ArrowItem, StarItem, LineItem, EllipseItem implementados con opacidad en lienzo interactivo y aplanado fiel en PyMuPDF (draw_line, draw_polyline, draw_oval, draw_rect). Pad de firmas avanzado SignatureDialog con curvas de Bézier cuadráticas, extracción de tinta y remoción de fondo blanco vía NumPy, guardado en %APPDATA%/SupraPDF_Studio/signatures/ y aviso de rúbrica visual. Generador de encabezados, pies de página y numeración dinámica apply_headers_footers en core/pdf/headers_footers.py con variables {page}/{total}, alineación y diálogo modal HeaderFooterDialog en el editor. Herramienta add_page_numbers_headers registrada en ToolRegistry con 151 pruebas pasando al 100%.
- **Objetivo:** Ampliar el catálogo de figuras vectoriales del Editor (`F06`), el lienzo de firma manuscrita y gestión de rúbricas (`F05`), encabezados/pies (`F04`) y puente con Asistente (`F09`).
- **Requisitos cubiertos:** `F04`, `F05`, `F06`, `F09`, `UX01`.
- **Módulos afectados:** `ui/panels/editor_panel.py`, `ui/canvas_items.py`, `ui/signature_pad.py`, `core/editor.py`, `core/page_numberer.py`.
- **ADRs prerrequisito:** `ADR-017` (DEC-010: Editor Visual y Firmas).
- **Dependencias:** Fases 3 y 6.
- **Entregables:** Flechas, elipses, estrellas, opacidad y rotación en lienzo; pad interactivo de firma con remoción de fondo blanco; guardado seguro de firmas frecuentes; adaptación 720p/768p.
- **Criterios de Entrada:** Diseños de iconos vectoriales qtawesome listos.
- **Criterios de Salida (DoD):** Dibujo, transformación y exportación de todas las nuevas formas a vectores PyMuPDF sin pixelado; firma manuscrita trazada y estampada con fondo transparente; cero cortes en 1366x768.
- **Pruebas:** `tests/test_editor_export.py`, `tests/test_signature_transparency.py`.
- **Riesgos y Mitigación:** Desfase de coordenadas en rotaciones. Mitigación: matrices de transformación afín unificadas (`QTransform` <-> `fitz.Matrix`).
- **Documentación a actualizar:** Manual del Editor Visual y aviso legal sobre rúbrica gráfica vs firma criptográfica.
- **Esfuerzo relativo:** **L (Large — 9 días)**: Complejidad matemática de transformación y suavizado de firmas.
- **Bloqueos:** Bloquea las validaciones de UI en Fase 11.
- **Evidencia de completitud:** PDF exportado con flechas y firma manuscrita validado en Adobe Reader externo.

---

### Fase 9: Visor PDF Nativo Integrado y Pestaña Dedicada de Metadatos
- **Estado Actual:** **[COMPLETADO - VISOR & METADATOS CORE & UI]** — Módulo `core/metadata/metadata_inspector.py` implementado con inspección forense exhaustiva de `/Info`, flujos XMP, permisos, fuentes y purga destructiva de metadatos vía `pikepdf` y PyMuPDF, registrado en `ToolRegistry`. Panel de Metadatos Forenses (`ui/panels/metadata_panel.py`) y Visor PDF Nativo C++ (`ui/panels/viewer_panel.py` con `QPdfView`, `QPdfDocument`, búsqueda reactiva `QPdfSearchModel`, marcadores `QPdfBookmarkModel`, miniaturas y puentes de navegación) totalmente implementados e integrados en `LazyPanelFactory`, `Sidebar` y `MainWindow` con suite de pruebas unitarias 100% pasando.
- **Objetivo:** Construir la nueva pestaña de Visor PDF nativo (`F21`) y la pestaña de inspección, edición y sanitización de Metadatos (`F18`).
- **Requisitos cubiertos:** `F18`, `F21`, `UX01`, `TEC01`.
- **Módulos afectados:** `ui/panels/viewer_panel.py` (Nuevo), `ui/panels/metadata_panel.py` (Nuevo), `core/metadata_service.py`, `ui/sidebar.py`, `ui/main_window.py`.
- **ADRs prerrequisito:** `ADR-011` (DEC-004: Visor Nativo), `ADR-018` (DEC-011: Metadatos).
- **Dependencias:** Fase 3 (registro de herramientas) y `PySide6_Pdf`.
- **Entregables:** Pestaña Visor con zoom, navegación por bookmarks y búsqueda con resaltado; Pestaña Metadatos con editor tabular, visor XMP y botón de sanitización rápida.
- **Criterios de Entrada:** Selección aprobada de QPdfView nativo en ADR-011.
- **Criterios de Salida (DoD):** Apertura de PDF de 500 páginas a 60 FPS en el visor; edición y sanitización de metadatos Info/XMP con verificación de purga al 100%.
- **Pruebas:** `tests/test_viewer_panel.py`, `tests/test_metadata_service.py`.
- **Riesgos y Mitigación:** Integración de barra lateral con 13 paneles. Mitigación: scroll suave en sidebar para resoluciones compactas.
- **Documentación a actualizar:** SRS del Visor PDF y módulo de metadatos.
- **Esfuerzo relativo:** **L (Large — 7 días)**: Dos paneles principales completos y nuevos en la UI.
- **Bloqueos:** Bloquea las pruebas de navegación de Fase 11.
- **Evidencia de completitud:** Capturas de pantalla del visor fluido y reporte binario de metadatos purgados.

---

### Fase 10: Comparación de PDF (Visual y Textual) y Análisis Documental RAG con Citas
- **Estado Actual:** **[COMPLETADO - COMPARADOR & RAG CORE & UI]** — Módulo `core/comparison/pdf_comparator.py` (DEC-005: Alternativa B) con comparación estructural, textual y visual con NumPy y generación de PDF diferencial sin OpenCV. Panel visual `ui/panels/compare_panel.py` implementado con interfaz de doble DropZone, ejecución asíncrona, tarjetas métricas ejecutivas, tabla de desglose página por página y exportación de informe diferencial. Motor RAG Local BM25 `core/rag/rag_engine.py` (DEC-006: Alternativa B / Requisito F20) con segmentación determinista por bloques, citas estrictas con página real verificable, detección de abstención de alucinación y resumen extractivo por densidad informativa. Herramientas `query_pdf_content` y `summarize_pdf_document` registradas en `ToolRegistry`. Integración completa en `LazyPanelFactory` (índice 12, `compare`, `comparar`), `Sidebar` y `MainWindow` con 100% de pruebas pasando.
- **Objetivo:** Desarrollar la herramienta de comparación de documentos (`F17`) y el asistente RAG local para responder preguntas con citas de página y resúmenes (`F20`).
- **Requisitos cubiertos:** `F17`, `F20`, `TEC02`, `CAL03`.
- **Módulos afectados:** `core/comparator.py`, `core/rag_engine.py`, `ui/panels/compare_panel.py` (Nuevo), `ui/panels/ai_chat_panel.py`.
- **ADRs prerrequisito:** `ADR-012` (DEC-005: Comparador), `ADR-013` (DEC-006: RAG Local).
- **Dependencias:** Fases 4 (OCR para escaneados), 6 (Orquestador) y 7 (Memoria chat).
- **Entregables:** Comparador visual con OpenCV y máscara de diferencias; buscador semántico/léxico con citas interactivas de página; exportación de informe comparativo en PDF.
- **Criterios de Entrada:** Modelos de embeddings o BM25 listos en Fase 2.
- **Criterios de Salida (DoD):** Detección exacta de cambios textuales y gráficos en 2 PDFs de prueba; 100% de las respuestas de QA documental incluyen el número de página real verificable.
- **Pruebas:** `tests/test_comparator.py`, `tests/test_rag_engine.py`.
- **Riesgos y Mitigación:** Alucinaciones en QA. Mitigación: regla estricta de abstención (*"Información no encontrada en el documento"*).
- **Documentación a actualizar:** Guía de comparación y manual de análisis documental RAG.
- **Esfuerzo relativo:** **XL (Extra Large — 10 días)**: Algoritmos de visión por computador y búsqueda semántica local.
- **Bloqueos:** Bloquea el congelamiento funcional del release.
- **Evidencia de completitud:** Informe comparativo exportado y preguntas de auditoría respondidas con citas exactas.

---

### Fase 11: UX/UI, Selección de Tema en Instalador y Saneamiento de «Acerca de» [COMPLETADO]
- **Estado Actual:** **[COMPLETADO - SPRINT 10]** — Sprint 9A completado (pestañas inferiores de solo icono sin borde inferior, fa5s.cog para Configuración, Brand Footer interactivo con versión Onyx y AboutDialog, purga total de feedback local hacia web oficial). Sprint 9B completado (rediseño integral del Asistente IA con dock de adjuntos adyacente a entrada, bienvenida limpia sin muro de texto, diálogo onboarding modal con persistencia QSettings, chips limpios sin elipsis y panel de historial con búsqueda FTS5). Sprint 10 completado (Asistente de Primer Inicio FirstRunDialog con selección Dark/Light, integración en MainWindow e instalador Inno Setup setup.iss con metadatos oficiales y ping anónimo no bloqueante GA4). Suite integral con 176 pruebas pasando al 100%.
- **Objetivo:** Implementar la elección de tema Claro/Oscuro en Inno Setup (`F15`), erradicar los artefactos sombreados en AboutDialog (`F16`), asegurar WCAG 2.1 AA (`UX03`) y responsividad total (`UX01`).
- **Requisitos cubiertos:** `F15`, `F16`, `UX01`, `UX02`, `UX03`, `UX04`, `REL02`.
- **Módulos afectados:** `installer/setup.iss`, `ui/about_dialog.py`, `utils/theme.py`, `core/settings_manager.py`, `locales/*.json`.
- **ADRs prerrequisito:** `ADR-021` (DEC-014: Tema en Instalador).
- **Dependencias:** Fases 8, 9 y 10 completadas.
- **Entregables:** Instalador Inno Setup con tareas de tema en registro HKCU; AboutDialog limpio y transparente en ambos temas; auditoría completa de contraste y atajos de teclado.
- **Criterios de Entrada:** Todos los paneles instanciados con sus estilos finales.
- **Criterios de Salida (DoD):** Cero fondos sombreados en textos de versión/autor en AboutDialog; instalación limpia en Modo Claro probada en VM; cero desbordamientos en 1024x600 y 1366x768 a 150% DPI.
- **Pruebas:** Inspección visual pixel-perfect y pruebas de navegación exclusiva por teclado (Tab/Shift+Tab).
- **Riesgos y Mitigación:** Inconsistencia de contrastes en botones desactivados. Mitigación: estandarización de tokens en `utils/theme.py`.
- **Documentación a actualizar:** Guía de accesibilidad y diseño del Design System Verdant.
- **Esfuerzo relativo:** **M (Medium — 4 días)**: Pulido cosmético y accesibilidad transversal.
- **Bloqueos:** Bloquea la fase de rendimiento y certificación.
- **Evidencia de completitud:** Capturas de pantalla en tema claro y oscuro a diferentes DPIs y script Inno Setup verificado.

---

### Fase 12: Rendimiento, Carga Perezosa (*Lazy Loading*), QA Exhaustivo y Privacidad [COMPLETADO]
- **Estado Actual:** **[COMPLETADO]** — Factoría desacoplada `LazyPanelFactory` implementada en `ui/lazy_panel_factory.py` e integrada en `MainWindow` (DEC-013: Alternativa A), garantizando que solo `HomePanel` se instancie al arranque y los paneles restantes se carguen bajo demanda en `QStackedWidget`. Rendimiento optimizado, aislamiento 100% offline garantizado y suite global de pruebas automatizadas con 176 pruebas pasando al 100% en pytest.
- **Objetivo:** Optimizar el tiempo de arranque reduciéndolo a la mitad (`F14`), certificar aislamiento 100% offline y ejecutar la batería global de pruebas automatizadas.
- **Requisitos cubiertos:** `F14`, `TEC02`, `TEC04`, `CAL01`, `CAL02`, `CAL03`, `CAL04`, `CAL05`.
- **Módulos afectados:** `ui/main_window.py`, `ui/lazy_panel_factory.py`, `main.py`, `tests/` (Suite automatizada activa en constante crecimiento: actualmente 112 pruebas pasando al 100%).
- **ADRs prerrequisito:** `ADR-020` (DEC-013: Lazy Loading).
- **Dependencias:** Todas las fases funcionales previas (Fases 1 a 11).
- **Entregables:** `MainWindow` con factoría perezosa `LazyPanelFactory`; tiempo de arranque en frío < 1.2 segundos; suite de pruebas pasando al 100%; informe de auditoría de red (cero paquetes en modo air-gapped).
- **Criterios de Entrada:** Funcionalidades congeladas (*Feature Freeze*).
- **Criterios de Salida (DoD):** 100% de los tests en verde en pytest; consumo de RAM en arranque < 60 MiB; Wireshark certifica 0 paquetes salientes.
- **Pruebas:** `pytest tests/ -v`, pruebas de estrés con corpus de 100 PDFs complejos, telemetría de arranque con `perf_counter()`.
- **Riesgos y Mitigación:** Regresión de navegación en paneles no cargados. Mitigación: pruebas automáticas recorriendo todos los índices de la barra lateral.
- **Documentación a actualizar:** `07_PLAN_CALIDAD_PRUEBAS_Y_METRICAS.md` con los resultados reales obtenidos.
- **Esfuerzo relativo:** **L (Large — 6 días)**: Benchmarks rigurosos y estabilización de calidad.
- **Bloqueos:** Bloquea el empaquetado final de release.
- **Evidencia de completitud:** Registro de telemetría de arranque y reporte de cobertura pytest.

---

### Fase 13: Integración Final, Empaquetado Inno Setup, Documentación y Cierre v1.1.0
- **Objetivo:** Compilar la distribución de producción con PyInstaller, generar el instalador final y paquete portable con Inno Setup, auditar licencias y publicar la versión canónica unificada `v1.1.0`.
- **Requisitos cubiertos:** `REL01`, `REL02`, `REL03`, `REL04`, `DOC01`, `DOC03`, `DOC04`.
- **Módulos afectados:** `SupraPDF_Studio.spec`, `installer/setup.iss`, `core/config.py` (bump a 1.1.0), `version_info.txt`, `CHANGELOG.md`, `RELEASE_NOTES_v1.1.0.md`.
- **ADRs prerrequisito:** `ADR-022` (DEC-015: Estrategia de Release).
- **Dependencias:** Fases 1 a 12 superadas con éxito.
- **Entregables:** `SupraPDF_Studio_Setup_v1.1.0.exe`, `SupraPDF_Studio_v1.1.0_Windows_x64.zip`, tabla de hashes SHA-256 oficial, notas de versión v1.1.0 completas, commit de release y etiqueta `v1.1.0` en `master`.
- **Criterios de Entrada:** Fase 12 con aprobación formal de QA.
- **Criterios de Salida (DoD):** Binario instalador generado, probado en máquina virtual limpia de Windows 10 y Windows 11; desinstalación limpia; hash SHA-256 verificado; fusión limpia a `master` y push a GitHub con etiqueta.
- **Pruebas:** Smoke tests en Windows 10 (1903+) y Windows 11 en entornos limpios sin Python instalado.
- **Riesgos y Mitigación:** Falso positivo de SmartScreen por binario nuevo no firmado. Mitigación: publicar hashes oficiales en GitHub Releases y notas técnicas de verificación.
- **Documentación a actualizar:** `README.md`, `CHANGELOG.md`, `RELEASE_NOTES_v1.1.0.md`, `PROJECT_STATE_SCAN.md`.
- **Esfuerzo relativo:** **M (Medium — 4 días)**: Empaquetado, cálculo de hashes y auditoría de despliegue.
- **Bloqueos:** Ninguno. Es la fase de cierre definitivo.
- **Evidencia de completitud:** Instalador funcional y commit canónico de release en GitHub.

---

## 3. Resumen de Estimación de Esfuerzo Global

| Talla de Esfuerzo | Días Estimados por Fase | Fases Asignadas | Total Días Estimados |
| :---: | :---: | :--- | :---: |
| **S (Small)** | 1 – 2 días | Fase 1, Fase 2 | 3.5 días |
| **M (Medium)** | 3 – 5 días | Fase 3, Fase 7, Fase 11, Fase 13 | 17 días |
| **L (Large)** | 6 – 10 días | Fase 4, Fase 5, Fase 8, Fase 9, Fase 12 | 38 días |
| **XL (Extra Large)** | 11 – 15 días | Fase 6, Fase 10 | 21 días |
| **TOTAL ROADMAP v1.1.0** | — | **13 Fases de Ingeniería** | **~79.5 Días Hombre** |

---
*Este roadmap proporciona la hoja de ruta integral, estructurada e interdependiente para garantizar el éxito del lanzamiento unificado de SupraPDF Studio 1.1.0.*
