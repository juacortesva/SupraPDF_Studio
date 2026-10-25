# ADR-011: Arquitectura del Visor PDF Nativo Integrado

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-004`  
**Resolución:** Alternativa A (PySide6.QtPdf / QPdfView Nativo C++)  
**Requisitos Vinculados:** `F21` (Visor PDF Nativo), `UX01` (Responsividad/High-DPI), `TEC04` (Concurrencia), `REL01` (Empaquetado)  
**Autor:** Especialista UI/UX y Arquitectura Qt6/PySide6  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3 no existe una pestaña de visualización pura de PDFs. Cuando el usuario desea consultar un documento, debe ingresar forzosamente al Editor Visual (`ui/panels/editor_panel.py`), el cual carga un pesado lienzo `QGraphicsScene` con herramientas de dibujo y edición que no están diseñadas para una lectura fluida, búsqueda interactiva ni navegación por árbol de marcadores (*bookmarks*).

Para la versión 1.1.0 se requiere una nueva pestaña principal en la barra lateral con un **Visor PDF Nativo Moderno** que ofrezca: renderizado de alto rendimiento, controles de zoom continuos, navegación por miniaturas y marcadores, búsqueda de texto con resaltado de coincidencias, selección y copia al portapapeles, y un botón de puente para abrir el documento directamente en el Editor Visual cuando se requiera modificarlo.

---

### Alternativas Evaluadas

#### Alternativa A: Módulo Nativo `PySide6.QtPdf` y `PySide6.QtPdfWidgets` (`QPdfView` / `QPdfDocument`)
1. **Descripción técnica:** Utilización del módulo oficial de Qt6 `PySide6.QtPdf` (basado en el motor de renderizado C++ de PDFium), empleando `QPdfDocument`, `QPdfView`, `QPdfPageNavigator`, `QPdfSearchModel` y `QPdfBookmarkModel`.
2. **Cómo funcionaría en la app:** `ui/panels/viewer_panel.py` instancia `QPdfView` en modo continuo (`QPdfView.PageMode.MultiPage`), enlaza las miniaturas mediante `QPdfDocument` asíncrono y los marcadores en un `QTreeView` conectado directamente al `QPdfBookmarkModel`.
3. **Ventajas:** Componente C++ nativo de Qt6 oficial, ya presente en el entorno virtual (`PySide6_Pdf 6.12.0.140`); aceleración por hardware nativa; soporte automático y fluido de zoom, selección de texto nativa de Windows, búsqueda con resaltado integrado y árbol de marcadores nativo; consumo mínimo de código Python (~300 líneas en total).
4. **Desventajas:** La API de `QPdfView` en PySide6 tiene opciones de personalización cosmética de barras de desplazamiento más rígidas que un widget personalizado desde cero.
5. **Coste y esfuerzo:** Bajo (S). La mayoría de las funciones complejas (navegación, búsqueda, bookmarks) ya están implementadas en C++ por Qt.
6. **Impacto en arquitectura:** Mínimo. Añade un panel desacoplado `ViewerPanel` en el índice de la barra lateral.
7. **Dependencias y licencias:** `PySide6_Pdf` (LGPLv3). Compatible con distribución comercial de escritorio.
8. **Rendimiento:** Excepcional. Renderizado multihilo directo en GPU/DirectWrite con 60 FPS estables incluso en documentos de 1000+ páginas.
9. **Impacto UX:** La experiencia más fluida, profesional y nativa para el usuario de Windows.
10. **Efecto en instalador:** Cero MiB adicionales en PyInstaller, ya que las DLLs de PDFium de Qt ya están instaladas en el venv.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Muy bajo. Componente estándar mantenido por The Qt Company.
13. **Mantenibilidad:** Máxima. Cero mantenimiento de lógica de rendering a bajo nivel.
14. **Pruebas necesarias:** Apertura de PDFs pesados y validación de la copia de texto al portapapeles.
15. **Documentación a actualizar:** SRS del Visor PDF y guía de navegación.
16. **Viabilidad v1.1.0:** Inmediata y altamente recomendada.

#### Alternativa B: Viewport Virtualizado con `PyMuPDF` + `QGraphicsView` / `QScrollArea` con Mosaico (*Tiling*)
1. **Descripción técnica:** Desarrollo de un visor personalizado en Python utilizando `PyMuPDF` (`fitz.Page.get_pixmap()`) para generar imágenes de páginas bajo demanda y renderizarlas dentro de un `QScrollArea` o `QGraphicsView` con virtualización de viewport (solo renderiza las páginas visibles).
2. **Cómo funcionaría en la app:** Un subhilo `QThread` rasteriza las páginas a medida que el usuario hace scroll, almacenando en una caché LRU en RAM los pixmaps vecinos y descartando las páginas lejanas.
3. **Ventajas:** Control total pixel por pixel sobre cada elemento de la interfaz, estilos QSS completamente personalizados y unificación con la tecnología usada en `editor_panel.py`.
4. **Desventajas:** Requiere reimplementar manualmente la selección de texto con ratón (cálculo de rectángulos de texto, hit-testing), la búsqueda visual de coincidencias, la navegación por marcadores y la gestión compleja de caché para evitar tartamudeos (*stuttering*) durante el desplazamiento rápido.
5. **Coste y esfuerzo:** Muy Alto (XL). Miles de líneas de código propenso a bugs de interacción.
6. **Impacto en arquitectura:** Alto. Crea una duplicación de subsistemas de renderizado.
7. **Dependencias y licencias:** `PyMuPDF` (AGPLv3/Commercial).
8. **Rendimiento:** Moderado a bajo en documentos extensos; riesgo de congelamientos breves al hacer scroll rápido si la CPU satura la rasterización.
9. **Impacto UX:** Sensación menos nativa en la selección de texto comparada con PDFium.
10. **Efecto en instalador:** Cero MiB nuevos.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Alto riesgo de regresiones en escalado High-DPI y selección de texto en columnas complejas.
13. **Mantenibilidad:** Baja. Requiere mantener lógica de renderizado compleja a medida que Qt evolucione.
14. **Pruebas necesarias:** Pruebas intensivas de memoria y velocidad de scroll.
15. **Documentación a actualizar:** Documentación exhaustiva del pipeline de rasterización.
16. **Viabilidad v1.1.0:** Riesgosa para los plazos del release integral.

#### Alternativa C: Visor Embebido con `PySide6.QtWebEngine` + PDF.js de Mozilla
1. **Descripción técnica:** Incrustación de un navegador web local ligero mediante `QWebEngineView` que carga la biblioteca JavaScript de código abierto PDF.js de Mozilla alojada localmente en `assets/pdfjs/`.
2. **Cómo funcionaría en la app:** La app levanta un visor HTML5/JS local que maneja la presentación, búsqueda y navegación, comunicándose con Python a través de `QWebChannel`.
3. **Ventajas:** Interfaz muy completa y familiar para usuarios acostumbrados a navegadores como Firefox o Chrome; renderizado tipográfico probado.
4. **Desventajas:** Consumo astronómico de memoria RAM (más de 250 MiB solo para el proceso Chromium de WebEngine), penalización masiva en el tiempo de arranque de la suite (más de 1.5 segundos adicionales de inicio), y empaquetado de PyInstaller inflado en más de 90 MiB por el motor Chromium.
5. **Coste y esfuerzo:** Medio (M).
6. **Impacto en arquitectura:** Muy Alto. Vulnera los objetivos de arranque rápido y peso contenido del proyecto.
7. **Dependencias y licencias:** `PySide6_WebEngine` (LGPLv3), PDF.js (Apache 2.0).
8. **Rendimiento:** Excelente renderizado pero consumo de recursos inaceptable para una app ligera de escritorio.
9. **Impacto UX:** Buena apariencia, pero inicio lento.
10. **Efecto en instalador:** Añade entre 80 y 110 MiB al instalador empaquetado.
11. **Privacidad y Offline:** 100% Offline si PDF.js está local, pero requiere deshabilitar telemetría de Chromium.
12. **Riesgos y regresión:** Dificultad para garantizar que WebEngine no intente resoluciones DNS locales en entornos corporativos cerrados.
13. **Mantenibilidad:** Media.
14. **Pruebas necesarias:** Auditoría de red para garantizar cero llamadas salientes.
15. **Documentación a actualizar:** Guía de integración web y licencias.
16. **Viabilidad v1.1.0:** Descartable por impacto negativo en peso y arranque.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (PySide6.QtPdf C++) | Alternativa B (PyMuPDF Custom Viewport) | Alternativa C (QtWebEngine + PDF.js) |
| :--- | :---: | :---: | :---: |
| **Fluidez y 60 FPS en Scroll** | **Sobresaliente (GPU/DirectWrite)** | Aceptable / Variable | Muy Buena |
| **Consumo de Memoria RAM** | **Muy Bajo (~45 MiB)** | Medio (~110 MiB) | Muy Alto (~280 MiB) |
| **Impacto en Tiempo de Arranque** | **Imperceptible (< 50 ms)** | Imperceptible (< 40 ms) | Muy Negativo (+1500 ms) |
| **Peso Añadido al Instalador** | **0 MiB (Ya en venv)** | 0 MiB | +90 MiB (Chromium) |
| **Selección y Copia de Texto** | **Nativa Automática** | Manual compleja | Nativa de Navegador |
| **Árbol de Marcadores (Bookmarks)** | **Nativo (`QPdfBookmarkModel`)** | Manual con QTree | Nativo en HTML |
| **Esfuerzo de Desarrollo** | **Bajo (S)** | Muy Alto (XL) | Medio (M) |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (`PySide6.QtPdf` / `QPdfView` Nativo C++)**.  
*Justificación:* Aprobada por unanimidad. Proporciona aceleración por hardware (60 FPS), selección nativa de texto, soporte de bookmarks y cero peso añadido (0 MiB extras por estar ya en el runtime de PySide6).

*Estado de la Decisión: Aceptado.*
