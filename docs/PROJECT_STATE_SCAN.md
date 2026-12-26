# Dossier de Estado del Proyecto y Radiografía Técnica (PROJECT_STATE_SCAN)
**SupraPDF Studio — `v1.1.2 "Onyx"` (Cierre de Oleada B: B0–B4.5)**  
*Fecha de auditoría:* 26 de Diciembre de 2026  
*Autor y Líder de Desarrollo:* Juan David Cortés (`juacortesva`)  
*Repositorio Oficial de Releases:* `https://github.com/juacortesva/suprapdf-studio-releases`  
*Entorno de referencia:* Windows 11 / Windows 10 (Arquitectura x86_64)  
*Versión Canónica:* `v1.1.2 Onyx` (Desktop Suite Integral — publicada y etiquetada `v1.1.2` en `master`)  
*Estado de rama de producción:* Rama `master` (`9f73775`, tag `v1.1.2`), release `v1.1.2 Onyx` publicado en `suprapdf-studio-releases` y actualización WinGet enviada para `JuanCortes.SupraPDFStudio`.

---

## 1. Estado del Proyecto y Ficha Técnica

### 1.1 Linaje Evolutivo y Estado Operativo
SupraPDF Studio ha completado el cierre técnico de **`v1.1.2 "Onyx"`** (26 de diciembre de 2026), culminando la **Oleada B (B0–B4.5)** sobre la base de producción **`v1.1.1 "Onyx"`** (25 de diciembre de 2026, Oleada A) y `v1.1.0 "Onyx"` (que completó los 13 sprints y fases del plan maestro de evolución).

La aplicación de escritorio (`SupraPDF_Studio.exe`) está concebida, desarrollada y distribuida bajo el paradigma inmutable **100% Offline (Air-Gapped)** y licencia libre **`GNU AGPL-3.0-only`** (`ADR-023`; migrada desde MIT): procesamiento estrictamente en CPU/RAM local, cero telemetría en tiempo de ejecución, cero peticiones de red hacia APIs de terceros y máxima soberanía de datos personales y corporativos. *(Únicamente el instalador de Windows envía un evento anónimo único de conteo de instalación vía GA4 Measurement Protocol; ver `PRIVACY.md`.)*

**Visibilidad de repositorios y respaldo histórico:**
- `SupraPDF_Studio` y `suprapdf-studio-releases`: **públicos**.
- `suprapdf-studio-web`: **privado** (sitio estático en Astro / Cloudflare Workers sin código fuente de la aplicación).
- Tag legado `v1.2.0`: respaldado como `legacy-privatepdf-v1.2.0`.

```
[Sprint v1.0.0 Verdant] ───► [v1.0.1 - v1.0.3 Mainline] ───► [v1.1.0 Onyx (2026)] ───► [v1.1.1 Onyx (25/12/2026)] ───► [v1.1.2 Onyx (26/12/2026)]
 • 10 Paneles Base            • Estabilización Win32          • 15 Módulos + 1 Beta     • Licencia GNU AGPL-3.0-only      • Oleada B completa (B0–B4.5)
 • Motor NLU Heurístico       • Saneamiento High-DPI          • Visor PDF Nativo        • Estabilidad Visor/SearchModel   • Impresión, Editor & Historial
 • Win32 JumpList COM         • Selectores Seguros            • Reparación XRef         • Home Recent + tool_catalog.py   • AIChat #16 & Tema ~1.2 s
 • Temas Claro / Oscuro       • Responsividad 768p            • i18n 6 Idiomas          • Adjuntos acumulativos IA        • OnyxComboPopup vectorial
                                                              • Paleta Obsidiana        • Release, Web y WinGet #517605   • 334 passed, 0 failed
```

### 1.2 Ficha Técnica del Sistema

| Parámetro | Especificación Técnica v1.1.2 Onyx |
| :--- | :--- |
| **Nombre Oficial** | SupraPDF Studio |
| **Versión Canónica** | v1.1.2 |
| **Nombre Clave de Versión** | Onyx (2026) |
| **Estructura Modular** | **15 Módulos de Primer Nivel Consolidados** + **1 Módulo Experimental [BETA]** *(16 entradas en `Sidebar.TOOLS`, incluyendo `ComparePanel` en `ui/panels/compare_panel.py`)* |
| **Volumen de Código** | ~32.000 LOC estructuradas en `core/`, `ui/`, `utils/`, `locales/`, `docs/`, `tests/` |
| **Suite de Pruebas Automatizadas**| **335 passed, 0 failed** en `master` (cierre `9f73775` = `334 passed` + verificación legal 6 idiomas en `AboutDialog`) con `QT_QPA_PLATFORM=offscreen`, limpieza determinista de widgets Qt y aislamiento de `settings_manager` e `history_repo` en `tests/conftest.py`. (Oleada B0–B3.7: 316 passed; Oleada A `v1.1.1`: 284 passed; baseline `v1.1.0`: 264 passed.) |
| **Filosofía de Aislamiento** | 100% Offline en la app, Cero Nube, Procesamiento en RAM Volátil, Licencia **`GNU AGPL-3.0-only`** (`ADR-023`) |
| **Framework de Interfaz** | PySide6 6.12.0 (Qt 6 para Python, LGPL-3.0) con estilo Windows 11 Fluent UI / acento Verdant Green (`#22C55E`) |
| **Motor Vectorial y Gráfico** | PyMuPDF 1.28.2 (`fitz`, AGPL-3.0), QPainter, QPdfView, QGraphicsScene / View, QtAwesome 1.4.2 |
| **Motor Criptográfico y PDF** | pikepdf 10.17.0 (MPL-2.0, QPDF 12.4.2 C++ + OpenSSL 3.6.0), PyMuPDF Crypt, hashlib, AES-256 |
| **Procesamiento de Documentos**| pdf2docx 0.5.13 (MIT), python-docx, openpyxl, xlsxwriter, python-pptx, Markdown, Pillow, img2pdf, opencv-python-headless, winsdk (Windows.Media.Ocr) |
| **Motor NLU Local** | Heurístico, determinista y multilingüe 100% en CPU (tolerancia léxica en ES, EN, FR, PT, RU, ZH) |
| **Persistencia Local** | SQLite 3 (`%APPDATA%\SupraPDF_Studio\history.db`, gestionado por `core/history_repository.py` para auditoría y `core/history/chat_repository.py` —reexportado en `core/database/chat_repository.py`— para conversaciones y FTS5 conforme a `ADR-015`; no existe un archivo `conversations.db` separado), JSON estructurado (`config/user_settings.json`) |
| **Integración con el SO** | Win32 Frameless con Aero Snap magnético, Windows Shell COM (JumpList), WinRT / Secur32 API |
| **Empaquetado y Distribución** | PyInstaller (Standalone Onedir), Inno Setup Compiler 6+ (LZMA2 Ultra) |

---

## 2. Inventario de Módulos y Herramientas (15 Consolidadas + 1 Beta)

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

- **Resultado actual en `master` (`9f73775`, tag `v1.1.2` + normalización documental):** **335 passed, 0 failed** (`venv\Scripts\python.exe -m pytest -q`; `334 passed` en el tag `v1.1.2` + nueva prueba multilingüe de resolución `docs/legal/` en `AboutDialog`).
- **Infraestructura de pruebas (`tests/conftest.py`):**
  - `QT_QPA_PLATFORM=offscreen` forzado antes de importar PySide6, teardown automático de widgets top-level/timers/workers y guard rápido contra diálogos modales bloqueantes no mockeados (`b2a1c1d`).
  - Fixtures de sesión `autouse=True` para aislar `settings_manager` (`_isolate_settings_manager`) y `history_repo` (`_isolate_history_repository`), garantizando que `pytest` nunca modifique `config/user_settings.json` ni contamine `%APPDATA%\SupraPDF_Studio\history.db` (`d1978f4`).
- **Evolución de cobertura:** Baseline `v1.1.0 Onyx` (264) → Oleada A `v1.1.1` (284) → Oleada B0–B3.7 (316) → Cierre Oleada B `v1.1.2 Onyx` B4–B4.5 (**334**), incorporando `tests/ui/test_wave_b2_settings_convert_wheel.py`, `tests/ui/test_wave_b3_convert_editor_history_i18n.py` y `tests/ui/test_wave_b4_final_polish.py` (cobertura de impresión, anti-sobrescritura, cinta responsiva, miniaturas colapsables, alineación/borrado real de historial, `#16` chats colapsables, rendimiento de tema y `OnyxComboPopup`).
- **Matriz de Internacionalización (i18n):**
  - Paridad simétrica al 100% en los 6 idiomas: `es.json`, `en.json`, `fr.json`, `pt.json`, `ru.json`, `zh.json` (incluyendo las claves nuevas de B2–B4.5 y `about.btn_whats_new` en `v1.1.2`).

---

## 4. Cierre Formal de Oleada A (`v1.1.1 "Onyx"`, 25 de Diciembre de 2026) y Backlog

### 4.1 Ítems de Oleada A (`v1.1.1 "Onyx"`) — Cerrados, mergeados y publicados
1. **Migración legal a `GNU AGPL-3.0-only` y transparencia del instalador** (Checklist `#18`; `44a5eb2`, merge `901d0bc` de `chore/agpl-3.0-migration`):
   - Licencia vigente unificada: **`GNU AGPL-3.0-only`** (`ADR-023`; ya no MIT) en `LICENSE` (raíz) y avisos localizados unificados en `docs/legal/LICENSE_*.txt` (retiradas las copias duplicadas en `installer/`).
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

### 4.2 Ecosistema Publicado (`v1.1.2 "Onyx"`)
- **Releases (`suprapdf-studio-releases`):** Release e instaladores `v1.1.2 Onyx` (`SupraPDF_Studio_Setup_v1.1.2_Onyx.exe`, `SupraPDF_Studio_v1.1.2_Onyx_Portable.zip`, `SHA256SUMS_v1.1.2.txt`) publicados como `Latest` sobre `master` (`9f73775`, tag `v1.1.2`).
- **Web de producción (`https://suprapdf.studio` — `suprapdf-studio-web`):** Desplegada en Cloudflare Workers con `wrangler.jsonc` estático:
  - 48 páginas (6 idiomas), historial de versiones, `/licencia/`, dropdowns accesibles `Legal` y `GitHub`, CTAs de descarga explícitos, `sitemap-index.xml` y **opción de instalación vía WinGet en `/descargas/`**.
- **WinGet:** Paquete oficial `JuanCortes.SupraPDFStudio` (`License: AGPL-3.0`) aprobado en `microsoft/winget-pkgs` (PR `#517605` para `v1.1.1`) y actualización **`v1.1.2` enviada**.

### 4.3 Hallazgos Resueltos en Oleada B (`v1.1.2 "Onyx"`, B0–B4.5 — Completada el 26 de Diciembre de 2026)
- **Lote B0 (`c0e4f98`):** Corrección de CI, Inno Setup (`ChineseSimplified`), `hiddenimports` en `SupraPDF_Studio.spec` y glob de artefactos.
- **`fix/pytest-qt-hangs` (`b2a1c1d`):** `pytest` offscreen estable, limpieza determinista de widgets Qt y aislamiento de `settings_manager`.
- **Lote B1 (`51d7c21`):** Impresión directa en `ViewerPanel`, miniaturas progresivas sobre fondo blanco, protección anti-sobrescritura `(1)/(2)` global y limpieza de textos obsoletos de Tesseract.
- **Lotes B2 / B2.5 / B2.6 (`a6b84bd`):** Carpeta de entrada predeterminada con autoguardado, controles Imagen → PDF inline en `ConvertPanel`, bloqueo de rueda en `QComboBox`, flechas PNG globales en spinbox/combobox y neutralización de tonos azulados hacia Onyx.
- **Lotes B3 / B3.5 / B3.6 / B3.7 (`a56247c`):** Eliminación `×` por fila y modo PDFs individuales en `ConvertPanel`; `QueueFileRowWidget` + escoba global en `MergePanel`; menú unificado `Continue processing in...` (`...more`); `EditorPanel` con `QScrollArea` en pestañas, cinta responsiva real (`⋯` dinámico), miniaturas tipo PowerPoint (badge numérico, marco proporcional centrado, escalado dinámico y listón vertical colapsable); tarjeta `QFrame` limpia y radios transparentes en `SplitPanel`; `HistoryPanel` sin scroll anidado, columna `Acciones` fija y botones `30×30` centrados; y aislamiento de `history_repo` en `tests/conftest.py`.
- **Higiene documental y archivo (`4b6b746`):** Archivo de planificación `v1.1.0` y notas `v1.0.x` en `docs/archive/`, retiro de artefactos residuales y corrección del conteo modular (`15 consolidados + 1 experimental [BETA]`).
- **Lotes B4 / B4.1–B4.5 (`9f73775`, tag `v1.1.2`):** Borrado real en SQLite + refresco de `Limpiar Historial` en `HistoryPanel`; `#16` panel lateral de Chats colapsable en `AIChatPanel` con botones solo-icono, tooltips localizados, elisión `…` y burbuja de bienvenida en caliente; `AIHelpDialog` con checkbox transparente y contraste Onyx; optimización de cambio de tema (`~7.1–9.7 s` → `~1.2 s` con 7 paneles / `~0.4 s` en arranque fresco: `Fusion` único, fix fuga `QMenu` en `HistoryPanel`, `_theme_dirty` en `BasePanel`, caché QSS/iconos y suspensión de event filters); arranque en modo claro de `HomePanel` (`update_theme` inicial, saludo limpio y frase ámbar quemado `#B45309`); placeholder del buscador global traducido desde el arranque; y nuevo `OnyxComboPopup` vectorial (`ui/widgets/onyx_combo_popup.py`) con `QComboBox::drop-down` transparente continuo.

### 4.4 Backlog Pendiente y Siguiente Horizonte
- **Estado `v1.1.2`:** Mergeado en `master` (`9f73775`), etiquetado `v1.1.2`, release publicado, actualización WinGet enviada y auditoría/normalización de ingeniería y documentación viva completada (`docs/CODE_STYLE.md`, `docs/legal/`, `docs/adr/` `ADR-001`–`ADR-033`, `docs/architecture/` `v1.1.2`).
- **Mediano plazo (`v1.2.0`):** `#8`–`#12`, `#20`, PNG con fondo negro tras guardar en Editor Visual, cuadrícula visual compartida para Dividir/Organizar PDF y optimización del tirón de ~1 s al abrir `HistoryPanel`.
- **Largo plazo:** `#19` (evaluar reescribir la app en otro lenguaje para optimizar rendimiento).

---

## 5. Estructura e Inventario Físico del Repositorio

```
SupraPDF_Studio/
├── core/                       # Motores de bajo nivel y controladores de dominio (100% Offline)
│   ├── config.py               # Constantes de versión, rutas canónicas y enlaces oficiales
│   ├── i18n.py                 # Gestor reactivo I18nManager (6 idiomas)
│   ├── image_extractor.py      # Extractor nativo lossless de imágenes XObjects
│   ├── pdf_repair.py           # Motor de saneamiento estructural de tablas xref
│   ├── settings_manager.py     # Gestor singleton persistente JSON (`config/user_settings.json`)
│   ├── history_repository.py   # Repositorio SQLite de auditoría (`%APPDATA%\SupraPDF_Studio\history.db`)
│   ├── history/chat_repository.py # Repositorio SQLite/FTS5 de conversaciones en `history.db` (ADR-015)
│   └── ...
├── ui/                         # Capa de presentación gráfica PySide6 (Windows 11 Fluent)
│   ├── main_window.py          # Ventana principal frameless Win32 con lazy loading (0..16)
│   ├── lazy_panel_factory.py   # Factoría perezosa de paneles (ADR-020)
│   ├── sidebar.py              # Barra de navegación lateral con QScrollArea y Brand Footer
│   ├── about_dialog.py         # Diálogo Acerca de con soporte i18n y visor docs/legal/
│   ├── dialogs/                # Diálogos modales (first_run_dialog.py, ai_help_dialog.py, signature_dialog.py, ...)
│   ├── widgets/                # Controles reutilizables Onyx (`onyx_combo_popup.py`)
│   └── panels/                 # 15 paneles consolidados (incl. compare_panel.py) + 1 experimental [BETA] + settings
├── utils/                      # Utilidades transversales de UI y catálogo compartido
│   ├── theme.py                # Motor de temas claro/oscuro y QSS (incl. QMessageBox y tokens Onyx)
│   ├── wheel_guard.py          # Filtro global anti-scroll accidental y puente a OnyxComboPopup (ADR-024)
│   └── tool_catalog.py         # Catálogo compartido de metadatos y rutas de herramientas
├── installer/                  # Script Inno Setup (`setup.iss` -> `../docs/legal/LICENSE_*.txt`) y `ChineseSimplified.isl`
├── scripts/                    # Scripts de build y utilidad (`build_assets.py`, `build.bat`, `run_dev.bat`, `run_exe.bat`)
├── locales/                    # Diccionarios simétricos de internacionalización (es, en, fr, pt, ru, zh)
├── docs/                       # Documentación viva de ingeniería, arquitectura y requerimientos
│   ├── CODE_STYLE.md           # Estándar formal de estilo, nombres, Qt/SQLite/i18n y Git
│   ├── DEVELOPMENT.md          # Manual técnico de desarrollo, pruebas y empaquetado (v1.1.2)
│   ├── ENTERPRISE_SPEC.md      # Especificación de arquitectura empresarial (v1.1.2)
│   ├── PROJECT_STATE_SCAN.md   # Radiografía técnica canónica del sistema
│   ├── ROADMAP.md              # Mapa de ruta y cumplimiento de hitos
│   ├── adr/                    # Índice maestro (`README.md`) y ADRs `ADR-001` a `ADR-033` (sin colisiones)
│   ├── architecture/           # Diagramas y specs vivos (`c4_model.md`, `data_flow.md`, `nlu_pipeline.md`, `packaging_and_release.md`, `ui_theming_and_i18n.md`)
│   ├── legal/                  # Fuente única de `LICENSE_*.txt` y `TERMS_AND_PRIVACY*.md` en 6 idiomas
│   ├── archive/                # Archivo histórico (`planning_v1.1.0/` y `release_notes/` v1.0.x)
│   └── requirements/           # Matrices formales SRS y especificaciones (fuente canónica: `SRS_INDEX.md`)
├── tests/                      # Suite de pruebas automatizadas (`pytest`, `QT_QPA_PLATFORM=offscreen`)
├── CHANGELOG.md                # Bitácora formal de cambios (Keep a Changelog)
├── CONTRIBUTING.md             # Guía de contribución y enlace a `docs/CODE_STYLE.md`
├── LICENSE                     # Texto oficial vinculante GNU AGPL-3.0-only (raíz GitHub/SPDX)
├── PRIVACY.md                  # Declaración de privacidad y transparencia del instalador
├── SECURITY.md                 # Política de seguridad y protocolo criptográfico
├── THIRD_PARTY_NOTICES.md      # Inventario de componentes de terceros y licencias
├── SupraPDF_Studio.spec        # Especificación PyInstaller (incl. `docs/`, legales raíz y `copy_metadata`)
├── version_info.txt            # Metadatos de versión PE para `SupraPDF_Studio.exe`
└── main.py                     # Punto de entrada con splash screen transparente
```
