# ADR-019: Conversión Bidireccional de Imágenes a PDF y Servicio Transversal de Geometría de Página

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-012`  
**Resolución:** Alternativa A (img2pdf sin recodificar JPEG + Pillow para formatos auxiliares + PageGeometryConfig)  
**Requisitos Vinculados:** `F02` (Conversión Imágenes-PDF), `F03` (Configuración de Página Transversal), `TEC03` (Memoria), `UX01` (Ergonomía)  
**Autor:** Especialista en Procesamiento de Imágenes y Formatos PDF  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, la conversión de imágenes a PDF se encuentra dispersa y limitada: utiliza `img2pdf` de forma básica en [core/converter.py](file:///c:/Projects/SupraPDF_Studio/core/converter.py), pero carece de soporte estructurado para formatos modernos como WEBP o TIFF multipágina escaneados, no permite previsualizar ni reordenar interactivamente las imágenes antes de compilar el PDF, no ofrece control fino sobre márgenes por página o centrado automático, y no existe un modelo unificado de **geometría de página** que sirva indistintamente a la conversión de imágenes, al convertidor de Markdown, a la imposición N-up y a la exportación de notas.

Para la versión 1.1.0 se requiere: (1) Un conversor bidireccional de alto rendimiento entre imágenes (PNG, JPG, WEBP, TIFF, BMP) y PDF con control de DPI, compresión y orientación; (2) Un componente de geometría transversal (`PageGeometryConfig`) que unifique tamaños estandarizados (A4, Carta/Letter, Oficio/Legal, A3, A5, Ajuste a Imagen), orientación y márgenes en todas las herramientas donde aplique; y (3) Disponibilidad dual tanto desde la interfaz gráfica tradicional como mediante órdenes en lenguaje natural en el Asistente IA.

---

### Alternativas Evaluadas

#### Alternativa A: Pipeline Híbrido Optimizado (`img2pdf` para JPG/PNG sin pérdidas + `Pillow` para WEBP/TIFF/BMP + Modelo `PageGeometryConfig`)
1. **Descripción técnica:** Creación del servicio `core/image_converter.py` y del modelo de datos `core/geometry.py`. Para imágenes JPEG y PNG compatibles, se utiliza `img2pdf` para incrustar los streams directamente en el PDF sin re-codificación ni pérdida de calidad generacional, aplicando la geometría solicitada (`A4`, `Letter`, `Legal` o `Auto`). Para formatos con canal alfa o compresión heterogénea (WEBP, TIFF multipágina, BMP), `Pillow` normaliza las capas y genera páginas PDF de alta resolución con PyMuPDF. La extracción inversa de PDF a imágenes utiliza `fitz.Page.get_pixmap()` con selección de DPI (72, 96, 150, 300, 600) y compresión JPEG configurable.
2. **Cómo funcionaría en la app:** En `ConvertPanel` (Panel 6) y en el Asistente IA (`TOOL-13`), se presenta una lista con miniaturas reordenables mediante drag & drop, selectores de tamaño de papel y opciones de márgenes (0 mm, 10 mm, 20 mm). El procesamiento por lotes se delega a `PDFWorker` para no congelar la interfaz.
3. **Ventajas:** `img2pdf` garantiza la conversión más rápida posible y el menor tamaño de archivo para fotos JPEG (cero re-compresión, preservando los bytes exactos de la cámara/escáner); `Pillow` resuelve limpiamente cualquier formato moderno o exótico; `core/geometry.py` proporciona una única fuente de la verdad para dimensiones de página en toda la suite.
4. **Desventajas:** Requiere dos rutas de código de incrustación según el formato de imagen.
5. **Coste y esfuerzo:** Bajo-Medio (S-M). Todas las bibliotecas (`img2pdf`, `Pillow`, `PyMuPDF`) ya están instaladas y probadas en el entorno.
6. **Impacto en arquitectura:** Muy positivo. Centraliza y estandariza las medidas tipográficas (72 pt/pulgada) y los presets de papel.
7. **Dependencias y licencias:** `img2pdf` (LGPLv3), `Pillow` (HPND License), `PyMuPDF` (AGPLv3/Commercial).
8. **Rendimiento:** El más rápido posible: compilar 50 fotos JPEG en un PDF toma menos de 1.5 segundos en CPU.
9. **Impacto UX:** El usuario tiene control visual total sobre el orden de sus fotos y las dimensiones del PDF resultante.
10. **Efecto en instalador:** Cero MiB adicionales.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Manejo de orientación EXIF en fotos tomadas con móviles (debe aplicarse `ImageOps.exif_transpose` para evitar imágenes rotadas al revés).
13. **Mantenibilidad:** Alta.
14. **Pruebas necesarias:** Pruebas con lotes masivos de imágenes, imágenes panorámicas extremas, canales alfa transparentes y archivos TIFF con 50 páginas.
15. **Documentación a actualizar:** Especificación de conversión de imágenes y catálogo de tamaños de papel.
16. **Viabilidad v1.1.0:** Inmediata y altamente recomendada.

#### Alternativa B: Conversión Exclusiva con PyMuPDF (`doc.new_page()` + `page.insert_image()`)
1. **Descripción técnica:** Realizar toda la inserción de imágenes exclusivamente mediante las primitivas de PyMuPDF, abriendo un documento vacío y ejecutando `page.insert_image(rect, filename=..., keep_proportion=True)` para cada imagen.
2. **Cómo funcionaría en la app:** Un solo bucle de PyMuPDF procesa tanto imágenes como dimensiones de página.
3. **Ventajas:** Unificación bajo una sola biblioteca sin depender de `img2pdf`.
4. **Desventajas:** PyMuPDF tiende a descomprimir y re-comprimir en memoria interna ciertas imágenes JPEG al insertarlas mediante `insert_image()`, lo que incrementa ligeramente el tamaño final del archivo PDF resultante frente a `img2pdf` (que realiza concatenación de flujos sin pérdida).
5. **Coste y esfuerzo:** Bajo (S).
6. **Impacto en arquitectura:** Mínimo.
7. **Dependencias y licencias:** `PyMuPDF`.
8. **Rendimiento:** Muy rápido, aunque con ligero sobreconsumo de RAM en imágenes masivas.
9. **Impacto UX:** Similar a la Alternativa A.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Aumento de tamaño en PDFs fotográficos.
13. **Mantenibilidad:** Alta.
14. **Pruebas necesarias:** Comparativa de tamaño de archivo resultante frente a `img2pdf`.
15. **Documentación a actualizar:** Guía de inserción PyMuPDF.
16. **Viabilidad v1.1.0:** Viable, pero genera PDFs ligeramente más pesados.

#### Alternativa C: Motor Basado en ReportLab Canvas
1. **Descripción técnica:** Usar `reportlab.pdfgen.canvas` para crear páginas programáticas, dibujar márgenes e insertar imágenes con `canvas.drawImage()`.
2. **Cómo funcionaría en la app:** Se genera un script de ReportLab que compila el PDF a disco.
3. **Ventajas:** Excelente precisión tipográfica en encabezados y textos acompañantes.
4. **Desventajas:** Innecesariamente lento y complejo para conversión pura de imágenes; ReportLab no cuenta con optimización passthrough sin pérdidas para JPEG y añade una dependencia pesada en tiempo de ejecución.
5. **Coste y esfuerzo:** Medio (M).
6. **Impacto en arquitectura:** Introduce un tercer motor PDF innecesario teniendo ya PyMuPDF y pikepdf.
7. **Dependencias y licencias:** `reportlab` (BSD License).
8. **Rendimiento:** Más lento que C++.
9. **Impacto UX:** Idéntico para el usuario final.
10. **Efecto en instalador:** Añade ~8 MiB innecesarios.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Inconsistencias de fuentes.
13. **Mantenibilidad:** Baja.
14. **Pruebas necesarias:** Pruebas de renderizado ReportLab.
15. **Documentación a actualizar:** Especificación de ReportLab.
16. **Viabilidad v1.1.0:** Descartada por redundancia arquitectónica.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Híbrido `img2pdf` + `Pillow` + PyMuPDF) | Alternativa B (PyMuPDF Nativo Puro) | Alternativa C (ReportLab Canvas) |
| :--- | :---: | :---: | :---: |
| **Preservación 100% Sin Pérdidas (JPEG)** | **Garantizada (Passthrough byte a byte)** | Variable (Re-compresión interna) | Re-compresión |
| **Soporte Formatos Modernos (WEBP/TIFF)** | **Completo (Vía Pillow)** | Limitado en ciertos TIFFs | Básico |
| **Corrección Automática de Rotación EXIF** | **Nativa (`ImageOps.exif_transpose`)** | Manual compleja | Manual |
| **Velocidad de Conversión** | **Máxima (Sin decodificar JPEG)** | Muy Rápida | Media |
| **Tamaño del PDF Resultante** | **El más pequeño posible** | +15% a +30% más pesado | Pesado |
| **Unificación de Geometría (`geometry.py`)** | **Centralizada y Reutilizable** | Centralizada | Aislada |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (img2pdf sin recodificar JPEG + Pillow para formatos auxiliares + PageGeometryConfig)**.  
*Justificación:* Garantiza el menor tamaño de archivo y máxima velocidad mediante inyección directa byte a byte sin recompresión de imágenes JPEG con `img2pdf`, compatibilidad ampliada con WEBP y TIFF vía Pillow, y unifica la gestión de márgenes, tamaños canónicos y orientación en un módulo transversal reutilizable `core/geometry.py`.

*Estado de la Decisión: Aceptado.*
