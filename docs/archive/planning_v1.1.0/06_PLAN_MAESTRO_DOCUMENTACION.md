# Plan Maestro de Documentación Técnica y de Usuario — SupraPDF Studio 1.1.0
**Documento:** Entregable 6 — Estrategia de Documentación y Mantenimiento del Conocimiento  
**Versión de Destino:** 1.1.0  
**Estándar Aplicado:** ISO/IEC/IEEE 26511 / 26515 / 29148  
**Línea Base Documental:** Repositorio v1.0.3 (`docs/`, raíz del proyecto)  

---

## 1. Inventario y Auditoría de la Documentación Existente (v1.0.3)

| Archivo / Ruta Actual | Estado Auditado | Decisión v1.1.0 | Justificación Técnica |
| :--- | :---: | :---: | :--- |
| `README.md` | Actualizado v1.0.3 | **Actualizar en Fase 13** | Reflejar nuevas capacidades (OCR, Visor nativo, Comparador, RAG local). |
| `CONTRIBUTING.md` | Vigente v1.0.3 | **Actualizar en Fase 1** | Añadir flujo de ramas temáticas y convenciones de commits semánticos. |
| `SECURITY.md` | Vigente v1.0.3 | **Conservar** | Las políticas de reporte de vulnerabilidades y canal seguro siguen vigentes. |
| `PRIVACY.md` / `TERMS_AND_PRIVACY.md` | Vigente v1.0.3 | **Conservar / Ajustar** | Reafirmar garantías 100% offline para OCR y procesamiento de IA local. |
| `LICENSE` | Vigente (EULA) | **Conservar** | Licencia Personal Gratuita con protección de código fuente. |
| `docs/PROJECT_STATE_SCAN.md` | Auditado v1.0.3 | **Actualizar en Fase 13** | Actualizar la radiografía con las 21 áreas de la versión 1.1.0. |
| `docs/DEVELOPMENT.md` | Vigente v1.0.3 | **Actualizar en Fase 1** | Incorporar requisitos de Python 3.11, dependencias de IA y pruebas pytest. |
| `docs/ENTERPRISE_SPEC.md` | Vigente v1.0.1 | **Conservar** | Especificación histórica de arquitectura de aislamiento empresarial. |
| `docs/requirements/srs.md` | Vigente v1.0.3 | **Actualizar en Fase 2** | Integrar el inventario maestro F01-F21 en la especificación global. |
| `docs/requirements/SRS_INDEX.md` | Vigente v1.0.3 | **Actualizar en Fase 2** | Añadir nuevos identificadores funcionales (RF-110 a RF-128). |
| `docs/requirements/functional/*.md` | Vigentes v1.0.3 | **Conservar y Ampliar** | Conservar RF-001 a RF-102 y redactar las fichas para las nuevas capacidades. |
| `docs/adr/ADR-001-*.md` a `ADR-007-*.md` | Aceptados | **Conservar Intactos** | Preservar el linaje y memoria histórica de decisiones de la v1.0.0 a v1.0.3. |
| `docs/adr/ADR-008-*.md` a `ADR-022-*.md` | Nuevos (Propuesto)| **Gestionar en Fases 2-13** | Nuevas decisiones atómicas para v1.1.0. |
| `docs/architecture/c4_model.md` | Vigente v1.0.3 | **Actualizar en Fase 3** | Incorporar `ToolRegistry`, nuevo Visor, Comparador y servicios RAG. |
| `docs/architecture/data_flow.md` | Vigente v1.0.3 | **Actualizar en Fase 6** | Añadir flujo de ejecución DAG multitarea y gestión de temporales. |
| `docs/architecture/nlu_pipeline.md` | Vigente v1.0.3 | **Actualizar en Fase 5** | Incorporar pipeline de POS Tagging en 6 idiomas y traducción offline. |

---

## 2. Plan Estructurado por Áreas de Documentación (Secciones 8.1 a 8.6)

### 8.1 Especificación de Requisitos (ISO/IEC/IEEE 29148)
- **Propósito:** Mantener la matriz formal de requerimientos de software con trazabilidad bidireccional estricta hacia el código fuente y las pruebas.
- **Archivos impactados:**
  - `docs/requirements/srs.md` (Documento maestro consolidado).
  - `docs/requirements/SRS_INDEX.md` (Matriz de trazabilidad y estados).
  - `docs/requirements/functional/RF-110-pos-linguistic-analysis.md` (Nuevo).
  - `docs/requirements/functional/RF-111-bidirectional-images-pdf.md` (Nuevo).
  - `docs/requirements/functional/RF-112-transversal-page-geometry.md` (Nuevo).
  - `docs/requirements/functional/RF-114-advanced-signatures-pad.md` (Nuevo).
  - `docs/requirements/functional/RF-115-extended-vector-editor.md` (Nuevo).
  - `docs/requirements/functional/RF-116-offline-neural-translation.md` (Nuevo).
  - `docs/requirements/functional/RF-117-high-fidelity-ocr.md` (Nuevo).
  - `docs/requirements/functional/RF-120-chat-persistent-memory.md` (Nuevo).
  - `docs/requirements/functional/RF-122-tool-registry-contract.md` (Nuevo).
  - `docs/requirements/functional/RF-124-pdf-comparator.md` (Nuevo).
  - `docs/requirements/functional/RF-125-pdf-metadata-forensic.md` (Nuevo).
  - `docs/requirements/functional/RF-126-multitask-dag-orchestrator.md` (Nuevo).
  - `docs/requirements/functional/RF-127-document-qa-rag-citations.md` (Nuevo).
  - `docs/requirements/functional/RF-128-native-pdf-viewer.md` (Nuevo).
- **Fase de actualización:** Fase 2 (Congelamiento formal) y Fases 3 a 10 (Aprobación de cada módulo).
- **Rol responsable:** Ingeniero de Requisitos y Arquitecto de Software.

### 8.2 Arquitectura y Registros de Decisiones (ADRs)
- **Propósito:** Documentar el diseño de alto nivel (C4 Model), flujos de datos y todas las decisiones atómicas con sus alternativas evaluadas en 16 puntos.
- **Archivos impactados:**
  - `docs/architecture/c4_model.md`: Diagramas de Contexto, Contenedores y Componentes actualizados con los nuevos paneles y motores.
  - `docs/architecture/data_flow.md`: Flujo de ejecución del orquestador multitarea DAG, generación de archivos intermedios y limpieza.
  - `docs/architecture/nlu_pipeline.md`: Flujo del analizador de lenguaje natural, tokenización, POS Tagging en 6 idiomas y desambiguación.
  - `docs/adr/ADR-008-*.md` a `ADR-022-*.md`: Actualización del campo `Estado` de `Propuesto` a `Aceptado` conforme el usuario seleccione cada alternativa.
- **Fase de actualización:** Fases 2, 3, 5, 6 y 13.
- **Rol responsable:** Arquitecto de Software.

### 8.3 Planificación, Riesgos y Seguimiento del Proyecto
- **Propósito:** Proporcionar visibilidad continua sobre el estado del proyecto, el cumplimiento de las 13 fases del roadmap y la mitigación de riesgos técnicos.
- **Archivos impactados:**
  - `docs/planning_v1.1.0/05_ROADMAP_INTEGRAL_v1.1.0.md`: Actualización del avance y evidencias de entrada/salida de cada fase.
  - `docs/PROJECT_STATE_SCAN.md`: Radiografía exhaustiva actualizada al finalizar la versión 1.1.0.
  - `docs/planning_v1.1.0/09_MATRIZ_TRAZABILIDAD_COMPLETA.md`: Verificación de cero requisitos huérfanos y cero ADRs desconectados.
- **Fase de actualización:** Al cierre de cada una de las 13 fases.
- **Rol responsable:** Líder Técnico y Gestor de Riesgos.

### 8.4 Calidad, Métricas y Certificación de Pruebas
- **Propósito:** Registrar formalmente la estrategia de pruebas, los umbrales cuantitativos de precisión (OCR, NLP, traducción), la telemetría de arranque y la auditoría de licencias de dependencias.
- **Archivos impactados:**
  - `docs/planning_v1.1.0/07_PLAN_CALIDAD_PRUEBAS_Y_METRICAS.md`: Plan maestro de QA, resultados de pruebas automatizadas y protocolo de benchmarks.
  - `tests/README.md` (Nuevo): Guía para ejecutar la suite de pruebas con `pytest` y generar reportes de cobertura.
- **Fase de actualización:** Fase 1 (Diseño), Fases 4 a 10 (Métricas específicas) y Fase 12 (Certificación final).
- **Rol responsable:** Especialista QA y Auditor de Seguridad.

### 8.5 Guías Técnicas, de Usuario y Avisos Legales
- **Propósito:** Dotar al usuario final y a los desarrolladores de guías claras para utilizar las nuevas funciones y entender las implicaciones legales de cada operación.
- **Archivos impactados:**
  - `docs/DEVELOPMENT.md`: Guía de configuración del entorno de desarrollo, instalación de modelos locales y compilación con PyInstaller.
  - `docs/USER_GUIDE.md` (Nuevo): Manual completo de usuario con capturas de pantalla, atajos de teclado y ejemplos de comandos para el Asistente IA.
  - `docs/LEGAL_NOTICES.md` (Nuevo): Distinción legal y técnica explícita entre **firma visual/rúbrica gráfica** y **firma digital criptográfica (PAdES/X.509)**, advirtiendo sobre su valor probatorio según la jurisdicción.
- **Fase de actualización:** Fases 8, 11 y 13.
- **Rol responsable:** Redactor Técnico (Technical Writer) y Especialista UX.

### 8.6 CHANGELOG, Notas de Versión y Proceso de Release
- **Propósito:** Registrar de forma inmutable el historial de cambios semánticos, las novedades visibles para el usuario y el protocolo de empaquetado del lanzamiento oficial.
- **Archivos impactados:**
  - `CHANGELOG.md`: Registro semántico siguiendo el estándar Keep a Changelog (Secciones: Added, Changed, Deprecated, Removed, Fixed, Security).
  - `docs/RELEASE_NOTES_v1.1.0.md` (Nuevo): Novedades oficiales del lanzamiento 1.1.0, tabla de hashes criptográficos SHA-256 de los binarios, instrucciones de instalación y agradecimientos.
  - `installer/setup.iss`: Metadatos de versión `1.1.0`, codename y enlaces de soporte.
- **Fase de actualización:** Fase 13 (Cierre de Release).
- **Rol responsable:** Líder de Release y Especialista Git/GitHub.

---

## 3. Matriz de Roles y Responsabilidades Documentales

| Documento / Artefacto | Rol Primario | Rol Revisor | Frecuencia de Actualización |
| :--- | :--- | :--- | :---: |
| **SRS ISO 29148 y Fichas RF** | Ingeniero de Requisitos | Arquitecto de Software | Por cada fase funcional |
| **ADRs y C4 Architecture** | Arquitecto de Software | Líder Técnico | En cada decisión técnica |
| **Roadmap y Trazabilidad** | Gestor de Riesgos / PM | Líder Técnico | Semanal / Por fase |
| **Plan de Calidad y Métricas** | Especialista QA | Desarrollador Módulo | Al validar cada pasarela |
| **Manual de Usuario y Legal** | Redactor Técnico | Especialista UX / Legal | En Fases 8, 11 y 13 |
| **Release Notes y CHANGELOG** | Líder de Release | Todo el Equipo | Hito de congelación final |

---
*Este plan garantiza que la documentación técnica y de usuario evolucione de forma sincronizada con el código fuente, sin dejar lagunas de conocimiento ni artefactos desactualizados.*
