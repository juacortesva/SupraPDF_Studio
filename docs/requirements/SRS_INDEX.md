# Matriz de Trazabilidad y Especificación Global de Requerimientos (ISO/IEC/IEEE 29148)

**Producto:** SupraPDF Studio  
**Versión de Línea Base:** 1.0.3 Verdant  
**Estándar Aplicado:** ISO/IEC/IEEE 29148:2018 (Systems and software engineering — Life cycle processes — Requirements engineering)  
**Alcance:** Suite de Escritorio Windows x64 (100% Offline / Air-Gapped)  
**Fecha de Publicación:** Octubre 2026  
**Responsable Técnico:** Senior Software Engineer & Technical Writer (`juacortesva@unal.edu.co`)  

---

## 1. Visión General de la Especificación

Este índice consolida la **Matriz de Trazabilidad Global** de SupraPDF Studio, desglosando la totalidad de capacidades funcionales, de sistema y no funcionales en especificaciones atómicas e independientes. Cada requerimiento formal documenta su lógica de negocio, manejo de excepciones, criterios de aceptación en formato BDD (Given-When-Then) y trazabilidad bidireccional hacia las clases del código fuente.

---

## 2. Índice de Requerimientos Funcionales (`functional/`)

### Panel 0: Inicio y Dashboard Principal (Home)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-001** | Saludo Dinámico Horario con Extracción Nativa Win32 | Must | Verificado | [RF-001](functional/RF-001-dynamic-win32-greeting.md) | `core/config.py`, `ui/panels/home_panel.py` |
| **RF-002** | Rotación de Frases Inspiradoras Localizadas (Splash Quotes) | Should | Verificado | [RF-002](functional/RF-002-splash-quotes-i18n.md) | `core/i18n.py`, `ui/panels/home_panel.py` |
| **RF-003** | Cuadrícula de Lanzadores Rápidos a Módulos Documentales | Must | Verificado | [RF-003](functional/RF-003-home-module-launchers.md) | `ui/panels/home_panel.py`, `ui/sidebar.py` |
| **RF-004** | Acceso Rápido al Historial de Archivos Recientes | Should | Verificado | [RF-004](functional/RF-004-recent-files-quick-access.md) | `core/history_repository.py`, `ui/panels/home_panel.py` |

### Panel 1: Fusión y Unión de Documentos (Merge)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-010** | Fusión Secuencial con Normalización de Esquemas | Must | Verificado | [RF-010](functional/RF-010-merge-pipeline.md) | `core/merger.py`, `ui/panels/merge_panel.py` |
| **RF-011** | Tabla Interactiva con Reordenamiento y Drag & Drop | Must | Verificado | [RF-011](functional/RF-011-merge-drag-drop-reorder.md) | `ui/panels/merge_panel.py`, `ui/drop_zone.py` |
| **RF-012** | Flujo de Transferencia y Continuidad (Handover Flow) | Should | Verificado | [RF-012](functional/RF-012-merge-handover-flow.md) | `core/pipeline_manager.py`, `ui/progress_panel.py` |

### Panel 2: Particionado y Extracción (Split)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-020** | Extracción y Particionado por Rangos Arbitrarios | Must | Verificado | [RF-020](functional/RF-020-split-arbitrary-ranges.md) | `core/splitter.py`, `ui/panels/split_panel.py` |
| **RF-021** | Partición Automatizada en Lotes Fijos de Páginas | Should | Verificado | [RF-021](functional/RF-021-split-fixed-batches.md) | `core/splitter.py`, `ui/panels/split_panel.py` |
| **RF-022** | Extracción en Ráfaga de Páginas Individuales (Burst) | Should | Verificado | [RF-022](functional/RF-022-split-single-burst.md) | `core/splitter.py`, `ui/panels/split_panel.py` |

### Panel 3: Compresión y Optimización de Archivos (Compress)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-030** | Optimización y Compresión por Presets Calibrados | Must | Verificado | [RF-030](functional/RF-030-compress-presets.md) | `core/compressor.py`, `ui/panels/compress_panel.py` |
| **RF-031** | Control Manual Avanzado de DPI y Calidad JPEG | Could | Verificado | [RF-031](functional/RF-031-compress-manual-dpi-quality.md) | `core/compressor.py`, `ui/panels/compress_panel.py` |
| **RF-032** | Telemetría y Métricas Locales de Ahorro de Disco | Should | Verificado | [RF-032](functional/RF-032-compress-delta-telemetry.md) | `core/history_repository.py`, `ui/panels/compress_panel.py` |

### Panel 4: Suite de Cifrado, Protección y Rescate (Security)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-040** | Cifrado Criptográfico Militar AES-256 (Roles Usuario/Owner) | Must | Verificado | [RF-040](functional/RF-040-aes256-encryption.md) | `core/security.py`, `ui/panels/security_panel.py` |
| **RF-041** | Descifrado y Remoción Definitiva de Permisos | Must | Verificado | [RF-041](functional/RF-041-pdf-decryption-unlock.md) | `core/security.py`, `ui/panels/security_panel.py` |
| **RF-042** | Estampado Vectorial de Marcas de Agua Paramétricas | Must | Verificado | [RF-042](functional/RF-042-watermark-overlay.md) | `core/watermark_engine.py`, `ui/panels/security_panel.py` |
| **RF-043** | Reconstrucción Profunda de Tablas XRef y Rescate | Must | Verificado | [RF-043](functional/RF-043-xref-structural-repair.md) | `core/pdf_repair.py`, `ui/panels/security_panel.py` |

### Panel 5: Organización y Foliado de Páginas (Organize)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-050** | Rotación Angular Selectiva y Global de Páginas | Must | Verificado | [RF-050](functional/RF-050-page-rotation.md) | `core/organizer.py`, `ui/panels/organize_panel.py` |
| **RF-051** | Supresión No Destructiva de Páginas Seleccionadas | Must | Verificado | [RF-051](functional/RF-051-page-deletion.md) | `core/organizer.py`, `ui/panels/organize_panel.py` |
| **RF-052** | Foliado Paramétrico de Expedientes (Bates Numbering) | Must | Verificado | [RF-052](functional/RF-052-parametric-bates-numbering.md) | `core/page_numberer.py`, `ui/panels/organize_panel.py` |

### Panel 6: Motor Multiformato y Conversiones (Convert)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-060** | Conversión Local de Microsoft Office a PDF | Must | Verificado | [RF-060](functional/RF-060-office-to-pdf.md) | `core/converter.py`, `ui/panels/convert_panel.py` |
| **RF-061** | Ensamblado y Empaquetado de Imágenes a PDF | Must | Verificado | [RF-061](functional/RF-061-images-to-pdf.md) | `core/converter.py`, `ui/panels/convert_panel.py` |
| **RF-062** | Conversión Vectorial de Markdown (.md) a PDF Verdant | Must | Verificado | [RF-062](functional/RF-062-markdown-to-pdf.md) | `core/converter.py`, `ui/panels/convert_panel.py` |
| **RF-063** | Extracción Estructurada de PDF a Sintaxis Markdown | Should | Verificado | [RF-063](functional/RF-063-pdf-to-markdown.md) | `core/converter.py`, `ui/panels/convert_panel.py` |
| **RF-064** | Exportación de PDF a Formatos Editables (DOCX, XLSX, IMG) | Should | Verificado | [RF-064](functional/RF-064-pdf-to-editables.md) | `core/converter.py`, `ui/panels/convert_panel.py` |

### Panel 7: Editor Visual y Visor Interactivo (Editor)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-070** | Renderizado Asíncrono de Miniaturas (`QThread`) | Must | Verificado | [RF-070](functional/RF-070-async-thumbnail-loader.md) | `core/editor.py`, `ui/panels/editor_panel.py` |
| **RF-071** | Lienzo Gráfico Interactivo de Anotación Vectorial y Layout Responsivo | Must | Verificado | [RF-071](functional/RF-071-interactive-vector-canvas.md) | `core/editor.py`, `ui/panels/editor_panel.py` |
| **RF-072** | Navegación por Lienzo con Zoom Suave y Exportación Aplanada | Must | Verificado | [RF-072](functional/RF-072-viewport-zoom-navigation.md) | `core/editor.py`, `ui/panels/editor_panel.py` |

### Panel 8: Auditoría y Trazabilidad Local (History)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-080** | Registro de Auditoría Transaccional en SQLite Local | Must | Verificado | [RF-080](functional/RF-080-sqlite-audit-trail.md) | `core/history_repository.py`, `ui/panels/history_panel.py` |
| **RF-081** | Búsqueda Reactiva, Filtrado por Herramientas y Purga | Should | Verificado | [RF-081](functional/RF-081-history-filtering-purge.md) | `core/history_repository.py`, `ui/panels/history_panel.py` |

### Panel 9: Asistente IA Conversacional y Auditoría Forense (AI Assistant)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-090** | Motor Determinista NLU en 6 Idiomas 100% Offline | Must | Verificado | [RF-090](functional/RF-090-local-nlu-parser.md) | `core/nlu_engine.py`, `ui/panels/ai_chat_panel.py` |
| **RF-091** | Detección de Parámetros Faltantes y Diálogos Clarificadores | Must | Verificado | [RF-091](functional/RF-091-interactive-clarification-dialogs.md) | `core/nlu_agent.py`, `ui/panels/ai_chat_panel.py` |
| **RF-092** | Auditoría Forense y Detección de Microtexto Oculto | Should | Verificado | [RF-092](functional/RF-092-pdf-forensic-inspector.md) | `core/pdf_inspector.py`, `ui/panels/ai_chat_panel.py` |

### Panel 10: Preferencias y Configuración Central (Settings)
| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RF-100** | Conmutación Reactiva de Idioma en Caliente (Hot-Reload) | Must | Verificado | [RF-100](functional/RF-100-hot-language-switching.md) | `core/i18n.py`, `ui/panels/settings_panel.py` |
| **RF-101** | Motor Dinámico de Temas con Cumplimiento WCAG AA | Must | Verificado | [RF-101](functional/RF-101-theme-engine-wcag.md) | `utils/theme.py`, `ui/panels/settings_panel.py` |
| **RF-102** | Gestión Centralizada de Directorios de Salida y Aislamiento de Flujos | Must | Verificado | [RF-102](functional/RF-102-output-directory-management.md) | `core/settings_manager.py`, `ui/panels/settings_panel.py`, `utils/helpers.py` |

---

## 3. Índice de Requerimientos de Sistema (`system/`)

| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **SYS-001** | Ventana Frameless Fluent con Soporte Windows Aero Snap y Escalado High-DPI | Must | Verificado | [SYS-001](system/SYS-001-win32-frameless-aero-snap.md) | `ui/main_window.py`, `utils/win32_frameless.py` |
| **SYS-002** | Integración Nativa con Barra de Tareas (COM JumpList) | Should | Verificado | [SYS-002](system/SYS-002-windows-jumplist-com.md) | `core/jumplist.py`, `main.py` |

---

## 4. Índice de Requerimientos No Funcionales (`non-functional/`)

| Código ID | Título del Requerimiento | Prioridad | Estado | Enlace al Documento | Componente Código Principal |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **RNF-001** | Aislamiento Total Fuera de Red y Cero Telemetría | Must | Verificado | [RNF-001](non-functional/RNF-001-air-gapped-isolation.md) | Todo el código base / Red nula |
| **RNF-002** | Procesamiento en Memoria Volátil y Saneamiento | Must | Verificado | [RNF-002](non-functional/RNF-002-volatile-memory-processing.md) | `core/worker.py`, `core/security.py` |
| **RNF-003** | Empaquetado Binario Onedir y Distribución LZMA2 Ultra | Must | Verificado | [RNF-003](non-functional/RNF-003-binary-packaging-lzma2.md) | `SupraPDF_Studio.spec`, `installer/setup.iss` |

---

## 5. Resumen de Cobertura y Métricas de Ingeniería

- **Total de Requerimientos Atómicos Especificados:** 41 Requerimientos.
  - **Requerimientos Funcionales:** 36 Requerimientos (distribuidos en 11 paneles de usuario).
  - **Requerimientos de Sistema e Integración SO:** 2 Requerimientos.
  - **Requerimientos No Funcionales de Arquitectura:** 3 Requerimientos.
- **Distribución MoSCoW:**
  - **Must Have:** 30 (73.2%) — Núcleo fundamental y de seguridad.
  - **Should Have:** 10 (24.4%) — Productividad avanzada y ergonomía.
  - **Could Have:** 1 (2.4%) — Ajustes manuales hiperparamétricos.
- **Estado de Implementación:** 100% Implementado y Verificado en la versión 1.0.3 Verdant.
- **Plantilla Oficial Aplicada:** [TEMPLATE.md](TEMPLATE.md) (ISO/IEC/IEEE 29148).
