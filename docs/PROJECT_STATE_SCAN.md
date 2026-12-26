# Dossier de Estado del Proyecto y Radiografía Técnica (PROJECT_STATE_SCAN)
**SupraPDF Studio — v1.1.1 "Onyx" (publicada en `master`)**  
*Fecha de auditoría:* 25 de Diciembre de 2026  
*Autor y Líder de Desarrollo:* Juan David Cortés (`juacortesva`)  
*Repositorio Oficial de Releases:* `https://github.com/juacortesva/suprapdf-studio-releases`  
*Entorno de referencia:* Windows 11 / Windows 10 (Arquitectura x86_64)  
*Versión Canónica Publicada:* `v1.1.1 Onyx` (Desktop Suite Integral — `Latest`)  
*Estado de la rama `master`:* Oleada A cerrada, compilada, publicada y sincronizada con el ecosistema (web y WinGet)

---

## 1. Estado del Proyecto y Ficha Técnica

### 1.1 Linaje Evolutivo y Estado Operativo
SupraPDF Studio ha consolidado y publicado su versión canónica de producción **`v1.1.1 "Onyx"`** (25 de diciembre de 2026), cerrando formalmente la **Oleada A** sobre la base de `v1.1.0 "Onyx"` (que completó los 13 sprints y fases del plan maestro de evolución).

La aplicación de escritorio (`SupraPDF_Studio.exe`) está concebida, desarrollada y distribuida bajo el paradigma inmutable **100% Offline (Air-Gapped)** y licencia libre **`GNU AGPL-3.0-only`** (`ADR-023`; migrada desde MIT): procesamiento estrictamente en CPU/RAM local, cero telemetría en tiempo de ejecución, cero peticiones de red hacia APIs de terceros y máxima soberanía de datos personales y corporativos. *(Únicamente el instalador de Windows envía un evento anónimo único de conteo de instalación vía GA4 Measurement Protocol; ver `PRIVACY.md`.)*

**Visibilidad de repositorios y respaldo histórico:**
- `SupraPDF_Studio` y `suprapdf-studio-releases`: **públicos**.
- `suprapdf-studio-web`: **privado** (sitio estático en Astro / Cloudflare Workers sin código fuente de la aplicación).
- Tag legado `v1.2.0`: respaldado como `legacy-privatepdf-v1.2.0`.

```
[Sprint v1.0.0 Verdant] ───► [v1.0.1 - v1.0.3 Mainline] ───► [v1.1.0 Onyx (2026)] ───► [v1.1.1 Onyx (Oleada A, 25/12/2026)]
 • 10 Paneles Base            • Estabilización Win32          • 14 Módulos + 1 Beta     • Licencia GNU AGPL-3.0-only (ADR-023)
 • Motor NLU Heurístico       • Saneamiento High-DPI          • Visor PDF Nativo        • Estabilidad Visor / QPdfSearchModel
 • Win32 JumpList COM         • Selectores Seguros            • Reparación XRef         • Home Recent Activity + tool_catalog.py
 • Temas Claro / Oscuro       • Responsividad 768p            • i18n 6 Idiomas          • Adjuntos acumulativos AIChatPanel
                                                              • Paleta Obsidiana        • Release, Web Prod y WinGet PR #517605
```

### 1.2 Ficha Técnica del Sistema

| Parámetro | Especificación Técnica v1.1.1 Onyx |
| :--- | :--- |
| **Nombre Oficial** | SupraPDF Studio |
| **Versión Canónica** | v1.1.1 |
| **Nombre Clave de Versión** | Onyx (2026) |
| **Estructura Modular** | **14 Módulos de Primer Nivel Consolidados** + **1 Módulo Experimental [BETA]** *(incluye `ComparePanel` en `ui/panels/compare_panel.py`)* |
| **Volumen de Código** | ~32.000 LOC estructuradas en `core/`, `ui/`, `utils/`, `locales/`, `docs/`, `tests/` |
| **Suite de Pruebas Automatizadas**| **284 passed, 0 failed** en cierre de Oleada A (`v1.1.1`). Baseline v1.1.0: 264 pruebas + pruebas añadidas en `test_viewer_panel.py`, `test_history_repository.py`, `test_home_recent_activity.py` y `test_chat_panel_redesign.py`. Los 2 tests obsoletos de Tesseract en `tests/ui/test_ocr_and_viewer_features.py` fueron retirados (ver §3). |
| **Filosofía de Aislamiento** | 100% Offline en la app, Cero Nube, Procesamiento en RAM Volátil, Licencia **`GNU AGPL-3.0-only`** (`ADR-023`) |
| **Framework de Interfaz** | PySide6 6.12.0 (Qt 6 para Python, LGPL-3.0) con estilo Windows 11 Fluent UI / acento Verdant Green (`#22C55E`) |
| **Motor Vectorial y Gráfico** | PyMuPDF 1.28.2 (`fitz`, AGPL-3.0), QPainter, QPdfView, QGraphicsScene / View, QtAwesome 1.4.2 |
| **Motor Criptográfico y PDF** | pikepdf 10.17.0 (MPL-2.0, QPDF 12.4.2 C++ + OpenSSL 3.6.0), PyMuPDF Crypt, hashlib, AES-256 |
| **Procesamiento de Documentos**| pdf2docx 0.5.13 (MIT), python-docx, openpyxl, xlsxwriter, python-pptx, Markdown, Pillow, img2pdf, opencv-python-headless, winsdk (Windows.Media.Ocr) |
| **Motor NLU Local** | Heurístico, determinista y multilingüe 100% en CPU (tolerancia léxica en ES, EN, FR, PT, RU, ZH) |
| **Persistencia Local** | SQLite 3 (`data/history.db`, `data/conversations.db` con FTS5), JSON estructurado (`config/`) |
| **Integración con el SO** | Win32 Frameless con Aero Snap magnético, Windows Shell COM (JumpList), WinRT / Secur32 API |
| **Empaquetado y Distribución** | PyInstaller (Standalone Onedir), Inno Setup Compiler 6+ (LZMA2 Ultra) |

---

## 2. Inventario de Módulos y Herramientas (14 Consolidadas + 1 Beta)

### 2.1 Herramientas Consolidadas de Primer Nivel (Barra Lateral y Navegación)
1. **Inicio (`HomePanel`):** Dashboard principal con saludo Win32, sección dinámica de **Herramientas Recientes (FIFO de 5 elementos)** e historial de tareas finalizadas.
2. **Asistente IA (`AIChatPanel`):** Orquestador conversacional local NLU con clarificación proactiva, hilos en SQLite con FTS5 y chips de sugerencia contextuales.
3. **Visor PDF (`ViewerPanel`):** Visor vectorial de alta precisión con motor `QPdfView`, modos de ajuste de página, navegación por miniaturas y buscador de texto integrado.
4. **Unir PDFs (`MergePanel`):** Fusión de múltiples documentos PDF con ordenamiento interactivo y preservación de marcadores de página.
5. **Dividir PDF (`SplitPanel`):** Segmentación por rangos, extracción de páginas individuales o ráfaga de documentos unitarios.
6. **Comprimir PDF (`CompressPanel`):** Optimización multicapa con re-muestreo inteligente de imágenes JPEG/PNG y preservación de vectores sin inflación.
7. **Seguridad (`SecurityPanel`):** Cifrado simétrico AES-256 de alta seguridad, descifrado con contraseña y estampado de marcas de agua personalizadas.
8. **Reparar PDF (`RepairPanel`):** Reconstrucción física de tablas de referencias cruzadas (`xref`), saneamiento de diccionarios corruptos y normalización de flujos de contenido.
9. **Organizar (`OrganizePanel`):** Reordenamiento visual de páginas, rotación horaria/antihoraria y supresión de pliegos no deseados.
10. **Conversiones (`ConvertPanel`):** Conversión bidireccional entre PDF e imágenes, documentos Word (`.docx`), hojas de cálculo (`.xlsx`), presentaciones (`.pptx`) y Markdown (`.md`).
11. **Editor Visual (`VisualEditorPanel`):** Inserción interactiva de texto, resaltados cromáticos, formas geométricas vectoriales, sellos y firmas manuscritas con remoción de fondo blanco.
12. **Extraer Imágenes (`ImageExtractorPanel`):** Extracción nativa sin pérdida (*lossless*) de todos los XObjects incrustados con exportación a carpeta o empaquetado directo en ZIP.
13. **Historial (`HistoryPanel`):** Auditoría local de todas las operaciones ejecutadas con fecha, hora, estado, tamaño y enlace directo a la carpeta contenedora.
14. **Metadatos (`MetadataPanel`):** Inspección exhaustiva y purga forense de información confidencial y propiedades de autoría en el documento.

15. **Comparador PDF (`ComparePanel`):** Comparativa visual y textual side-by-side (`ui/panels/compare_panel.py`).

### 2.2 Herramienta Experimental Confinada
16. **Reconocimiento OCR (`OCRPanel` — [BETA]):** Motor de captura de texto basado en `Windows.Media.Ocr`, confinado detrás de la bandera `enable_beta_features` en Configuración.

---

## 3. Estado de la Suite de Calidad y Pruebas (QA Metrics)

- **Resultado en cierre de Oleada A (`v1.1.1`):** **284 passed, 0 failed**.
- **Baseline v1.1.0 Onyx:** 264 pruebas automatizadas (`tests/core/`: 119; `tests/ui/`: 145).
- **Cobertura añadida en Oleada A (`master`):** Nuevas pruebas en `tests/ui/test_viewer_panel.py`, `tests/core/test_history_repository.py`, `tests/ui/test_home_recent_activity.py` y ampliación en `tests/ui/test_chat_panel_redesign.py`.
- **Limpieza completada:** Eliminados `bin/tesseract/`, `terms_*.txt`, `scripts/provision_tesseract.py` y los 2 tests obsoletos de Tesseract (`test_portable_tesseract_path_resolution` y `test_portable_tesseract_independence_from_program_files` en `tests/ui/test_ocr_and_viewer_features.py`), que dependían de `bin/tesseract/tesseract.exe` retirado en `ADR-023`.
- **Matriz de Internacionalización (i18n):**
  - Paridad simétrica al 100% en los 6 idiomas: `es.json`, `en.json`, `fr.json`, `pt.json`, `ru.json`, `zh.json`.
  - Cero cadenas vacías, cero textos residuales en español en idiomas extranjeros y validación automatizada en tiempo de ejecución.

---

## 4. Cierre Formal de Oleada A (`v1.1.1 "Onyx"`, 25 de Diciembre de 2026) y Backlog

### 4.1 Ítems de Oleada A (`v1.1.1 "Onyx"`) — Cerrados, mergeados y publicados
1. **Migración legal a `GNU AGPL-3.0-only` y transparencia del instalador** (Checklist `#18`; `44a5eb2`, merge `901d0bc` de `chore/agpl-3.0-migration`):
   - Licencia vigente unificada: **`GNU AGPL-3.0-only`** (`ADR-023`; ya no MIT) en `LICENSE`, `LICENSE_*.txt` e `installer/LICENSE_*.txt`.
   - `THIRD_PARTY_NOTICES.md` y `PRIVACY.md` integrados en `AboutDialog` y `SupraPDF_Studio.spec`.
   - Limpieza de `bin/tesseract/`, `installer/terms_*.txt`, `scripts/provision_tesseract.py` y 2 tests obsoletos de Tesseract.
   - Documentación explícita de la app 100% offline vs. el evento único anónimo `installer_completed` del instalador (GA4 Measurement Protocol sin PII).
   - Visibilidad: `SupraPDF_Studio` y `suprapdf-studio-releases` públicos; `suprapdf-studio-web` privado (sitio estático en Astro/Cloudflare Workers sin código de la app). Tag legado `v1.2.0` respaldado como `legacy-privatepdf-v1.2.0`.
2. **Ciclo de vida de rotación en `ViewerPanel` y eliminación del warning de `QPdfSearchModel`** (Checklist `#13`; `3f55184`, merge `ee3ed6c` de `fix/viewer-rotation-lifecycle`; y `439349e`, merge `5264d4a` de `fix/viewer-searchmodel-warning`):
   - `_close_and_release_document()` para liberar el handle de archivo en Windows y evitar `Permission denied`, rotación acumulativa en ciclo `90°/180°/270°/0°`, limpieza de temporales rotados, corrección de doble conexión en `btn_open_another` y cleanup al cierre en `MainWindow.closeEvent()`.
   - Warning `QObject::connect(QPdfDocument, QPdfSearchModel): invalid nullptr parameter` resuelto mediante `_replace_search_model()` en `ui/panels/viewer_panel.py`.
3. **`Recent Activity` en `HomePanel`, catálogo compartido y tema claro en `QMessageBox`** (Checklist `#17`; `18bacdd`, merge `9f8962b` de `fix/home-recent-activity`):
   - Alineación de `Recent Activity` con `HistoryRepository`.
   - Nuevo catálogo compartido `utils/tool_catalog.py`.
   - Fix de contraste y botones en `QMessageBox` para tema claro en `utils/theme.py` y acotación de hojas de estilo por `objectName` en `ui/main_window.py` (`#main_body_widget`, `#main_stack`).
4. **Adjuntos acumulativos y tema en caliente en `AIChatPanel`** (Checklist `#15`; `bc94a05`, merge `7593b5b` de `fix/ai-chat-attachments`):
   - Adjuntos acumulativos con deduplicación y eliminación individual en chips con `FlowLayout` estilo Gmail de 2 filas, actualización en caliente de burbujas al cambiar de tema, nuevas claves en los 6 `locales/*.json` y pruebas en `tests/ui/test_chat_panel_redesign.py`. *(Revisar en backlog si aplica en otras herramientas.)*

### 4.2 Ecosistema Publicado (`v1.1.1 "Onyx"`)
- **Releases (`suprapdf-studio-releases`):** Release e instaladores `v1.1.1` publicados como `Latest`; `README.md` actualizado en `fa73c1b`.
- **Web de producción (`https://suprapdf.studio`):** Desplegada en Cloudflare Workers con `wrangler.jsonc` estático (`c522da9` y `513f780`):
  - 48 páginas (6 idiomas).
  - Historial separado (`v1.1.1` actual, `v1.1.0` `REEMPLAZADA`, `v1.0.3` histórica).
  - Página `/licencia/`, dropdowns accesibles `Legal` y `GitHub`, CTAs de descarga explícitos y `sitemap-index.xml` en `https://suprapdf.studio`.
- **WinGet:** PR `#517605` enviado a `microsoft/winget-pkgs` (`JuanCortes.SupraPDFStudio` v1.1.1, `License: AGPL-3.0`).

### 4.3 Backlog Conciliado (resumen; checklist completo de 20 ítems en `docs/ROADMAP.md`)
- **Corto plazo — Oleada B (`v1.1.2`):** bugs, UX rápida y estética (`#1`, `#2`, `#3`, `#4`, `#5`, `#6`, `#7`, `#14`, `#16`), bloqueo de rueda del ratón en `QComboBox`, validación de burbuja de bienvenida en `AIChatPanel`, limpieza de strings obsoletos de Tesseract e i18n pendiente, y seguimiento al merge del PR `#517605` en `microsoft/winget-pkgs`.
- **Mediano plazo — Refactor de Visor/Editor y Organizar PDF:** `#8`, `#9`, `#10`, `#11`, `#12` y `#20` (selector de 3 colores para temas).
- **Largo plazo / Evaluación estratégica:** `#19` (evaluar reescribir la app en otro lenguaje para optimizar rendimiento).

### 4.4 Siguiente Paso Inmediato
- Dar seguimiento al merge del PR `#517605` en `microsoft/winget-pkgs` e iniciar la **Oleada B (`v1.1.2`)**.

---

## 5. Estructura e Inventario Físico del Repositorio

```
SupraPDF_Studio/
├── core/                       # Motores de bajo nivel y controladores de dominio (100% Offline)
│   ├── config.py               # Constantes de versión, rutas canónicas y enlaces oficiales
│   ├── i18n.py                 # Gestor reactivo I18nManager (6 idiomas)
│   ├── image_extractor.py      # Extractor nativo lossless de imágenes XObjects
│   ├── pdf_repair.py           # Motor de saneamiento estructural de tablas xref
│   ├── settings_manager.py     # Gestor singleton persistente JSON
│   ├── chat_repository.py      # Repositorio SQLite con soporte FTS5 para el chat
│   └── ...
├── ui/                         # Capa de presentación gráfica PySide6 (Windows 11 Fluent)
│   ├── main_window.py          # Ventana principal frameless Win32 con lazy loading
│   ├── sidebar.py              # Barra de navegación lateral con QScrollArea y Brand Footer
│   ├── about_dialog.py         # Diálogo Acerca de con soporte i18n completo y avisos legales
│   ├── first_run_dialog.py     # Diálogo frameless de primer inicio con selector de idioma
│   └── panels/                 # Paneles de primer nivel (incl. compare_panel.py) + 1 panel experimental
├── utils/                      # Utilidades transversales de UI y catálogo compartido
│   ├── theme.py                # Motor de temas claro/oscuro y QSS (incl. QMessageBox)
│   └── tool_catalog.py         # Catálogo compartido de metadatos y rutas de herramientas
├── installer/                  # Script Inno Setup (setup.iss), LICENSE_*.txt y ChineseSimplified.isl
├── locales/                    # Diccionarios simétricos de internacionalización
│   ├── es.json                 # Español (Base Canónica)
│   ├── en.json                 # Inglés
│   ├── fr.json                 # Francés
│   ├── pt.json                 # Portugués
│   ├── ru.json                 # Ruso
│   └── zh.json                 # Chino Simplificado
├── docs/                       # Documentación formal de arquitectura y requerimientos
│   ├── adr/                    # Architecture Decision Records (ADR-001 a ADR-023; ver [ADR-023](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))
│   ├── requirements/           # Matrices formales SRS y especificaciones
│   ├── planning_v1.1.0/        # Planes maestros de ingeniería y catálogos de decisiones
│   ├── PROJECT_STATE_SCAN.md   # Radiografía técnica canónica del sistema
│   └── ROADMAP.md              # Mapa de ruta y cumplimiento de hitos
├── tests/                      # Suite de pruebas automatizadas (pytest)
├── CHANGELOG.md                # Bitácora formal de cambios (Keep a Changelog)
├── PRIVACY.md                  # Declaración de privacidad y transparencia del instalador
├── THIRD_PARTY_NOTICES.md      # Inventario de componentes de terceros y licencias
├── SupraPDF_Studio.spec        # Especificación PyInstaller (incl. datas legales y copy_metadata)
├── version_info.txt            # Metadatos de versión PE para SupraPDF_Studio.exe
└── main.py                     # Punto de entrada con splash screen transparente
```
