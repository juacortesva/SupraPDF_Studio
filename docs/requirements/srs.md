# Software Requirements Specification (SRS)
## SupraPDF Studio — Enterprise Document Intelligence & PDF Manipulation Suite

**Document Version:** 1.0.0  
**Target Release:** v1.0.0 "Verdant"  
**Author / Chief Architect:** Juan Cortés  
**Status:** Approved / Architecture Baseline  
**Classification:** Enterprise Engineering Documentation  

---

### 1. Introduction

#### 1.1 Purpose
This document specifies the software requirements for **SupraPDF Studio**, an enterprise-grade desktop application for advanced PDF manipulation, multiformat document conversion, cryptographic document protection, forensic metadata auditing, local natural language command orchestration (NLU), and native Windows JumpList integration.

#### 1.2 Scope of the System
SupraPDF Studio runs entirely on the host operating system with a **Zero-Exfiltration / Zero-Network-Footprint** architectural guarantee. No document contents, metadata, keystrokes, or telemetry ever traverse a computer network. All conversions, parsing, optical rendering, cryptographic operations, and natural language intent parsing occur strictly within local CPU and memory resources.

#### 1.3 Definitions, Acronyms, and Abbreviations
- **NLU:** Natural Language Understanding.
- **SRS:** Software Requirements Specification.
- **ADR:** Architecture Decision Record.
- **AES-256:** Advanced Encryption Standard with 256-bit cryptographic keys.
- **DPI:** Dots Per Inch.
- **QSS:** Qt Style Sheets.
- **Aero Snap:** Windows window-management feature allowing snapping and resizing via desktop edges.

---

### 2. Functional Requirements (RF)

#### RF01: Procesamiento, Fusión y Reorganización de PDFs (Document Processing Core)
- **RF01.1 (Merge Multi-File):** El sistema debe permitir la selección, ordenamiento drag-and-drop y fusión de múltiples documentos PDF en un único archivo resultante preservando marcadores, hipervínculos internos y metadatos estructurales.
- **RF01.2 (Split & Extract):** El sistema debe permitir dividir un PDF por rangos de páginas (ej. `1-3, 5, 8-10`), extraer páginas individuales a archivos independientes o segmentar cada página en un documento individual.
- **RF01.3 (Organize & Page Manipulation):** El sistema debe permitir la rotación de páginas individuales o por lote (90°, 180°, 270° en sentido horario o antihorario) y la eliminación selectiva de páginas.
- **RF01.4 (Imposition 2-up):** El sistema debe permitir la composición tipo folleto o imposición de dos páginas lógicas en una única página física (2-up), reescalando el contenido y manteniendo los márgenes.
- **RF01.5 (Compression Profiles):** El sistema debe ofrecer compresión adaptativa en perfiles preconfigurados:
  - *Extrema:* Downsampling a 72 DPI y compresión agresiva de flujos de imágenes.
  - *Equilibrada (Recomendada):* Optimización de imágenes a 150 DPI y eliminación de objetos redundantes o streams sin comprimir.
  - *Ligera:* Limpieza estructural, desduplicación de fuentes y compresión sin pérdida visual (300 DPI).

#### RF02: Conversión y Extracción Multiformato (Multiformat Conversion Engine)
- **RF02.1 (Any-to-PDF Ingestion):** El sistema debe soportar la conversión e ingesta automática a PDF a partir de múltiples formatos:
  - Documentos de procesamiento de texto: Microsoft Word (`.docx`, `.doc`).
  - Hojas de cálculo: Microsoft Excel (`.xlsx`, `.xls`).
  - Presentaciones de diapositivas: Microsoft PowerPoint (`.pptx`, `.ppt`).
  - Imágenes rasterizadas: `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.tiff`.
- **RF02.2 (PDF-to-Office Export):** El sistema debe permitir la exportación de documentos PDF a formatos editables estándar de oficina:
  - A Microsoft Word (`.docx`) preservando jerarquía de texto, espaciados y párrafos.
  - A Microsoft Excel (`.xlsx`) extrayendo tablas tabuladas y celdas estructuradas mediante detección de bordes y geometría de líneas.
  - A Microsoft PowerPoint (`.pptx`) exportando diapositivas en alta fidelidad visual.
- **RF02.3 (PDF-to-Image & OCR):** El sistema debe permitir la renderización de páginas de PDF a imágenes individuales (`.png`, `.jpg`, `.webp`) a resoluciones configurables (150, 200, 300 DPI).

#### RF03: Seguridad Criptográfica y Auditoría Forense Offline (Security & Forensics)
- **RF03.1 (AES-256 Encryption):** El sistema debe permitir cifrar documentos PDF mediante el estándar criptográfico AES-256 con contraseñas de usuario (lectura) y propietario (permisos de impresión, modificación y copiado).
- **RF03.2 (Decryption):** El sistema debe permitir descifrar documentos protegidos mediante la provisión offline de la contraseña correspondiente, generando una copia limpia sin restricciones.
- **RF03.3 (Forensic Metadata Inspection):** El sistema debe analizar metadatos internos (productor, software de creación, fechas de modificación, historial de transformaciones XMP) para detectar discrepancias temporales o edición mixta.
- **RF03.4 (Heuristic Copy-Paste & Mixed Editing Detection):** El sistema debe auditar la consistencia tipográfica de las fuentes incrustadas, variaciones de streams y codificación de glifos para calcular una puntuación de riesgo forense (*Bajo*, *Medio*, *Alto*) sin enviar datos al exterior.

#### RF04: Agente NLU y Automatización de Prompts (Offline Intelligent Agent)
- **RF04.1 (Local Natural Language Parsing):** El sistema debe contar con un motor de NLU desacoplado que no consuma APIs externas, capaz de interpretar prompts en lenguaje natural en español e inglés.
- **RF04.2 (Entity & Intent Extraction):** El sistema debe clasificar intenciones de usuario (`MERGE`, `CONVERT`, `COMPRESS`, `ENCRYPT`, `DECRYPT`, `ORGANIZE`, `AUDIT`, `SPLIT`) y extraer parámetros (formatos de destino, rangos de páginas, niveles de compresión, colores de resaltado).
- **RF04.3 (Tool Routing & Orchestration):** El agente NLU debe enrutar automáticamente al panel correspondiente o ejecutar de forma interactiva la tarea solicitada, notificando el progreso mediante una interfaz conversacional con burbujas de diálogo y tarjetas de acción.
- **RF04.4 (Universal Search Bar Completer):** La barra de búsqueda global (`Ctrl+K`) debe ofrecer autocompletado y ejecución rápida hacia cualquier herramienta o comando de la aplicación.

#### RF05: Nombramiento Inteligente y Rutas por Categoría (Smart Storage & Output Management)
- **RF05.1 (Custom Naming Templates):** El sistema debe permitir nombrar archivos generados utilizando plantillas configurables con tags dinámicos:
  - `{original}`: Nombre del archivo base sin extensión.
  - `{date}`: Fecha actual en formato ISO (`YYYYMMDD` o `YYYY-MM-DD`).
  - `{time}`: Hora actual (`HHMMSS`).
  - `{action}`: Acción realizada (`unido`, `comprimido`, `convertido`, `protegido`).
  - `{random}`: Identificador hexadecimal corto pseudoaleatorio.
- **RF05.2 (Categorized Directory Routing):** El sistema debe permitir la selección entre un directorio de salida único (`single`) o separación automática por categorías (`by_category`), enrutando PDFs a `PDF/`, imágenes a `Imagenes/`, documentos Office a `Documentos/` y hojas de cálculo a `Tablas/`.
- **RF05.3 (Default to Downloads):** Por defecto, las rutas de almacenamiento deben resolverse a la carpeta oficial de Descargas del sistema operativo del usuario (`Downloads`), con opción de personalización persistente en `SettingsManager`.

---

### 3. Non-Functional Requirements (RNF)

#### RNF01: Privacidad 100% Local / Zero Network Footprint
- **RNF01.1:** La aplicación no abrirá sockets de red salientes, conexiones HTTP/HTTPS, WebSockets ni enviará paquetes UDP para telemetría, analítica, verificación de licencias o llamadas a LLMs.
- **RNF01.2:** Toda operación de procesamiento documental debe ser ejecutable en entornos completamente aislados de la red (*air-gapped*), bajo políticas de estricto secreto corporativo o gubernamental.

#### RNF02: Rendimiento, Concurrencia y Latencia de Procesamiento
- **RNF02.1:** Las operaciones de lectura, compresión, renderizado y conversión no deben bloquear el hilo principal de la interfaz de usuario (`GUI Main Thread`). Deben ejecutarse en subprocesos de trabajo basados en `QThread` con emisión de señales de progreso (`int 0-100%`).
- **RNF02.2:** La latencia del motor NLU offline para tokenizar, extraer entidades y clasificar intenciones debe ser inferior a **50 milisegundos** por prompt.
- **RNF02.3:** El consumo de memoria RAM durante la manipulación de documentos de gran tamaño (>500 páginas) debe optimizarse mediante streaming de streams con `pikepdf` y `fitz` sin duplicación innecesaria en memoria.

#### RNF03: Consistencia y Estética de UX/UI Fluent Antigravity
- **RNF03.1:** La interfaz debe presentar un diseño moderno sin bordes nativos tradicionales (*Frameless Window Hint*), con radio de curvatura Fluent de **14px** en estado normal y márgenes a **0px** al maximizarse.
- **RNF03.2:** Paleta cromática uniforme y profesional basada en Gris Slate / Zinc:
  - Fondo raíz contenedor: `#121215`
  - Paneles, barra lateral y tarjetas: `#18181B`
  - Bordes, líneas de separación y divisores: `#27272A`
  - Acentos interactivos corporativos: Verde Verdant `#22C55E` (hover `#16A34A`, active `#15803D`)
- **RNF03.3:** La ventana debe soportar interacción nativa con Windows 10/11 vía `WM_NCHITTEST`:
  - Detección de márgenes de redimensionamiento en todos los bordes y esquinas.
  - Soporte de Windows Aero Snap (rebotar hacia el borde superior para maximizar, doble clic en la barra de título, arrastrar para desmaximizar).

#### RNF04: Compatibilidad y Portabilidad en Windows
- **RNF04.1:** Compatible con arquitecturas Windows 10 y Windows 11 de 64 bits (x86_64).
- **RNF04.2:** Distribución empaquetada mediante instalador estándar compilado con Inno Setup (`SupraPDF_Studio_Setup_v1.0.0.exe`) con permisos mínimos requeridos (`PrivilegesRequired=lowest`), permitiendo instalación limpia sin requerir elevación de administrador obligatoria.
- **RNF04.3:** Soporte para escalado automático de pantallas High-DPI (`Qt.ApplicationAttribute.AA_EnableHighDpiScaling`).
- **RNF04.4:** Integración nativa con la barra de tareas de Windows vía JumpList API (`comtypes`) registrando `AppUserModelID = "SupraPDFStudio.App.1.0"` y tareas rápidas con iconos de alta resolución (`.ico`).
