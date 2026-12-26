# Roadmap de Desarrollo — SupraPDF Studio

Este documento establece el mapa de evolución técnica y estratégica de **SupraPDF Studio**, consolidando los logros de ingeniería completados y definiendo los objetivos de los próximos lanzamientos mayores y menores.

> **Convención de nombres clave por dígito `MINOR`:**
> - `1.0.x` = **Verdant**
> - `1.1.x` = **Onyx**
> - `1.2.0+` = Nuevo nombre clave (por definir)

---

## 1. Cronograma de Hitos y Versiones

| Versión | Nombre Clave | Estado | Enfoque Principal |
| :--- | :--- | :--- | :--- |
| **v1.0.0** | Verdant | **Completado (100%)** | Lanzamiento inicial 100% Offline con 10 herramientas base y asistencia NLU. |
| **v1.0.1** | Verdant | **Completado (100%)** | Paridad funcional, saludo nativo Win32, i18n inicial en 6 idiomas y ADRs formales. |
| **v1.0.2** | Verdant | **Completado (100%)** | Geometría responsiva, permisos HKA en instalador Inno Setup y Win32 JumpList. |
| **v1.0.3** | Verdant Mainline | **Completado (100%)** | Hotfix de producción: Hit-testing High-DPI en portátiles, selectores seguros y editor 768p. |
| **v1.1.0** | **Onyx (2026)** | **Completado (100%)** | **Evolución mayor integral:** Visor nativo, Extracción lossless, Reparación PDF de 1er nivel, i18n total en 6 idiomas, Herramientas Recientes dinámicas y paleta Onyx. |
| **v1.1.1** | **Onyx (Oleada A)** | **Completado (100% — publicado, 25/12/2026)** | Migración legal `GNU AGPL-3.0-only` (`ADR-023`), estabilidad de rotación y `QPdfSearchModel` en `ViewerPanel` (`#13`), adjuntos acumulativos en `AIChatPanel` (`#15`), `Recent Activity` + `utils/tool_catalog.py` + `QMessageBox` en tema claro (`#17`), limpieza de Tesseract (`284 passed, 0 failed`), release `Latest`, web `https://suprapdf.studio` y WinGet PR `#517605`. |
| **v1.1.2** | Onyx (Oleada B) | *Planificado (Corto plazo)* | Bugs, UX rápida y estética (`#1`, `#2`, `#3`, `#4`, `#5`, `#6`, `#7`, `#14`, `#16`), bloqueo de rueda en `QComboBox`, burbuja de bienvenida en `AIChatPanel`, limpieza de strings obsoletos de Tesseract e i18n pendiente, y seguimiento a WinGet PR `#517605`. |
| **v1.2.0** | *(por definir)* | *Planificado (Mediano plazo)* | Refactor de Visor/Editor y Organizar PDF (`#8`, `#9`, `#10`, `#11`, `#12`, `#20`) y evolución de capacidades core (OCR offline, PAdES, Desktop Search, PDF/A). |
| **Largo plazo** | — | *Evaluación estratégica* | Evaluar reescribir la app en otro lenguaje para optimizar rendimiento (`#19`). |
| **v2.0.0** | — | *Futuro* | Motor híbrido de maquetación avanzada, sincronización P2P local cifrada y plugins offline sandboxed. |

---

## 2. Hito Mayor: v1.1.0 "Onyx" (2026) — 100% Completado

El ciclo de desarrollo de **SupraPDF Studio 1.1.0 Onyx** ha sido ejecutado satisfactoriamente en su totalidad, superando las 13 fases de ingeniería del plan maestro y alcanzando **264 pruebas automatizadas con un 100% de éxito**.

### Resumen de Metas Alcanzadas:
- [x] **Módulo de Extracción de Imágenes Lossless (`ImageExtractorPanel`):** Extracción directa de streams XObjects y compresión ZIP sin recompresión destructiva.
- [x] **Módulo Dedicado de Reparación (`RepairPanel`):** Promoción a panel de primer nivel con reconstrucción física de tablas xref y flujos de contenido corruptos.
- [x] **Visor PDF Nativo Vectorial (`ViewerPanel`):** Integración con `QPdfView`, modos de página, miniaturas y búsqueda integrada.
- [x] **Internacionalización y Reactividad Hexagonal (6 Idiomas):** Paridad simétrica al 100% en ES, EN, FR, PT, RU y ZH, con barrido total de cadenas quemadas en la interfaz.
- [x] **Diálogo de Primer Inicio Frameless (`FirstRunDialog`):** Selector de idioma y tema interactivo antes de cargar la sesión principal.
- [x] **Herramientas Recientes Dinámicas en Home:** Rastreador FIFO de las últimas 5 herramientas utilizadas con tarjetas interactivas y tematizadas.
- [x] **Pestaña de Metadatos Documentales (`MetadataPanel`):** Inspección exhaustiva y purga forense de propiedades confidenciales.
- [x] **Comparador Visual de PDFs (`ComparePanel`):** Detección lado a lado de discrepancias visuales y estructurales.
- [x] **Editor Visual Enriquecido (`VisualEditorPanel`):** Firmas manuscritas con remoción de fondo blanco, sellos y formas vectoriales.
- [x] **Confinamiento Seguro de Funciones Beta:** Feature flag `enable_beta_features` para aislar herramientas preliminares como OCR.
- [x] **Diseño Visual Onyx:** Paleta de grafito neutro y obsidiana con acentos esmeralda y cero dependencias de servicios externos.

---

## 3. Checklist Completo Conciliado (20 Ítems Originales + Hallazgos `v1.1.1`)

### 3.1 Completados en Oleada A (`v1.1.1 "Onyx"`, 25 de Diciembre de 2026)
- [x] **#13** Múltiples rotaciones en el Visor PDF (`Permission denied` / handle de archivo temporal / warning `QPdfSearchModel`).
- [x] **#15** Adjuntos acumulativos en `AIChatPanel` con deduplicación y eliminación individual tipo Gmail *(revisar en backlog si aplica en otras herramientas)*.
- [x] **#17** `Recent Activity` en `HomePanel` alineado con `HistoryRepository` + `utils/tool_catalog.py` + contraste `QMessageBox` en tema claro.
- [x] **#18** Auditoría y migración legal de librerías, binarios y recursos (migrado de MIT a **`GNU AGPL-3.0-only`**, `THIRD_PARTY_NOTICES.md`, `PRIVACY.md`).

### 3.2 Pendientes — Corto Plazo (Oleada B / `v1.1.2` — Bugs, UX rápida y estética)
- [ ] **#1** Impresión directa desde el Visor PDF (integración con `QtPrintSupport`).
- [ ] **#2** Color de página en miniaturas del visor (evitar que se vean oscuras/negras y bloqueo en hilo de UI en `ui/panels/viewer_panel.py:1069-1080`).
- [ ] **#3** Carpeta predeterminada de entrada en Settings (aparte de la de salida).
- [ ] **#4** Controles de deslizamiento/flechas del Visual Editor (*Canvas / Watermark / Signature*).
- [ ] **#5** Mover ajustes de conversión JPG → PDF desde *Settings* a su propia herramienta.
- [ ] **#6** Menú `...more` en `Continue processing in...` (dejar fuera solo las 5 más recientes).
- [ ] **#7** Evitar sobrescritura de archivos (sufijo automático `(1)`, `(2)`, ... en todas las herramientas: `utils/helpers.py:46-52`, `metadata_panel.py`, `header_footer_dialog.py`, `image_converter.py`).
- [ ] **#14** Estética en `Split PDF` e `History` (franjas de color, botones/flechas sin estilo en `ui/panels/split_panel.py:119-134`, título casi invisible `#64748B`, columna numérica sin encabezado, corte inferior/scroll anidado y mezcla de idiomas PT/EN/ES; completar i18n en `ui/panels/history_panel.py`, `ui/panels/progress_panel.py:300-313` y `ui/panels/ai_chat_panel.py:1712-1719`).
- [ ] **#16** Contraer/mostrar panel lateral de Chats en *AI Assistant* (`_toggle_threads_panel`).
- [ ] **Extra registrado:** Deshabilitar cambio accidental de valor con la rueda del ratón en `QComboBox` (y validar que no quede rezago de tema en la burbuja de bienvenida de `AIChatPanel`).
- [ ] **Extra ecosistema:** Seguimiento al merge del PR `#517605` en `microsoft/winget-pkgs` (`JuanCortes.SupraPDFStudio` v1.1.1, `License: AGPL-3.0`).
- [ ] **Limpieza residual de Tesseract:** Actualizar strings obsoletos en `ui/panels/viewer_panel.py:1131` y `core/tools/pdf_image_tools.py:148`.

### 3.3 Pendientes — Mediano Plazo (Refactor de Visor/Editor y Organizar PDF)
- [ ] **#8** Rediseñar Organizar PDF (drag-and-drop visual para mover y eliminar páginas).
- [ ] **#9** Zoom real con touchpad en Visor PDF y Visual Editor desde el inicio (sin tocar primero un botón de zoom; `ui/panels/viewer_panel.py:1194-1212` y `ui/panels/editor_panel.py:2079-2083, 2118-2130`).
- [ ] **#10** Unificar "Visor PDF" y "Editor Visual" en un solo módulo **"Visor & Editor"**.
- [ ] **#11** Cinta simplificada con botón *Editar* en la vista unificada.
- [ ] **#12** Reducir/compactar interfaz del Visual Editor (evitar scroll vertical y recortes de cabecera/laterales).
- [ ] **#20** Selector de 3 colores para temas (tipo Antigravity: fondo, letra y acento/énfasis).

#### Capacidades core planificadas (`v1.2.0`)
- [ ] **Maduración del Motor de OCR 100% Offline:**
  - Optimización de segmentación por columnas y bloques de lectura en documentos con maquetación compleja sin requerir Language Packs externos.
  - Generación de capas de texto invisible incrustadas directamente en el PDF escaneado (PDF/A searchable).
- [ ] **Firmas Digitales Criptográficas PAdES (X.509):**
  - Firma documental digital mediante certificados de clave pública locales (`.pfx` / `.p12`) y validación de sellos de tiempo locales.
- [ ] **Indexación y Búsqueda en Lotes (Desktop Search):**
  - Motor de búsqueda local ultrarrápido sobre colecciones de PDFs en carpetas del usuario con índice invertido en SQLite FTS5.
- [ ] **Conversión Avanzada a Formato PDF/A:**
  - Preservación a largo plazo con validación de conformidad PDF/A-1b y PDF/A-2b para archivo legal.

### 3.4 Pendientes — Largo Plazo / Evaluación Estratégica
- [ ] **#19** Evaluar reescribir la app en otro lenguaje para optimizar rendimiento.

### Fuera de alcance por ahora
- OCR en beta y sufijos `_OCR_OCR...`.

---

## 4. Visión de Futuro: v2.0.0

- [ ] **Arquitectura de Plugins Offline Aislados:**
  - API de extensiones para permitir a la comunidad incorporar nuevos procesadores de documentos en entornos protegidos (sandbox local).
- [ ] **Sincronización P2P Cifrada Local (Air-Gapped Sync):**
  - Transferencia segura de documentos procesados entre equipos de la misma red de área local (LAN) sin tocar internet.
- [ ] **Soporte Multiplataforma (Linux / macOS):**
  - Desacoplamiento de las llamadas nativas Win32 hacia abstracciones POSIX nativas conservando PySide6.
