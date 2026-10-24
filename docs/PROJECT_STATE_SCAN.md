# Dossier de Estado del Proyecto y Radiografía Técnica (PROJECT_STATE_SCAN)
**SupraPDF Studio — v1.0.3 "Verdant Mainline"**  
*Fecha de auditoría:* 23 de Octubre de 2026  
*Autor y Líder de Desarrollo:* Juan David Cortés (`juacortesva`)  
*Contacto Oficial:* `juacortesva@unal.edu.co`  
*Entorno de referencia:* Windows 11 / Windows 10 (Arquitectura x86_64)  
*Versión Canónica de Producción:* `v1.0.3 Verdant Mainline` (Desktop Suite) / `v0.1.0` (Web Portal i18n)

---

## 1. Estado del Proyecto y Ficha Técnica

### 1.1 Linaje Evolutivo y Estado Operativo
SupraPDF Studio ha consolidado su versión canónica de producción estable **v1.0.3 "Verdant Mainline"**, tras completar con éxito las fases de pre-lanzamiento v1.0.0 "Verdant", la unificación de identidad v1.0.1, los ajustes Win32 de v1.0.2 y el hotfix crítico de producción v1.0.3 (saneamiento de hit-testing High-DPI, selectores seguros de apertura, editor visual responsivo 720p/768p y certificación QA de rutas de salida).

La suite ha sido concebida, desarrollada y empaquetada como una aplicación de escritorio nativa orientada a la **soberanía total de datos, privacidad absoluta y ejecución local desacoplada**, bajo un paradigma estricto **100% Offline (Air-Gapped)**: sin telemetría, sin conexiones a APIs de terceros, sin procesamiento en servidores en la nube y sin modelos de suscripción periódica.

```
[Sprint v1.0.0 Verdant] ───► [Release v1.0.1] ───► [Producción v1.0.2] ───► [Hotfix Producción v1.0.3]
 • Core 10 Paneles            • Desacople Settings   • Geometría Laptop/DPI   • Saneamiento High-DPI Win32
 • Conversor Markdown .md     • Extracción Secur32   • Inno Setup HKA (Err 5) • Selectores Apertura Seguros
 • Auditoría Tema Claro       • Paridad Motores Core • Taskbar Limpio Marca   • Editor Responsivo 720p/768p
 • NLU Clarificación RAM      • Estandarización EULA • EULA & SHA-256 Hashes  • Aislamiento QA In/Out
```

### 1.2 Ficha Técnica del Sistema

| Parámetro | Especificación Técnica |
| :--- | :--- |
| **Nombre Oficial** | SupraPDF Studio |
| **Versión Canónica** | v1.0.3 |
| **Nombre Clave de Versión** | Verdant Mainline |
| **Volumen de Código** | ~21.000 LOC estructuradas en `core/`, `ui/`, `utils/`, `locales/` |
| **Filosofía de Aislamiento** | 100% Offline, Cero Nube, Procesamiento en RAM Volátil, Licencia Personal Gratuita (EULA) |
| **Contacto Oficial** | `juacortesva@unal.edu.co` (Sustitución corporativa global) |
| **Framework de Interfaz** | PySide6 6.7+ (Qt para Python) con integración Fluent UI Windows 11 |
| **Motor Vectorial y Gráfico** | PyMuPDF (`fitz` 1.24+), QPainter, QGraphicsScene / QGraphicsView, QtAwesome (FontAwesome 5 Solid) |
| **Motor Criptográfico y PDF** | Pikepdf (QPDF C++ Core Engine), PyMuPDF Crypt, hashlib, AES-256 CBC/GCM |
| **Librerías de Procesamiento** | python-docx, openpyxl, python-pptx, markdown, reportlab, Pillow, img2pdf |
| **Motor NLU Local** | Heurístico, determinista y conversacional 100% en CPU (Clarificación proactiva, memoria de sesión en RAM, 6 idiomas) |
| **Persistencia Local** | SQLite 3 (`data/history.db`), JSON estructurado (`config/user_settings.json`) |
| **Integración con el SO** | Win32 Frameless con Aero Snap magnético, Windows Shell COM (JumpList en barra de tareas), Secur32 API |
| **Empaquetado y Distribución** | PyInstaller (Standalone Onedir), Inno Setup Compiler 6+ (LZMA2 Ultra) y Paquete Portable `.zip` |

---

## 2. Resumen de Implementaciones Recientes

### 2.1 Soporte Nativo Bidireccional para Markdown (.md)
Se implementó un flujo integral de conversión e ingesta de documentos Markdown en todo el ecosistema:
1. **Conversor de Markdown a PDF (`core/converter.py` -> `md_to_pdf`)**:
   - Transforma archivos `.md` / `.markdown` a PDF vectorial de alta fidelidad tipográfica.
   - Utiliza la librería Python `markdown` con extensiones de nivel corporativo: `extra`, `tables`, `fenced_code`, `nl2br` y `sane_lists`.
   - Incorpora motor fallback propio (`_markdown_to_html_fallback`) para entornos donde la librería externa no se encuentre disponible.
   - Renderizado con PyMuPDF (`fitz.Story`) empleando la hoja de estilos "Verdant CSS" (paleta `#22C55E`, tipografía Segoe UI / Inter, bloques de código estilizados y espaciado de lectura ergonómico).
2. **Conversor de PDF a Markdown (`core/converter.py` -> `pdf_to_md`)**:
   - Extracción estructurada y limpia de documentos PDF (`_extract_page_markdown_structured`).
   - Identificación y formateo de jerarquías de títulos (`#`, `##`, `###`), párrafos, texto en negrita/cursiva, listas ordenadas y tablas de datos Markdown.
3. **Integración en Paneles Operativos**:
   - **Panel 6 (Conversiones)**: Tarjetas interactivas dedicadas para *Markdown (.md) a PDF* y *PDF a Markdown (.md)*.
   - **Panel 9 (Asistente IA)**: Soporte completo para arrastrar y soltar (Drag & Drop) de archivos `.md`, cargando su contenido en el contexto conversacional del asistente.
4. **Intenciones NLU y Soporte i18n**:
   - Reconocimiento determinista de comandos en lenguaje natural para conversión de Markdown en los 6 idiomas del sistema.

### 2.2 Auditoría Integral del Tema Claro (Light Clean) y Contraste
Se ejecutó un barrido exhaustivo en los 10 paneles y componentes para garantizar una experiencia visual óptima en entornos iluminados:
- **Armonización de Paleta**: Definición rigurosa de `LIGHT_PALETTE` en [`utils/theme.py`](file:///c:/Projects/SupraPDF_Studio/utils/theme.py) (`bg_root: #F1F5F9`, `bg_primary: #F8FAFC`, `bg_secondary: #FFFFFF`, `text_main: #0F172A`).
- **Contraste de Tipografía y Controles**: Corrección de textos grises de bajo contraste en tablas de historial, diálogos modales (`AboutDialog`, `FeedbackDialog`) y tarjetas del Home Dashboard.
- **Limpieza de Bordes**: Supresión de bordes residuales o líneas inferiores en etiquetas de marca y menús contextuales.
- **Detección Automática del Sistema**: Conmutación dinámica del tema al detectar cambios en el registro de Windows (`AppsUseLightTheme`).

### 2.3 Modularización de Core y Nuevos Motores Especializados
Se desacoplaron tres motores independientes en `core/` para robustecer la arquitectura y alcanzar paridad con el Asistente IA:
1. **`core/pdf_repair.py`**:
   - Saneamiento estructural y recuperación de tablas de referencia cruzada (XRef) corruptas.
   - Estrategia en dos fases: intento primario estricto con `pikepdf` (motor QPDF C++) y fallback secundario de reconstrucción de objetos huérfanos con `PyMuPDF`.
2. **`core/page_numberer.py`**:
   - Foliado paramétrico de alta precisión para expedientes judiciales, administrativos y académicos.
   - Soporta selección de cuadrante/coordenadas, márgenes milimétricos, número de inicio y plantillas dinámicas (`"Página {N} de {TOTAL}"`, `"Folio {N}"`).
3. **`core/watermark_engine.py`**:
   - Motor vectorial de estampado morfológico con control exacto de ángulo de rotación, escala tipográfica, color RGB y canal alfa de transparencia.

### 2.4 Memoria de Sesión y Diálogos de Clarificación Proactiva NLU
El motor de lenguaje natural offline (`core/nlu_engine.py`) alcanzó paridad 1:1 con la interfaz gráfica:
- **Reconocimiento Total**: Soporta el 100% de las herramientas (`MERGE`, `SPLIT`, `COMPRESS`, `PROTECT`, `UNLOCK`, `WATERMARK`, `REPAIR_PDF`, `NUMBER_PAGES`, `CONVERT_MD`, `CONVERT_IMAGES`).
- **Clarificación Interactiva**: Si el usuario emite una orden con parámetros faltantes (ej: *"protege mi documento"* sin indicar contraseña), el motor no descarta la acción; genera un diálogo interactivo solicitando el dato puntual.
- **Memoria de Sesión en RAM**: Almacena en memoria volátil el documento de trabajo y la operación pendiente, completando la tarea en cuanto el usuario responde.

### 2.5 Extracción Nativa de Nombres de Pila Win32 (`Secur32.dll`)
- Consulta directa mediante `ctypes` y `Secur32.dll` invocando `GetUserNameExW(NameDisplay)`.
- Algoritmo de filtrado hispano: en nombres compuestos (ej: *"Juan David Cortés Vaca"*), extrae únicamente el nombre de pila (*"Juan David"*), integrándolo de forma natural al saludo del Home Dashboard (*"Buenos días, Juan David"*).

### 2.6 Geometría Adaptativa y Centrado Dinámico Seguro (Hotfix v1.0.2)
- **Diagnóstico del Desbordamiento**: En pantallas de portátil (1366x768 nativo o 1080p con escalado al 125%/150%), la altura útil es inferior a 720 px. La dimensión estática previa de 800 px arrojaba coordenadas `y` negativas al centrar la ventana, expulsando la barra de título fuera del monitor.
- **Cálculo Basado en `availableGeometry()`**: En `MainWindow._init_adaptive_geometry()`, el tamaño inicial se adapta al 85%-88% del espacio útil real con márgenes de seguridad.
- **Clamping Estricto en `_center_on_screen()`**: Garantiza que `y` jamás sea menor que `geo.y()` (`y = geo.y() + max(0, (geo.height() - h) // 2)`).
- **Ajuste de Navegación Lateral**: Se optimizó la altura de los botones de la barra lateral a 40 px, asegurando que los 11 módulos queden visibles simultáneamente sin scroll en pantallas compactas.

### 2.7 Saneamiento de Instalador Inno Setup y Marca en Windows
- **Corrección de Registro (Error Código 5)**: Sustitución de `HKCR` por la raíz automática `HKA` (`Software\Classes\Applications\SupraPDF_Studio.exe`) en `installer/setup.iss`, garantizando instalación exitosa sin requerir privilegios de administrador.
- **Publicador Oficial**: Unificación a "Juan Cortés" en metadatos del instalador, `version_info.txt`, diálogos About y términos legales.
- **Barra de Tareas Limpia**: Configuración de `AppUserModelID` y `FriendlyAppName` en Windows Shell para que el menú contextual de la barra de tareas muestre estrictamente **SupraPDF Studio** (sin sufijos `.exe` ni guiones bajos).
- **Licenciamiento Propietario EULA**: Adopción de términos de licencia comercial personal gratuita en 6 idiomas en el instalador y la suite.

### 2.8 Hotfix Crítico de Estabilidad, Escalado High-DPI y Responsividad (v1.0.3)
Se diagnosticaron, resolvieron y certificaron mediante pruebas automatizadas tres incidentes críticos de producción:

1. **Saneamiento de Hit-Testing Win32 ante Escalado High-DPI (`ui/main_window.py`)**:
   - *Causa Raíz:* En pantallas de portátiles y entornos multi-monitor con escalado (125%, 150%, 175%, 200%), `WM_NCHITTEST` recibía coordenadas físicas de pantalla mientras que el árbol de widgets de Qt operaba en coordenadas lógicas independientes del dispositivo (`devicePixelRatioF()`). La discrepancia provocaba que prácticamente toda la superficie interior de la aplicación fuera interpretada como borde o esquina de redimensionamiento (`HTBOTTOMRIGHT`, `HTRIGHT`, `HTBOTTOM`), bloqueando los clics en botones, tarjetas y controles.
   - *Solución Quirúrgica:* Se implementó la consulta de coordenadas físicas de la ventana con `GetWindowRect`, normalización bidireccional mediante `devicePixelRatioF()`, mapeo relativo del encabezado con `header.mapFrom(self, local_pt)` y precedencia estricta devolviendo `HTCLIENT` cuando el cursor se sitúa sobre controles interactivos (botones de ventana, menús, buscador, tarjetas del dashboard).

2. **Cascada Determinista en Selectores de Apertura (`utils/helpers.py`)**:
   - *Causa Raíz:* Invocaciones a `QFileDialog.getOpenFileName` sin directorio inicial abrían rutas arbitrarias del sistema operativo (ej. `C:\Windows\System32` o el directorio raíz del ejecutable), desconcertando al usuario y requiriendo navegación manual prolongada.
   - *Solución Quirúrgica:* Creación de las funciones auxiliares `get_default_open_dir()` y `remember_last_open_dir()`, aplicando una cascada de fallback determinista: último directorio utilizado en sesión &gt; carpeta `Descargas` (`Path.home() / "Downloads"`) &gt; `Escritorio` &gt; `Documentos` &gt; `Home`. Integrado transversalmente en `DropZone`, `MainWindow`, `EditorPanel` y `AIChatPanel`.

3. **Arquitectura Elástica y Responsividad en Editor Visual (`ui/panels/editor_panel.py`)**:
   - *Causa Raíz:* En resoluciones típicas de portátiles (1024 a 1280 px útiles tras escalado), los botones de acción superior derecha se truncaban (`"Gu..."`), el botón `"Cambiar carp..."` se desbordaba y el canvas se encajonaba. El `QStackedWidget` estándar forzaba a la vista de bienvenida (`empty_view`) a adoptar el ancho mínimo del canvas de edición (`1019 px`).
   - *Solución Quirúrgica:*
     - `ResponsiveStackedWidget`: Subclase desacoplada de `QStackedWidget` que sobreescribe `minimumSizeHint()` y `sizeHint()` para reportar exclusivamente las dimensiones de la página visible activa (`currentWidget()`). Esto redujo el ancho mínimo de bienvenida de 1019 px a ~105 px (-89.7%).
     - Relocalización ergonómica de zoom: Los controles de zoom (-/+, porcentaje, reset, ajustar ancho, ajustar página) se reubicaron desde la cabecera superior a la barra inferior de previsualización (`preview_bar`) dentro de `center_widget`, reduciendo el ancho mínimo del contenedor central de 589 px a 340 px (-42.3%).
     - Optimización de columnas: Barra de herramientas izquierda compactada a 130 px y barra de propiedades derecha compactada a 235 px, logrando un ancho mínimo del editor activo de 709 px (-30.4%) y permitiendo operación sin desbordes desde 1024x600 px.
     - Compactación elástica de `OutputNameWidget`: Flexibilización de campos de texto y combos para adaptarse fluidamente a contenedores compactos.

4. **Certificación QA de Aislamiento de Rutas de Entrada vs. Salida**:
   - Suite de validación automatizada (`scratch/test_output_routing.py`) que certificó con 100% de éxito el desacople total entre los selectores de lectura (`get_default_open_dir()`) y las preferencias persistentes de exportación en `SettingsManager` y `OutputNameWidget`.

---

## 3. Checklist Integral de Módulos y Capacidades

### 3.1 Los 10 Paneles Operativos de la Suite

- [x] **Panel 0: Inicio (Home Dashboard) — `home_panel.py`**:
  - Saludo dinámico horario (*Buenos días*, *Buenas tardes*, *Buenas noches*) combinado con el nombre de pila nativo Win32 o apodo personalizado (`user_nickname`).
  - Frases inspiradoras aleatorias ("Splash Quotes") extraídas de catálogos i18n, formateadas limpiamente sin comillas tipográficas redundantes.
  - 8 tarjetas de acceso directo interactivo a módulos operativos con microinteracciones visuales.
  - Historial reciente de los últimos 5 archivos procesados con botones directos para abrir o revelar en el Explorador de Windows.

- [x] **Panel 1: Unir PDFs (Merge) — `merge_panel.py`**:
  - Zona de arrastrar y soltar masiva con tabla de vista previa de páginas y tamaño.
  - Reordenamiento manual interactivo (subir, bajar, eliminar fila).
  - Preservación íntegra de la tabla de marcadores jerárquicos (Outline) y metadatos del documento.
  - Continuidad de flujo: botón para transferir el archivo unido directamente a otros paneles (Comprimir, Proteger, Foliar).

- [x] **Panel 2: Dividir PDF (Split) — `split_panel.py`**:
  - Modo 1: Extracción por intervalos o listas arbitrarias de páginas (ej: `1, 3, 5-10`).
  - Modo 2: Partición en lotes regulares de *N* páginas por archivo.
  - Modo 3: Ráfaga de extracción de páginas individuales en documentos separados.

- [x] **Panel 3: Comprimir PDF (Compress) — `compress_panel.py`**:
  - Tres presets preconfigurados: Extrema (Bajo DPI), Recomendada (Balance óptimo) y Calidad Máxima.
  - Ajuste manual avanzado: selector de DPI (72 a 300) y factor de calidad de compresión JPEG.
  - Medidor de reducción porcentual de tamaño y ahorro de almacenamiento en disco.

- [x] **Panel 4: Seguridad y Recuperación (Security) — `security_panel.py`**:
  - **Cifrado AES-256**: Contraseña de usuario (apertura) y contraseña de propietario (permisos de impresión, copia y ensamblado).
  - Eliminación definitiva de restricciones mediante contraseña conocida.
  - **Pestaña 2: Marca de Agua Vectorial (`core/watermark_engine.py`)**: Estampado con ángulo de rotación, escala y transparencia alfa configurable.
  - **Pestaña 3: Reparar PDF (`core/pdf_repair.py`)**: Reconstrucción estructural y saneamiento de referencias cruzadas (XRef) corruptas mediante doble motor pikepdf / PyMuPDF.

- [x] **Panel 5: Organizar y Foliar (Organize) — `organize_panel.py`**:
  - Rotación angular selectiva de páginas (90° izquierda, 90° derecha, 180°).
  - Supresión definitiva de páginas específicas sin tocar el archivo fuente.
  - **Pestaña 2: Numerar / Foliar (`core/page_numberer.py`)**: Foliado paramétrico de alta precisión para expedientes académicos y judiciales, con control de coordenadas, margen milimétrico y plantillas dinámicas (`Folio {N}`, `Página {N} de {TOTAL}`).

- [x] **Panel 6: Conversiones Multiformato (Convert) — `convert_panel.py`**:
  - Matriz bidireccional completa.
  - De formatos externos a PDF: Word (`.docx`), Excel (`.xlsx`), PowerPoint (`.pptx`), Texto (`.txt`), Imágenes (`.png`, `.jpg`, `.webp`) y Markdown (`.md`).
  - De PDF a editables: PDF a Word, PDF a Excel, PDF a Imágenes (ZIP o individuales) y PDF a Markdown (.md).

- [x] **Panel 7: Editor y Visor Visual (Editor) — `editor_panel.py`**:
  - Arquitectura responsiva elástica basada en `ResponsiveStackedWidget`, desacoplando la pantalla de bienvenida (DropZone) del lienzo interactivo.
  - Visor de alto rendimiento con carga asíncrona de miniaturas en hilo secundario (`ThumbnailLoaderThread`).
  - Lienzo interactivo `QGraphicsScene` / `QGraphicsView` con soporte para trazo libre, formas geométricas (rectángulos, círculos, líneas), notas de texto, rotación y borrador vectorial.
  - Controles de zoom ergonómicos reubicados en la barra inferior de previsualización (25% a 400%, ajuste de ancho y ajuste de página), optimizando el ancho mínimo del panel a 709 px para pantallas de portátiles (720p/768p).
  - Deshacer/rehacer (`QUndoStack`) y exportación plana del documento consolidando capas vectoriales.

- [x] **Panel 8: Historial y Auditoría (History) — `history_panel.py`**:
  - Base de datos local SQLite persistente (`data/history.db`).
  - Registro de tipo de operación, archivo de entrada, archivo de salida, fecha/hora y estado (`SUCCESS` / `ERROR`).
  - Buscador de texto en tiempo real, filtro por herramientas y acciones directas para abrir archivo, revelar carpeta o purgar registros.

- [x] **Panel 9: Asistente IA Offline (AI Assistant) — `ai_chat_panel.py`**:
  - Motor NLU heurístico y determinista sin conexión externa en 6 idiomas.
  - **Paridad 1:1**: Soporta todas las funciones de la suite vía lenguaje natural.
  - **Diálogos de Clarificación**: Detecta parámetros omitidos y los solicita interactivamente.
  - **Inspector Forense (`PDFInspector`)**: Análisis de micro-texto oculto, párrafos duplicados (detección de copy-paste), inventario de tipografías y cálculo de nivel de riesgo.
  - Tarjetas interactivas con botones para abrir resultados directamente.

- [x] **Panel 10: Configuración y Preferencias (Settings) — `settings_panel.py`**:
  - Conmutador reactivo de idiomas en caliente (sin requerir reinicio de la aplicación).
  - Selector de temas (Oscuro, Claro, Sistema).
  - Entrada de apodo de usuario (`user_nickname`) con guardado instantáneo.
  - Gestión de carpetas de salida predeterminadas (global y por categoría documental).
  - Conmutadores Fluent para apertura automática de archivos y eliminación de metadatos confidenciales.

### 3.2 Integraciones Nativas con Windows
- [x] **Windows JumpList (COM `ICustomDestinationList`)**: Accesos directos contextuales en el icono de la barra de tareas de Windows para abrir directamente los módulos principales (`--action=merge`, `--action=compress`, `--action=security`, `--action=editor`, `--action=ai`).
- [x] **Ventana Frameless con Aero Snap (`utils/win32_frameless.py`)**: Interfaz sin bordes toscos pero conservando el comportamiento nativo de Windows (Snap Assist magnético, sombras DWM, maximizar/restaurar suave).

### 3.3 Cobertura de Internacionalización (i18n)
- [x] Cobertura completa y sincronizada en los 6 catálogos JSON (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
- [x] Emisión de señal `i18n.language_changed` que propaga `retranslate_ui()` de manera reactiva por toda la jerarquía de widgets.

---

## 4. Estado de UI/UX, Estilos y Ergonomía

### 4.1 Identidad Visual y Paleta Corporativa
- **Acento Principal**: Verde Verdant (`#22C55E`), complementado por tonos secundarios (`#16A34A` en hover, `#15803D` en bordes oscuros).
- **Superficies**: Escala moderna de grises Zinc (`#09090B` fondo raíz, `#121215` encabezado, `#18181B` paneles y barra lateral, `#27272A` bordes sutiles).
- **Tipografía**: Fuente del sistema Windows Fluent UI (Segoe UI / Inter) con jerarquía clara y legibilidad mejorada.

### 4.2 Componentes de Navegación y Encabezado
- **Encabezado Dual Frameless (`AntigravityDualHeader`)**:
  - *Fila Superior (36 px)*: Título estilizado ("Supra" blanco + "PDF Studio" verde), menús desplegables clásicos con flotado moderno y botones de control de ventana (Minimizar, Maximizar, Cerrar).
  - *Fila Inferior (50 px)*: Botón Home simétrico (32x32 px) perfectamente alineado con Toggle Sidebar y flechas de navegación Atrás/Adelante; buscador rápido centrado estilo `Ctrl+K`; accesos directos de acción rápida (Carpeta de Salidas y Enlace Web).
- **Menús Flotantes QMenu (`configure_floating_menu`)**:
  - Estilizados con bordes redondeados (`border-radius: 8px`), fondos semi-translúcidos, sombras y padding ergonómico para evitar que se sientan como cajas toscas del sistema clásico.
- **Desacople en Barra Lateral**:
  - El botón de Configuración se ubica en el fondo absoluto de la barra lateral mediante `layout.addStretch()`, separado por una línea divisoria horizontal elegante (`sep_settings`).

---

## 5. Matriz Atómica de Requisitos de Software (ISO/IEC/IEEE 29148)

En la suite de escritorio (`C:\Projects\SupraPDF_Studio\docs\requirements\`), se implementó la especificación formal de requerimientos de software de nivel corporativo bajo el estándar internacional ISO/IEC/IEEE 29148:

* **Estructura Metodológica**:
  - `TEMPLATE.md`: Estructura estándar con identificador, prioridad MoSCoW, precondiciones, flujo principal, flujos alternativos, postcondiciones y criterios de aceptación Gherkin (`Dado / Cuando / Entonces`).
  - `SRS_INDEX.md`: Matriz de trazabilidad y mapa exhaustivo de cobertura.
* **Requerimientos Funcionales (36 especificaciones atómicas en `functional/`):**
  - **Panel 0 (Home):** RF-001 (Dynamic Greeting & Name), RF-002 (Inspirational Quotes), RF-003 (Direct Launch Tiles), RF-004 (Recent Files History).
  - **Panel 1 (Merge):** RF-010 (File List DragDrop), RF-011 (Reordering & Outlines), RF-012 (Merge Execution Pipeline).
  - **Panel 2 (Split):** RF-020 (Page Range Extraction), RF-021 (Fixed Burst Partition), RF-022 (Individual Page Burst).
  - **Panel 3 (Compress):** RF-030 (Flate Stream Optimization), RF-031 (DPI Downsampling Presets), RF-032 (Savings Metric Gauge).
  - **Panel 4 (Security):** RF-040 (AES-256 Encryption), RF-041 (Password Decryption), RF-042 (Vector Watermark Engine), RF-043 (Deep XRef Repair Engine).
  - **Panel 5 (Organize):** RF-050 (Page Rotation Engine), RF-051 (Page Deletion Engine), RF-052 (Parametric Page Numberer).
  - **Panel 6 (Convert):** RF-060 (Office/Text to PDF), RF-061 (Markdown to PDF Engine), RF-062 (PDF to Markdown Engine), RF-063 (PDF to Images/Office).
  - **Panel 7 (Editor):** RF-070 (Interactive Canvas Render), RF-071 (Freehand & Shapes Drawing), RF-072 (Text Annotation & Eraser), RF-073 (Vector Flattening Export).
  - **Panel 8 (History):** RF-080 (SQLite Audit Log Persistence), RF-081 (Log Search & Action Dispatcher).
  - **Panel 9 (AI Assistant):** RF-090 (Deterministic NLU Parser), RF-091 (Proactive Clarification Flow), RF-092 (Forensic PDF Inspector), RF-093 (AI Session State Memory).
  - **Panel 10 (Settings):** RF-100 (Hot-Reload i18n Selector), RF-101 (Theme Engine Switcher), RF-102 (Privacy & Path Preferences).
* **Requerimientos de Sistema (2 especificaciones en `system/`):**
  - `SYS-001`: Win32 Frameless Aero Snap Engine.
  - `SYS-002`: Windows Shell COM Taskbar JumpList.
* **Requerimientos No Funcionales (3 especificaciones en `non-functional/`):**
  - `RNF-001`: Strict Air-Gapped Network Isolation (100% Offline).
  - `RNF-002`: Volatile RAM Processing & Immediate Cleanup.
  - `RNF-003`: Deterministic Binary Packaging (LZMA2 Ultra).

---

## 6. Ecosistema Web y Portal Oficial (`suprapdf-studio-web`)

La plataforma web oficial (`C:\Projects\suprapdf-studio-web`) complementa el ecosistema como el hub comercial de presentación, descargas seguras y documentación pública:

1. **Arquitectura y Stack Tecnológico**:
   - Desarrollada sobre **Astro 7** con compilación estática ultrarrápida (36 páginas en <600 ms).
   - Estilizado moderno con **Tailwind CSS v4** (`@tailwindcss/vite`), optimizado para temas Oscuro y Claro.
   - Internacionalización nativa `astro:i18n` cubriendo los **6 idiomas oficiales** (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
   - Arquitectura DRY de vistas en `src/views/` (`LandingView.astro`, `DownloadsView.astro`, `DocsView.astro`, `NewsView.astro`, `FeedbackView.astro`, `EnterpriseView.astro`).
2. **Telemetría Ética y Analítica**:
   - Integración oficial de **Google Analytics 4** (`G-CZQPY904NN`) en `Layout.astro`.
   - Instrumentación de eventos de conversión para descargas de instalador (`download_installer_exe`) y paquete portable (`download_portable_zip`).
3. **SEO, Sitemap y Verificación en Motores de Búsqueda**:
   - Generación automática de mapa del sitio con `@astrojs/sitemap`.
   - Verificación de propiedad en **Google Search Console** mediante archivo HTML dedicado.
   - Etiquetas Open Graph y Twitter Cards multilingües con descripciones adaptadas por idioma.
4. **Experiencia de Descarga Segura y Modal Pre-Flight**:
   - Modal preventivo educativo (`#download-preflight-modal`) previo a la descarga en `LandingView.astro` y `DownloadsView.astro`.
   - Pestañas interactivas para Google Chrome y Microsoft Edge guiando al usuario sobre cómo sortear los avisos de reputación SmartScreen para software independiente sin certificado EV costoso.
5. **Despliegue Global en Cloudflare Workers CI**:
   - URL activa: `https://suprapdf-studio-web.juacortesva.workers.dev`
   - Distribución perimetral Anycast en más de 300 puntos de presencia globales con SSL/TLS automatizado.
6. **Matriz de Requisitos Web (ISO/IEC/IEEE 29148)**:
   - Especificaciones atómicas completas en `docs/requirements/` con `WEB_SPEC_INDEX.md`, cubriendo RFW-001 a RFW-007 (Funcionales) y RNFW-001 a RNFW-004 (No Funcionales).

---

## 7. Infraestructura, Aprobación GitHub Pack y Hashes Oficiales

### 7.1 Aprobación del GitHub Student Developer Pack
- **Estado Oficial:** **APROBADO el 21 de octubre de 2026**.
- **Beneficiario:** Juan David Cortés (`juacortesva`), Universidad Nacional de Colombia (UNAL), correo institucional verificado `juacortesva@unal.edu.co`.
- **Soporte Académico:** Horario y Reporte de Matrícula semestral validado ante el Sistema de Información Académica (SIA UNAL).
- **Ventana de Propagación de Beneficios:** Período de 72 horas para activación de acuerdos de socios.
- **Hoja de Ruta de Dominio Propio:**
  - Canje de dominio anual gratuito: candidato `.me` en Namecheap (`suprapdf.me`) o `.tech` en Radix (`suprapdf.tech`).
  - Vinculación DNS a la plataforma Cloudflare Workers para reemplazar la URL de desarrollo.

### 7.2 Binarios de Producción Oficiales (`v1.0.2`)
Los artefactos binarios finales de la suite de escritorio fueron empaquetados y validados criptográficamente:

| Archivo Binario | Tamaño | Algoritmo | Hash Criptográfico SHA-256 |
| :--- | :--- | :--- | :--- |
| **Instalador Oficial Windows**<br>`SupraPDF_Studio_Setup_v1.0.2.exe` | 103.33 MiB (108,347,521 B) | SHA-256 | `2ae7de9a07f90443bfb00df3a20b7d066ad8ea1eb16e5eb9e08d4e900230de48` |
| **Paquete Portable ZIP**<br>`SupraPDF_Studio_v1.0.2_Windows_x64.zip` | 147.86 MiB (155,042,730 B) | SHA-256 | `342921c1b3ac1d8b924c231a54287477152ba0a1c227ca8bea23d9b5a57ceae9` |

- **Publicación Oficial:** Disponibles y actualizados en GitHub Releases en el repositorio público [`juacortesva/suprapdf-studio-releases`](https://github.com/juacortesva/suprapdf-studio-releases/releases/tag/v1.0.2).

---

## 8. Hoja de Ruta Inmediata y Evolución Futura (Ciclo v1.0.2 / v1.1.0)

El desarrollo del proyecto se estructura en tres ejes estratégicos, priorizando la experiencia del usuario y la expansión de capacidades locales:

```
                               ┌────────────────────────────────────────┐
                               │       SupraPDF Studio Roadmap          │
                               └──────────────────┬─────────────────────┘
                                                  │
         ┌────────────────────────────────────────┼────────────────────────────────────────┐
         ▼                                        ▼                                        ▼
 [EJE A: Experiencia y Core]      [EJE B: Fundaciones Corporativas]         [EJE C: Web y Dominio]
 - ADR-005: Motor OCR Local       - Empaquetado MSI desatendido             - Canje dominio (.me/.tech)
 - ADR-006: Firma y Rúbrica       - Batch CLI sin interfaz gráfica          - DNS Cloudflare Workers
 - ADR-007: Pipeline 300 DPI      - Políticas de grupo de Windows (GPO)     - Campaña de feedback v1.0.2
```

1. **Eje A: Experiencia de Usuario y Capacidades del Core**:
   - **ADR-005 (Proposed): Motor OCR Local Embebido para PDFs Escaneados**: Integración de motor OCR ligero y desacoplado para extraer texto seleccionable en documentos escaneados sin conexión.
   - **ADR-006 (Proposed): Estampado Visual de Rúbrica y Firma Documental Local**: Canvas interactivo para trazado manual de firma o importación de sello PNG transparente, con aplanado vectorial seguro.
   - **ADR-007 (Proposed): Pipeline de Conversión Documental por Lotes**: Renderizado multihilo optimizado a 300 DPI para procesamiento intensivo de archivos masivos.
2. **Eje B: Fundaciones Corporativas y Despliegue Empresarial**:
   - Empaquetado MSI para despliegues desatendidos vía SCCM / Intune.
   - Interfaz de comandos CLI (`suprapdf-cli`) para automatización de pipelines y scripts locales.
   - Plantillas ADMX para Políticas de Grupo (GPO) de Windows para control de directivas de privacidad.
3. **Eje C: Infraestructura Web y Marca**:
   - Configuración del dominio de primer nivel (`suprapdf.me` o `suprapdf.tech`) una vez concluida la ventana de propagación del GitHub Student Pack.
   - Monitorización continua de métricas en GA4 y Google Search Console.

---
*Dossier oficial de arquitectura, especificación de requerimientos y estado de producción consolidado.*
