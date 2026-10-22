# Dossier de Estado del Proyecto y Radiografía Técnica (PROJECT_STATE_SCAN)
**SupraPDF Studio — v1.0.0 "Verdant" Pre-release Sprint**  
*Fecha de auditoría: 21 de octubre de 2026*  
*Entorno de referencia: Windows 11 / Windows 10 (Arquitectura x86_64)*

---

## 1. Estado del Proyecto y Ficha Técnica

SupraPDF Studio se encuentra en su fase de **Pre-release Sprint** de cara a la congelación y distribución de la versión **v1.0.0 "Verdant"**. La suite ha sido concebida y construida como una aplicación de escritorio nativa orientada a la privacidad incondicional, operando bajo un modelo **100% Offline (Air-Gapped)** sin telemetría, sin transmisión de datos a servidores externos y sin modelos de suscripción periódica.

### Ficha Técnica del Sistema

| Parámetro | Especificación Técnica |
| :--- | :--- |
| **Nombre Oficial** | SupraPDF Studio |
| **Versión de Sprint** | v1.0.0 "Verdant" (Pre-release Sprint) |
| **Nombre Clave** | Verdant Mainline |
| **Volumen de Código** | ~19.500 LOC (Líneas de código Python estructuradas en `core/`, `ui/`, `utils/`, `locales/`) |
| **Filosofía de Aislamiento** | 100% Offline, Cero Nube, Procesamiento en RAM Volátil, Licencia Personal Gratuita (EULA) |
| **Framework de Interfaz** | PySide6 6.7+ (Qt para Python) con integración Fluent UI Windows 11 |
| **Motor Vectorial y Gráfico** | PyMuPDF (`fitz` 1.24+), QPainter, QGraphicsScene / QGraphicsView, QtAwesome (FontAwesome 5 Solid) |
| **Motor Criptográfico y PDF** | Pikepdf (QPDF C++ Core Engine), PyMuPDF Crypt, hashlib, AES-256 CBC/GCM |
| **Librerías de Procesamiento** | python-docx, openpyxl, python-pptx, markdown, reportlab, Pillow, img2pdf |
| **Motor NLU Local** | Comprensión heurística y determinista 100% en CPU (Regex sintáctico, clarificación interactiva, 6 idiomas) |
| **Persistencia Local** | SQLite 3 (`data/history.db`), JSON estructurado (`config/user_settings.json`) |
| **Integración con el SO** | Win32 Frameless con Aero Snap nativo, Windows Shell COM (JumpList en barra de tareas), Secur32 API |
| **Empaquetado y Distribución** | PyInstaller (Standalone Onedir), Inno Setup Compiler 6+ con interfaz moderna y paquete portable `.zip` |

---

## 2. Resumen de Implementaciones Recientes

### 2.1 Soporte Nativo y Bidireccional de Markdown (.md)
El formato Markdown ha sido incorporado como ciudadano de primera clase en toda la arquitectura del sistema, cubriendo procesamiento, presentación gráfica y comandos de IA:

1. **Conversión Markdown a PDF (`core/converter.py` -> `md_to_pdf`)**:
   - Transforma sintaxis Markdown estándar (encabezados jerárquicos H1-H6, listas ordenadas y desordenadas, tablas, citas `blockquote`, negritas, cursivas y bloques de código con resaltado tipográfico) en un documento PDF vectorial de alta calidad.
   - Utiliza la biblioteca `markdown` de Python junto con el motor de maquetación tipográfica `fitz.Story` de PyMuPDF.
   - Aplica estilos visuales de la paleta Verdant: títulos con acento `#22C55E`, tipografías limpias del sistema (`Segoe UI`, `Inter`), espaciado balanceado y bloques de código con fondo diferenciado y bordes suaves.
   - Respeta los márgenes configurables (`none`, `small`, `large`) y tamaños de página estándar (`A4`, `Letter`).

2. **Conversión PDF a Markdown (`core/converter.py` -> `pdf_to_md`)**:
   - Emplea la extracción semántica avanzada de PyMuPDF (`page.get_text("markdown")`).
   - Reconstruye automáticamente títulos, párrafos con saltos limpios, listas viñeteadas y formatos de énfasis sin insertar caracteres de control ilegibles.

3. **Matriz de Conversiones (`ui/panels/convert_panel.py`)**:
   - Integración de tarjetas interactivas "Markdown (.md)" tanto en la columna de entrada (formatos de origen) como en la de salida (formatos de destino).
   - Diálogos de selección de archivo actualizados con filtros explícitos para extensiones `*.md` y `*.markdown`.

4. **Ingesta y Drag & Drop en Asistente IA (`ui/panels/ai_chat_panel.py`)**:
   - Soporte para arrastrar y soltar directamente archivos `.md` en la barra de chat del asistente.
   - Lectura local e ingesta de fragmentos de texto en memoria volátil para análisis, traducción o imposición.

5. **Intenciones NLU y Traducciones i18n (`core/nlu_engine.py` & `locales/`)**:
   - Nuevos patrones de reconocimiento sintáctico para la intención `CONVERT_MD` (ej: *"convierte este archivo a markdown"*, *"exporta a .md"*, *"pasa mis notas md a pdf"*).
   - Preservación del invariante de dominio PDF: si se solicita consolidar notas `.md` con otros archivos, el pipeline genera un documento PDF unificado.
   - Traducción de las etiquetas, explicaciones y respuestas en los 6 idiomas soportados.

### 2.2 Auditoría Integral del Tema Claro y Correcciones de Contraste
Se llevó a cabo una exhaustiva revisión de contraste visual (WCAG AA/AAA) en el motor de estilos (`utils/theme.py` y paneles derivados) para erradicar cualquier artefacto de baja legibilidad en modo claro:
- **Estandarización de Textos**: Eliminado por completo cualquier texto blanco o gris claro residual sobre fondos claros. Los textos principales se fijaron en `#111827` / `#0F172A`, y los secundarios/descripciones en `#4B5563` / `#374151`.
- **Delimitación de Bordes**: Contraste aumentado a `#CBD5E1` y `#94A3B8` en tarjetas, divisores y contenedores.
- **Controles de Formulario**: `QLineEdit`, `QSpinBox`, `QComboBox` y `QListWidget` cuentan con fondo blanco puro (`#FFFFFF`), bordes contrastados y halo de foco en verde Verdant (`#22C55E`).
- **Estados y Chips**: Fondos de éxito claros con texto oscuro de alto contraste (`#DCFCE7` de fondo con texto `#15803D`).

---

## 3. Checklist de Funcionalidades por Módulo

### 3.1 Los 10 Paneles Operativos de la Suite

- [x] **Panel 0: Inicio (Home Dashboard) — `home_panel.py`**:
  - Saludo dinámico horario (*Buenos días*, *Buenas tardes*, *Buenas noches*) combinado con el nombre de pila nativo del usuario de Windows (`Secur32.dll`) o su apodo configurado (`user_nickname`).
  - Frases inspiradoras aleatorias de bienvenida ("Splash Quotes") extraídas de catálogos i18n, formateadas limpiamente sin comillas externas redundantes.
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
  - **Paridad 1:1**: Soporta todas las funciones de la suite vía lenguaje natural (`MERGE`, `SPLIT`, `COMPRESS`, `PROTECT`, `UNLOCK`, `WATERMARK`, `REPAIR_PDF`, `NUMBER_PAGES`, `CONVERT_MD`, `CONVERT_IMAGES`).
  - **Diálogos de Clarificación**: Detecta parámetros omitidos (ej. clave faltante o texto de marca de agua) y los solicita interactivamente sin perder el contexto de la orden.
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
- [x] Cobertura completa y sincronizada en los 6 catálogos JSON:
  1. Español (`es`) — Base
  2. Inglés (`en`)
  3. Francés (`fr`)
  4. Portugués (`pt`)
  5. Chino Simplificado (`zh`)
  6. Ruso (`ru`)
- [x] Emisión de señal `i18n.language_changed` que propaga `retranslate_ui()` de manera reactiva por toda la jerarquía de widgets.

---

## 4. Estado de UI/UX y Estilos

### 4.1 Identidad y Paleta Verdant Green
- **Color de Acento Primario**: `#22C55E` (Verde Esmeralda Verdant).
- **Acento Hover / Activo**: `#16A34A` / `#15803D`.
- **Acento Secundario (Editor)**: `#06B6D4` (Cian Suave).
- **Superficies Tema Oscuro**: `#09090B` (Fondo raíz), `#18181B` (Tarjetas y paneles), `#27272A` (Bordes y separadores).
- **Superficies Tema Claro**: `#F8FAFC` (Fondo raíz), `#FFFFFF` (Tarjetas), `#CBD5E1` (Bordes definidos).

### 4.2 Componentes de Interfaz Estandarizados
- **Botón Home Simétrico (32x32 px)**: Ubicado en la barra superior, con proporción cuadrada perfecta, radio de esquina de `8px`, icono centrado y alineado con la barra de título continua sin desbordamiento.
- **TopBar Unificada**: Título de la aplicación `lbl_app_title` totalmente limpio de líneas fantasma (`border: none; outline: none; background: transparent;`).
- **Menús Flotantes `QMenu`**: Menús contextuales y de barra superior estilizados con esquinas redondeadas (`8px`), sombras Fluent elevadas, espaciado cómodo e indicadores vectoriales adaptativos.
- **Botón de Configuración Desacoplado**: En `ui/sidebar.py`, el botón de configuración se encuentra desplazado al fondo de la barra lateral mediante `addStretch()`, separado del bloque de herramientas por una línea divisoria `sep_settings`.
- **Saludo Personalizado Pulido**:
  - Saludo horario con extracción Win32 de los nombres de pila del usuario registrado (`Secur32.dll`), evitando nombres de usuario de consola o apellidos formales.
  - Citas splash aleatorias sin comillas externas tipográficas para un acabado limpio y moderno.

---

## 5. Hoja de Ruta Inmediata Pre-Lanzamiento v1.0.0

Para congelar oficialmente la versión **v1.0.0 "Verdant"** y proceder a la emisión de la release final:

1. **Congelación de Código y Traducciones**:
   - Bloquear nuevas características de gran envergadura (las funcionalidades avanzadas de OCR local, firma interactiva manuscrita y conversión bidireccional masiva quedan formalizadas como propuestas en `docs/ADR-005`, `docs/ADR-006` y `docs/ADR-007` para el siguiente ciclo).
   - Validar que todas las cadenas de texto añadidas para Markdown y ajustes visuales estén traducidas al 100% en los 6 idiomas.

2. **Auditoría de Entorno Limpio**:
   - Ejecutar suite de pruebas en modo `offscreen` simulado en Python 3.11/3.12 x64.
   - Verificar la ausencia de advertencias de recursos huérfanos o handles de archivos sin cerrar en operaciones masivas de PDF.

3. **Generación de Distribución y Empaquetado**:
   - Ejecutar la compilación standalone con PyInstaller:
     ```powershell
     pyinstaller SupraPDF_Studio.spec --noconfirm --clean
     ```
   - Compilar el instalador oficial de Windows con Inno Setup 6:
     ```powershell
     iscc installer/setup.iss
     ```
   - Empaquetar el archivo portable `.zip` correspondiente para entornos restringidos.

4. **Verificación Criptográfica y Publicación**:
   - Calcular y certificar el hash SHA-256 de los binarios finales generados mediante `CertUtil`.
   - Etiquetar la versión en el repositorio git con el tag `v1.0.0` y adjuntar los binarios a la release correspondiente.
