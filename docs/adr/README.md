# Índice Maestro de Registros de Decisiones de Arquitectura (ADRs)

**Repositorio:** SupraPDF Studio (`v1.1.2 Onyx`)  
**Rango vigente:** `ADR-001` a `ADR-033` (33 decisiones registradas, numeración única sin colisiones)  
**Convención de nombres:** `ADR-NNN-kebab-case.md` (ver [`docs/CODE_STYLE.md`](../CODE_STYLE.md))

---

## 1. Catálogo Completo (`ADR-001` a `ADR-033`)

| ID | Título | Fecha | Estado | Archivo |
| :--- | :--- | :---: | :--- | :--- |
| **ADR-001** | Selección de PySide6 con Ventana Frameless Fluent Personalizada | 2026-10-20 | Accepted | [ADR-001-pyside6-frameless-ui.md](ADR-001-pyside6-frameless-ui.md) |
| **ADR-002** | Motor de Lenguaje Natural Offline Basado en Reglas Locales | 2026-10-20 | Accepted | [ADR-002-offline-local-nlu.md](ADR-002-offline-local-nlu.md) |
| **ADR-003** | Empaquetado y Distribución Nativa en Windows mediante Inno Setup y PyInstaller | 2026-10-20 | Superseded partially by [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) *(suite legal `LICENSE_*.txt` y ping instalador)* | [ADR-003-inno-setup-distribution.md](ADR-003-inno-setup-distribution.md) |
| **ADR-004** | Almacenamiento Desacoplado en JSON Local con `SettingsManager` Singleton | 2026-10-20 | Accepted | [ADR-004-json-persistent-settings.md](ADR-004-json-persistent-settings.md) |
| **ADR-005** | Integración Nativa con Windows JumpList mediante Interfaces COM y ShellLink | 2026-10-20 | Accepted | [ADR-005-win32-jumplist-com-integration.md](ADR-005-win32-jumplist-com-integration.md) |
| **ADR-006** | Marco Reactivo de Internacionalización (i18n) en 6 Idiomas con Fallback Jerárquico | 2026-10-20 | Accepted *(evolucionado en [ADR-033](ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md))* | [ADR-006-reactive-i18n-framework.md](ADR-006-reactive-i18n-framework.md) |
| **ADR-007** | Arquitectura del Panel de Inicio (Home Dashboard) con Acceso Rápido y Resunción de Tareas | 2026-10-20 | Accepted | [ADR-007-home-dashboard-architecture.md](ADR-007-home-dashboard-architecture.md) |
| **ADR-008** | Selección del Motor de Reconocimiento Óptico de Caracteres (OCR) 100% Offline | 2026-10-25 | Superseded partially by [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) y [ADR-030](ADR-030-confinamiento-windows-ocr-feature-flag-beta.md) | [ADR-008-motor-ocr-offline.md](ADR-008-motor-ocr-offline.md) |
| **ADR-009** | Motor de Análisis Morfosintáctico y Clasificación Gramatical en 6 Idiomas | 2026-10-25 | Superseded partially by [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) *(licencia)* | [ADR-009-motor-analisis-linguistico-6-idiomas.md](ADR-009-motor-analisis-linguistico-6-idiomas.md) |
| **ADR-010** | Motor de Traducción Documental 100% Offline y Segmentación Inteligente | 2026-10-25 | Superseded by [ADR-029](ADR-029-deprecacion-purga-traduccion-bilingue.md) *(purga del lector bilingüe)* | [ADR-010-motor-traduccion-offline.md](ADR-010-motor-traduccion-offline.md) |
| **ADR-011** | Arquitectura del Visor PDF Nativo Integrado | 2026-10-25 | Accepted | [ADR-011-arquitectura-visor-pdf-nativo.md](ADR-011-arquitectura-visor-pdf-nativo.md) |
| **ADR-012** | Motor de Comparación de Documentos PDF (Visual, Textual y Estructural) | 2026-10-25 | Accepted | [ADR-012-motor-comparacion-pdf.md](ADR-012-motor-comparacion-pdf.md) |
| **ADR-013** | Arquitectura RAG Local y Asistente Documental con Citas de Página | 2026-10-25 | Accepted | [ADR-013-asistente-rag-qa-local-citas.md](ADR-013-asistente-rag-qa-local-citas.md) |
| **ADR-014** | Arquitectura del Catálogo Unificado de Herramientas (`ToolRegistry`) y Orquestador Multitarea | 2026-10-25 | Accepted | [ADR-014-catalogo-herramientas-orquestador.md](ADR-014-catalogo-herramientas-orquestador.md) |
| **ADR-015** | Persistencia y Aislamiento de Memoria Conversacional del Asistente IA (`history.db` + FTS5) | 2026-10-25 | Accepted | [ADR-015-persistencia-memoria-conversacional.md](ADR-015-persistencia-memoria-conversacional.md) |
| **ADR-016** | Manipulación, Redacción y Operaciones Nativas sobre Contenido PDF | 2026-10-25 | Accepted | [ADR-016-manipulacion-contenido-pdf.md](ADR-016-manipulacion-contenido-pdf.md) |
| **ADR-017** | Arquitectura de Ampliación del Editor Visual, Formas Geométricas Avanzadas y Firmas | 2026-10-25 | Accepted | [ADR-017-ampliacion-editor-visual-firmas.md](ADR-017-ampliacion-editor-visual-firmas.md) |
| **ADR-018** | Arquitectura de la Pestaña Dedicada de Metadatos PDF e Inspección Forense | 2026-10-25 | Superseded partially by [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) *(licencia)* | [ADR-018-arquitectura-pestana-metadatos.md](ADR-018-arquitectura-pestana-metadatos.md) |
| **ADR-019** | Conversión Bidireccional de Imágenes a PDF y Servicio Transversal de Geometría de Página | 2026-10-25 | Accepted | [ADR-019-conversion-imagenes-geometria-pagina.md](ADR-019-conversion-imagenes-geometria-pagina.md) |
| **ADR-020** | Optimización de Rendimiento, Tiempo de Arranque y Carga Perezosa (*Lazy Loading*) de Paneles | 2026-10-25 | Accepted | [ADR-020-optimizacion-arranque-lazy-loading.md](ADR-020-optimizacion-arranque-lazy-loading.md) |
| **ADR-021** | Mecanismo de Selección de Tema Visual en el Instalador y Primer Inicio | 2026-10-25 | Accepted | [ADR-021-seleccion-tema-instalador.md](ADR-021-seleccion-tema-instalador.md) |
| **ADR-022** | Gestión Estratégica del Alcance, Integración y Lanzamiento Unificado de la Versión 1.1.0 | 2026-10-25 | Accepted | [ADR-022-estrategia-alcance-integracion-v110.md](ADR-022-estrategia-alcance-integracion-v110.md) |
| **ADR-023** | Migración Integral a Licencia `GNU AGPL-3.0-only` y Transparencia del Evento Anónimo de Instalación | 2026-12-25 | Accepted | [ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) |
| **ADR-024** | Popup Flotante Vectorial `OnyxComboPopup` para `QComboBox` | 2026-12-26 | Accepted | [ADR-024-popup-vectorial-onyx-combo-popup.md](ADR-024-popup-vectorial-onyx-combo-popup.md) |
| **ADR-025** | Arquitectura 100% Offline (Air-Gapped) y Soberanía Local de Datos | 2026-10-21 | Accepted *(complementado por [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))* | [ADR-025-offline-first-architecture.md](ADR-025-offline-first-architecture.md) |
| **ADR-026** | Orquestador NLU Simbólico y Determinista Local vs. Modelos LLM Cloud | 2026-10-21 | Accepted | [ADR-026-deterministic-nlu-orchestrator.md](ADR-026-deterministic-nlu-orchestrator.md) |
| **ADR-027** | Invariante Estricto de Dominio Documental PDF | 2026-10-21 | Accepted | [ADR-027-pdf-domain-invariant.md](ADR-027-pdf-domain-invariant.md) |
| **ADR-028** | Integración Nativa con Windows Shell mediante `ctypes` y Win32 | 2026-10-21 | Accepted | [ADR-028-native-windows-integration.md](ADR-028-native-windows-integration.md) |
| **ADR-029** | Deprecación y Purga Estructural del Módulo de Traducción y Lector Bilingüe | 2026-10-26 | Accepted | [ADR-029-deprecacion-purga-traduccion-bilingue.md](ADR-029-deprecacion-purga-traduccion-bilingue.md) |
| **ADR-030** | Confinamiento del Motor Nativo Windows OCR bajo Feature Flag Experimental (`enable_beta_features`) | 2026-10-27 | Accepted | [ADR-030-confinamiento-windows-ocr-feature-flag-beta.md](ADR-030-confinamiento-windows-ocr-feature-flag-beta.md) |
| **ADR-031** | Implementación de Extracción Nativa Lossless de Imágenes | 2026-10-27 | Accepted | [ADR-031-extraccion-nativa-lossless-imagenes.md](ADR-031-extraccion-nativa-lossless-imagenes.md) |
| **ADR-032** | Promoción de «Reparar PDF» a Módulo Oficial de Primer Nivel | 2026-10-28 | Accepted | [ADR-032-promocion-reparar-pdf-modulo-primer-nivel.md](ADR-032-promocion-reparar-pdf-modulo-primer-nivel.md) |
| **ADR-033** | Arquitectura de Internacionalización Hexagonal y Reactividad en Caliente | 2026-10-28 | Accepted | [ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md](ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md) |

---

## 2. Tabla de Equivalencia Histórica (Renumeración `v1.1.2 Onyx`)

Durante el cierre documental de `v1.1.2 Onyx` se detectaron 9 pares con numeración colisionada (`ADR-001` a `ADR-009`). Se preservó el número original en el ADR más antiguo/referenciado y se renumeró el segundo mediante `git mv` para garantizar trazabilidad con commits históricos:

| Número anterior | Archivo anterior | Nuevo número | Archivo actual | Motivo de conservación del par original |
| :---: | :--- | :---: | :--- | :--- |
| `ADR-001` | `ADR-001-offline-first-architecture.md` | **ADR-025** | [ADR-025-offline-first-architecture.md](ADR-025-offline-first-architecture.md) | `ADR-001-pyside6-frameless-ui.md` es anterior (`55b44b4`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md`. |
| `ADR-002` | `ADR-002-deterministic-nlu-orchestrator.md` | **ADR-026** | [ADR-026-deterministic-nlu-orchestrator.md](ADR-026-deterministic-nlu-orchestrator.md) | `ADR-002-offline-local-nlu.md` es anterior (`55b44b4`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md`. |
| `ADR-003` | `ADR-003-pdf-domain-invariant.md` | **ADR-027** | [ADR-027-pdf-domain-invariant.md](ADR-027-pdf-domain-invariant.md) | `ADR-003-inno-setup-distribution.md` es anterior (`55b44b4`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md`. |
| `ADR-004` | `ADR-004-native-windows-integration.md` | **ADR-028** | [ADR-028-native-windows-integration.md](ADR-028-native-windows-integration.md) | `ADR-004-json-persistent-settings.md` es anterior (`55b44b4`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md`. |
| `ADR-005` | `ADR-005-deprecacion-purga-traduccion-bilingue.md` | **ADR-029** | [ADR-029-deprecacion-purga-traduccion-bilingue.md](ADR-029-deprecacion-purga-traduccion-bilingue.md) | `ADR-005-win32-jumplist-com-integration.md` es anterior (`ddb147b`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md`. |
| `ADR-006` | `ADR-006-confinamiento-windows-ocr-feature-flag-beta.md` | **ADR-030** | [ADR-030-confinamiento-windows-ocr-feature-flag-beta.md](ADR-030-confinamiento-windows-ocr-feature-flag-beta.md) | `ADR-006-reactive-i18n-framework.md` es anterior (`ddb147b`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md` y `ADR-033`. |
| `ADR-007` | `ADR-007-extraccion-nativa-lossless-imagenes.md` | **ADR-031** | [ADR-031-extraccion-nativa-lossless-imagenes.md](ADR-031-extraccion-nativa-lossless-imagenes.md) | `ADR-007-home-dashboard-architecture.md` es anterior (`ddb147b`, 2026-10-20) y referenciado en `ENTERPRISE_SPEC.md`. |
| `ADR-008` | `ADR-008-promocion-reparar-pdf-modulo-primer-nivel.md` | **ADR-032** | [ADR-032-promocion-reparar-pdf-modulo-primer-nivel.md](ADR-032-promocion-reparar-pdf-modulo-primer-nivel.md) | `ADR-008-motor-ocr-offline.md` es anterior (`82ed710`, 2026-10-24) y referenciado en `ADR-030` (`DEC-001`). |
| `ADR-009` | `ADR-009-arquitectura-i18n-hexagonal-reactividad-en-caliente.md` | **ADR-033** | [ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md](ADR-033-arquitectura-i18n-hexagonal-reactividad-en-caliente.md) | `ADR-009-motor-analisis-linguistico-6-idiomas.md` es anterior (`82ed710`, 2026-10-24, `DEC-002`). |
