# Dossier de Estado del Proyecto y Radiografía Técnica (PROJECT_STATE_SCAN)
**SupraPDF Studio — v1.0.2 "Verdant Mainline"**  
*Fecha de auditoría:* 21-22 de Octubre de 2026  
*Autor y Líder de Desarrollo:* Juan David Cortés (`juacortesva`)  
*Contacto Oficial:* `juacortesva@unal.edu.co`  
*Entorno de referencia:* Windows 11 / Windows 10 (Arquitectura x86_64)  
*Versión de Producción:* `v1.0.2 Verdant Mainline` (Desktop) / `v0.1.0` (Web i18n)

---

## 1. Estado del Proyecto y Ficha Técnica

SupraPDF Studio se encuentra en su versión de producción estable **v1.0.2 "Verdant Mainline"**, con su código fuente blindado y sincronizado en el repositorio privado de GitHub (`juacortesva/SupraPDF_Studio`). La suite ha sido concebida, estructurada y empaquetada como una aplicación de escritorio nativa orientada a la **privacidad absoluta, soberanía de datos y ejecución local desacoplada**, operando bajo un modelo **100% Offline (Air-Gapped)** sin telemetría, sin dependencias de APIs en la nube y sin modelos de suscripción periódica.

### Ficha Técnica del Sistema

| Parámetro | Especificación Técnica |
| :--- | :--- |
| **Nombre Oficial** | SupraPDF Studio |
| **Versión Oficial** | v1.0.2 |
| **Nombre Clave** | Verdant Mainline |
| **Volumen de Código** | ~20.500 LOC (Líneas de código Python estructuradas en `core/`, `ui/`, `utils/`, `locales/`) |
| **Filosofía de Aislamiento** | 100% Offline, Cero Nube, Procesamiento en RAM Volátil, Licencia Personal Gratuita (EULA) |
| **Contacto Oficial** | `juacortesva@unal.edu.co` (Sustitución corporativa global) |
| **Framework de Interfaz** | PySide6 6.7+ (Qt para Python) con integración Fluent UI Windows 11 |
| **Motor Vectorial y Gráfico** | PyMuPDF (`fitz` 1.24+), QPainter, QGraphicsScene / QGraphicsView, QtAwesome (FontAwesome 5 Solid) |
| **Motor Criptográfico y PDF** | Pikepdf (QPDF C++ Core Engine), PyMuPDF Crypt, hashlib, AES-256 CBC/GCM |
| **Librerías de Procesamiento** | python-docx, openpyxl, python-pptx, markdown, reportlab, Pillow, img2pdf |
| **Motor NLU Local** | Heurístico, determinista y conversacional 100% en CPU (Clarificación proactiva, memoria de sesión, 6 idiomas) |
| **Persistencia Local** | SQLite 3 (`data/history.db`), JSON estructurado (`config/user_settings.json`) |
| **Integración con el SO** | Win32 Frameless con Aero Snap nativo, Windows Shell COM (JumpList en barra de tareas), Secur32 API |
| **Empaquetado y Distribución** | PyInstaller (Standalone Onedir), Inno Setup Compiler 6+ con interfaz moderna y paquete portable `.zip` |

---

## 2. Resumen de Implementaciones y Mejoras de la v1.0.2

### 2.1 Desacople de Ajustes y Refinamiento Estético de Interfaz
1. **Desacople del Botón de Configuración (`ui/sidebar.py`)**:
   - En la barra lateral (`Sidebar`), el botón de Configuración se desacopló del bloque funcional de herramientas operativas.
   - Implementado mediante `layout.addStretch()`, empujando el control hacia el extremo inferior del sidebar.
   - Separado visualmente mediante una línea divisoria horizontal sutil (`sep_settings`) para optimizar la ergonomía y jerarquía de navegación.
2. **Eliminación Definitiva de Líneas Fantasma en Título (`ui/main_window.py`)**:
   - Inspección y limpieza de `lbl_app_title` y el layout del encabezado superior (`_build_top_menubar`).
   - Removido cualquier borde, outline o línea inferior residual mediante reglas CSS estrictas (`border: none; outline: none; background: transparent; padding: 0 8px;`).
   - Alineación tipográfica perfecta con el botón Home simétrico (32x32 px).

### 2.2 Extracción de Nombres de Pila Nativos de Windows
- **Motor de Identidad Win32 (`core/config.py` -> `get_windows_display_name`)**:
  - Consulta a nivel de API nativa mediante `ctypes` y `Secur32.dll` invocando `GetUserNameExW(NameDisplay)`.
  - **Algoritmo de Filtrado Hispano Estricto**:
    - Estructura de 4 palabras (dos nombres y dos apellidos, ej: *"Juan David Cortés Vaca"*): toma las dos primeras palabras $\rightarrow$ `"Juan David"`.
    - Estructura de 3 palabras (un nombre y dos apellidos, ej: *"Juan Cortés Vaca"*): toma la primera palabra $\rightarrow$ `"Juan"`.
    - Estructura de 2 palabras (nombre y apellido, ej: *"Juan Cortés"*): toma la primera palabra $\rightarrow$ `"Juan"`.
    - Estructura de 1 palabra: conserva el nombre íntegro.
  - Integrado de forma reactiva en el saludo horario del Home Dashboard (*"Buenos días, Juan David"*), erradicando nombres de login crudos o apellidos formales impersonales.

### 2.3 Modularización del Core y Nuevos Motores
Se incorporaron tres nuevos motores independientes en `core/` para desacoplar responsabilidades y posibilitar la paridad funcional con el Asistente IA:
1. **`core/pdf_repair.py`**:
   - Motor de saneamiento estructural y recuperación de tablas de referencia cruzada (XRef) corruptas.
   - Estrategia en dos fases: intento primario con `pikepdf` (reparación estricta de flujo QPDF) y fallback secundario de reconstrucción de objetos huérfanos con `PyMuPDF`.
2. **`core/page_numberer.py`**:
   - Foliado paramétrico de alta precisión para expedientes judiciales, administrativos y académicos.
   - Permite configuración de cuadrante/coordenadas, márgenes milimétricos, offset inicial y plantillas dinámicas (`"Página {N} de {TOTAL}"`, `"Folio {N}"`).
3. **`core/watermark_engine.py`**:
   - Motor vectorial de estampado morfológico con control milimétrico de ángulo de rotación, escala, color RGB y transparencia alfa.

### 2.4 Memoria de Sesión y Diálogos de Clarificación NLU (`core/nlu_engine.py`)
- **Paridad Funcional 1:1**: El motor de lenguaje natural offline reconoce y ejecuta el 100% de las operaciones de la interfaz gráfica (`MERGE`, `SPLIT`, `COMPRESS`, `PROTECT`, `UNLOCK`, `WATERMARK`, `REPAIR_PDF`, `NUMBER_PAGES`, `CONVERT_MD`, `CONVERT_IMAGES`).
- **Clarificación Proactiva**: Cuando el usuario emite una orden con parámetros faltantes (ej: *"protege mi archivo"* sin contraseña, o *"ponle marca de agua"* sin texto), el motor no aborta la operación; genera un diálogo interactivo de clarificación solicitando únicamente el parámetro faltante.
- **Memoria de Sesión Volátil**: Retiene el archivo de trabajo activo y el comando pendiente en memoria RAM, resolviendo la orden inmediatamente tan pronto como el usuario introduce el dato requerido.

### 2.5 Estandarización de Identidad Comercial y Contacto
- **Sustitución de Contacto**: Reemplazo global de correos de soporte/contacto ficticios por el correo oficial institucional del creador: `juacortesva@unal.edu.co`.
- **README Ejecutivo**: Rediseño comercial del `README.md` principal enfocado en la propuesta de valor para el usuario final, soberanía de datos y especificaciones técnicas de alto impacto.

---

## 3. Checklist Integral de Módulos y Capacidades

### 3.1 Los 10 Paneles Operativos de la Suite

- [x] **Panel 0: Inicio (Home Dashboard) — `home_panel.py`**:
  - Saludo dinámico horario (*Buenos días*, *Buenas tardes*, *Buenas noches*) combinado con el nombre de pila nativo Win32 (`Secur32.dll`) o apodo personalizado (`user_nickname`).
  - Frases inspiradoras aleatorias de bienvenida ("Splash Quotes") extraídas de catálogos i18n, formateadas limpiamente sin comillas tipográficas redundantes.
  - 8 tarjetas de acceso directo interactivo a módulos operativos con microinteracciones visuales.
  - Historial reciente de los últimos 5 archivos procesados con botones directos para abrir o revelar en el Explorador de Windows.

- [x] **Panel 1: Unir PDFs (Merge) — `merge_panel.py`**:
  - Zona de arrastrar y soltar masiva con tabla de vista previa.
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
  - Visor de alto rendimiento con carga asíncrona de miniaturas en hilo secundario (`ThumbnailLoaderThread`).
  - Lienzo interactivo `QGraphicsScene` / `QGraphicsView` con soporte para trazo libre, formas geométricas (rectángulos, círculos, líneas), notas de texto, rotación y borrador vectorial.
  - Controles de zoom suave (25% a 400%), deshacer/rehacer y exportación plana del documento.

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

## 4. Matriz Atómica de Requisitos (ISO/IEC/IEEE 29148)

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

## 5. Ecosistema Web y Portal Oficial (`suprapdf-studio-web`)

La plataforma web oficial (`C:\Projects\suprapdf-studio-web`) complementa el ecosistema como el hub de presentación, descargas seguras y documentación pública:

1. **Arquitectura Astro con `astro:i18n`**:
   - Soporte nativo para los **6 idiomas oficiales** (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
   - Arquitectura DRY basada en vistas parametrizadas en `src/views/` (`LandingView.astro`, `DownloadsView.astro`, `DocsView.astro`, `NewsView.astro`, `FeedbackView.astro`, `EnterpriseView.astro`).
   - Enrutamiento dinámico `src/pages/[lang]/*.astro` mediante `getStaticPaths()`, y rutas base en `src/pages/*.astro` predeterminadas en español.
2. **Rendimiento Extremo y Accesibilidad**:
   - Generación estática pura: **36 páginas compiladas en 554 ms** en `npm run build`.
   - Selector reactivo `LanguagePicker.astro`, script anti-FOUC y persistencia en `Layout.astro`.
   - Auditoría de contraste y temas Oscuro / Claro en Tailwind CSS.
3. **Despliegue Global en Cloudflare Workers CI**:
   - URL activa: `https://suprapdf-studio-web.juacortesva.workers.dev`
   - Distribución perimetral Anycast en más de 300 centros de datos globales con SSL gestionado.
4. **Matriz de Requerimientos Web (ISO/IEC/IEEE 29148)**:
   - Especificaciones atómicas completas en `docs/requirements/` con `WEB_SPEC_INDEX.md`, cubriendo RFW-001 a RFW-007 (Funcionales) y RNFW-001 a RNFW-004 (No Funcionales).

---

## 6. Infraestructura y Estado Administrativo

### 6.1 Aprobación del GitHub Student Developer Pack
- **Estado Oficial:** **APROBADO el 21 de octubre de 2026**.
- **Beneficiario:** Juan David Cortés (`juacortesva`), Universidad Nacional de Colombia (UNAL), correo institucional verificado `juacortesva@unal.edu.co`.
- **Soporte Académico:** Horario y Reporte de Matrícula semestral extraído del Sistema de Información Académica (SIA UNAL).
- **Ventana de Desbloqueo Técnico:** Periodo de propagación de ofertas de socios (estimado en 72 horas / 3 días hábiles).
- **Hoja de Ruta de Dominio Propio:**
  - Canje de dominio anual gratuito: candidato `.me` en Namecheap (`suprapdf.me`) o `.tech` en Radix (`suprapdf.tech`).
  - Vinculación mediante DNS en el panel de Cloudflare Workers CI para sustituir la URL provisional `.workers.dev`.

### 6.2 Binarios de Producción Oficiales (`v1.0.2`)
Los artefactos binarios finales de la suite de escritorio fueron empaquetados y validados criptográficamente:

| Archivo Binario | Tamaño | Hash SHA-256 |
| :--- | :--- | :--- |
| `SupraPDF_Studio_Setup_v1.0.2.exe` | 103.33 MiB (108.35 MB) | `2ae7de9a07f90443bfb00df3a20b7d066ad8ea1eb16e5eb9e08d4e900230de48` |
| `SupraPDF_Studio_v1.0.2_Windows_x64.zip` | 147.86 MiB (155.04 MB) | `342921c1b3ac1d8b924c231a54287477152ba0a1c227ca8bea23d9b5a57ceae9` |

### 6.3 Geometría Adaptativa y Centrado Seguro en Portátiles y High-DPI (v1.0.2 Hotfix)
- **Diagnóstico y Corrección de Desbordamiento:** En pantallas compactas (1366x768, 1080p con 125%/150% DPI de escalado de Windows), la altura útil es inferior a 720px. Se erradicó el dimensionamiento rígido de 800px que desplazaba la barra de título fuera de la pantalla.
- **Cálculo Dinámico Basado en `availableGeometry()`:** Dimensionamiento inicial proporcional con margen de seguridad respecto a la barra de tareas de Windows y clamping estricto en `_center_on_screen()` para asegurar `y >= geo.y()`.
- **Proporciones Compactas en Navegación Lateral:** Ajuste vertical a 40px en los elementos de `SidebarButton` para garantizar visibilidad total de los 11 módulos sin requerir barra de desplazamiento vertical en resoluciones portátiles.

---

## 7. Roadmap Evolutivo y Próximos Pasos (Ciclo v1.0.2 / v1.1.0)

El desarrollo futuro se estructura en dos ejes estratégicos, priorizando el **Eje A (Usuario Final)**:

```
                               ┌────────────────────────────────────────┐
                               │       SupraPDF Studio Roadmap          │
                               └──────────────────┬─────────────────────┘
                                                  │
                 ┌────────────────────────────────┴────────────────────────────────┐
                 ▼                                                                 ▼
   [EJE A: Experiencia y Core]                                     [EJE B: Fundaciones Corporativas]
   - ADR-005 (Proposed): Motor OCR Local                           - Empaquetado MSI desatendido
   - ADR-006 (Proposed): Firma y Rúbrica Visual                    - Batch CLI sin interfaz gráfica
   - ADR-007 (Proposed): Conversión Bidireccional                  - Políticas de grupo (GPO)
```

1. **ADR-005: Motor OCR Local Embebido para PDFs Escaneados**:
   - Integración de motor OCR offline ligero para extracción de texto seleccionable en documentos escaneados.
2. **ADR-006: Estampado Visual de Rúbrica y Firma Documental Local**:
   - Canvas interactivo de trazo libre de rúbrica o estampado de sellos PNG transparentes sin pasar por plataformas externas.
3. **ADR-007: Pipeline de Conversión Documental Bidireccional**:
   - Ensamblado y rasterizado por lotes multihilo a 300 DPI.
4. **Infraestructura Web**:
   - Vinculación del dominio de nivel superior (`.me` o `.tech`) al expirar la ventana de 72 horas del GitHub Student Pack.

---
*Dossier de estado técnico consolidado oficialmente.*
