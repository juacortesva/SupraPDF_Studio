# Changelog

Todos los cambios notables en este proyecto serán documentados en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/), y este proyecto se adhiere a [Semantic Versioning](https://semver.org/lang/es/).

---

## [Unreleased]

### Changed
- **Normalización de ingeniería y documentación viva (`v1.1.2 Onyx`):**
  - Consolidación de archivos legales localizados (`LICENSE_*.txt` y `TERMS_AND_PRIVACY*.md`) en `docs/legal/` (manteniendo `LICENSE`, `PRIVACY.md`, `SECURITY.md` y `THIRD_PARTY_NOTICES.md` en raíz), eliminación de las 6 copias duplicadas en `installer/LICENSE_*.txt` y del script legado `freeze_version.py`.
  - Traslado y normalización de scripts `.bat` a `scripts/build.bat`, `scripts/run_dev.bat` y `scripts/run_exe.bat`, actualizando `installer/setup.iss`, `SupraPDF_Studio.spec`, `ui/about_dialog.py`, `locales/*.json` y pruebas en `tests/ui/test_about_dialog.py`.
  - Renumeración segura de los 9 pares de ADRs colisionados (`ADR-001`..`ADR-009` → `ADR-025`..`ADR-033`) y creación del índice maestro `docs/adr/README.md` con tabla de equivalencia histórica.
  - Creación de `docs/CODE_STYLE.md`, actualización a `v1.1.2 Onyx` de `docs/architecture/{c4_model,data_flow,nlu_pipeline}.md`, incorporación de `docs/architecture/{packaging_and_release,ui_theming_and_i18n}.md` y sincronización de `PROJECT_STATE_SCAN.md`, `ROADMAP.md`, `README.md`, `SECURITY.md`, `CONTRIBUTING.md`, `docs/DEVELOPMENT.md` y `docs/ENTERPRISE_SPEC.md`.

---

## [1.1.2] - Onyx (2026-12-26)

### Changed
- **Bump de versión a `v1.1.2 Onyx`:** Actualización en `core/config.py`, `version_info.txt` (`1.1.2.0`), `installer/setup.iss` (`SupraPDF_Studio_Setup_v1.1.2_Onyx`), `SupraPDF_Studio.spec`, `main.py`, `ui/about_dialog.py`, `locales/*.json` (`btn_whats_new`), `PRIVACY.md`, `THIRD_PARTY_NOTICES.md`, `README.md`, `docs/REQUIREMENTS.md` y tests de versión.
- **Rendimiento de cambio de tema (Lote B4.2–B4.3):** Reducción del tiempo de cambio de tema de `~7.1–9.7 s` a `~1.2 s` con 7 paneles cargados (`~0.4 s` en arranque fresco) mediante aplicación única de `setStyle("Fusion")`, corrección de fuga de `QMenu` en `HistoryPanel`, despacho único con actualización diferida (`_theme_dirty`) en `BasePanel`, caché de QSS/iconos y suspensión temporal de event filters durante `app.setStyleSheet`.

### Added
- **Selector vectorial `OnyxComboPopup` (`ui/widgets/onyx_combo_popup.py` — Lote B4.4–B4.5):**
  - Nuevo popup vectorial con esquinas redondeadas de `8 px` con antialiasing, separación de `4 px`, sin `setMask` ni bordes dobles, junto con `QComboBox::drop-down` transparente continuo en todos los estados y temas.
- **Asistente IA (`AIChatPanel` — `#16`, Lote B4):**
  - Toggle izquierdo para contraer/mostrar el panel de Chats, botones superiores solo-icono con tooltips localizados, elisión responsiva con `…` y tooltip completo, actualización en caliente de la burbuja de bienvenida y paridad i18n al 100% en los 6 idiomas.
- **Visor PDF (`ViewerPanel` — Lote B1, `25504a1` / `51d7c21`, `f979d5a`):**
  - Impresión directa desde el Visor PDF mediante `QtPrintSupport` (`QPrinter` / `QPrintDialog`).
  - Miniaturas progresivas sobre fondo blanco preservando la relación de aspecto real de cada página.
- **Protección global anti-sobrescritura (Lote B1, `25504a1` / `51d7c21`):**
  - Generación automática de sufijos incrementales `(1)`, `(2)`, ... para evitar sobrescribir archivos existentes en todas las herramientas de exportación.
- **Configuración, Tema Onyx y Controles Globales (Lotes B2 / B2.5 / B2.6, `900eb90`, `4c474dc`, `f979d5a`, `a6b84bd`):**
  - Carpeta predeterminada de entrada configurable en `SettingsPanel` con persistencia inmediata y autoguardado de preferencias.
  - Guard global contra cambio accidental de valor con la rueda del ratón en `QComboBox`.
  - Flechas vectoriales/PNG nítidas globales para `QSpinBox`, `QDoubleSpinBox` y `QComboBox`, y neutralización de tonos azulados residuales hacia tokens grafito Onyx en `utils/theme.py`.
- **Conversiones (`ConvertPanel` — Lotes B2 / B3, `900eb90`, `317ae91`):**
  - Controles inline de conversión Imagen → PDF (márgenes y tamaño de página) movidos desde Configuración a la propia herramienta.
  - Eliminación individual por fila mediante botón `×` (`QueueFileRowWidget`) y selector inline de modo de salida con ≥2 archivos (un solo PDF consolidado vs. PDFs individuales sin ZIP).
- **Unir PDFs (`MergePanel` — Lote B3.5, `9f6927a`):**
  - Patrón `QueueFileRowWidget` con botón `×` por fila (preservado al reordenar con `↑`/`↓` o drag-and-drop), reemplazo del botón global de limpiar por icono de escoba (`fa5s.broom`) con tooltip localizado y retirada de la caneca roja redundante.
- **Editor Visual (`EditorPanel` — Lotes B3 / B3.5 / B3.6 / B3.7, `317ae91`, `9f6927a`, `d1978f4`, `0bbd68d`):**
  - `QScrollArea` en las 4 pestañas de herramientas, sincronización bidireccional segura `slider <-> spin` y herencia de flechas PNG globales.
  - Pestañas y barras de desplazamiento estilizadas con paleta Onyx y ajuste de `QSplitter` sin recortes iniciales.
  - Cinta central responsiva real (`_update_responsive_ribbon`): muestra las 14 herramientas en línea cuando hay espacio y desplaza dinámicamente solo las desbordadas al menú `⋯` (`tools_overflow_menu`), con paginación compacta en la barra inferior.
  - Panel de miniaturas tipo PowerPoint (`ThumbnailItemDelegate` + `VerticalCollapseStrip`): badge numérico compacto en esquina inferior derecha (sin texto `"Página N"` al costado), marco verde ceñido y centrado a la proporción real (landscape/portrait), escalado dinámico al redimensionar el splitter y colapsado automático (`< 95 px`) a listón vertical localizado (`visual_editor.thumbnails_strip` en los 6 idiomas) expandible con clic.
- **Menú unificado `Continue processing in...` (Lote B3, `317ae91`):**
  - Agrupación unificada en `utils/tool_catalog.py` con máximo 5 herramientas recientes visibles y submenú `...more` localizado, excluyendo herramienta actual, `history` y `settings`, y respetando `enable_beta_features`.
- **Distribución Release & WinGet:**
  - Release `v1.1.2 Onyx` publicado en `suprapdf-studio-releases` (sobre `master` `9f73775`, tag `v1.1.2`) con `SupraPDF_Studio_Setup_v1.1.2_Onyx.exe`, `SupraPDF_Studio_v1.1.2_Onyx_Portable.zip` y `SHA256SUMS_v1.1.2.txt`.
  - Paquete oficial `JuanCortes.SupraPDFStudio` (`License: AGPL-3.0`) aprobado en `microsoft/winget-pkgs` (PR `#517605` para `v1.1.1`), opción WinGet habilitada en `/descargas/` de `suprapdf-studio-web`, y actualización WinGet `v1.1.2` enviada.

### Fixed
- **CI, Inno Setup y PyInstaller spec (Lote B0, `e853733` / `c0e4f98`):**
  - Eliminada ruta inexistente del compilador `ChineseSimplified`, corregidos `hiddenimports` en `SupraPDF_Studio.spec` y ajustado el glob de artefactos en el workflow de CI.
- **Estabilidad de `pytest` y aislamiento de datos de usuario (`fc6f961` / `b2a1c1d`, `d1978f4`):**
  - `QT_QPA_PLATFORM=offscreen` por defecto, limpieza determinista de widgets top-level/timers/workers tras cada test y bloqueo rápido de diálogos modales no mockeados en `tests/conftest.py`.
  - Aislamiento de sesión (`autouse=True`) tanto para `settings_manager` (`config/user_settings.json`) como para `history_repo` (`%APPDATA%/SupraPDF_Studio/history.db`), evitando contaminación del historial real durante la suite de pruebas (`334 passed, 0 failed`).
- **Limpiar Historial (`HistoryPanel` / `HistoryRepository` — Lote B4):**
  - Corregido el botón `Limpiar Historial` para ejecutar el borrado real de registros en SQLite y refrescar inmediatamente la tabla visible.
- **Diálogo `AIHelpDialog` (Lote B4.1):**
  - Fondo transparente limpio en el checkbox y contraste Onyx corregido en tema claro y oscuro.
- **Inicio y buscador global en tema claro (`HomePanel`, `MainWindow` — Lote B4.3):**
  - Arranque en modo claro de `HomePanel` con `update_theme` inicial, saludo sin banda sombreada y frase motivacional en ámbar quemado (`#B45309`) en tema claro.
  - Placeholder del buscador global traducido desde el arranque (`tr("header.search_placeholder", ...)`).
- **Dividir PDF (`SplitPanel` — Lotes B3 / B3.5 / B3.6, `317ae91`, `9f6927a`, `d1978f4`):**
  - i18n dinámico al cargar archivos, herencia de flechas globales en `pages_per_part`, eliminación del fondo sombreado detrás de cada `QRadioButton` y reemplazo de `QGroupBox` con título flotante por tarjeta `QFrame#split_mode_card` con título interno `QLabel` sin superposiciones.
- **Historial (`HistoryPanel` — Lotes B3 / B3.5 / B3.6 / B3.7, `317ae91`, `9f6927a`, `d1978f4`, `0bbd68d`):**
  - Ocultación de `verticalHeader`, eliminación de `QScrollArea` anidado, contraste de título con tokens Onyx y re-traducción completa (incl. alias `ai_chat`).
  - Columna `Acciones` con ancho fijo (`108 px`), altura de fila `48 px` y botones `btn_open`/`btn_cont` (`30×30`) alineados y centrados simétricamente en tema oscuro y claro.
- **Limpieza residual de Tesseract (Lote B1, `25504a1`):**
  - Retirados textos obsoletos que aún referenciaban Tesseract en visor y herramientas de imagen.

---

## [1.1.1] - Onyx (2026-12-25)

### Changed
- **Bump de versión a `v1.1.1 Onyx`:** Actualización en `core/config.py`, `version_info.txt`, `installer/setup.iss` (incluyendo referencia a `ADR-023`), `SupraPDF_Studio.spec` (incorporando `PRIVACY.md` en `datas`), `main.py`, `ui/about_dialog.py`, `locales/*.json` (`btn_whats_new`), `PRIVACY.md`, `THIRD_PARTY_NOTICES.md`, `README.md` y tests de versión.
- **Migración integral a licencia `GNU AGPL-3.0-only` ([ADR-023](docs/adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md)):**
  - Reemplazo de `LICENSE` con el texto oficial completo de GNU Affero General Public License v3.0 (FSF).
  - Unificación de `LICENSE_en.txt`, `LICENSE_es.txt`, `LICENSE_fr.txt`, `LICENSE_pt.txt`, `LICENSE_ru.txt`, `LICENSE_zh.txt` y sus copias en `installer/LICENSE_*.txt` bajo `GNU AGPL-3.0-only` con `Copyright (c) 2026 Juan David Cortés Vaca` y nota indicando que la versión oficial en inglés de `LICENSE` es la legalmente vinculante.
  - Actualización de `version_info.txt` a versión `1.1.1.0` y `LegalCopyright` coherente con `GNU AGPL-3.0`.
  - Alineación de `README.md`, `SECURITY.md`, `PROJECT_STATE_SCAN.md`, `docs/DEVELOPMENT.md`, `docs/ENTERPRISE_SPEC.md`, `CONTRIBUTING.md`, `docs/REQUIREMENTS.md`, `docs/archive/planning_v1.1.0/07_PLAN_CALIDAD_PRUEBAS_Y_METRICAS.md` y `.gitignore`.
- **Transparencia del ping anónimo del instalador:**
  - Actualización de `PRIVACY.md`, `TERMS_AND_PRIVACY.md` y las 6 variantes `TERMS_AND_PRIVACY_*.md` distinguiendo explícitamente entre la aplicación (`SupraPDF_Studio.exe`, 100% offline y sin telemetría de uso) y el único evento anónimo `installer_completed` enviado por `installer/setup.iss` (GA4 Measurement Protocol sin PII, no bloqueante).
- **Diálogo `AboutDialog` y localizaciones (`locales/*.json`):**
  - Actualización de la etiqueta del botón de licencia a `AGPL-3.0` y eliminación de menciones previas a `MIT` / `EULA` en los 6 idiomas.
  - Limpieza de `SupraPDF_Studio.spec` eliminando imports no instalados (`win32com`, `win32com.client`), incorporando `THIRD_PARTY_NOTICES.md` en `datas` y añadiendo `copy_metadata` para los paquetes clave distribuidos.

### Added
- **`THIRD_PARTY_NOTICES.md`:** Inventario completo de componentes de terceros empaquetados con versiones y licencias verificadas en `.dist-info`, incluyendo atribución de `assets/` e `installer/ChineseSimplified.isl`.
- **Acceso a avisos de terceros en `AboutDialog`:** Nuevo botón internacionalizado en los 6 idiomas para consultar `THIRD_PARTY_NOTICES.md` dentro de la aplicación.
- **[ADR-023](docs/adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md):** Registro formal de decisión arquitectónica sobre la migración a `GNU AGPL-3.0-only` y la transparencia del evento anónimo de instalación.
- **Catálogo compartido de herramientas (`utils/tool_catalog.py`):** Registro centralizado de metadatos, iconos y rutas de herramientas consumido por `HomePanel` y los flujos de actividad reciente.
- **Adjuntos acumulativos con chips estilo Gmail en `AIChatPanel`:** Soporte para acumular múltiples archivos adjuntos en chips con `FlowLayout` de 2 filas y nuevas cadenas internacionalizadas en los 6 archivos `locales/*.json`.

### Fixed
- **Ciclo de vida y rotación en `ViewerPanel` (`ui/panels/viewer_panel.py`, `ui/main_window.py`):**
  - Liberación determinista del handle de archivo en Windows mediante `_close_and_release_document()` para evitar errores `Permission denied` al rotar o recargar.
  - Rotación acumulativa en ciclo `90°/180°/270°/0°`, limpieza automática de archivos temporales rotados, corrección de doble conexión en `btn_open_another` y liberación de documentos al cerrar la ventana en `MainWindow.closeEvent()`.
  - Reemplazo de `QPdfSearchModel` mediante `_replace_search_model()` en lugar de `setDocument(None)` para eliminar el warning `QObject::connect(QPdfDocument, QPdfSearchModel): invalid nullptr parameter` en Qt 6.
- **`Recent Activity` en `HomePanel` y `QMessageBox` en tema claro (`ui/panels/home_panel.py`, `utils/theme.py`, `ui/main_window.py`):**
  - Alineación de `Recent Activity` con `HistoryRepository`.
  - Corrección de contraste y estilos de botones de `QMessageBox` en tema claro (`utils/theme.py`) y acotación de hojas de estilo de contenedores principales por `objectName` (`#main_body_widget`, `#main_stack`).
- **Actualización en caliente de burbujas en `AIChatPanel`:** Refresco inmediato de los estilos de burbujas al cambiar entre tema claro y oscuro.

### Removed
- Eliminación de `bin/tesseract/` (`tesseract.exe`, `stub_tesseract.py`, `tessdata/eng.traineddata`, `tessdata/spa.traineddata`), dejando un fallback seguro sin subprocesos en `core/ocr/windows_ocr.py`.
- Eliminación de los 2 tests obsoletos de Tesseract en `tests/ui/test_ocr_and_viewer_features.py` (`test_portable_tesseract_path_resolution` y `test_portable_tesseract_independence_from_program_files`) y sus imports sin uso.
- Eliminación del script obsoleto `scripts/provision_tesseract.py`.
- Eliminación de archivos huérfanos de EULA cerrada en `installer/terms_*.txt`.

---

## [1.1.0] - Onyx (2026)

### Added
- **Módulo Oficial de Extracción Nativa de Imágenes (`ImageExtractorPanel`):**
  - Extracción directa sin pérdida (*lossless*) de flujos binarios XObjects desde el documento PDF preservando formatos originales (PNG, JPEG, TIFF, JPX).
  - Empaquetado automático en formato ZIP y carpeta de destino seleccionable.
  - Flujo asíncrono con `PDFWorker` reportando progreso de 0% a 100% y conteo de recursos en tiempo real.
- **Módulo Dedicado de Reparación y Reconstrucción de PDF (`RepairPanel`):**
  - Promoción de la sanación documental a herramienta oficial de primer nivel en la barra lateral con navegación directa y atajos globales.
  - Reconstrucción de tablas `xref` dañadas, normalización de árboles de páginas y saneamiento de flujos corruptos mediante `pikepdf` y `PyMuPDF`.
- **Internacionalización Completa en 6 Idiomas (ES, EN, FR, PT, RU, ZH):**
  - Soporte integral y paridad simétrica de claves al 100% entre Español, Inglés, Francés, Portugués, Ruso y Chino Simplificado.
  - Actualización reactiva en caliente en todos los componentes y paneles mediante la señal `language_changed` y el método `retranslate_ui()`.
- **Selector de Idioma y Tema en Diálogo de Primer Inicio (`FirstRunDialog`):**
  - Rediseño estructural con ventana *frameless* personalizada, barra de título integrada y arrastre suave.
  - Selector interactivo de idioma en el primer arranque para configurar la experiencia antes de cargar el entorno principal.
- **Sección Dinámica de «Herramientas Recientes» en el Panel de Inicio (`HomePanel`):**
  - Reemplazo de la cuadrícula estática por un rastreador FIFO dinámico que destaca las últimas 5 herramientas utilizadas.
  - Tarjetas reactivas con soporte para temas claro/oscuro, badges de estado e internacionalización.
- **Visor PDF Nativo de Alto Rendimiento (`ViewerPanel`):**
  - Renderizado vectorial de páginas mediante `QPdfView` / `fitz` con selector de zoom, buscador de texto integrado y navegación rápida.
- **Pestaña de Inspección y Saneamiento de Metadatos (`MetadataPanel`):**
  - Visualización, edición y purga forense de metadatos estructurales (Título, Autor, Productor, Fechas de Creación/Modificación).
- **Módulo de Comparación Documental (`ComparePanel`):**
  - Comparativa visual y textual side-by-side entre dos documentos PDF con resaltado cromático de diferencias.
- **Editor Visual Enriquecido (`VisualEditorPanel`):**
  - Herramientas de dibujo vectorial, formas geométricas, sellos, firmas manuscritas con remoción de fondo y estampado de marcas de agua.
- **Feature Flag para Capacidades Experimentales (`enable_beta_features`):**
  - Aislamiento del módulo de Reconocimiento Óptico de Caracteres (`OCRPanel`) detrás de una bandera en configuración con distintivo visual `[BETA]`.

### Changed
- **Rediseño Estético Suite Onyx (2026):**
  - Sustitución de acentos y tonos azules residuales por la paleta neutra Obsidiana/Grafito (`#121212`, `#18181B`, `#27272A`) y acento esmeralda característico (`#22C55E`).
  - Purga de emojis en crudo en diálogos y menús, reemplazados por iconografía vectorial neutra `qtawesome` (FontAwesome 5 Solid).
- **Configuración de URLs Canónicas Oficiales:**
  - Unificación de la URL del repositorio público de releases a: `https://github.com/juacortesva/suprapdf-studio-releases`.
- **Saneamiento del Menú Superior `Tools`:**
  - Integración homogénea de las herramientas sin botones desalineados ni estilos discordantes en `QMenu`.
- **Desacoplamiento Estricto en `SecurityPanel`:**
  - Panel de Seguridad enfocado puramente en Criptografía simétrica AES-256, Descifrado y Marca de Agua, desvinculándolo de la reconstrucción física de archivos.

### Deprecated / Removed
- **Purga Total del Subsistema de Traducción y Lector Bilingüe:**
  - Erradicación de `core/translator.py` y `ui/panels/translator_panel.py` debido a la inviabilidad de conservar estilos vectoriales y la huella ligera del instalador sin modelos masivos.
  - Sustitución de la tarjeta obsoleta en el diálogo de Capacidades IA por *"Extracción Nativa de Recursos"*.
- **Eliminación de Dependencias Huérfanas de Tesseract OCR:**
  - Limpieza de binarios externos voluminosos en el empaquetado del instalador (`setup.iss`).

### Fixed
- **Transparencia en Esquinas del Splash Screen (`main.py`):**
  - Eliminación de picos/triángulos negros en el arranque mediante inicialización de pixmap transparente y `Qt.WA_TranslucentBackground`.
- **Desbordes de Layout en Pestaña Marca de Agua (`SecurityPanel`):**
  - Rediseño de formularios y controles con contenedores elásticos y márgenes de respiración en resoluciones compactas (720p/768p).
- **Saneamiento de Títulos Residuales en Base de Datos de Chat SQLite (`ChatRepository`):**
  - Normalización de títulos por defecto ("Nueva conversación") para que se traduzcan dinámicamente según el idioma activo del usuario.
- **Corrección de Evaluación de Expresiones F-String en Hojas de Estilo QSS (`HomePanel`):**
  - Escape de llaves CSS dobles `{{ ... }}` para evitar errores de interpretación léxica en tiempo de ejecución.
- **Prevención de Inversión Cromática en Imágenes Monocromo:**
  - Detección estricta de `/Decode [1 0]` para no invertir mapas de bits en blanco y negro al extraer o comprimir.

---

## [1.0.3] - Verdant Mainline (2026-10-23)

### Fixed
- Saneamiento de hit-testing Win32 ante escalado High-DPI en portátiles (`WM_NCHITTEST`).
- Selectores deterministas y seguros de apertura de archivos (`get_default_open_dir`).
- Desborde horizontal y recorte de controles en el Editor Visual para resoluciones 720p/768p.
- Aislamiento estricto de rutas de exportación y saneamiento de paths temporales.

---

## [1.0.2] - Verdant (2026-10-22)

### Changed
- Optimización de geometría y márgenes de ventana en pantallas portátiles.
- Ajustes de integración con Inno Setup para permisos de instalación por usuario (`HKA`).
- Limpieza de iconos y accesos en barra de tareas de Windows.

---

## [1.0.1] - Verdant (2026-10-21)

### Added
- Estandarización de marca a SupraPDF Studio.
- Saludo de bienvenida en pantalla de inicio extrayendo el nombre de usuario local mediante `Secur32.dll`.
- Incorporación de registros de arquitectura (ADR-001 a ADR-004) y especificación formal de requisitos.
- Soporte inicial multilingüe en 6 idiomas y clarificación proactiva en el Asistente NLU.

---

## [1.0.0] - Verdant (2026-10-20)

### Added
- Lanzamiento inicial de la suite documental 100% Offline (Air-Gapped) para Windows.
- 10 paneles base: Unir, Dividir, Comprimir, Seguridad, Organizar, Conversiones, Editor, Historial, Asistente IA, Configuración.
- Integración nativa Win32 (Aero Snap magnético y soporte para JumpList).
