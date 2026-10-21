# Escaneo del Estado del Proyecto y Radiografía Técnica
**SupraPDF Studio — Versión 1.0.1 Verdant**  
*Fecha de auditoría: 21 de octubre de 2026*  
*Entorno de ejecución: Windows 11 / Windows 10 (x86_64)*

---

## 1. Ficha Técnica y Visión General

| Parámetro | Especificación |
| :--- | :--- |
| **Nombre del Producto** | SupraPDF Studio |
| **Versión Oficial** | 1.0.1 Verdant |
| **Nombre Clave** | Verdant |
| **Volumen de Código Auditado** | ~18.800 LOC (Líneas de código Python en `core/`, `ui/`, `utils/`) |
| **Filosofía de Arquitectura** | 100% Offline, Cero Telemetría, Privacidad Criptográfica Encapsulada, Sin Suscripciones |
| **Framework de Interfaz** | PySide6 6.7+ (Qt para Python) con renderizado Windows 11 Fluent UI |
| **Motor Gráfico y Vectorial** | PyMuPDF (fitz 1.24+), QPainter, QGraphicsScene, QtAwesome (FontAwesome 5 Solid) |
| **Motor Criptográfico y PDF** | Pikepdf (QPDF C++ Core Engine), PyMuPDF Crypt, hashlib, AES-256 CBC/GCM |
| **Procesamiento de Documentos** | python-docx, openpyxl, python-pptx, markdown, reportlab, Pillow |
| **Motor de Lenguaje Natural** | NLU Heurístico y Determinista 100% Offline (Regex, Diálogos de Clarificación, 6 Idiomas) |
| **Persistencia Local** | SQLite 3 (`data/history.db`), JSON estructurado (`config/user_settings.json`) |
| **Empaquetado y Distribución** | PyInstaller (Standalone Onedir), Inno Setup Compiler 6+ con estética Fluent |
| **Instalador Oficial Compilado**| `SupraPDF_Studio_Setup_v1.0.1.exe` (~103.2 MB, compresión ultra LZMA2) |

---

## 2. Estructura y Arquitectura de Archivos

```
SupraPDF_Studio/
├── app.py                      # Punto de entrada principal y bootstrap de la aplicación
├── SupraPDF_Studio.spec        # Especificación de compilación binaria con PyInstaller
├── requirements.txt            # Dependencias fijadas para el entorno de producción
├── core/                       # Núcleo de lógica documental, pipelines y persistencia
│   ├── config.py               # Identidad, versiones, nombre nativo de Windows (Secur32) y rutas
│   ├── converter.py            # Motor multiformato bidireccional (PDF, Office, Imágenes, MD)
│   ├── history_repository.py   # Repositorio SQLite para auditoría y actividad reciente
│   ├── i18n.py                 # Motor de internacionalización en tiempo real (6 idiomas)
│   ├── merger.py               # Algoritmo de unión de PDFs con conservación de marcadores
│   ├── nlu_engine.py           # Analizador semántico, clarificación interactiva y 6 idiomas
│   ├── optimizer.py            # Compresor de PDFs por DPI, calidad JPEG y limpieza de flujos
│   ├── organizer.py            # Reordenamiento, rotación diferencial y eliminación de páginas
│   ├── page_numberer.py        # Foliado y numeración paramétrica de páginas con PyMuPDF
│   ├── pdf_inspector.py        # Inspector forense de integridad, micro-texto y duplicados
│   ├── pdf_repair.py           # Motor de saneamiento XRef y reconstrucción pikepdf/PyMuPDF
│   ├── pipeline_manager.py     # Gestor de continuidad y transferencia de archivos entre paneles
│   ├── security.py             # Cifrado y descifrado AES-256 con gestión de permisos
│   ├── settings_manager.py     # Gestor reactivo de configuración de usuario en JSON
│   ├── splitter.py             # Algoritmos de particionado por rango, partes iguales o páginas
│   └── watermark_engine.py     # Motor de marcas de agua vectoriales rotadas con opacidad alfa
├── ui/                         # Capa de presentación visual e interacción de usuario
│   ├── main_window.py          # Ventana principal frameless, Aero Snap, TopBar y enrutador
│   ├── sidebar.py              # Barra de navegación vertical Fluent con iconos vectoriales
│   ├── drop_zone.py            # Componente de arrastrar y soltar interactivo y animado
│   ├── output_name_widget.py   # Selector de nombre y carpeta de salida con validación
│   ├── progress_panel.py       # Barra de progreso flotante, cancelación y acciones de flujo
│   ├── about_dialog.py         # Modal "Acerca de" con información técnica y novedades
│   ├── feedback_dialog.py      # Modal de evaluación de satisfacción y soporte offline
│   ├── theme.py                # Adaptador de estilos heredados y alias temáticos
│   └── panels/                 # Paneles de trabajo especializados (Vistas del QStackedWidget)
│       ├── home_panel.py       # Dashboard con saludo horario, citas splash y accesos rápidos
│       ├── merge_panel.py      # Interfaz para combinar múltiples documentos PDF
│       ├── split_panel.py      # Interfaz de división por intervalos o partes individuales
│       ├── compress_panel.py   # Interfaz de optimización y reducción de peso con presets
│       ├── security_panel.py   # Interfaz para cifrado y desbloqueo de contraseñas AES
│       ├── organize_panel.py   # Interfaz para rotación angular y supresión de páginas
│       ├── convert_panel.py    # Interfaz matricial para conversión multiformato bidireccional
│       ├── editor_panel.py     # Editor y visor visual con lienzo gráfico y herramientas vectoriales
│       ├── history_panel.py    # Visor y buscador de auditoría de documentos procesados
│       ├── ai_chat_panel.py    # Terminal conversacional del Asistente IA con análisis forense
│       └── settings_panel.py   # Panel de control de idiomas, rutas, temas y opciones de usuario
├── utils/                      # Utilidades de sistema, estilos y wrappers de Windows
│   ├── theme.py                # Motor centralizado de temas (Dark, Light, System) y generador QSS
│   ├── jumplist.py             # Integración con Windows Shell COM para JumpList en barra de tareas
│   └── win32_frameless.py      # Control nativo de bordes Win32, sombras y Aero Snap
├── locales/                    # Catálogos de cadenas traducidas en formato JSON
│   ├── es.json                 # Español (Idioma base del sistema)
│   ├── en.json                 # Inglés (Internacional)
│   ├── fr.json                 # Francés
│   ├── pt.json                 # Portugués
│   ├── zh.json                 # Chino Simplificado
│   └── ru.json                 # Ruso
├── installer/                  # Recursos y scripts para empaquetado final
│   ├── setup.iss               # Script de compilación de instalador profesional Inno Setup
│   └── assets/                 # Iconos oficiales, banners y bitmaps del asistente de instalación
└── docs/                       # Especificaciones técnicas, arquitectura y requerimientos
    ├── PROJECT_STATE_SCAN.md   # Radiografía técnica completa del sistema (este documento)
    ├── ENTERPRISE_SPEC.md      # Especificación técnica corporativa
    ├── DEVELOPMENT.md          # Guía para desarrolladores y entorno local
    ├── requirements/srs.md     # Especificación de Requisitos de Software (IEEE 29148)
    ├── architecture/           # Modelos de arquitectura C4, flujo de datos y pipeline NLU
    └── adr/                    # Registros de Decisiones de Arquitectura (ADR-001 a ADR-007)
```

---

## 3. Estado de la Interfaz y Motor de Estilos

### 3.1 Motor de Temas (`utils/theme.py`)
- **Modos Soportados**: `dark` (Predeterminado corporativo), `light` (Modo claro de alto contraste) y `system` (Sincronización en tiempo real con el registro de Windows `AppsUseLightTheme`).
- **Paleta Verdant**:
  - Acento Primario: `#22C55E` (Verde Esmeralda Verdant).
  - Acento Hover: `#16A34A` / `#15803D`.
  - Acento Editor: `#06B6D4` (Cian Suave).
  - Fondo Oscuro Primario: `#121215` / `#18181B`.
  - Fondo Claro Primario: `#F8FAFC` / `#FFFFFF`.
- **Auditoría de Contraste en Modo Claro**:
  - Todos los textos primarios han sido estandarizados a `#111827` o `#0F172A` (eliminando texto blanco o gris claro sobre fondos luminosos).
  - Todos los textos secundarios, descripciones y placeholders han sido ajustados a `#4B5563` o `#374151`.
  - Todos los bordes y separadores han sido contrastados a `#CBD5E1` o `#94A3B8`, garantizando delimitación visual sin saturación.
  - Los campos de texto (`QLineEdit`), números (`QSpinBox`), listas (`QListWidget`) y desplegables (`QComboBox`) presentan fondos blancos puros (`#FFFFFF`) con bordes definidos y acento verde en foco.
  - Los botones secundarios y chips de estado utilizan combinaciones de alto contraste (fondo `#DCFCE7` con texto `#15803D` para estados de éxito).

### 3.2 Componentes Visuales Exclusivos
- **Botón Home Integrado**: Cuadrado perfecto con esquinas redondeadas estándar (`8px`), alineado con el encabezado continuo de la ventana.
- **TopBar Unificada y Sin Líneas Fantasma**: Encabezado continuo con `lbl_app_title` totalmente limpio de bordes (`border: none; border-bottom: none; outline: none; margin: 0px; padding: 0px 8px; background: transparent;`) y tipografía alineada al centro vertical.
- **Desacople de Configuración en Barra Lateral**: El botón de Configuración (`btn_settings`) se encuentra desacoplado del grupo operativo principal en `ui/sidebar.py`, empujado hacia el fondo mediante `addStretch()` y separado visualmente por una línea divisoria horizontal `sep_settings` (`#CBD5E1` en Claro / `#27272A` en Oscuro) inmediatamente encima del pie de versión.
- **Menús Flotantes QMenu**: Menús contextuales con bordes curvos (`8px`), sombras de elevación, indicadores vectoriales y espaciado Fluent, totalmente reactivos al tema.
- **Saludo Dinámico con Nombres de Pila Nativos de Windows**: El panel de inicio extrae el nombre registrado en la cuenta de Windows mediante la API Win32 `Secur32.dll` (`GetUserNameExW(NameDisplay=3)`), filtrando inteligentemente únicamente los nombres de pila del usuario (ej: *"Juan David"* en lugar del nombre completo con apellidos o el nombre de usuario de consola) con fallback reactivo a `user_nickname` de preferencias.

---

## 4. Checklist de Funcionalidades Implementadas

### Módulos Principales (10 Paneles)
- [x] **Panel 0: Inicio (Home Dashboard)**:
  - Saludo dinámico con extracción de nombres de pila nativos de Windows (`Secur32.dll`) o apodo del usuario.
  - Frases inspiradoras aleatorias estilo "Minecraft Splash Quotes" provenientes de los archivos de localización.
  - 8 tarjetas interactivas de acceso directo a módulos clave con transiciones de color.
  - Historial reciente de los últimos 5 archivos procesados con apertura directa y revelación en el Explorador de Windows.
- [x] **Panel 1: Unir PDFs (Merge)**:
  - Carga masiva mediante arrastrar y soltar con previsualización en tabla.
  - Reordenamiento interactivo de elementos hacia arriba y hacia abajo.
  - Preservación íntegra de la estructura de marcadores y metadatos.
  - Nombramiento inteligente del documento resultante y continuidad de flujo.
- [x] **Panel 2: Dividir PDF (Split)**:
  - Extracción selectiva de páginas por lista o rangos personalizados (ej: `1, 3, 5-8`).
  - Particionado en bloques iguales de *N* páginas con selector numérico.
  - Ráfaga de extracción de páginas individuales a documentos separados.
- [x] **Panel 3: Comprimir PDF (Compress)**:
  - Presets preconfigurados: Extrema (DPI bajo), Recomendada (balance óptimo) y Calidad Máxima.
  - Selector manual de DPI (72 a 300) y factor de calidad JPEG para compresión fina.
  - Cálculo de porcentaje de reducción de tamaño y ahorro de espacio en disco.
- [x] **Panel 4: Seguridad (Security)**:
  - Cifrado robusto con estándar de grado militar AES-256.
  - Configuración diferenciada para contraseña de apertura (User) y contraseña de permisos (Owner).
  - Eliminación permanente de restricciones de contraseñas conocidas.
  - Medidor de robustez criptográfica en tiempo real.
  - **Pestaña 2: Marca de Agua**: Estampado vectorial de marcas de agua personalizadas con rotación angular morfológica y transparencia alfa configurable (`core/watermark_engine.py`).
  - **Pestaña 3: Reparar PDF**: Reconstrucción estructural y saneamiento de referencias cruzadas (XRef) dañadas mediante pikepdf y PyMuPDF (`core/pdf_repair.py`).
- [x] **Panel 5: Organizar Páginas (Organize)**:
  - Rotación diferencial de páginas: 90 grados a la izquierda, 90 grados a la derecha o 180 grados.
  - Supresión definitiva de páginas seleccionadas sin alterar el archivo original.
  - **Pestaña 2: Numerar / Foliar**: Foliado paramétrico de páginas con posición seleccionable (`bottom-right`, `bottom-center`, `bottom-left`, `top-right`, etc.) y formatos dinámicos (`core/page_numberer.py`).
- [x] **Panel 6: Conversiones Multiformato (Convert)**:
  - Matriz interactiva de origen y destino multiformato.
  - Documentos a PDF: Word (`.docx`), Excel (`.xlsx`), PowerPoint (`.pptx`), Texto (`.txt`), Imágenes y Markdown (`.md`).
  - PDF a Formatos Editables: PDF a Word, PDF a Excel, PDF a Imágenes y PDF a Markdown.
- [x] **Panel 7: Editor Visual (Editor)**:
  - Visualizador de páginas de alto rendimiento con hilo secundario de carga de miniaturas (`ThumbnailLoaderThread`).
  - Lienzo interactivo basado en `QGraphicsScene` / `QGraphicsView`.
  - Herramienta de selección y traslación de anotaciones vectoriales.
  - Trazo libre continuo con lápiz estilizado y paleta de colores.
  - Anotaciones tipográficas y cuadros de texto integrados.
  - Formas geométricas vectoriales: Rectángulos, Círculos y Líneas rectas.
  - Controles de zoom (alejar, acercar y restablecer a 100%), deshacer elementos y borrado de capa.
- [x] **Panel 8: Historial de Operaciones (History)**:
  - Registro de auditoría persistente almacenado en base de datos local SQLite.
  - Filtro por herramienta ejecutada, estado (`SUCCESS`, `ERROR`) y búsqueda textual.
  - Acciones de 1 clic para abrir archivo resultante, abrir carpeta contenedora y purga de historial.
- [x] **Panel 9: Asistente IA Offline (AI Assistant) & NLU Resiliente**:
  - Motor de comprensión de lenguaje natural (NLU) basado en reglas y expresiones regulares offline en **6 idiomas** (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
  - **Paridad Funcional 1:1**: Soporte para `REPAIR_PDF`, `NUMBER_PAGES` y `WATERMARK_PDF` junto con todas las operaciones clásicas.
  - **Diálogos de Clarificación Interactivos**: Detección de parámetros faltantes (`waiting_parameter` para contraseñas o textos de marca de agua); solicita conversacionalmente el dato requerido sin descartar la intención ni fallar la consulta.
  - Tarjeta ejecutiva de inspección forense (`PDFInspector`): detección de micro-texto oculto, detección de párrafos duplicados (detección de copy-paste), inventario de fuentes tipográficas y nivel de riesgo documental.
  - Botones de acción integrados en las respuestas para abrir archivos y continuar el flujo hacia otras herramientas.
- [x] **Panel 10: Configuración y Preferencias (Settings)**:
  - Selector de idiomas con actualización reactiva instantánea en toda la interfaz sin reiniciar la app.
  - Selector de temas visuales (Oscuro, Claro, Sistema).
  - Campo para apodo personalizado del usuario (`user_nickname`).
  - Asignación de carpetas de salida predeterminadas de forma global y por categoría documental.
  - Conmutadores estilo Fluent UI para apertura automática y eliminación de metadatos confidenciales.
- [x] **Menús Superiores y Acciones Rápidas**:
  - Acceso directo de 1 clic *"Reparar PDF dañado..."* en el menú Herramientas con navegación fluida al flujo de recuperación.

---

## 5. Soporte Bidireccional de Markdown (.md)

El soporte de archivos Markdown ha sido implementado transversalmente en el núcleo y la interfaz:

1. **Conversión Markdown a PDF (`md_to_pdf`)**:
   - Transforma sintaxis Markdown estándar (encabezados, listas, citas, tablas, negritas, cursivas y bloques de código) a documento PDF formateado.
   - Aplica hoja de estilo corporativa con tipografía limpia del sistema (`Segoe UI`, `Inter`), espaciado balanceado, encabezados con acento de color Verdant (`#22C55E`) y bloques de código con fondo diferenciado.
2. **Conversión PDF a Markdown (`pdf_to_md`)**:
   - Utiliza las capacidades de extracción semántica de PyMuPDF (`page.get_text("markdown")`).
   - Reconstruye encabezados jerárquicos, párrafos estructurados y listas viñeteadas en archivos planos `.md`.
3. **Integración en la Interfaz de Usuario**:
   - Incorporación de tarjetas interactivas "Markdown (.md)" tanto en la columna de entrada como de salida del panel de conversiones (`ConvertPanel`).
   - Filtros de diálogo de archivos adaptados para incluir extensiones `*.md`.
   - Soporte en el Asistente IA para procesar comandos directos como `"convierte este documento a markdown"` o `"transforma mis notas md a pdf"`.

---

## 6. Integración Nativa con el Sistema Operativo Windows

1. **Windows JumpList (COM `ICustomDestinationList`)**:
   - Creación de accesos directos nativos en el menú contextual del icono de la barra de tareas de Windows.
   - Accesos directos integrados con parámetros de línea de comandos:
     - Unir PDFs (`--action=merge`)
     - Comprimir PDF (`--action=compress`)
     - Seguridad PDF (`--action=security`)
     - Editor Visual (`--action=editor`)
     - Asistente IA (`--action=ai`)
2. **Ventana Frameless con Aero Snap (`utils/win32_frameless.py`)**:
   - Eliminación de la barra de título clásica de Win32 para una estética Fluent limpia y moderna.
   - Conservación completa de los comportamientos nativos de Windows:
     - Snap Assist (ajuste magnético a bordes y cuadrantes de la pantalla).
     - Minimizar, restaurar y maximizar con animaciones nativas del Administrador de Ventanas de Windows (DWM).
     - Sombra nativa del sistema alrededor de la ventana.
     - Redimensionamiento suave mediante zonas de detección en los 4 bordes y las 4 esquinas.

---

## 7. Internacionalización (i18n)

- **Cobertura de Idiomas**:
  1. Español (`es`) — Idioma nativo y predeterminado.
  2. Inglés (`en`) — English.
  3. Francés (`fr`) — Français.
  4. Portugués (`pt`) — Português.
  5. Chino Simplificado (`zh`) — 简体中文.
  6. Ruso (`ru`) — Русский.
- **Mecanismo Reactivo**: Al modificar el idioma en el panel de configuración, se emite la señal `i18n.language_changed`, provocando la reejecución de los métodos `retranslate_ui()` en todos los componentes y diálogos abiertos en tiempo de ejecución sin pérdida de estado ni recarga de documentos en curso.

---

## 8. Verificación Técnica Previa a la Release

### Checklist de Calidad y Robustez
- [x] Ejecución sin errores de inicialización en entorno gráfico simulado (modo `offscreen`).
- [x] Conmutación limpia de temas en caliente (`set_current_theme` Dark <-> Light) sin excepciones visuales ni de jerarquía.
- [x] Integridad sintáctica comprobada con el intérprete de Python del entorno virtual.
- [x] Ausencia de caracteres emoji informales en los archivos de interfaz y módulos centrales.
- [x] Texto del acuerdo de licencia del instalador formateado en texto plano legible sin marcas Markdown.
- [x] Cierre y liberación de punteros de archivos temporales y descriptores de base de datos SQLite.

### Flujo de Compilación Oficial
Para la generación del binario y el instalador distribuible de la versión 1.0.1 Verdant:

1. **Compilación de Código con PyInstaller**:
   ```powershell
   pyinstaller SupraPDF_Studio.spec --noconfirm --clean
   ```
2. **Generación del Instalador con Inno Setup**:
   ```powershell
   iscc installer/setup.iss
   ```
3. **Artefacto de Salida Generado**:
   `installer/Output/SupraPDF_Studio_Setup_v1.0.1.exe` (~103.2 MB)

---

## 9. Paridad Funcional 1:1 (Herramientas Clásicas vs. Asistente IA)

En la versión 1.0.1 Verdant se ha consolidado la simetría operativa total: cada función accesible desde la barra de herramientas clásica cuenta con su equivalente orquestado mediante lenguaje natural en el Asistente IA, respetando el invariante de dominio PDF:

| Capacidad Documental | Panel / Herramienta Clásica | Orquestación en Asistente IA | Paridad |
| :--- | :--- | :--- | :---: |
| Unión / Concatenación | Panel Unir (`MergePanel`) | `"une estos documentos"`, `"fusiona los pdfs"` | 100% |
| División / Extracción | Panel Dividir (`SplitPanel`) | `"extrae de la página 2 a la 5"`, `"divide en partes"` | 100% |
| Compresión / Optimización | Panel Comprimir (`CompressPanel`) | `"comprime este archivo"`, `"optimización alta"` | 100% |
| Cifrado y Descifrado AES-256| Panel Seguridad (`SecurityPanel`) | `"ponle contraseña"`, `"desbloquea con clave"` | 100% |
| Foliado y Numeración | Panel Foliado (`PageNumberer`) | `"enumera las páginas"`, `"folia en esquina inferior"` | 100% |
| Estampado de Marcas de Agua | Panel Marcas de Agua (`WatermarkEngine`) | `"agrega marca de agua CONFIDENCIAL rotada"` | 100% |
| Reparación XRef / Rescate | Panel Reparación (`PdfRepair`) | `"repara este pdf dañado"`, `"sanea la tabla xref"` | 100% |
| Conversión Bidireccional | Panel Convertir (`ConvertPanel`) | `"convierte a markdown"`, `"transforma notas a pdf"` | 100% |
| Organización y Rotación | Panel Organizar (`OrganizePanel`) | `"rota 90 grados a la derecha"`, `"elimina la pág 3"` | 100% |
| Traducción Neuronal Offline | Menú / Herramienta Traducción | `"traduce este fragmento a inglés"` | 100% |

