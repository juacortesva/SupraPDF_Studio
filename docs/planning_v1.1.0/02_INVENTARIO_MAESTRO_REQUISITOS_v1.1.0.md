# Inventario Maestro de Requisitos — SupraPDF Studio 1.1.0 Onyx
**Estándar Aplicado:** ISO/IEC/IEEE 29148:2018 (Systems and software engineering — Requirements engineering)  
**Versión Objetivo:** SupraPDF Studio 1.1.0 Onyx (Lanzamiento Integral Unificado — Sucesor oficial de Verdant Mainline)  
**Estado General de Requisitos:** `Analizado` / `Pendiente de decisión` (Ningún requisito en estado Implementado ni Aprobado)  
**Línea Base Técnica:** v1.0.3 Verdant Mainline (Commit `8fa7e0f`)  
**Filosofía:** 100% Offline (Air-Gapped), Cero Nube, Procesamiento en RAM Volátil, Licencia Personal  

---

## 1. Convención de Identificadores y Estructura

Siguiendo las directrices del proyecto y la compatibilidad con el SRS previo (`docs/requirements/`), se utiliza una taxonomía atómica de identificadores prefijados:
- **`F01` – `F21`**: Requisitos Funcionales de Dominio y Capacidades del Sistema.
- **`UX01` – `UX06`**: Requisitos de Experiencia de Usuario, Ergonomía y Accesibilidad.
- **`AI01` – `AI04`**: Requisitos de Ergonomía y Experiencia Conversacional del Asistente IA.
- **`TEC01` – `TEC07`**: Requisitos Técnicos, Arquitectura y Rendimiento.
- **`CAL01` – `CAL05`**: Requisitos de Calidad, Fiabilidad y Certificación de Pruebas.
- **`DOC01` – `DOC04`**: Requisitos de Documentación y Trazabilidad.
- **`REL01` – `REL04`**: Requisitos de Empaquetado, Licencias y Distribución.

---

## 2. Catálogo Completo de Requisitos Funcionales (F01 a F21)

### F01: Análisis Lingüístico Avanzado Multilingüe (6 Idiomas)
1. **Identificador único:** `F01` (ISO-29148: `RF-110`).
2. **Nombre breve:** Análisis morfosintáctico y clasificación gramatical en 6 idiomas.
3. **Descripción completa:** Reconocimiento y clasificación sistemática de categorías gramaticales en textos documentales para los idiomas Español (`es`), Inglés (`en`), Francés (`fr`), Portugués (`pt`), Chino (`zh`) y Ruso (`ru`). Identificación precisa de números/expresiones numéricas, puntuación/caracteres especiales, sustantivos, verbos, adjetivos, adverbios, preposiciones, pronombres, determinantes/artículos, conjunciones e interjecciones, gestionando ambigüedad contextual, homógrafos y palabras fuera de vocabulario (OOV) sin depender de APIs en la nube.
4. **Problema que resuelve:** Actualmente, el asistente solo "reconoce" sustantivos en español buscando palabras que inician en mayúscula con un regex básico, lo que genera falsos positivos y la imposibilidad de operar sobre otras categorías gramaticales o en otros idiomas.
5. **Resultado esperado para el usuario:** El usuario puede solicitar órdenes como *"resalta todos los verbos en verde"*, *"tacha los números mayores a 1000"*, *"subraya los adjetivos en inglés"*, obteniendo resultados lingüísticamente fundamentados.
6. **Comportamiento actual comprobado:** [core/nlu_agent.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_agent.py#L87-L90) contiene `PATTERNS_CRITERIA["nouns"] = re.compile(r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}\b")`. No existe etiquetado morfosintáctico (POS Tagging) ni soporte gramatical para inglés, francés, portugués, ruso ni chino.
7. **Comportamiento futuro esperado:** Un pipeline local de procesamiento del lenguaje natural tokeniza el texto, analiza el contexto oracional, asigna etiquetas POS estandarizadas (Universal POS Tags) con métricas de confianza y ofrece acceso unificado a las 11 categorías en los 6 idiomas.
8. **Módulos probablemente afectados:**
   - `core/nlp_tagger.py` (Nuevo módulo — *Confirmado*).
   - `core/nlu_agent.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `locales/*.json` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Motor NLP local seleccionado bajo `DEC-002` / `ADR-009`.
10. **Riesgos y limitaciones:** Modelos neuronales pesados pueden incrementar el instalador más de 100 MiB o ralentizar la CPU. Chino (`zh`) requiere segmentación sin espacios (Word Segmentation) y Ruso (`ru`) morfología flexiva compleja.
11. **Criterios de aceptación verificables:**
   - Precisión mínima de etiquetado POS > 88% en oraciones de prueba para los 6 idiomas.
   - Tiempo de inferencia < 250 ms por cada 500 palabras en CPU x64 estándar.
   - Cero conexiones de red (100% offline).
12. **Estrategia de pruebas:** Batería de pruebas unitarias con corpus estandarizados de prueba para cada idioma (ej. Universal Dependencies Treebanks adaptados), evaluando homógrafos (ej. *"vino"* sustantivo vs *"vino"* verbo).
13. **Documentación que deberá actualizarse:** `docs/architecture/nlu_pipeline.md`, SRS funcional, Manual de Usuario.
14. **Decisiones relacionadas:** `DEC-002` (`ADR-009`).
15. **Prioridad propuesta:** Must (Crítico para el Asistente v1.1.0).
16. **Fase sugerida del roadmap:** Fase 5.
17. **Estado actual:** `Analizado`.

---

### F02: Conversión Bidireccional entre Imágenes y PDF
1. **Identificador único:** `F02` (ISO-29148: `RF-111`).
2. **Nombre breve:** Conversión bidireccional y lote de Imágenes <-> PDF.
3. **Descripción completa:** Conversión de una o múltiples imágenes (PNG, JPG/JPEG, WEBP, TIFF, BMP) a un único documento PDF normalizado, y conversión/extracción inversa de páginas PDF hacia imágenes rasterizadas con resolución (DPI), calidad JPEG, transparencia y orientación configurables.
4. **Problema que resuelve:** En la v1.0.3, la conversión de imágenes a PDF carece de controles visuales integrados de DPI, márgenes personalizables por imagen y previsualización de reordenamiento antes de procesar.
5. **Resultado esperado para el usuario:** El usuario puede seleccionar múltiples fotos o capturas, ordenarlas arrastrando, definir calidad/compresión, dimensiones y generar un PDF perfecto, o extraer todas las páginas de un PDF en imágenes individuales PNG/JPG en una subcarpeta organizada.
6. **Comportamiento actual comprobado:** `core/converter.py` cuenta con `images_to_pdf` usando `img2pdf` básico y `pdf_to_images` usando PyMuPDF pixmaps. Sin embargo, no hay soporte para WebP ni TIFF multipágina en la UI, ni control de márgenes finos desde el Asistente IA.
7. **Comportamiento futuro esperado:** Servicio transversal `ImagePDFConverterService` integrado tanto en el panel de Conversiones (`ConvertPanel`), en una tarjeta de inicio y accesible mediante lenguaje natural en el Asistente (`AIChatPanel`).
8. **Módulos probablemente afectados:**
   - `core/converter.py` (*Confirmado*).
   - `ui/panels/convert_panel.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `utils/helpers.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `Pillow`, `img2pdf`, `PyMuPDF`. Decisión `DEC-012` / `ADR-019`.
10. **Riesgos y limitaciones:** Imágenes masivas (resoluciones 8K / TIFFs escaneados de 300+ DPI) pueden agotar la memoria si no se gestionan con procesamiento por bloques (*streaming/chunking*).
11. **Criterios de aceptación verificables:**
   - Conversión exitosa de 50 imágenes mixtas (JPG, PNG, WEBP, BMP) a un único PDF en < 5 segundos.
   - Extracción de un PDF de 20 páginas a PNG con 150/300 DPI sin distorsión geométrica.
   - Preservación idéntica del canal alfa en imágenes transparentes PNG/WEBP.
12. **Estrategia de pruebas:** Pruebas de integración con archivos de prueba corruptos, imágenes con dimensiones heterogéneas y formatos extremos.
13. **Documentación que deberá actualizarse:** `docs/requirements/functional/RF-061-images-to-pdf.md`, manual de conversión.
14. **Decisiones relacionadas:** `DEC-012` (`ADR-019`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 4.
17. **Estado actual:** `Analizado`.

---

### F03: Configuración de Página Transversal Unificada
1. **Identificador único:** `F03` (ISO-29148: `RF-112`).
2. **Nombre breve:** Configuración transversal de geometría y página.
3. **Descripción completa:** Parámetros unificados para ajustar orientación (Vertical/Horizontal), tamaño de papel estandarizado (A4, Carta/Letter, Oficio/Legal, A3, A5, B5, Personalizado/Auto), márgenes simétricos/asimétricos y factores de escalado (*Fit to Page*, *Stretch*, *Maintain Aspect Ratio*) en todas las operaciones del sistema.
4. **Problema que resuelve:** Parámetros dispersos y hardcodeados en diferentes herramientas. Por ejemplo, `imposition_nup` usa dimensiones rígidas y `converter.py` asume tamaños fijos sin permitir selección transversal.
5. **Resultado esperado para el usuario:** Diálogo o panel desplegable estándar reutilizable que permite elegir las dimensiones finales del papel al convertir imágenes, imprimir, remaquetar o exportar notas.
6. **Comportamiento actual comprobado:** `core/settings_manager.py` tiene `default_page_size` limitado a `("Letter", "A4", "Fit_Image")`, pero su aplicación no es consistente en todos los módulos de `core/`.
7. **Comportamiento futuro esperado:** Estructura de datos `PageGeometryConfig` en `core/geometry.py` consumida por convertidores, editor, imposición y orquestador del asistente.
8. **Módulos probablemente afectados:**
   - `core/geometry.py` (Nuevo módulo — *Confirmado*).
   - `core/converter.py` (*Confirmado*).
   - `ui/panels/editor_panel.py` (*Confirmado*).
   - `ui/panels/convert_panel.py` (*Confirmado*).
   - `core/settings_manager.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `PyMuPDF` (puntos tipográficos 72 pt/pulgada), `DEC-012`.
10. **Riesgos y limitaciones:** Escalar contenido vectorial complejo sin distorsionar fuentes incrustadas o cortar elementos fuera de margen.
11. **Criterios de aceptación verificables:**
   - Precisión milimétrica (tolerancia < 0.5 pt) en dimensiones A4 (595.28 x 841.89 pt) y Carta (612 x 792 pt).
   - Previsualización visual fidedigna antes de aplicar el cambio.
12. **Estrategia de pruebas:** Pruebas automatizadas validando `page.rect` con PyMuPDF tras la transformación.
13. **Documentación que deberá actualizarse:** Guía técnica de desarrollo y especificación de geometría.
14. **Decisiones relacionadas:** `DEC-012` (`ADR-019`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 4.
17. **Estado actual:** `Analizado`.

---

### F04: Encabezados, Pies de Página y Numeración Paramétrica
1. **Identificador único:** `F04` (ISO-29148: `RF-113`).
2. **Nombre breve:** Servicio avanzado de encabezados, pies de página y foliado.
3. **Descripción completa:** Inserción paramétrica y no destructiva de encabezados y pies de página en PDFs existentes. Control de ubicación (superior/inferior; izquierda, centro, derecha), texto dinámico (fecha actual, título de documento, nombre de archivo), tipografías locales, tamaño, color, márgenes y formatos de foliado (ej. *"Página {page} de {total}"*, *"Doc-001"*, números romanos, números arábigos, omisión en primera página).
4. **Problema que resuelve:** En v1.0.3, la numeración está disponible de forma básica en `core/page_numberer.py` y `editor_panel.py`, pero no permite encabezados de texto libre, múltiples zonas independientes en la misma página ni control condicional de rangos.
5. **Resultado esperado para el usuario:** Capacidad de foliar y membretar expedientes completos en un clic desde la UI o indicando en el chat: *"añade pie de página 'Confidencial - Juan Cortés' centrado y numera desde la página 2"*.
6. **Comportamiento actual comprobado:** `core/page_numberer.py` añade cadenas simples de texto en posiciones fijas. `ui/panels/editor_panel.py` tiene un combo básico de formatos.
7. **Comportamiento futuro esperado:** Motor `HeaderFooterEngine` con soporte para variables de plantilla (`{page}`, `{total}`, `{date}`, `{title}`) y cálculo automático de cajas de texto (*bounding boxes*) para evitar superposiciones con el contenido preexistente.
8. **Módulos probablemente afectados:**
   - `core/page_numberer.py` (*Confirmado*).
   - `ui/panels/editor_panel.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `PyMuPDF`.
10. **Riesgos y limitaciones:** Superposición de encabezados sobre textos preexistentes si los márgenes originales del PDF son menores a 36 pt.
11. **Criterios de aceptación verificables:**
   - Inserción correcta sin alterar flujos de texto preexistentes en documentos de 100+ páginas en < 1 segundo.
   - Respeto estricto del rango de páginas configurado.
12. **Estrategia de pruebas:** Comprobación visual y extracción de texto de la capa vectorial generada.
13. **Documentación que deberá actualizarse:** `docs/requirements/functional/RF-052-parametric-bates-numbering.md`.
14. **Decisiones relacionadas:** `DEC-010` (`ADR-017`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 8.
17. **Estado actual:** `Analizado`.

---

### F05: Ampliación y Personalización Integral de Firmas
1. **Identificador único:** `F05` (ISO-29148: `RF-114`).
2. **Nombre breve:** Rúbrica manuscrita interactiva, importación y gestión de firmas.
3. **Descripción completa:** Suite de firma gráfica/visual que incluye: (1) Lienzo interactivo para dibujar rúbrica a mano alzada con suavizado de curvas Bézier (Splines / Catmull-Rom) y sensibilidad simulada; (2) Importación de imagen de firma con filtro opcional de remoción automática de fondo blanco/grisáceo a transparente; (3) Almacenamiento local seguro encriptado para firmas frecuentes reutilizables; (4) Posicionamiento libre y escalado por arrastre en el lienzo; (5) Distinción explícita en la UI y manuales entre **firma visual/rúbrica gráfica** y **firma digital criptográfica (PAdES/X.509)**.
4. **Problema que resuelve:** En la v1.0.3, solo se permite cargar un archivo PNG externo en 5 posiciones fijas. No se puede dibujar la firma en pantalla, no se guardan firmas frecuentes y los fondos blancos de fotos de firmas ensucian el PDF.
5. **Resultado esperado para el usuario:** El usuario puede trazar su firma con el ratón o lápiz táctil, guardarla como favorita en su PC local y estamparla arrastrándola exactamente a la línea de firma de cualquier contrato.
6. **Comportamiento actual comprobado:** [ui/panels/editor_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/editor_panel.py#L1295-L1340) Tab 3 "Firma" solo ofrece botón `Cargar Firma...` de archivo y un combo de 5 posiciones fijas.
7. **Comportamiento futuro esperado:** Componente `SignaturePadWidget` para dibujo vectorial, procesamiento de transparencia en `utils/helpers.py` y diálogo de confirmación que previene equívocos legales sobre firmas criptográficas.
8. **Módulos probablemente afectados:**
   - `ui/signature_dialog.py` (Nuevo — *Confirmado*).
   - `core/signature_manager.py` (Nuevo — *Confirmado*).
   - `ui/panels/editor_panel.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `Pillow`, `PySide6.QtGui.QPainterPath`, `DEC-010` / `ADR-017`.
10. **Riesgos y limitaciones:** Garantizar que los archivos de firma almacenados localmente estén en una ubicación protegida del usuario (`%APPDATA%`) con permisos restringidos.
11. **Criterios de aceptación verificables:**
   - Trazado suave sin artefactos dentados a 60 FPS en pantalla.
   - Algoritmo de umbralización transparente que remueve fondos de papel blanco conservando trazos oscuros con contraste > 30%.
   - Inserción nítida en el PDF final sin pixelado.
12. **Estrategia de pruebas:** Pruebas unitarias del algoritmo de transparencia y pruebas de interacción en la UI.
13. **Documentación que deberá actualizarse:** Sección de firmas del Editor, aviso legal de rúbrica visual vs firma digital.
14. **Decisiones relacionadas:** `DEC-010` (`ADR-017`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 8.
17. **Estado actual:** `Analizado`.

---

### F06: Ampliación del Editor Visual (Formas, Estilos y Ergonomía Responsiva)
1. **Identificador único:** `F06` (ISO-29148: `RF-115`).
2. **Nombre breve:** Formas geométricas avanzadas, propiedades de diseño y adaptabilidad responsiva.
3. **Descripción completa:** Ampliación integral de las capacidades de anotación gráfica del Editor Visual (`ui/panels/editor_panel.py`): incorporación de flechas direccionales y bidireccionales, elipses, rectángulos redondeados, estrellas/polígonos, líneas segmentadas; control individual de color de relleno, color de borde, grosor, opacidad/transparencia (canal alfa de 0 a 100%), rotación interactiva con punto de anclaje, redimensionamiento mediante manejadores (*handles* de transformación) y persistencia estricta en el PDF exportado/aplanado. Rediseño ergonómico de barras de herramientas para garantizar cero desbordamiento en 720p/768p y High-DPI (100%-200%).
4. **Problema que resuelve:** En la v1.0.3, las formas están restringidas a rectángulos, círculos y líneas simples sin rotación ni opacidad ajustable, limitando severamente la diagramación y revisión de planos o informes.
5. **Resultado esperado para el usuario:** Experiencia moderna similar a Figma/Acrobat para dibujar llamadas de atención, flechas indicativas y recuadros destacados translúcidos sobre cualquier página.
6. **Comportamiento actual comprobado:** [ui/panels/editor_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/editor_panel.py#L1000-L1010) solo define `RECT`, `CIRCLE`, `LINE` y carece de deslizador de opacidad para anotaciones ni control de rotación.
7. **Comportamiento futuro esperado:** Clases especializadas `PDFArrowItem`, `PDFEllipseItem`, `PDFStarItem` derivadas de `QGraphicsItem` con selectores de opacidad y serialización bidireccional a comandos PyMuPDF vectoriales.
8. **Módulos probablemente afectados:**
   - `ui/panels/editor_panel.py` (*Confirmado*).
   - `core/editor.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `PySide6.QtWidgets.QGraphicsView`, `PyMuPDF`. Decisión `DEC-010` / `ADR-017`.
10. **Riesgos y limitaciones:** Mapeo matemático preciso entre las coordenadas del viewport de Qt (escala arbitraria y rotación) y las coordenadas de usuario de la página PDF de PyMuPDF (72 DPI, origen inferior o superior según rotación).
11. **Criterios de aceptación verificables:**
   - Fidelidad de posición y dimensiones exportadas con desviación < 1 píxel respecto al lienzo interactivo.
   - Renderizado limpio de flechas y figuras con opacidades del 10% al 100%.
   - Cero truncamiento de botones en pantallas de 1366x768 con escalado al 125% y 150%.
12. **Estrategia de pruebas:** Exportación y relectura automatizada de anotaciones con PyMuPDF comprobando `annot.rect`, `annot.colors` y `annot.opacity`.
13. **Documentación que deberá actualizarse:** `docs/requirements/functional/RF-071-interactive-vector-canvas.md`.
14. **Decisiones relacionadas:** `DEC-010` (`ADR-017`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 8.
17. **Estado actual:** `Analizado`.

---

### F07: Corrección Integral de la Traducción Documental Multilingüe
1. **Identificador único:** `F07` (ISO-29148: `RF-116`).
2. **Nombre breve:** Traducción completa de documentos largos y segmentación inteligente.
3. **Descripción completa:** Motor de traducción documental 100% offline capaz de procesar textos íntegros y documentos PDF paginados de extensión arbitraria sin omitir oraciones ni palabras desconocidas. Incorpora segmentación sintáctica (*smart chunking*) respetando límites de párrafos, oraciones y tablas; maquetación y reconstrucción visual del texto traducido; reporte explícito de palabras no traducidas o tecnicismos; y telemetría local de cobertura de traducción.
4. **Problema que resuelve:** En v1.0.3, la traducción depende de un fallback de reemplazo estático palabra por palabra en diccionarios de menos de 100 términos, lo que causa omisiones masivas en documentos reales dejando textos a medio traducir.
5. **Resultado esperado para el usuario:** Un documento en inglés, francés, ruso o portugués se traduce fielmente al español (o viceversa) manteniendo su estructura de lectura sin perder párrafos ni palabras.
6. **Comportamiento actual comprobado:** [core/translator.py](file:///c:/Projects/SupraPDF_Studio/core/translator.py#L347-L432) ejecuta `_fallback_translate` que solo sustituye términos presentes en diccionarios fijos como `PHRASEBOOK_TO_EN` y `WORD_MAP_ES_EN`.
7. **Comportamiento futuro esperado:** Integración de un motor de traducción neuronal local optimizado (evaluando empaquetado de modelos CTranslate2 / Argos Translate) con pipeline de pre-segmentación y post-alineación de bloques.
8. **Módulos probablemente afectados:**
   - `core/translator.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
   - `ui/panels/convert_panel.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Motor neuronal offline evaluado en `DEC-003` / `ADR-010`.
10. **Riesgos y limitaciones:** Tamaño de los modelos offline (puede oscilar entre 40 y 150 MiB por par de idiomas) y consumo de memoria RAM durante la inferencia en CPU.
11. **Criterios de aceptación verificables:**
   - Cobertura de traducción > 95% de los tokens en textos corporativos y técnicos estándar.
   - Cero llamadas a APIs web en modo avión / air-gapped.
   - Tiempo de traducción < 3 segundos por página de 400 palabras en CPU x64.
12. **Estrategia de pruebas:** Batería de pruebas automatizadas con 15 documentos de referencia en los 6 idiomas comparando métricas BLEU/chrF y ausencia de oraciones truncadas.
13. **Documentación que deberá actualizarse:** Guía técnica de traducción offline y actualización de `core/translator.py`.
14. **Decisiones relacionadas:** `DEC-003` (`ADR-010`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 5.
17. **Estado actual:** `Analizado`.

---

### F08: Reconocimiento Óptico de Caracteres (OCR) de Alta Fidelidad
1. **Identificador único:** `F08` (ISO-29148: `RF-117`).
2. **Nombre breve:** OCR multilingüe offline y generación de Sandwich PDF buscable.
3. **Descripción completa:** Motor de OCR 100% local para extraer texto seleccionable y generar PDFs buscables (*searchable sandwich PDFs*) a partir de documentos escaneados, imágenes rasterizadas y fotografías de documentos. Incluye pipeline de preprocesamiento (corrección de inclinación/*deskew*, eliminación de ruido de escaneo, normalización de contraste), reconocimiento multilingüe en los 6 idiomas, inyección de capa invisible de texto con coordenadas precisas (*hOCR/PDF sandwich*) y extracción de texto estructurado. Distinción explícita entre texto impreso y escritura manuscrita (HTR).
4. **Problema que resuelve:** SupraPDF Studio v1.0.3 carece absolutamente de OCR. Si el usuario abre un PDF escaneado, no puede buscar, copiar texto ni aplicar las herramientas del Asistente IA sobre su contenido.
5. **Resultado esperado para el usuario:** El usuario pulsa "Aplicar OCR" o dice en el chat *"haz que este PDF escaneado sea buscable"*, y en segundos obtiene un PDF idéntico visualmente pero donde todo el texto puede seleccionarse, copiarse y buscarse con Ctrl+F.
6. **Comportamiento actual comprobado:** Inexistente en la v1.0.3 (0% código previo de OCR).
7. **Comportamiento futuro esperado:** Servicio `OCRService` desacoplado en `core/ocr_engine.py` ejecutable en segundo plano con barra de progreso, métricas de confianza por palabra y soporte batch.
8. **Módulos probablemente afectados:**
   - `core/ocr_engine.py` (Nuevo — *Confirmado*).
   - `ui/panels/convert_panel.py` (*Confirmado*).
   - `ui/panels/editor_panel.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `installer/setup.iss` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Motor OCR seleccionado en `DEC-001` / `ADR-008` (Tesseract / PyMuPDF-OCR / PaddleOCR).
10. **Riesgos y limitaciones:** Peso de binarios y datos de entrenamiento de idiomas en el instalador; consumo intensivo de CPU durante el análisis de páginas de alta resolución (300+ DPI).
11. **Criterios de aceptación verificables:**
   - Tasa de precisión de caracteres (CER) < 2% y tasa de precisión de palabras (WER) < 6% en documentos escaneados impresos limpios a 300 DPI.
   - Generación de PDF buscable donde la capa de texto invisible coincida con el texto subyacente con desviación < 2 pt.
   - Operación 100% offline y cancelable en cualquier momento.
12. **Estrategia de pruebas:** Corpus de 30 páginas escaneadas reales con inclinación, ruido y tablas en los 6 idiomas.
13. **Documentación que deberá actualizarse:** Nueva especificación formal de OCR, manual de usuario y notas de versión.
14. **Decisiones relacionadas:** `DEC-001` (`ADR-008`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 4.
17. **Estado actual:** `Analizado`.

---

### F09: Integración de Funciones del Editor Visual en el Asistente IA
1. **Identificador único:** `F09` (ISO-29148: `RF-118`).
2. **Nombre breve:** Invocación de herramientas de diseño y edición mediante lenguaje natural.
3. **Descripción completa:** Puente arquitectónico desacoplado entre el catálogo de acciones del Editor Visual y el motor de comprensión NLU. Permite al usuario ordenar acciones como: *"dibuja un rectángulo rojo alrededor del total de la factura"*, *"añade una flecha azul apuntando a la firma"*, *"inserta una nota que diga 'Revisado' en la esquina superior"*, ejecutando la lógica vectorial subyacente sin acoplarse a eventos de ratón de la interfaz.
4. **Problema que resuelve:** En la v1.0.3, las capacidades del Editor Visual solo están accesibles manipulando manualmente herramientas con el ratón en la pestaña del editor; el Asistente no puede interactuar con el lienzo ni invocar sus operaciones estructuradas.
5. **Resultado esperado para el usuario:** Capacidad de automatizar tareas complejas de anotación y marcado simplemente pidiéndolas en lenguaje natural dentro del chat.
6. **Comportamiento actual comprobado:** `AIChatPanel` y `editor_panel.py` son mundos aislados que únicamente comparten la transferencia secuencial básica a través de `PipelineManager`.
7. **Comportamiento futuro esperado:** Servicios comunes en `core/editor_commands.py` invocables indistintamente por la UI interactiva (`QGraphicsScene`) o por el Asistente IA (`execute_nlu_action`).
8. **Módulos probablemente afectados:**
   - `core/editor_commands.py` (Nuevo — *Confirmado*).
   - `core/editor.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `ui/panels/editor_panel.py` (*Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `DEC-007` (`ADR-014`), `DEC-010` (`ADR-017`).
10. **Riesgos y limitaciones:** La ambigüedad espacial en lenguaje natural (*"en la esquina"*, *"cerca del título"*). Requiere un motor heurístico de coordenadas relativas o anclaje semántico a cajas de texto existentes.
11. **Criterios de aceptación verificables:**
   - Ejecución correcta de al menos 10 tipos de anotaciones ordenadas por chat con coordenadas relativas calculadas automáticamente.
   - Posibilidad de abrir el PDF resultante en el Editor Visual con los elementos creados listos para seguir editándose interactivamente.
12. **Estrategia de pruebas:** Pruebas de integración simulando comandos del asistente y verificando el árbol de anotaciones en el PDF generado.
13. **Documentación que deberá actualizarse:** Manual del asistente y especificación de interoperabilidad interna.
14. **Decisiones relacionadas:** `DEC-007` (`ADR-014`), `DEC-010` (`ADR-017`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 8.
17. **Estado actual:** `Analizado`.

---

### F10: Operaciones Nativas del Asistente sobre Contenido Documental
1. **Identificador único:** `F10` (ISO-29148: `RF-119`).
2. **Nombre breve:** Eliminación, resaltado persistente y rediseño de contenido mediante NLU.
3. **Descripción completa:** Capacidades avanzadas para que el asistente pueda: (1) Eliminar palabras específicas o categorías gramaticales completas (ej. *"elimina todos los adverbios"*, *"borra los números de cuenta"*); (2) Resaltar palabras o expresiones con persistencia real al guardar y exportar; (3) Redistribuir texto en columnas; (4) Redimensionar elementos. Incluye análisis técnico riguroso de la diferencia entre **anotaciones de marcado (capa superior)**, **redacción/eliminación en content streams (sanitización destructiva)** y **reconstrucción de diseño (*reflow*)**.
4. **Problema que resuelve:** El PDF es un formato orientado a impresión de coordenadas fijas, no a flujo libre (*reflowable*). Modificar flujos de texto sin romper fuentes incrustadas o el layout general exige una arquitectura especializada.
5. **Resultado esperado para el usuario:** Respuestas seguras, con opciones transparentes entre *"Ocultar/Censurar mediante caja opaca"*, *"Eliminar del flujo interno (Redacción permanente)"* o *"Reconstruir página"*, advirtiendo al usuario del impacto estructural antes de ejecutar.
6. **Comportamiento actual comprobado:** [core/nlu_agent.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_agent.py#L280-L370) implementa `apply_nlu_annotations` que aplica anotaciones PyMuPDF estándar (`add_highlight_annot`, `add_redact_annot`), pero no modifica los *content streams* de bajo nivel ni ofrece redistribución de texto.
7. **Comportamiento futuro esperado:** Motor `DocumentContentService` con operaciones atómicas diferenciadas: capa de anotación vectorial vs saneamiento de flujos XObject/Text con PyMuPDF y Pikepdf.
8. **Módulos probablemente afectados:**
   - `core/content_manipulator.py` (Nuevo — *Confirmado*).
   - `core/nlu_agent.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `PyMuPDF`, `pikepdf`, `DEC-009` / `ADR-016`.
10. **Riesgos y limitaciones:** El *reflow* automático en PDFs sin estructura Tagged-PDF previa es matemáticamente indeterminado; debe gestionarse con advertencias claras de diseño para no engañar al usuario.
11. **Criterios de aceptación verificables:**
   - En eliminación destructiva (redacción), el texto eliminado no debe ser recuperable mediante extracción de texto ni búsqueda de bajo nivel.
   - En resaltado semántico, las anotaciones deben persistir y ser visibles en visores estándar externos (Adobe Acrobat, Edge, Chrome).
12. **Estrategia de pruebas:** Inspección binaria del PDF resultante verificando la eliminación de flujos de texto y presencia de anotaciones PDF estandarizadas (ISO 32000-1).
13. **Documentación que deberá actualizarse:** SRS de manipulación de contenido y advertencias técnicas de formato PDF.
14. **Decisiones relacionadas:** `DEC-009` (`ADR-016`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 6.
17. **Estado actual:** `Analizado`.

---

### F11: Historial de Conversaciones y Memoria Contextual por Chat
1. **Identificador único:** `F11` (ISO-29148: `RF-120`).
2. **Nombre breve:** Gestión y persistencia de múltiples hilos de conversación en el Asistente.
3. **Descripción completa:** Sistema estructurado de gestión de hilos de chat en el panel del asistente: barra lateral de conversaciones previas, creación de nuevos hilos, recuperación de historial, renombrado automático/manual, búsqueda de mensajes y eliminación definitiva. Persistencia transaccional local en base de datos SQLite dedicada, aislamiento estricto de memoria contextual entre conversaciones distintas para evitar contaminación o alucinaciones, y esquema formal de migración de versiones.
4. **Problema que resuelve:** En la v1.0.3, las conversaciones del chat residen exclusivamente en una variable volátil de RAM (`self.active_session_context`) que se destruye por completo al cerrar la ventana o iniciar una nueva sesión, sin posibilidad de retomar chats anteriores.
5. **Resultado esperado para el usuario:** El usuario puede tener varios proyectos o documentos en análisis y cambiar entre hilos de conversación guardados, revisando lo que conversó ayer sin perder el contexto de sus archivos adjuntos.
6. **Comportamiento actual comprobado:** [ui/panels/ai_chat_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/ai_chat_panel.py#L776-L785) solo almacena `self.active_session_context` en memoria RAM durante la ejecución activa.
7. **Comportamiento futuro esperado:** Repositorio persistente `ChatHistoryRepository` basado en SQLite (`chat_history.db`), con paneles en la UI para listar sesiones y recuperar mensajes serializados en JSON/campos relacionales.
8. **Módulos probablemente afectados:**
   - `core/chat_repository.py` (Nuevo — *Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
   - `ui/chat_threads_widget.py` (Nuevo — *Confirmado*).
9. **Dependencias técnicas y funcionales:** `sqlite3` nativo de Python, `DEC-008` / `ADR-015`.
10. **Riesgos y limitaciones:** Bloqueos de base de datos en hilos secundarios si no se configura modo WAL (*Write-Ahead Logging*) y timeout de conexión adecuado.
11. **Criterios de aceptación verificables:**
   - Persistencia íntegra de 100+ mensajes y restauración fiel de la vista en < 150 ms al reiniciar la app.
   - Aislamiento estricto: las variables de contexto del Chat A jamás deben responder en el Chat B.
12. **Estrategia de pruebas:** Pruebas unitarias de concurrencia y validación de borrado en cascada de mensajes adjuntos.
13. **Documentación que deberá actualizarse:** SRS de persistencia de chat y modelo de datos relacional.
14. **Decisiones relacionadas:** `DEC-008` (`ADR-015`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 7.
17. **Estado actual:** `Analizado`.

---

### F12: Desambiguación, Comprensión Robusta y Tolerancia a Errores
1. **Identificador único:** `F12` (ISO-29148: `RF-121`).
2. **Nombre breve:** NLU resiliente a erratas, sinónimos y desambiguación interactiva.
3. **Descripción completa:** Capacidad del Asistente IA para comprender instrucciones complejas frente a faltas ortográficas, erratas tipográficas (*typos*), variantes coloquiales y sinónimos en los 6 idiomas mediante algoritmos locales de distancia de tokens (*fuzzy matching* / SymSpell / Levenshtein). Detección automática de parámetros faltantes o interpretaciones múltiples, formulación de preguntas aclaratorias concisas y solicitud obligatoria de confirmación en diálogos destructivos (como sobrescribir o eliminar páginas).
4. **Problema que resuelve:** Las expresiones regulares rígidas fallan si el usuario escribe *"rotar 90 gados"* (con errata) o utiliza un sinónimo no previsto, respondiendo con un genérico `UNKNOWN` y frustrando al usuario.
5. **Resultado esperado para el usuario:** El asistente comprende lo que el usuario quiso decir aunque haya un error de tipeo, y si la orden es ambigua (ej. *"divídelo"* sin decir cómo), le muestra botones rápidos con opciones claras para continuar.
6. **Comportamiento actual comprobado:** `ui/panels/ai_chat_panel.py` cuenta con un soporte elemental de clarificación unidimensional (`self._pending_clarification`), pero carece de un motor de normalización fonética/ortográfica o menús de desambiguación múltiple.
7. **Comportamiento futuro esperado:** Servicio `FuzzyIntentMatcher` y diálogos interactivos enriquecidos con botones de selección de intención en la burbuja de chat.
8. **Módulos probablemente afectados:**
   - `core/nlu_fuzzy.py` (Nuevo — *Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Biblioteca local ligera de fuzzy matching (evaluada en arquitectura).
10. **Riesgos y limitaciones:** Falsos positivos por normalizaciones agresivas que confundan órdenes completamente distintas.
11. **Criterios de aceptación verificables:**
   - Tolerancia demostrada a distancias Levenshtein de hasta 2 caracteres en palabras clave de herramientas.
   - Petición obligatoria de confirmación antes de eliminar páginas o sobrescribir archivos.
12. **Estrategia de pruebas:** Corpus de 100 oraciones con erratas ortográficas comunes en los 6 idiomas.
13. **Documentación que deberá actualizarse:** `docs/requirements/functional/RF-091-interactive-clarification-dialogs.md`.
14. **Decisiones relacionadas:** `DEC-007` (`ADR-014`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 6.
17. **Estado actual:** `Analizado`.

---

### F13: Catálogo Unificado de Herramientas del Asistente (`ToolRegistry`)
1. **Identificador único:** `F13` (ISO-29148: `RF-122`).
2. **Nombre breve:** Arquitectura de registro y contrato formal de herramientas.
3. **Descripción completa:** Creación de un subsistema unificado de registro (`ToolRegistry`) para TODAS las herramientas del ecosistema SupraPDF Studio. Cada herramienta se define mediante un contrato estricto: ID canónico, nombre, descripción, esquema de parámetros validados, tipos de archivos admitidos, resultado estructurado (`ToolExecutionResult`), soporte de procesamiento por lotes (*batch*), reversibilidad (*undo*), requerimiento de confirmación y permisos. Queda estrictamente prohibida cualquier respuesta simulada de herramientas inexistentes.
4. **Problema que resuelve:** En v1.0.3, las operaciones del asistente se encuentran codificadas en una serie monolítica de bloques `if/elif` en `core/nlu_engine.py` de más de 450 líneas, dificultando la extensibilidad, el testing unitario y la validación de parámetros.
5. **Resultado esperado para el usuario:** Ejecución consistente, transparente y confiable de cualquier operación de la suite con reporte detallado de estado y cero fallos por herramientas desconectadas.
6. **Comportamiento actual comprobado:** [core/nlu_engine.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_engine.py#L1713-L2137) gestiona las herramientas mediante una función procedural `execute_nlu_action` sin abstracción de contratos.
7. **Comportamiento futuro esperado:** Clase singleton `ToolRegistry` en `core/tool_registry.py` con decorador `@register_tool` e introspección de esquemas tipados.
8. **Módulos probablemente afectados:**
   - `core/tool_registry.py` (Nuevo — *Confirmado*).
   - `core/tools/*.py` (Desacople modular — *Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `DEC-007` (`ADR-014`).
10. **Riesgos y limitaciones:** Refactorizar la ejecución sin romper la compatibilidad con el pipeline continuo existente (`PipelineManager`).
11. **Criterios de aceptación verificables:**
   - 100% de las herramientas de la v1.0.3 y las nuevas de la v1.1.0 registradas bajo el contrato único.
   - Validación automática de parámetros antes de invocar la ejecución de negocio.
12. **Estrategia de pruebas:** Pruebas unitarias de registro, validación de parámetros erróneos y contratos de retorno.
13. **Documentación que deberá actualizarse:** Especificación de arquitectura C4, catálogo formal de herramientas en `docs/`.
14. **Decisiones relacionadas:** `DEC-007` (`ADR-014`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 3.
17. **Estado actual:** `Analizado`.

---

### F14: Optimización de Rendimiento y Tiempo de Arranque
1. **Identificador único:** `F14` (ISO-29148: `RNF-101`).
2. **Nombre breve:** Arranque ultra-rápido y carga perezosa (*Lazy Loading*) de paneles.
3. **Descripción completa:** Optimización del ciclo de vida de arranque de SupraPDF Studio mediante: (1) Carga perezosa (*lazy instantiation*) de los paneles en `QStackedWidget`, instanciando únicamente `HomePanel` al iniciar y demorando los otros 10+ paneles hasta su primera navegación; (2) Importaciones dinámicas/diferidas de dependencias pesadas (`pdf2docx`, `openpyxl`, `python-pptx`, modelos NLP); (3) Medición y telemetría de rendimiento reproducible (línea base fría y caliente); (4) Inicialización en segundo plano mediante `QThreadPool` sin bloquear el hilo de la GUI.
4. **Problema que resuelve:** En la v1.0.3, la ventana principal tarda varios segundos en aparecer debido a la creación sincrónica de los 11 paneles y la carga de todas las librerías en el hilo principal de Qt.
5. **Resultado esperado para el usuario:** La aplicación aparece instantáneamente en pantalla (< 1.5 segundos en frío, < 0.5 segundos en caliente) y se siente ligera y fluida desde el primer clic.
6. **Comportamiento actual comprobado:** [ui/main_window.py](file:///c:/Projects/SupraPDF_Studio/ui/main_window.py#L1319-L1331) crea todos los paneles en `__init__`.
7. **Comportamiento futuro esperado:** Mecanismo de proxys o factorías diferidas en `MainWindow`: `get_or_create_panel(index)` instanciado a demanda.
8. **Módulos probablemente afectados:**
   - `ui/main_window.py` (*Confirmado*).
   - `main.py` (*Confirmado*).
   - `core/worker.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `DEC-013` (`ADR-020`).
10. **Riesgos y limitaciones:** Posible micro-latencia (de 50 a 100 ms) la primera vez que el usuario hace clic en una pestaña no cargada previamente; debe mitigarse con un spinner o carga asíncrona preventiva.
11. **Criterios de aceptación verificables:**
   - Reducción del tiempo de arranque en frío en al menos un 50% frente a la v1.0.3 en el mismo equipo.
   - Consumo de memoria RAM inicial en reposo reducido en al menos un 35%.
12. **Estrategia de pruebas:** Protocolo automatizado con `time.perf_counter()` midiendo tiempo hasta el primer evento `showEvent` de `MainWindow`.
13. **Documentación que deberá actualizarse:** Protocolo de benchmark en `docs/planning_v1.1.0/07_PLAN_CALIDAD_PRUEBAS_Y_METRICAS.md`.
14. **Decisiones relacionadas:** `DEC-013` (`ADR-020`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 12.
17. **Estado actual:** `Analizado`.

---

### F15: Selección de Tema Claro/Oscuro desde el Instalador y Primer Inicio
1. **Identificador único:** `F15` (ISO-29148: `RF-123`).
2. **Nombre breve:** Elección de tema visual en el asistente de instalación y primer inicio.
3. **Descripción completa:** Integración de la selección del tema visual (Oscuro / Claro / Sistema) directamente durante el proceso de instalación en Inno Setup (escribiendo en registro de Windows `HKCU\Software\SupraPDF Studio` o inicializando el archivo de configuración), así como soporte para detección y confirmación en el primer arranque de la suite, sincronizado de inmediato con `SettingsManager` y las hojas de estilo QSS.
4. **Problema que resuelve:** En la v1.0.3, el instalador viene configurado con `WizardStyle=modern dark` y no consulta al usuario sus preferencias de tema; los usuarios que prefieren interfaces claras deben abrir la app a oscuras y buscar manualmente la configuración.
5. **Resultado esperado para el usuario:** El instalador pregunta con claridad: *"¿Qué tema visual prefieres para SupraPDF Studio? [ ] Modo Oscuro [ ] Modo Claro"*, y la aplicación arranca desde el primer segundo con el tema seleccionado.
6. **Comportamiento actual comprobado:** [installer/setup.iss](file:///c:/Projects/SupraPDF_Studio/installer/setup.iss#L44-L57) solo tiene la opción de crear icono en el escritorio (`desktopicon`) y no incluye tareas de selección de tema ni entradas de registro asociadas.
7. **Comportamiento futuro esperado:** Tareas personalizadas en `[Tasks]` de Inno Setup y lectura nativa en `core/settings_manager.py` con sincronización inmediata.
8. **Módulos probablemente afectados:**
   - `installer/setup.iss` (*Confirmado*).
   - `core/settings_manager.py` (*Confirmado*).
   - `utils/theme.py` (*Confirmado*).
   - `main.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Inno Setup Compiler 6+, `DEC-014` (`ADR-021`).
10. **Riesgos y limitaciones:** Asegurar que si el instalador se ejecuta en modo silencioso (`/SILENT`), asigne el valor por defecto de forma segura.
11. **Criterios de aceptación verificables:**
   - Selección de "Tema Claro" en Inno Setup genera la clave o configuración correspondiente e inicia la app en tema Claro de forma determinista.
12. **Estrategia de pruebas:** Pruebas de instalación completa en máquina virtual limpia verificando ambos temas.
13. **Documentación que deberá actualizarse:** Manual de instalación y especificación de Inno Setup.
14. **Decisiones relacionadas:** `DEC-014` (`ADR-021`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 11.
17. **Estado actual:** `[COMPLETADO]` (Implementado FirstRunDialog en ui/dialogs/first_run_dialog.py conforme a DEC-014: Alternativa B, integrado en MainWindow.showEvent y configurado instalador Inno Setup con metadatos v1.1.0 Onyx y telemetría de instalación anónima GA4).

---

### F16: Saneamiento Visual del Cuadro de Diálogo «Acerca de»
1. **Identificador único:** `F16` (ISO-29148: `UX-101`).
2. **Nombre breve:** Eliminación de artefactos de fondo en el diálogo Acerca de.
3. **Descripción completa:** Corrección estética y técnica en `ui/about_dialog.py` para erradicar fondos sombreados, cajas grises o rectángulos opacos indeseados detrás de los textos del nombre de la aplicación, número de versión y autor, logrando una renderización 100% limpia, transparente y consistente tanto en Modo Oscuro como en Modo Claro.
4. **Problema que resuelve:** Defecto visual evidente en la v1.0.3 donde los textos principales de cabecera en el diálogo aparecen con contenedores rectangulares con sombras o fondos discordantes con el diseño Fluent.
5. **Resultado esperado para el usuario:** Tipografía nítida que descansa directamente sobre el fondo limpio del diálogo, con acentos verdes corporativos bien definidos y legibilidad impecable.
6. **Comportamiento actual comprobado:** [ui/about_dialog.py](file:///c:/Projects/SupraPDF_Studio/ui/about_dialog.py#L79-L90) omite la propiedad CSS `background: transparent; border: none;` en `title_lbl`, `ver_lbl` y `author_lbl`.
7. **Comportamiento futuro esperado:** Hoja de estilo saneada con propiedades explícitas de transparencia y actualización reactiva al cambiar de tema.
8. **Módulos probablemente afectados:**
   - `ui/about_dialog.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `utils/theme.py`.
10. **Riesgos y limitaciones:** Ninguno (cambio puramente visual y de estilización QSS).
11. **Criterios de aceptación verificables:**
   - Cero artefactos de fondo o marcos en las etiquetas de texto en capturas de pantalla de prueba a 100%, 125%, 150% y 200% de DPI.
12. **Estrategia de pruebas:** Inspección visual pixel-perfect en tema oscuro y claro.
13. **Documentación que deberá actualizarse:** Registro de correcciones cosméticas en notas de release v1.1.0.
14. **Decisiones relacionadas:** Ninguna decisión arquitectónica mayor requerida (tarea atómica directa).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 11.
17. **Estado actual:** `Analizado`.

---

### F17: Herramienta de Comparación de Documentos PDF
1. **Identificador único:** `F17` (ISO-29148: `RF-124`).
2. **Nombre breve:** Comparador visual, textual y estructural de PDFs con reporte.
3. **Descripción completa:** Herramienta integral para comparar dos o más documentos PDF generando un informe analítico estructurado. Distinción explícita de tres capas de análisis: (1) **Diferencia textual (diff)**: adición, eliminación y modificación de palabras/caracteres; (2) **Diferencia visual (pixel/layout)**: detección de modificaciones gráficas, firmas o cambios de posición mediante resaltado con máscara de color (rojo/verde); (3) **Diferencia estructural**: metadatos, fuentes, número de páginas, tablas e imágenes. Capacidad de exportar el informe comparativo en PDF interactivo con marcas visuales.
4. **Problema que resuelve:** Los usuarios de despachos jurídicos y auditorías necesitan verificar con total certeza qué cláusulas o números cambiaron entre dos versiones de un contrato sin tener que leer manualmente cada página.
5. **Resultado esperado para el usuario:** El usuario selecciona "Documento Original" y "Documento Modificado", pulsa "Comparar" y ve una pantalla dividida con los cambios resaltados en colores y un resumen ejecutivo con la lista exacta de modificaciones.
6. **Comportamiento actual comprobado:** Inexistente en la v1.0.3.
7. **Comportamiento futuro esperado:** Módulo `PDFComparatorService` en `core/comparator.py` con interfaz gráfica dedicada e integración con el Asistente IA (*"compara estos dos PDFs e infórmame qué cambió"*).
8. **Módulos probablemente afectados:**
   - `core/comparator.py` (Nuevo — *Confirmado*).
   - `ui/panels/compare_panel.py` (Nuevo panel — *Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `ui/sidebar.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `PyMuPDF`, `Pillow`, `DEC-005` / `ADR-012`.
10. **Riesgos y limitaciones:** PDFs escaneados sin capa de texto requieren ejecución previa obligatoria de OCR para permitir la comparación textual; si no hay texto, solo opera la comparación visual de mapa de bits.
11. **Criterios de aceptación verificables:**
   - Detección precisa de diferencias tipográficas y de diseño en documentos de 50 páginas en < 3 segundos.
   - Generación de informe PDF exportable con estadísticas de coincidencia porcentual.
12. **Estrategia de pruebas:** Banco de pruebas con pares de documentos idénticos, con cambios leves de texto y con inserción de imágenes o páginas nuevas.
13. **Documentación que deberá actualizarse:** Nueva especificación formal de comparación y guía de usuario.
14. **Decisiones relacionadas:** `DEC-005` (`ADR-012`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 10.
17. **Estado actual:** `Analizado`.

---

### F18: Pestaña Dedicada de Inspección y Edición de Metadatos PDF
1. **Identificador único:** `F18` (ISO-29148: `RF-125`).
2. **Nombre breve:** Panel de diagnóstico forense, edición y sanitización de metadatos.
3. **Descripción completa:** Nueva pestaña dedicada en la barra lateral e interfaz para inspeccionar a fondo, editar, limpiar/sanitizar y exportar metadatos estándar y avanzados: Título, Autor, Asunto, Palabras clave, Fechas de creación y modificación, Software creador, Productor PDF, Versión de especificación PDF (1.4 a 2.0), dimensiones exactas de página (MediaBox, CropBox), orientación, listado exhaustivo de fuentes incrustadas/referenciadas, estado de cifrado/permisos y flujos XMP completos. Distinción explícita entre metadatos presentes, ausentes y calculados/inferidos.
4. **Problema que resuelve:** En la v1.0.3, la inspección de metadatos solo está disponible de forma oculta a través de una orden de texto en el asistente (`COPYPASTE_INSPECTOR`), sin una pantalla dedicada con campos editables ni visor de flujos XMP.
5. **Resultado esperado para el usuario:** Un centro de control donde los usuarios puedan revisar la autoría de un documento, sanitizar metadatos antes de enviarlo a clientes para evitar fugas de privacidad, o cambiar el título oficial del archivo.
6. **Comportamiento actual comprobado:** [core/nlu_engine.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_engine.py#L300-L400) contiene `inspect_pdf_sources` pero no existe ningún panel gráfico en `ui/panels/` dedicado a metadatos.
7. **Comportamiento futuro esperado:** `MetadataPanel` en `ui/panels/metadata_panel.py` con vista tabular, editor de campos, visor XMP en árbol y botón de "Sanitización Rápida en 1 Clic".
8. **Módulos probablemente afectados:**
   - `core/metadata_service.py` (Nuevo — *Confirmado*).
   - `ui/panels/metadata_panel.py` (Nuevo panel — *Confirmado*).
   - `ui/sidebar.py` (*Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `pikepdf` (QPDF nativo), `PyMuPDF`, `DEC-011` / `ADR-018`.
10. **Riesgos y limitaciones:** Modificar metadatos en documentos firmados digitalmente (PAdES) invalida la firma criptográfica existente; el sistema debe advertir al usuario antes de proceder.
11. **Criterios de aceptación verificables:**
   - Lectura y edición exitosa de metadatos Info y flujos XMP sincronizados.
   - La sanitización debe remover 100% de nombres de autor, creador y fechas previas comprobado mediante volcado binario.
12. **Estrategia de pruebas:** Pruebas automatizadas de lectura, edición y sanitización forense con `pikepdf`.
13. **Documentación que deberá actualizarse:** Especificación de metadatos y seguridad documental.
14. **Decisiones relacionadas:** `DEC-011` (`ADR-018`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 9.
17. **Estado actual:** `Analizado`.

---

### F19: Orquestación Multitarea de Pipelines en una Sola Instrucción
1. **Identificador único:** `F19` (ISO-29148: `RF-126`).
2. **Nombre breve:** Descomposición y ejecución encadenada de pipelines compuestos (`ExecutionPlan`).
3. **Descripción completa:** Motor de orquestación en el Asistente IA capaz de interpretar instrucciones complejas multietapa (ej. *"convierte estas imágenes a PDF, únelo con el archivo contrato.pdf, comprímelo al máximo y dame el informe de metadatos"*). Genera un grafo de ejecución acíclico (`ExecutionPlan`), muestra al usuario la secuencia paso a paso antes de iniciar, administra archivos temporales intermedios garantizando su borrado seguro, previene sobrescrituras accidentales, permite cancelación en cualquier etapa y maneja fallos parciales con reversión (*rollback*) o reporte claro del punto exacto de interrupción.
4. **Problema que resuelve:** En la v1.0.3, el soporte para instrucciones complejas es rudimentario y rígido (solo maneja un caso cableado `MULTITASK_PIPELINE` para traducir y montar en hoja carta), sin un motor genérico capaz de encadenar cualquier herramienta de la suite.
5. **Resultado esperado para el usuario:** El usuario puede expresar flujos de trabajo completos en una sola frase y ver cómo el asistente ejecuta cada paso mostrando el progreso sin perderse ni requerir intervenciones intermedias.
6. **Comportamiento actual comprobado:** [core/nlu_engine.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_engine.py#L1215-L1233) contiene lógica fija para un solo tipo de composición.
7. **Comportamiento futuro esperado:** Planificador `PipelineOrchestrator` basado en DAG de tareas atómicas registradas en `ToolRegistry`.
8. **Módulos probablemente afectados:**
   - `core/orchestrator.py` (Nuevo — *Confirmado*).
   - `core/nlu_engine.py` (*Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
   - `core/pipeline_manager.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** `DEC-007` (`ADR-014`).
10. **Riesgos y limitaciones:** Bucles infinitos o condiciones de carrera si las dependencias entre etapas no se validan antes de iniciar la ejecución.
11. **Criterios de aceptación verificables:**
   - Descomposición y ejecución exitosa de un pipeline de 4 etapas consecutivas en una sola instrucción.
   - Limpieza garantizada del 100% de los archivos temporales intermedios tras la finalización o cancelación.
12. **Estrategia de pruebas:** Pruebas automatizadas de orquestación con cancelación forzada y comprobación de rollback y limpieza de disco.
13. **Documentación que deberá actualizarse:** `docs/architecture/data_flow.md` y guía de comandos avanzados del asistente.
14. **Decisiones relacionadas:** `DEC-007` (`ADR-014`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 6.
17. **Estado actual:** `Analizado`.

---

### F20: Asistente Inteligente para Análisis Documental (RAG / QA Local con Citas)
1. **Identificador único:** `F20` (ISO-29148: `RF-127`).
2. **Nombre breve:** RAG offline, preguntas y respuestas sobre documentos con cita de página y resumen.
3. **Descripción completa:** Asistente documental interactivo 100% offline capaz de responder preguntas sobre el contenido de uno o múltiples PDFs adjuntos, indicando de forma explícita el número exacto de página de donde se extrajo la respuesta (e informando con transparencia si un dato no aparece en el texto para prevenir alucinaciones). Generación de resúmenes ejecutivos estructurados (por capítulos, puntos clave o tablas comparativas), extracción de entidades (fechas clave, nombres, montos, compromisos) y exportación del informe a PDF.
4. **Problema que resuelve:** SupraPDF Studio v1.0.3 no puede responder preguntas sobre el contenido semántico de un PDF ni generar resúmenes automáticos.
5. **Resultado esperado para el usuario:** Un estudiante o profesional puede adjuntar un reporte de 200 páginas y preguntar: *"¿Cuál fue el beneficio neto en 2025 y qué riesgos legales se mencionan?"*, recibiendo la respuesta con enlaces clicables a las páginas 45 y 112 que abren el visor en dicho punto exacto.
6. **Comportamiento actual comprobado:** Inexistente en la v1.0.3.
7. **Comportamiento futuro esperado:** Motor local `DocumentQAService` que indexa fragmentos de texto con vectorización o ranking BM25/TF-IDF y genera respuestas fundamentadas con citas verificables.
8. **Módulos probablemente afectados:**
   - `core/rag_engine.py` (Nuevo — *Confirmado*).
   - `core/summarizer.py` (Nuevo — *Confirmado*).
   - `ui/panels/ai_chat_panel.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Evaluado en `DEC-006` / `ADR-013`.
10. **Riesgos y limitaciones:** Balance entre peso del modelo local de lenguaje/embeddings y velocidad de respuesta en CPUs estándar de portátiles sin GPU dedicada.
11. **Criterios de aceptación verificables:**
   - 100% de las respuestas generadas deben incluir la cita de página respaldada por texto real del documento.
   - Declaración explícita de *"Información no encontrada en el documento"* cuando la pregunta no tenga fundamento en el texto analizado.
12. **Estrategia de pruebas:** Batería de 50 preguntas de prueba sobre informes reales de auditoría verificando precisión de citas y ausencia de respuestas inventadas.
13. **Documentación que deberá actualizarse:** Especificación de QA local, manual de usuario y advertencias de soberanía de datos.
14. **Decisiones relacionadas:** `DEC-006` (`ADR-013`).
15. **Prioridad propuesta:** Should.
16. **Fase sugerida del roadmap:** Fase 10.
17. **Estado actual:** `Analizado`.

---

### F21: Visor PDF Nativo Integrado (Pestaña Dedicada)
1. **Identificador único:** `F21` (ISO-29148: `RF-128`).
2. **Nombre breve:** Panel de visor PDF fluido con navegación, miniaturas y búsqueda.
3. **Descripción completa:** Nueva pestaña principal en la barra lateral con un visor de documentos PDF de nivel profesional y alto rendimiento: renderizado fluido por páginas, navegación por teclado y ratón, controles continuos de zoom (ajuste al ancho, ajuste a la página, escala manual del 25% al 500%), rotación interactiva de vista (sin modificar el archivo en disco), búsqueda de texto con resaltado de coincidencias y navegación anterior/siguiente, selección y copia de texto al portapapeles, panel lateral colapsable de miniaturas asíncronas, navegación jerárquica por marcadores/índice (*outline/bookmarks*), y botón de puente rápido para abrir el documento directamente en el Editor Visual o enviarlo a cualquier otra herramienta de la suite.
4. **Problema que resuelve:** En la v1.0.3, para ver un PDF el usuario se ve forzado a entrar al Editor Visual (`EditorPanel`), que está concebido para alterar el documento y resulta pesado para una lectura fluida, careciendo de panel de marcadores e índice estructurado.
5. **Resultado esperado para el usuario:** Un visor rápido, ligero y elegante para leer, buscar y consultar documentos cotidianos sin abrir programas externos como Adobe Reader o el navegador web.
6. **Comportamiento actual comprobado:** [ui/panels/editor_panel.py](file:///c:/Projects/SupraPDF_Studio/ui/panels/editor_panel.py) combina visor y lienzo gráfico en un solo widget pesado sin vista nativa de marcadores jerárquicos.
7. **Comportamiento futuro esperado:** `ViewerPanel` en `ui/panels/viewer_panel.py` optimizado para visualización pura, con subhilos de renderizado y puente con el Editor Visual.
8. **Módulos probablemente afectados:**
   - `ui/panels/viewer_panel.py` (Nuevo panel — *Confirmado*).
   - `ui/sidebar.py` (*Confirmado*).
   - `ui/main_window.py` (*Confirmado*).
   - `core/pipeline_manager.py` (*Confirmado*).
9. **Dependencias técnicas y funcionales:** Evaluado en `DEC-004` / `ADR-011` (PySide6.QtPdf vs PyMuPDF viewport).
10. **Riesgos y limitaciones:** Rendimiento en documentos masivos (1000+ páginas); debe utilizar virtualización de páginas en memoria (*page viewport virtualization*) para cargar únicamente las páginas visibles en el viewport.
11. **Criterios de aceptación verificables:**
   - Apertura de un PDF de 500 páginas en < 500 ms con desplazamiento a 60 FPS.
   - Búsqueda de texto instantánea con resaltado visual en todas las coincidencias encontradas.
12. **Estrategia de pruebas:** Pruebas de estrés con PDFs pesados (revistas con gráficos de alta resolución y libros de 1000 páginas).
13. **Documentación que deberá actualizarse:** Especificación del Visor PDF y guía de usuario.
14. **Decisiones relacionadas:** `DEC-004` (`ADR-011`).
15. **Prioridad propuesta:** Must.
16. **Fase sugerida del roadmap:** Fase 9.
17. **Estado actual:** `Analizado`.

---

## 3. Catálogo de Requisitos Transversales de Ingeniería (Sección 5)

### UX y Accesibilidad (UX01 a UX06)
- **UX01 (Responsividad en 720p/768p y High-DPI):** Garantizar que todas las interfaces, barras de herramientas y diálogos se adapten sin cortes ni desbordamientos en pantallas compactas (resoluciones desde 1024x600 y 1366x768 hasta 4K) y escalas High-DPI del 100%, 125%, 150%, 175% y 200%.
- **UX02 (Navegación Completa por Teclado):** Accesibilidad universal mediante teclado: atajos estándar (Ctrl+O, Ctrl+S, Ctrl+P, Ctrl+F, Ctrl+K, Ctrl+B, F11, Escape), orden de tabulación (*tab order*) coherente y foco visual perceptible en todos los controles interactivos.
- **UX03 (Contraste Visual y Cumplimiento WCAG 2.1 AA):** Ratio de contraste mínimo de 4.5:1 para texto normal y 3:1 para texto grande y elementos de interfaz tanto en Modo Claro como en Modo Oscuro.
- **UX04 (Localización Completa en 6 Idiomas):** Cobertura del 100% de cadenas de texto en los diccionarios `locales/*.json` para español, inglés, francés, portugués, chino simplificado y ruso, sin cadenas huérfanas en código fuente.
- **UX05 (Canales de Feedback Externos y Pestañas Base sin Borde Inferior):** Rediseño ergonómico de las pestañas inferiores del shell exterior a 5 botones compactos de solo icono con eliminación de borde inferior (`border-bottom: none;`) para fundirse limpiamente con la base de la ventana, y redirección directa de feedback al canal web oficial (https://suprapdf.studio/feedback), purgando persistencia local residual.
- **UX06 (Brand Footer en Sidebar y Configuración a Engranaje Inferior):** Migración del acceso a Configuración desde la barra lateral hacia el engranaje clásico (`fa5s.cog`) en la barra inferior, e incorporación en la base del sidebar de una tarjeta distintiva de versión Onyx (`SupraPDF Onyx v1.1.0 ● 100% Offline`) con apertura modal del diálogo Acerca de.

### Ergonomía del Asistente IA (AI01 a AI04)
- **AI01 (Desambiguación Interactiva y Diálogos de Clarificación):** [COMPLETADO] Formulación de preguntas aclaratorias concisas con botones rápidos de opciones cuando una orden es ambigua o imprecisa.
- **AI02 (Historial de Hilos Transaccional Multisesión):** [COMPLETADO] Panel lateral de gestión de hilos de conversación independientes con persistencia en SQLite local (WAL mode).
- **AI03 (Dock de Adjuntos Inferior en Asistente):** [COMPLETADO] Disposición ergonómica del dock de carga de archivos adjuntos en el área inferior del panel de chat, contiguo al campo de entrada de texto, facilitando el arrastrar y soltar contextual sin desviar la vista del flujo conversacional.
- **AI04 (Onboarding Amigable sin Muro de Texto):** [COMPLETADO] Bienvenida inicial al asistente conversacional concisa, visual y moderna con tarjetas de sugerencias rápidas de 1 clic, evitando párrafos densos o muros de texto intimidantes para el usuario.

### Técnicos y Arquitectura (TEC01 a TEC07)
- **TEC01 (Separación Arquitectónica Estricta):** Desacoplamiento limpio en 3 capas: Presentación (`ui/`), Dominio de Negocio (`core/`) e Infraestructura/Utilidades (`utils/`). Prohibición de importar widgets Qt en módulos de lógica de `core/`.
- **TEC02 (Aislamiento Total 100% Offline / Air-Gapped):** Cero llamadas a la red, cero peticiones HTTP/HTTPS, cero telemetría y cero descargas en tiempo de ejecución. Cualquier dependencia o peso de modelo debe residir localmente en la distribución empaquetada.
- **TEC03 (Gestión de Memoria Volátil Segura):** Liberación inmediata de descriptores de archivos, documentos PDF y pixmaps mediante cláusulas contextuales `with` y recolección explícita de basura para prevenir fugas de RAM.
- **TEC04 (Concurrencia y No Bloqueo de la GUI):** Ejecución de todas las tareas pesadas (conversión, OCR, compresión, traducción, RAG) en hilos secundarios mediante `QThread` / `QThreadPool`, garantizando una interfaz siempre reactiva a 60 FPS.
- **TEC05 (Compatibilidad Nativa Windows x64):** Soporte garantizado para Windows 10 (versión 1903+) y Windows 11 sobre arquitectura de 64 bits (x86_64).
- **TEC06 (Integración Windows Shell y Aero Snap):** Conservación de la barra de título dual frameless con soporte nativo de mensajes `WM_NCHITTEST`, Aero Snap magnético y tareas directas de JumpList COM.
- **TEC07 (Persistencia Transaccional ACID Local):** Almacenamiento seguro en SQLite (`history.db`, `chat_history.db`) con modo WAL, transacciones seguras y esquemas de migración ascendente.

### Calidad y Pruebas (CAL01 a CAL05)
- **CAL01 (Suite de Pruebas Automatizadas en `tests/`):** Estructura formal de pruebas con `pytest` que cubra pruebas unitarias, de integración, de regresión y de límites de memoria.
- **CAL02 (Corpus de Pruebas de Estrés Documental):** Banco de 100+ archivos PDF reales que incluya documentos con errores de sintaxis, protegidos, escaneados, de gran volumen (1000+ pág.) y con metadatos heterogéneos.
- **CAL03 (Métricas Verificables de Precisión):** Umbrales mínimos obligatorios: OCR (CER < 2%, WER < 6%), Análisis Lingüístico (F1-Score > 88%), Traducción (cobertura sintáctica > 95%).
- **CAL04 (Protocolo de Certificación de Tiempos de Arranque):** Medición automatizada de arranque en frío y caliente en hardware de referencia.
- **CAL05 (Pruebas de Fuga de Red y Privacidad):** Certificación mediante herramientas de inspección de red (Wireshark / Fiddler) comprobando cero paquetes salientes durante el ciclo de vida completo de la app.

### Documentación (DOC01 a DOC04)
- **DOC01 (Especificación SRS ISO/IEC/IEEE 29148 Completa):** Mantenimiento y actualización de matrices de requisitos con criterios de aceptación Given-When-Then.
- **DOC02 (Registro Exhaustivo de ADRs):** Documentación de todas las decisiones arquitectónicas significativas en estado `Propuesto` con alternativas A, B y C.
- **DOC03 (Manual de Usuario y Guía de NLU):** Actualización de la documentación de usuario final reflejando las nuevas pestañas y comandos del asistente.
- **DOC04 (Bitácora de Cambios y Notas de Versión v1.1.0):** `CHANGELOG.md` formal y `RELEASE_NOTES_v1.1.0.md` unificado.

### Lanzamiento, Empaquetado y Distribución (REL01 a REL04)
- **REL01 (Empaquetado Limpio con PyInstaller):** Archivo `.spec` robusto con dependencias explícitas y exclusión rigurosa de bibliotecas innecesarias para controlar el peso del binario.
- **REL02 (Instalador Profesional Inno Setup):** Generador de instalador con compresión LZMA2 ultra64, soporte para privilegios estándar de usuario (`lowest`), integración de selección de tema y accesos directos.
- **REL03 (Auditoría Legal y Matriz de Licencias):** Verificación estricta de compatibilidad de licencias (MIT, Apache 2.0, BSD, LGPLv3, AGPLv3) asegurando el cumplimiento legal del software empaquetado.
- **REL04 (Lanzamiento Integral Único v1.1.0):** Publicación consolidada que integra todas las capacidades de la suite en una sola entrega estable, sin versiones fragmentadas.

---

## 4. Catálogo Unificado de Herramientas del Asistente (Actuales y Futuras)

| ID de Herramienta | Nombre Operativo | Descripción Breve | Parámetros Requeridos / Opcionales | Archivos In / Out | Reafirmación / Confirmación | Disponible en UI Tradicional | Disponible en Asistente | Pruebas Requeridas |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **TOOL-01** | `merge_pdfs` | Fusión secuencial de múltiples documentos | Req: `files`; Opt: `target_name` | Múltiples PDF -> 1 PDF | No | Sí (Panel 1) | Sí | Integración |
| **TOOL-02** | `split_pages` | División por rangos o lotes fijos | Req: `file`, `ranges` o `batch_size` | 1 PDF -> N PDFs | No | Sí (Panel 2) | Sí | Límites de rango |
| **TOOL-03** | `compress_pdf` | Optimización de tamaño por presets | Req: `file`; Opt: `dpi`, `quality` | 1 PDF -> 1 PDF | No | Sí (Panel 3) | Sí | Calidad/Ahorro |
| **TOOL-04** | `encrypt_pdf` | Cifrado criptográfico AES-256 | Req: `file`, `password`; Opt: `perms` | 1 PDF -> 1 PDF | No | Sí (Panel 4) | Sí | Criptográfica |
| **TOOL-05** | `decrypt_pdf` | Desbloqueo y remoción de clave | Req: `file`, `password` | 1 PDF -> 1 PDF | No | Sí (Panel 4) | Sí | Desbloqueo |
| **TOOL-06** | `rotate_pages` | Rotación de páginas (90°, 180°, 270°) | Req: `file`, `angle`; Opt: `pages` | 1 PDF -> 1 PDF | No | Sí (Panel 5) | Sí | Geometría |
| **TOOL-07** | `delete_pages` | Eliminación permanente de páginas | Req: `file`, `pages` | 1 PDF -> 1 PDF | **Sí (Destructiva)** | Sí (Panel 5) | Sí | Integridad |
| **TOOL-08** | `apply_watermark` | Estampado de marca de agua de texto | Req: `file`, `text`; Opt: `angle`, `opacity` | 1 PDF -> 1 PDF | No | Sí (Panel 7) | Sí | Renderizado |
| **TOOL-09** | `number_pages` | Foliado y paginación paramétrica | Req: `file`, `format`; Opt: `pos`, `start` | 1 PDF -> 1 PDF | No | Sí (Panel 7) | Sí | Formato/Margen |
| **TOOL-10** | `repair_pdf` | Rescate estructural XREF dañado | Req: `file` | 1 PDF -> 1 PDF | No | Sí (Panel 4) | Sí | Rescate sintáctico |
| **TOOL-11** | `convert_office` | Conversión PDF a Word/Excel/PowerPoint | Req: `file`, `target_format` | 1 PDF -> 1 DOCX/XLSX/PPTX | No | Sí (Panel 6) | Sí | Fidelidad formato |
| **TOOL-12** | `convert_images` | Extracción de páginas PDF a imágenes | Req: `file`, `fmt` (png/jpg); Opt: `dpi` | 1 PDF -> N Imágenes | No | Sí (Panel 6) | Sí | Resolución |
| **TOOL-13** | `images_to_pdf` *(Nuevo)* | Creación de PDF desde imágenes | Req: `images`; Opt: `page_size`, `margin` | N Imágenes -> 1 PDF | No | Sí (Panel 6) | Sí | Canales alfa/DPI |
| **TOOL-14** | `apply_ocr` *(Nuevo)* | OCR y generación de PDF buscable | Req: `file`; Opt: `languages`, `deskew` | 1 PDF/Img -> 1 PDF buscable | No | Sí (Panel 6) | Sí | CER / WER |
| **TOOL-15** | `translate_document` *(Nuevo)* | Traducción integral de texto o PDF | Req: `file`, `target_lang`; Opt: `src_lang` | 1 PDF/TXT -> 1 PDF/TXT | No | Sí (Panel 6) | Sí | Cobertura léxica |
| **TOOL-16** | `compare_pdfs` *(Nuevo)* | Comparación diff visual/textual | Req: `file_a`, `file_b`; Opt: `report_type` | 2 PDFs -> 1 Informe PDF | No | Sí (Panel Comp) | Sí | Detección cambios |
| **TOOL-17** | `inspect_metadata` *(Nuevo)* | Diagnóstico y extracción de metadatos | Req: `file` | 1 PDF -> JSON/Dict | No | Sí (Panel Meta) | Sí | Integridad XMP |
| **TOOL-18** | `edit_metadata` *(Nuevo)* | Edición y sanitización de metadatos | Req: `file`, `metadata_dict` | 1 PDF -> 1 PDF sanitizado | **Sí (Sanitizar)** | Sí (Panel Meta) | Sí | Fuga datos |
| **TOOL-19** | `document_qa` *(Nuevo)* | QA sobre documentos con citas | Req: `file`, `question` | 1 PDF -> Respuesta + Págs | No | No (Exclusivo Asistente) | Sí | Precisión citas |
| **TOOL-20** | `summarize_pdf` *(Nuevo)* | Resumen estructurado del contenido | Req: `file`; Opt: `summary_type` | 1 PDF -> Resumen estructurado | No | No (Exclusivo Asistente) | Sí | Cobertura temas |
| **TOOL-21** | `linguistic_mark` *(Nuevo)* | Resaltado/tachado por categoría gramatical | Req: `file`, `pos_category`, `color` | 1 PDF -> 1 PDF anotado | No | Sí (Panel 7) | Sí | POS accuracy |
| **TOOL-22** | `execute_pipeline` *(Nuevo)* | Orquestación de instrucciones compuestas | Req: `execution_plan` (lista de pasos) | N Archivos -> Archivo final | **Sí (Si hay destructivas)** | No (Exclusivo Asistente) | Sí | Transaccional/DAG |

---
*Este inventario consolida todos los requisitos funcionales, transversales y el catálogo de herramientas sin omisiones para la versión 1.1.0.*
