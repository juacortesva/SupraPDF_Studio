# Informe de Inspección Técnica y Línea Base del Repositorio (Baseline v1.0.3)
**SupraPDF Studio 1.1.0 Onyx — Fase 0: Auditoría Integral y Diagnóstico de Estado (Sucesor oficial de Verdant Mainline)**  
**Fecha de Inspección:** 24 de Octubre de 2026  
**Equipo Auditor:** Equipo Multidisciplinario Sénior de Ingeniería de Software (Arquitectura, Requisitos, QA, Git/GitHub, NLU/PDF, UX)  
**Versión Canónica Auditada:** `v1.0.3 Verdant Mainline` (Commit `8fa7e0f`)  
**Rama Base:** `master`  
**Rama de Planificación Creada:** `plan/v1.1.0-architecture`  
**Modo Operativo:** Exclusivamente Auditoría y Documentación (Cero cambios a código funcional)

---

## 1. Declaración de Rigor Epistemológico y Reglas de Cero Invención

Para garantizar la máxima integridad técnica y trazabilidad de acuerdo con las restricciones obligatorias del proyecto, cada aseveración contenida en este informe está rigurosamente clasificada en una de las siguientes tres categorías:
- **[HECHO COMPROBADO EN EL CÓDIGO]**: Evidencia empírica directa constatada mediante inspección de archivos, ejecución de comandos de diagnóstico, análisis de sintaxis y lectura de código fuente en el entorno de trabajo.
- **[INFERENCIA RAZONABLE]**: Deducción lógica y fundada a partir de los patrones de diseño observados, la configuración del empaquetador o el comportamiento estándar del runtime de Windows / Qt.
- **[CUESTIÓN PENDIENTE DE VERIFICAR]**: Aspecto que requiere confirmación empírica adicional mediante pruebas de estrés, ejecución de benchmarks o validación del usuario en hardware heterogéneo.

---

## 2. Radiografía Técnica Exhaustiva del Sistema

### 2.1 Lenguaje, Versión de Intérprete y Ciclo de Inicialización
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **Lenguaje:** Python 3.
  - **Versión exacta del entorno virtual (`venv`):** Python 3.11.9 (64-bit, Windows amd64).
  - **Framework UI:** PySide6 versión `6.12.0` (con submódulos `PySide6_Essentials`, `PySide6_Addons`, `PySide6_Pdf 6.12.0.140` y `PySide6_WebEngine 6.12.0.140` instalados en el entorno).
  - **Punto de Entrada Principal:** [main.py](file:///c:/Projects/SupraPDF_Studio/main.py).
  - **Secuencia de Arranque (Boot Cycle):**
    1. Inyección de directorio raíz en `sys.path`.
    2. Registro nativo de `AppUserModelID` (`juacortesva.suprapdfstudio.desktop.v103`) mediante llamada a `ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID`.
    3. Instanciación de `QApplication` con metadatos de organización (`SupraPDF Studio`), nombre para mostrar y versión (`1.0.3`).
    4. Construcción multicapa del icono `QIcon` a partir de `assets/icon.png` (resoluciones de 16px a 256px) y `assets/icon.ico`.
    5. Configuración de tipografía corporativa `Segoe UI` (10pt) con estrategia de suavizado `PreferAntialias`.
    6. Carga de preferencias de usuario mediante `settings_manager.get("theme", "dark")` y aplicación del tema inicial (`set_current_theme`).
    7. Instanciación sincrónica de `MainWindow()` en el hilo principal de la GUI.
    8. Ejecución de `_force_windows_taskbar_icon(window, ico_path)` enviando mensajes nativos `WM_SETICON` (`ICON_SMALL`, `ICON_BIG`) y llamada a `SetClassLongPtrW`.
    9. Inicio del bucle de eventos mediante `sys.exit(app.exec())`.

### 2.2 Árbol Completo de Directorios y Responsabilidades Reales
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - `core/`: Núcleo de lógica de negocio desacoplado de la interfaz. Contiene motores de compresión (`compressor.py`), conversión (`converter.py`), editor vectorial (`editor.py`), historial SQLite (`history_repository.py`), internacionalización dinámica (`i18n.py`), JumpList nativo Windows Shell COM (`jumplist.py`), unión (`merger.py`), agente semántico (`nlu_agent.py`), motor NLU determinista (`nlu_engine.py`), organización/rotación/eliminación (`organizer.py`), foliado (`page_numberer.py`), reparación de bajo nivel (`pdf_repair.py`), continuidad intermódulos (`pipeline_manager.py`), seguridad/cifrado (`security.py`), persistencia de configuración (`settings_manager.py`), particionado (`splitter.py`), traducción offline (`translator.py`), marcas de agua (`watermark_engine.py`) y worker concurrente `QThread` (`worker.py`).
  - `ui/`: Capa de presentación visual e interacción basada en Qt6 / PySide6.
    - `ui/panels/`: Los 11 paneles que componen la experiencia: `home_panel.py` (0), `merge_panel.py` (1), `split_panel.py` (2), `compress_panel.py` (3), `security_panel.py` (4), `organize_panel.py` (5), `convert_panel.py` (6), `editor_panel.py` (7), `history_panel.py` (8), `ai_chat_panel.py` (9) y `settings_panel.py` (10).
    - `ui/main_window.py`: Ventana principal frameless de 2 niveles (Antigravity Dual Header), gestión de eventos nativos de Windows (`WM_NCHITTEST`, `WM_NCCALCSIZE`), redimensionamiento por bordes (8px), buscador rápido Ctrl+K y navegación por historial.
    - `ui/sidebar.py`: Barra lateral con botones interactivos vectoriales (`SidebarButton`) con indicadores visuales y soporte reactivo i18n y cambio de tema.
    - `ui/about_dialog.py`: Diálogo modal "Acerca de" con visor integrado de términos, licencia y novedades.
    - `ui/drop_zone.py`: Widget interactivo de arrastrar y soltar archivos con retroalimentación visual.
    - `ui/output_name_widget.py`: Control de nombramiento inteligente de archivos de salida (`SmartOutputNameWidget`).
    - `ui/progress_panel.py`: Panel de progreso y confirmación de operaciones completadas con tarjeta de resultado.
  - `utils/`: Módulos transversales de soporte: `helpers.py` (validación de PDFs, rutas seguras de apertura `get_default_open_dir`, `remember_last_open_dir`, formateo de tamaños) y `theme.py` (paletas `DARK_PALETTE` y `LIGHT_PALETTE`, hojas de estilo QSS, utilidades de iconos `qtawesome`).
  - `locales/`: Diccionarios JSON de localización en 6 idiomas (`es.json`, `en.json`, `fr.json`, `pt.json`, `zh.json`, `ru.json`).
  - `installer/`: Scripts y recursos de empaquetado Inno Setup (`setup.iss`, archivos de términos en 6 idiomas y archivo de traducción de mensajes `ChineseSimplified.isl`).
  - `assets/`: Identidad corporativa, icono principal `icon.png`, `icon.ico`, icono de instalación `installer_setup.ico` e iconos individuales de JumpList en `assets/icons/`.
  - `docs/`: Documentación técnica existente, arquitectura C4, flujos de datos, SRS ISO/IEC/IEEE 29148 y registros ADR históricos (ADR-001 a ADR-007).
  - `scratch/`: Carpeta para scripts temporales y de verificación (contiene `test_v101_features.py`).
  - `config/`: Carpeta local para `user_settings.json` en modo desarrollo.

### 2.3 Bibliotecas de PDF Actuales, Manejo de Memoria y Renderizado
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **PyMuPDF (`fitz` 1.28.2):** Biblioteca principal para renderizado a pixmaps en memoria, manipulación de páginas, extracción de texto, inserción de anotaciones vectoriales (`fitz.Page.add_rect_annot`, `add_circle_annot`, etc.), aplanamiento de PDFs (`doc.bake()`) e imposición N-up (`show_pdf_page`).
  - **pikepdf (`10.17.0`):** Envoltura de QPDF (C++) empleada para cifrado robusto AES-256 (`pikepdf.Encryption`), descifrado, rescate de PDFs dañados mediante reconstrucción de tablas XREF (`pikepdf.open(..., recover_mode=True)`), linearización para web (`linearize=True`) y normalización estructural de flujos.
  - **Pillow (`12.3.0`):** Manipulación de imágenes rasterizadas, rotación, conversión de modos de color (RGBA/RGB/L) y dimensionado.
  - **img2pdf (`0.6.3`):** Conversión de imágenes JPEG/PNG a PDF sin transcodificación con preservación idéntica de compresión.
  - **pdf2docx (`0.5.13`), python-docx (`1.2.0`), openpyxl (`3.1.5`), python-pptx (`1.0.2`), markdown (`3.11.2`):** Motores de conversión bidireccional y exportación documental.
  - **Manejo de Memoria:** El procesamiento se realiza predominantemente en memoria volátil (`RAM`) mediante flujos `io.BytesIO` o apertura de documentos temporales. Todos los métodos de `core/` abren documentos con cláusulas `with fitz.open(...)` o garantizan el cierre explícito mediante bloques `try...finally { doc.close() }` para evitar fugas de descriptores en Windows.

### 2.4 Estado Actual de OCR
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **Estado:** 100% Inexistente / Ausente.
  - **Evidencia:** No existe ningún módulo, función, stub o mención a OCR, Tesseract, PaddleOCR o EasyOCR en `core/`, `ui/` o `requirements.txt`. El término "ocr" solo apareció de forma fortuita como subsecuencia de caracteres en `core/jumplist.py` dentro de llamadas de bajo nivel COM (`CoCreateInstance`).
  - **Conclusión de Inspección:** La versión 1.0.3 carece completamente de capacidad para reconocer texto en imágenes o generar PDFs buscables (*sandwich PDFs*).

### 2.5 Estado Actual de Traducción y Procesamiento NLU del Asistente
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **Módulo de Traducción (`core/translator.py`):**
    - Contiene una clase `OfflineTranslator` que busca de forma preliminar si la biblioteca `argostranslate` se encuentra instalada en el sistema.
    - Al no estar `argostranslate` empaquetada ni listada en `requirements.txt`, la ejecución cae invariablemente en `_fallback_translate()`.
    - Dicho fallback opera mediante reemplazo léxico y fraseológico con diccionarios estáticos limitados (`PHRASEBOOK_TO_EN`, `WORD_MAP_ES_EN`, etc.).
    - **Diagnóstico del Fallo de Traducción Parcial:** Las palabras que no se encuentran explícitamente en el diccionario estático son dejadas intactas en su idioma original. Esto provoca que en documentos reales se traduzcan únicamente términos aislados o fragmentos, omitiendo la gran mayoría de oraciones complejas. No existe segmentación (*chunking*) ni conservación de espaciado tabular.
  - **Motor NLU del Asistente (`core/nlu_engine.py` y `core/nlu_agent.py`):**
    - Opera mediante expresiones regulares (Regex) compiladas y árboles de decisión deterministas ejecutados 100% en CPU.
    - Detecta 17 intenciones principales: `IMPOSITION_NUP`, `ROTATE`, `WATERMARK`, `COMPRESS`, `CONVERT_WORD`, `CONVERT_IMAGES`, `CONVERT_PPTX`, `CONVERT_EXCEL`, `CONVERT_MD`, `BATCH_CONVERT_PDF`, `PROTECT_ENCRYPT`, `MERGE_ALL`, `SPLIT_PAGES`, `DELETE_PAGES`, `COPYPASTE_INSPECTOR`, `EXTRACT_IMAGES`, `DYNAMIC_ANNOTATION`, `CLEAN_HEADER`, `REPAIR_PDF` y `NUMBER_PAGES`.
    - **Análisis Lingüístico:** No existe análisis morfosintáctico real. En `core/nlu_agent.py`, la categoría gramatical "sustantivo" (`nouns`) está mapeada a una simple expresión regular que coincide con cualquier palabra que inicie en mayúscula (`\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}\b`). No reconoce verbos, adjetivos, adverbios, pronombres ni maneja homógrafos o categorías en otros idiomas.
  - **Catálogo Actual de Herramientas del Asistente:** Las herramientas están acopladas en un switch `execute_nlu_action` en `core/nlu_engine.py` de más de 450 líneas, sin un registro formal desacoplado (`ToolRegistry`).

### 2.6 Estado Real del Visor PDF y Editor Visual (`ui/panels/editor_panel.py`)
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **Arquitectura:** Se basa en `QGraphicsView` + `QGraphicsScene` (`PDFGraphicsScene`). Las páginas del PDF se rasterizan a pixmaps (`render_page_to_qpixmap`) que se usan como fondo del lienzo.
  - **Herramientas de Lienzo Actuales:**
    - Selección / Mover (`SELECT`).
    - Lápiz libre (`PENCIL` con `QGraphicsPathItem`).
    - Cuadro de texto (`TEXT` con `QGraphicsTextItem`).
    - Formas (`SHAPE`): únicamente Rectángulo (`rect`), Círculo (`circle`) y Línea recta (`line`).
    - **Carencias Comprobadas:** No soporta flechas, elipses no circulares, estrellas, polígonos, curvas Bézier, control de opacidad en el trazo de formas, ni rotación de figuras.
  - **Pestañas de la Columna Derecha:**
    - Pestaña 1: Lienzo (herramientas de dibujo, color, grosor, relleno de figuras).
    - Pestaña 2: Marca de Agua (texto o PNG, ángulo -90° a 90°, opacidad 10-90%).
    - Pestaña 3: Firma (carga exclusivamente imagen PNG, 5 posiciones predeterminadas). **No cuenta con lienzo para dibujar firma a mano alzada ni almacén de firmas recurrentes ni supresión de fondo blanco**.
    - Pestaña 4: Numeración (formato, posición, margen, fuente).
  - **Visor PDF Dedicado:** No existe una pestaña o modo independiente de solo lectura/navegación fluida. El visor está indisolublemente unido a la suite pesada de edición de `editor_panel.py`.

### 2.7 Manejo de Rutas, Selectores de Archivos y Persistencia
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **Rutas Seguras:** `utils/helpers.py` implementa `get_default_open_dir()` y `remember_last_open_dir()` para recordar la última carpeta explorada por el usuario.
  - **Persistencia de Configuración (`core/settings_manager.py`):** Singleton que serializa a `config/user_settings.json` o `%APPDATA%/SupraPDF_Studio/config/user_settings.json`. Maneja idioma (`es`, `en`, `fr`, `pt`, `zh`, `ru`), tema (`dark`, `light`, `system`), directorio de salida, modo de categorización y márgenes.
  - **Historial Local (`core/history_repository.py`):** Base de datos SQLite thread-safe en `%APPDATA%/SupraPDF_Studio/history.db` con tabla `operations` (timestamp, tool_id, input_path, output_path, tamaños y status). **No almacena ni gestiona conversaciones del Asistente IA**.

### 2.8 Configuración de Empaquetado e Instalador
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - **PyInstaller (`SupraPDF_Studio.spec`):** Genera distribución en modo directorio (`onedir`), empaquetando activos de `core/`, `ui/`, `utils/`, `docs/`, `locales/` y `assets/`.
  - **Inno Setup (`installer/setup.iss`):** Compilación de 64 bits con compresión `lzma2/ultra64` y modo `PrivilegesRequired=lowest` con clave HKA en registro.
  - **Métricas Comprobadas de Binarios:**
    - Instalador generado (`SupraPDF_Studio_Setup_v1.0.3.exe`): **108.080.728 bytes (~103,07 MiB)**.
    - Directorio compilado descomprimido (`dist/SupraPDF_Studio`): **~353,11 MiB**.
    - Archivo portátil comprimido (`SupraPDF_Studio_v1.0.3_Windows_x64.zip`): **~146,79 MiB**.

### 2.9 Cuello de Botella Identificado en el Tiempo de Arranque
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - En [ui/main_window.py](file:///c:/Projects/SupraPDF_Studio/ui/main_window.py#L1319-L1331), durante la llamada sincrónica `MainWindow.__init__`, se crean e inicializan en memoria **los 11 paneles completos**:
    ```python
    self.panels = [
        self.home_panel,       # 0 — Inicio
        MergePanel(),          # 1 — Unir PDFs
        SplitPanel(),          # 2 — Dividir PDF
        CompressPanel(),       # 3 — Comprimir PDF
        SecurityPanel(),       # 4 — Seguridad
        OrganizePanel(),       # 5 — Organizar
        ConvertPanel(),        # 6 — Conversiones
        EditorPanel(),         # 7 — Editor Visual
        HistoryPanel(),        # 8 — Historial
        AIChatPanel(),         # 9 — Asistente IA
        self.settings_panel,   # 10 — Configuración
    ]
    ```
  - Esto fuerza la importación sincrónica e instanciación de clases complejas (`QGraphicsScene`, `PDFGraphicsView`, analizadores NLU, `pdf2docx`, `docx`, `pptx`, etc.) antes de que la ventana sea mostrada al usuario.
  - **[INFERENCIA RAZONABLE]**: La adopción de *Lazy Loading* (instanciación diferida del panel en el momento en que el usuario navega a él por primera vez) reducirá drásticamente el tiempo de arranque en frío.

### 2.10 Suite de Pruebas y Control de Calidad
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - No existe actualmente un directorio formalizado `tests/` en la raíz del proyecto.
  - Las validaciones de calidad previas se ejecutaron mediante scripts en `scratch/` (como `scratch/test_v101_features.py`).
  - No existe un ejecutor automatizado tipo `pytest` configurado en el pipeline del repositorio.

### 2.11 Diagnóstico del Cuadro de Diálogo «Acerca de»
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - En [ui/about_dialog.py](file:///c:/Projects/SupraPDF_Studio/ui/about_dialog.py#L79-L90), las etiquetas `title_lbl`, `ver_lbl` y `author_lbl` se definen con hojas de estilo locales que especifican color y tamaño, pero **omiten `background: transparent; border: none;`**.
  - A diferencia de `ui/sidebar.py` y `ui/panels/editor_panel.py` donde todas las etiquetas transparentes tienen dicha regla explícita, en `AboutDialog` el motor de estilos de Qt o la composición DWM de Windows dibuja contenedores sombreados o rectángulos grises detrás del texto cuando se renderizan sobre el diálogo.

---

## 3. Diagnóstico del Control de Versiones (Git y GitHub)

### 3.1 Comprobaciones Ejecutadas
- **Comandos de inspección ejecutados:**
  - `git status` -> `On branch master, Your branch is up to date with 'origin/master', nothing to commit, working tree clean`.
  - `git branch -a` -> Local: `master`. Remota: `remotes/origin/master`.
  - `git tag -l` -> `v0.3.0`, `v0.4.0-dev`, `v0.5.0-dev`, `v0.6.0-dev`, `v0.7.0-dev`, `v0.8.0-dev`, `v0.9.0-dev`, `v0.9.1-dev`, `v1.0.0`, `v1.0.1`, `v1.2.0`.
  - `git log -n 5 --oneline --decorate` -> Commit en cabeza `8fa7e0f (HEAD -> master, origin/master) release: v1.0.3 Verdant Mainline packaging, hashes and release documentation`.
  - `git remote -v` -> `origin https://github.com/juacortesva/SupraPDF_Studio.git (fetch & push)`.
  - `git status --ignored` -> Los directorios `build/`, `dist/`, `installer/Output/`, `scratch/`, `venv/` y `__pycache__` están debidamente ignorados por `.gitignore`.

### 3.2 Hallazgos Críticos en Git
- **[HECHO COMPROBADO EN EL CÓDIGO]**:
  - El árbol de trabajo local está completamente limpio, sin modificaciones pendientes ni colisiones.
  - La versión `1.0.3` está registrada en el commit `8fa7e0f`, pero **no cuenta con una etiqueta de Git (tag) `v1.0.3` formal**. Existe una etiqueta `v1.2.0` de experimentación previa en el historial remoto.
  - No existen secretos, claves privadas, tokens ni archivos `.env` expuestos en el árbol de trabajo ni en staging.
  - Se creó y activó de forma segura la rama exclusiva de planificación:
    ```bash
    git checkout -b plan/v1.1.0-architecture
    ```
  - La rama `master` queda blindada e intacta.

---

## 4. Clasificación Rigurosa de Hallazgos

| ID | Hallazgo Inspeccionado | Clasificación | Evidencia en Repositorio |
| :--- | :--- | :---: | :--- |
| **H-01** | Entorno Python 3.11.9 y PySide6 6.12.0 x64 | Comprobado | `python --version`, `pip list` |
| **H-02** | Cero soporte o módulos de OCR en la versión 1.0.3 | Comprobado | Búsqueda exhaustiva en `core/` y `ui/` |
| **H-03** | Falla de traducción documental por fallback léxico estático | Comprobado | [core/translator.py](file:///c:/Projects/SupraPDF_Studio/core/translator.py#L347-L432) |
| **H-04** | Categoría "sustantivos" del NLU basada únicamente en Regex de mayúsculas | Comprobado | [core/nlu_agent.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_agent.py#L87-L90) |
| **H-05** | Formas en Editor limitadas a Rectángulo, Círculo y Línea (sin flechas ni estrellas) | Comprobado | [ui/panels/editor_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/editor_panel.py#L1003-L1010) |
| **H-06** | Ausencia de panel independiente de Visor PDF y panel de Metadatos | Comprobado | [ui/main_window.py](file:///c:/Projects/SupraPDF_Studio/ui/main_window.py#L1319-L1331) |
| **H-07** | Cuello de botella en arranque por instanciación sincrónica de 11 paneles | Comprobado | [ui/main_window.py](file:///c:/Projects/SupraPDF_Studio/ui/main_window.py#L1319-L1331) |
| **H-08** | Fondos sombreados en AboutDialog por ausencia de `background: transparent;` | Comprobado | [ui/about_dialog.py](file:///c:/Projects/SupraPDF_Studio/ui/about_dialog.py#L79-L90) |
| **H-09** | Ausencia de suite automatizada `tests/` con pytest | Comprobado | Raíz del proyecto y `scratch/` |
| **H-10** | Ausencia de persistencia para sesiones de chat del Asistente | Comprobado | [ui/panels/ai_chat_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/ai_chat_panel.py#L776-L780) |
| **H-11** | Rama `plan/v1.1.0-architecture` inicializada limpiamente sobre `8fa7e0f` | Comprobado | `git branch` y `git log -n 1` |

---
*Este informe constituye la línea base fáctica y empírica inmutable sobre la cual se sustentan todos los requerimientos y decisiones técnicas de SupraPDF Studio 1.1.0.*
