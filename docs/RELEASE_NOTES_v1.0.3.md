# SupraPDF Studio 1.0.3 Verdant — Production Hotfix & Stability Release

**SupraPDF Studio** es una suite documental de escritorio de alto rendimiento, nativa para Windows, orientada a la privacidad absoluta del usuario (100% Offline / Air-Gapped) con orquestación mediante procesamiento de lenguaje natural (NLU) local determinista.

La versión **v1.0.3 "Verdant Mainline"** es un release oficial de hotfix crítico y estabilidad, diseñado para resolver discrepancias de escalado High-DPI en pantallas de portátiles, asegurar selectores de archivos en directorios válidos de usuario, optimizar la responsividad del Editor Visual en resoluciones compactas (720p/768p) y certificar el aislamiento estricto de rutas de exportación.

---

### Resumen Ejecutivo / Executive Summary

- **Versión:** `1.0.3`
- **Nombre Clave:** `Verdant Mainline`
- **Fecha de Lanzamiento:** 23 de Octubre de 2026
- **Tipo de Versión:** Hotfix Crítico de Producción & Estabilidad UI/UX
- **Compatibilidad de SO:** Windows 10 (1903+) / Windows 11 (x64)
- **Aislamiento de Red:** 100% Offline / Cero Conexiones Externas / Air-Gapped

---

### Fixed (Correcciones Críticas de Producción)

- **Saneamiento de Hit-Testing Win32 ante Escalado High-DPI (`ui/main_window.py`):**
  - *Problema:* En pantallas de ordenadores portátiles (resoluciones típicas con escalado al 125%, 150%, 175% o 200%), la intercepción de mensajes de ventana `WM_NCHITTEST` provocaba la aparición de cursores de redimensionamiento diagonal y lateral en prácticamente toda la superficie interior de la aplicación. Esto bloqueaba la interactividad en botones de la barra de título (minimizar, maximizar, cerrar), menús flotantes, tarjetas del Home Dashboard y controles centrales.
  - *Causa:* El manejador `nativeEvent` comparaba coordenadas físicas de pantalla del mensaje Win32 (`GET_X_LPARAM`, `GET_Y_LPARAM`) contra coordenadas lógicas independientes de DPI de la jerarquía de widgets de Qt sin normalización, desfasando el bounding box de los bordes perimetrales.
  - *Solución:* Se implementó la consulta del rectángulo físico de ventana mediante la API Win32 `GetWindowRect`, normalización bidireccional a través de `self.devicePixelRatioF()`, mapeo relativo del encabezado con `header.mapFrom(self, local_pt)` y precedencia estricta devolviendo `HTCLIENT` para todos los controles interactivos hijos.

- **Selectores Deterministas y Seguros de Apertura de Archivos (`utils/helpers.py`):**
  - *Problema:* Los diálogos de apertura de archivos (`QFileDialog.getOpenFileName`) invocados desde la zona de arrastrar y soltar (`DropZone`), el Editor Visual o el Asistente IA iniciaban frecuentemente en rutas arbitrarias del sistema operativo (como `C:\Windows\System32` o el directorio raíz de la aplicación) al ser lanzados desde accesos directos o tareas programadas de Windows.
  - *Solución:* Se crearon las funciones canónicas `get_default_open_dir()` y `remember_last_open_dir()`, implementando una cascada determinista de fallback:
    1. Último directorio de lectura memorizado en la sesión activa.
    2. Carpeta `Descargas` del usuario (`Path.home() / "Downloads"`).
    3. Carpeta `Escritorio` (`Path.home() / "Desktop"`).
    4. Carpeta `Documentos` (`Path.home() / "Documents"`).
    5. Directorio raíz del perfil de usuario (`Path.home()`).
  - *Integración:* Aplicado de manera uniforme en `DropZone`, `EditorPanel`, `AIChatPanel` y `MainWindow`.

- **Desborde Horizontal y Recorte en el Editor Visual (`ui/panels/editor_panel.py`):**
  - *Problema:* En pantallas de portátiles con ancho lógico útil de 1024 a 1280 px (resoluciones 1366x768 al 100% o 1080p al 125%/150%), la barra superior del Editor Visual truncaba los botones de acción (`"Gu..."`), la barra inferior cortaba el botón `"Cambiar carp..."` y el área del canvas interactivo quedaba encajonada.
  - *Causa:* `QStackedWidget` estándar calculaba su `minimumSizeHint` agregando el tamaño mínimo de la vista de canvas cargado (`1019 px`), forzando ese ancho mínimo incluso cuando el panel se encontraba en estado de bienvenida / DropZone. Asimismo, los controles de zoom ubicados en la cabecera central expandían el ancho mínimo de la columna central a `589 px`.
  - *Solución:*
    1. Implementación de `ResponsiveStackedWidget`, desacoplando el cálculo de tamaño para que únicamente evalúe el widget actualmente visible (`currentWidget()`). El estado vacío ahora reporta un ancho mínimo elástico de ~105 px.
    2. Reubicación ergonómica de los controles de zoom hacia la barra inferior de previsualización (`preview_bar`) dentro del contenedor del canvas, reduciendo el ancho mínimo central de `589 px` a `340 px` (-42.3%).
    3. Reajuste elástico de anchos de columnas: barra de herramientas izquierda fijada en 130 px y panel lateral de propiedades en 235 px, permitiendo un ancho mínimo total del editor activo de 709 px (-30.4%).
    4. Elasticidad en `OutputNameWidget` (`ui/output_name_widget.py`) compactando campos de texto y selectores de extensión.

---

### Changed (Mejoras Ergonómicas y Arquitectura UI)

- **Distribución Ergonómica de Controles en Editor Visual:**
  - Los controles de zoom (-/+, porcentaje indicador, botón reset 1:1, ajustar al ancho y ajustar a página) ahora acompañan visualmente la barra de estado y paginación del documento en la base del visor.
  - La cabecera superior del editor queda despejada, mostrando limpiamente el nombre del archivo activo, el indicador de estado y los botones de acción principal ("Guardar copia plana").

- **Adaptabilidad Elástica en Componente de Nombramiento de Salida (`OutputNameWidget`):**
  - Se redujo el ancho mínimo rígido del campo de texto de nombre de archivo a 140 px y del selector de formato a 80 px.
  - Ajuste automático de espaciados y márgenes internos en layouts horizontales para evitar solapamientos con el botón de selección de carpeta.

---

### Security & Integrity (Certificación de QA y Aislamiento de Rutas)

- **Desacople Bidireccional Estricto (Entrada vs. Salida):**
  - La cascada determinista de apertura (`get_default_open_dir`) alimenta exclusivamente los diálogos de **lectura** (`getOpenFileName`).
  - Los flujos de **exportación y guardado** (`SettingsManager.get_effective_output_dir`, `getExistingDirectory`, `getSaveFileName`) mantienen total autonomía e integridad.
- **Suite de Pruebas Automatizadas de QA:**
  - Se ejecutó la suite de verificación automatizada (`scratch/test_output_routing.py`) evaluando:
    - Preferencias globales de salida configuradas por el usuario.
    - Sobrescrituras puntuales por herramienta (`OutputNameWidget.btn_change_dir`).
    - Inmutabilidad de los ajustes globales ante selecciones locales temporales.
    - Aislamiento absoluto entre lectura de insumos y generación de resultados.
  - **Resultado:** 100% de escenarios certificados con éxito (0 fallos, 0 regresiones).

---

### Technical Metrics (Métricas Técnicas y Tolerancia)

| Métrica / Dimensión | v1.0.2 (Anterior) | v1.0.3 (Actual) | Variación | Beneficio Operativo |
| :--- | :---: | :---: | :---: | :--- |
| **Ancho Mínimo: Pantalla Vacía Editor** | 1019 px | ~105 px | **-89.7%** | Permite arranque fluido en ventanas pequeñas |
| **Ancho Mínimo: Columna Central Canvas** | 589 px | 340 px | **-42.3%** | Evita desbordes horizontales de cabecera |
| **Ancho Mínimo: Editor Activo Total** | 1019 px | 709 px | **-30.4%** | Operación garantizada en resoluciones 720p/768p |
| **Tolerancia de Escalado High-DPI** | 100% únicamente | 100% - 200% | **+100%** | Soporte pleno para portátiles y multi-monitor |
| **Resolución Lógica Mínima Soportada** | 1280 x 800 | 1024 x 600 | **-20.0%** | Compatible con ultrabooks compactas y tablets |

---

### Matriz de Verificación de Pantalla y Escalado

| Resolución Física | Factor de Escala de Windows | Resolución Lógica de Trabajo | Estado v1.0.2 | Estado v1.0.3 |
| :---: | :---: | :---: | :---: | :---: |
| 1366 x 768 | 100% (1.0x) | 1366 x 768 | Desborde leve en Panel 7 | **100% Óptimo (0px overflow)** |
| 1920 x 1080 | 125% (1.25x) | 1536 x 864 | Error de cursores Win32 | **100% Óptimo (Hit-test perfecto)** |
| 1920 x 1080 | 150% (1.5x) | 1280 x 720 | Inutilizable (Cursores invasivos + Desborde) | **100% Óptimo (Ergonomía completa)** |
| 2560 x 1440 | 150% (1.5x) | 1706 x 960 | Falso borde en barra superior | **100% Óptimo** |
| 3840 x 2160 | 200% (2.0x) | 1920 x 1080 | Inutilizable por desfase de escala | **100% Óptimo (Precisión nativa)** |

---

### Información del Instalador y Artefactos Oficiales

- **Archivo Instalador:** `SupraPDF_Studio_Setup_v1.0.3.exe`
- **Archivo Portable:** `SupraPDF_Studio_v1.0.3_Windows_x64.zip`
- **Plataforma Objetivo:** Windows 10 / Windows 11 (Arquitectura x64)
- **Compilador y Empaquetado:** PyInstaller 6 (onedir) + Inno Setup 6 (Compresión sólida LZMA2 Ultra)
- **Modo de Privilegios:** Instalación local sin requerir privilegios de Administrador (`PrivilegesRequired=lowest` con diálogo de elevación opcional)
- **Repositorio Oficial de Releases:** [`https://github.com/juacortesva/suprapdf-studio-releases`](https://github.com/juacortesva/suprapdf-studio-releases)

---

### Verificación Criptográfica e Integridad de Binarios

| Archivo Binario | Tamaño | Algoritmo | Hash Criptográfico SHA-256 |
| :--- | :--- | :--- | :--- |
| **Instalador Oficial Windows**<br>`SupraPDF_Studio_Setup_v1.0.3.exe` | 103.07 MiB (108,080,728 B) | SHA-256 | `7dd5846d7af83658381bd475c1b6beadcab81596b368acf2875c5156d1d97015` |
| **Paquete Portable ZIP**<br>`SupraPDF_Studio_v1.0.3_Windows_x64.zip` | 146.79 MiB (153,917,493 B) | SHA-256 | `454584557519505a26ce7d50ef5025320e1bbf21eb61d35004a17ec33b43f6f7` |
