# Matriz de Especificación de Requisitos de Software (SRS) — SupraPDF Studio

> **Nota:** Este documento es un resumen histórico consolidado. La fuente canónica y granular de requisitos es [`docs/requirements/SRS_INDEX.md`](requirements/SRS_INDEX.md) (junto con `docs/requirements/srs.md` y las fichas `functional/`, `non-functional/` y `system/`).

**Documento:** Especificación Formal de Requisitos (SRS)  
**Versión del Producto:** 1.1.2 Onyx  
**Licencia:** GNU AGPL-3.0-only (ver [ADR-023](adr/ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md))  
**Fecha de Consolidación:** Octubre 2026  
**Clasificación:** Ingeniería de Software & Auditoría Técnica  
**Autor:** SupraPDF Studio Core Team (`juacortesva@unal.edu.co`)  

---

## 1. Introducción y Propósito

El presente documento define formalmente los **Requisitos Funcionales (RF)** y **Requisitos No Funcionales (RNF)** que rigen la arquitectura y comportamiento de **SupraPDF Studio**, una suite de ingeniería documental de escritorio para sistemas operativos Windows x64. El sistema opera bajo la premisa estricta de **Aislamiento Total Fuera de Red (Air-Gapped / Zero-Telemetry)**, delegando todo el procesamiento en motores nativos locales de alto rendimiento en C++ (`PyMuPDF` y `pikepdf`) acoplados a una interfaz gráfica de usuario reactiva construida en `PySide6` (Qt 6).

---

## 2. Requisitos Funcionales (RF-01 a RF-12)

### RF-01: Fusión y Unión Documental (PDF Merge)
- **Descripción:** El sistema debe permitir concatenar dos o más documentos PDF en un único archivo consolidado.
- **Detalle de Implementación:**
  - Soporte de reordenamiento visual de archivos mediante arrastrar y soltar (drag & drop) o controles de subida/bajada.
  - Preservación de marcadores (bookmarks), capas y formularios interactivos cuando sea técnicamente viable.
  - Saneamiento y resolución automática de colisiones en árboles de objetos de página (`/Pages`).

### RF-02: Particionado y Extracción Documental (PDF Split)
- **Descripción:** El sistema debe permitir dividir un documento PDF en múltiples fragmentos según directivas paramétricas del usuario.
- **Detalle de Implementación:**
  - Modos de particionado:
    1. *Por rangos discretos:* Páginas individuales o intervalos (ej. `1, 3-5, 8`).
    2. *Por tamaño de grupo:* Extracción en lotes de $N$ páginas continuas.
    3. *Extracción individual:* Desglose exhaustivo de cada página en un archivo independiente.
  - Validación sintáctica anticipada de la cadena de rangos con retroalimentación en tiempo real.

### RF-03: Conversión de Formatos Heterogéneos y Markdown (PDF Convert)
- **Descripción:** El sistema debe proveer conversión bidireccional entre documentos PDF y formatos externos populares.
- **Detalle de Implementación:**
  - *PDF a Imágenes:* Exportación de páginas a PNG/JPEG con resolución configurable (DPI 72 a 300).
  - *Imágenes a PDF:* Empaquetado de conjuntos de imágenes (PNG, JPG, BMP, WebP) en un documento PDF estructurado.
  - *Documentos Office a PDF:* Ingesta de archivos `.docx`, `.xlsx`, `.pptx` y renderizado a PDF mediante automatización local (Word/PowerPoint COM o convertidores nativos sin dependencias cloud).
  - *Soporte Bidireccional Markdown (.md):*
    - `md_to_pdf`: Parseo estructurado de sintaxis Markdown a HTML estilizado con tipografía limpia, tablas, bloques de código y márgenes Verdant.
    - `pdf_to_md`: Extracción de flujo textual estructurado conservando jerarquía de encabezados (`#`, `##`), listas y párrafos limpios.

### RF-04: Optimización y Compresión de Archivos (PDF Compress)
- **Descripción:** El sistema debe reducir el peso en bytes de documentos PDF mediante re-muestreo de activos e higienización de streams.
- **Detalle de Implementación:**
  - Niveles de compresión predefinidos:
    - *Baja (Máxima Calidad):* Limpieza de objetos huérfanos, eliminación de metadatos XML no estándar y desduplicación de fuentes.
    - *Media (Equilibrada - Recomendada):* Re-muestreo bicúbico de imágenes a 150 DPI y compactación Flate.
    - *Alta (Máximo Ahorro):* Re-compresión intensiva de imágenes JPEG a 72-96 DPI para distribución web o correo electrónico.
  - Reporte comparativo de tamaño original vs. tamaño optimizado con porcentaje de ahorro.

### RF-05: Organización y Manipulación de Páginas (PDF Organize)
- **Descripción:** El sistema debe ofrecer una mesa de trabajo visual e interactiva para reorganizar las páginas de un documento.
- **Detalle de Implementación:**
  - Generación de miniaturas (thumbnails) de alta definición en segundo plano.
  - Rotación horaria/antihoraria (90°, 180°, 270°) por página o en bloque.
  - Reordenamiento visual por arrastrar y soltar (Drag & Drop en cuadrícula).
  - Eliminación selectiva de páginas no deseadas.

### RF-06: Suite de Cifrado y Descifrado Criptográfico (PDF Security)
- **Descripción:** El sistema debe implementar protección criptográfica de grado militar bajo el estándar ISO 32000.
- **Detalle de Implementación:**
  - Cifrado simétrico AES-256 (Advanced Encryption Standard).
  - Configuración diferenciada de *Contraseña de Usuario* (requerida para lectura/apertura) y *Contraseña de Propietario* (requerida para permisos de modificación).
  - Gestión granular de restricciones: bloqueo de impresión, copiado de texto/gráficos, modificación de contenido y adición de comentarios.
  - Descifrado y eliminación de protección mediante el ingreso de la contraseña de propietario válida.

### RF-07: Foliado y Numeración Paramétrica de Páginas (Page Numbering Engine)
- **Descripción:** El sistema debe permitir estampar números de página dinámicos y foliado institucional sobre documentos PDF existentes.
- **Detalle de Implementación:**
  - Selección de cuadrantes de ubicación: Superior/Inferior $\times$ Izquierda/Centro/Derecha (6 posiciones estándar).
  - Plantillas de formato dinámicas: `"Página {n} de {total}"`, `"{n}/{total}"`, `"Folio: {n}"`, o valores numéricos simples.
  - Selección paramétrica de tipografía (Helvetica, Times, Courier), tamaño en puntos (8 a 16 pt), color hexadecimal y márgenes de sangrado.
  - Rango de páginas aplicable (todas, omitir primera portada, o rangos específicos).

### RF-08: Estampado de Marcas de Agua (Watermark Engine)
- **Descripción:** El sistema debe estampar sellos textuales o gráficos translúcidos sobre o bajo el contenido de las páginas.
- **Detalle de Implementación:**
  - Parámetros configurables: texto de la marca (ej. "CONFIDENCIAL", "COPIA", "BORRADOR"), ángulo de rotación (-90° a +90°, predeterminado 45°), opacidad (0.05 a 1.0) y capa (sobrepuesta o subyacente).
  - Inserción tipográfica vectorial nítida que no rasteriza ni degrada el texto vectorial original del documento.

### RF-09: Diagnóstico, Saneamiento y Rescate XRef (PDF Repair Engine)
- **Descripción:** El sistema debe detectar y reparar documentos PDF con tablas de referencias cruzadas (XRef) dañadas, árboles de páginas truncados o streams mal cerrados.
- **Detalle de Implementación:**
  - Invocación de rutinas de rescate de bajo nivel mediante `pikepdf` y la librería subyacente `qpdf`.
  - Reconstrucción de la tabla `/XRef` y regeneración del diccionario `/Trailer`.
  - Normalización de flujos de compresión y descarte seguro de streams corruptos huérfanos.

### RF-10: Asistente IA Conversacional y Orquestación NLU (AI Assistant & NLU)
- **Descripción:** El sistema debe integrar un asistente local con procesamiento de lenguaje natural para orquestar operaciones complejas mediante diálogo interactivo.
- **Detalle de Implementación:**
  - Motor NLU heurístico determinista y simbólico (`core/nlu_engine.py` y `core/nlu_agent.py`) sin llamadas a APIs externas.
  - Tolerancia léxica a errores ortográficos, variaciones morfológicas y comandos informales (ej. `"uneme estos pdfs"`, `"extrae de la 3 a la 7"`, `"ponle clave 1234"`).
  - Diálogos clarificadores: el asistente solicita de forma conversacional parámetros faltantes (ej. contraseña al cifrar, texto al añadir marca de agua).
  - Memoria conversacional de sesión que preserva el contexto de documentos y herramientas en uso.

### RF-11: Motor de Traducción Neuronal Offline (Offline Neural Translator)
- **Descripción:** El sistema debe proveer traducción automática de textos extraídos de documentos PDF de forma estrictamente local.
- **Detalle de Implementación:**
  - Soporte bidireccional entre idiomas principales (Español, Inglés, Francés, Portugués, Chino, Ruso).
  - Ejecución sobre modelos locales optimizados o diccionarios léxicos de alta velocidad.
  - Salida formateada de traducción lista para inserción documental.

### RF-12: Invariante de Dominio Documental PDF y Layout Canónico
- **Descripción:** Toda tubería multitarea o de generación sintética en el sistema debe converger invariablemente en un archivo PDF válido.
- **Detalle de Implementación:**
  - Cuando se generan reportes, resúmenes del asistente IA o exportaciones multiformato, el sistema renderiza un documento PDF canónico de tamaño Carta (612 $\times$ 792 pt).
  - Aplicación de diseño profesional: encabezado superior Verdant, tipografía limpia (Helvetica/Segoe UI), márgenes simétricos de 36 pt y pie de página con paginación y fecha.
  - Erradicación de metadatos invasivos o cabeceras de depuración en los documentos finales.

---

## 3. Requisitos No Funcionales (RNF-01 a RNF-08)

### RNF-01: Privacidad Absoluta y Cero Exfiltración (Zero-Telemetry Guarantee)
- **Especificación:** La aplicación de escritorio (`SupraPDF_Studio.exe`) debe operar con un aislamiento de red del 100%, sin emitir paquetes HTTP/HTTPS, WebSockets, consultas DNS no esenciales ni telemetría de uso en tiempo de ejecución. *(Nota de transparencia del instalador: únicamente `installer/setup.iss` envía un evento HTTP anónimo único `installer_completed` sin datos personales para contabilizar instalaciones; ver `PRIVACY.md` y `ADR-023`.)*
- **Verificación:** Proceso auditable mediante herramientas de captura de paquetes (Wireshark, Microsoft Network Monitor) mostrando cero bytes salientes.

### RNF-02: Rendimiento Nativo y Procesamiento Concurrente Multi-Hilo
- **Especificación:** La interfaz gráfica (GUI) no debe congelarse bajo ninguna circunstancia durante operaciones intensivas de I/O o renderizado.
- **Detalle:**
  - Toda tarea pesada se delega a trabajadores en hilos independientes (`PDFWorker` derivado de `QThread`).
  - Emisión de señales `progress(int)` y `finished(bool, str)` para actualización fluida de barras de progreso y estado.
  - Tiempo de arranque de la aplicación en frío inferior a 1.8 segundos en unidades SSD NVMe.

### RNF-03: Compatibilidad y Nativismo en Windows 10/11 x64
- **Especificación:** Integración fluida con el ecosistema de escritorio Windows de 64 bits.
- **Detalle:**
  - Soporte completo para Aero Snap (redimensionamiento magnético nativo en bordes de pantalla mediante hooks Win32 en `WM_NCHITTEST`).
  - Integración con Windows JumpList COM: accesos directos rápidos a Unir, Dividir, Comprimir y Asistente IA desde el icono de la barra de tareas.
  - Detección nativa del nombre de usuario de la cuenta Microsoft/Windows vía `Secur32.dll` (`GetUserNameExW`).

### RNF-04: Resiliencia Léxica y Arquitectura Tolerante a Fallos
- **Especificación:** El sistema debe manejar entradas de usuario imprecisas, archivos corruptos o interrupciones de proceso sin provocar cierres inesperados (crashes).
- **Detalle:**
  - Distancia de Levenshtein y normalización de cadenas en el analizador NLU.
  - Captura y reporte amigable de excepciones de bajo nivel en PyMuPDF (`fitz.FileDataError`) y pikepdf (`pikepdf.PdfError`).

### RNF-05: Internacionalización y Localización Reactiva (i18n)
- **Especificación:** La aplicación debe soportar 6 idiomas oficiales: Español (`es`), Inglés (`en`), Francés (`fr`), Portugués (`pt`), Chino Simplificado (`zh`) y Ruso (`ru`).
- **Detalle:**
  - Cambio reactivo en caliente de idioma sin requerir el reinicio de la aplicación.
  - Cero cadenas visibles hardcoded en el código Python; todas extraídas de catálogos JSON validados.

### RNF-06: Diseño Ergonómico de Alta Densidad y Sistema de Temas Fluent
- **Especificación:** La interfaz debe adherirse a los lineamientos Fluent UI / Antigravity con paleta corporativa Verdant (`#22C55E`).
- **Detalle:**
  - Soporte de modos: Oscuro (`#121215` / `#18181B`), Claro (`#F8FAFC` / `#FFFFFF`) y Sincronización con el Sistema Operativo.
  - Contraste riguroso WCAG AA garantizado en todos los elementos interactivos, textos secundarios y botones de acción.

### RNF-07: Conformidad Estricta con Estándares PDF (ISO 32000-1 / ISO 32000-2)
- **Especificación:** Todos los documentos generados, modificados o reparados por la suite deben ser 100% interoperables con visores estándar de la industria (Adobe Acrobat, Foxit, PDF-XChange, navegadores Chrome/Edge).

### RNF-08: Seguridad Criptográfica y Gestión Volátil de Secretos
- **Especificación:** La aplicación nunca debe persistir contraseñas de documentos en discos ni registros de auditoría.
- **Detalle:**
  - Las contraseñas se destruyen en memoria volátil tan pronto como el hilo de trabajo culmina su ejecución.
  - Registro de auditoría local (`history.db`) libre de credenciales o fragmentos de documentos.
