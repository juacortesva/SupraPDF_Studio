# RF-063: Extracción Estructurada de PDF a Sintaxis Markdown

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-063-PDF-TO-MARKDOWN |
| **Módulo / Subsistema** | Panel 6 (Convert Panel) / Core Converter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/convert_panel.py`, `core/converter.py` |

## 1. Declaración del Requerimiento
El sistema DEBE extraer el flujo textual de un documento PDF de origen y convertirlo en un archivo de texto en formato Markdown (`.md`) limpio y estructurado, preservando la jerarquía de títulos (`#`, `##`), estilos de texto en negrita y cursiva, viñetas de listas y saltos de párrafo naturales utilizando las capacidades de análisis semántico de PyMuPDF (`page.get_text("markdown")` o parser estructurado por bloques).

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF que contenga capas de texto seleccionable (no puramente rasterizado).
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al archivo PDF.
  * `output_path: str`: Ruta del archivo `.md` de salida.
* **Procesamiento Paso a Paso:**
  1. `core.converter.pdf_to_md()` abre el documento con `fitz.open(input_path)`.
  2. Itera sobre cada página:
     - Evalúa si el método nativo `page.get_text("markdown")` está disponible en la versión de PyMuPDF.
     - Si está disponible, extrae directamente la representación Markdown.
     - En caso de requerir enriquecimiento estructural, analiza la jerarquía de bloques (`page.get_text("blocks")` y `flags=fitz.TEXT_DEHYPHENATE`):
       - Identifica títulos por tamaño de fuente relativo (font_size > 16pt -> `##`, font_size > 20pt -> `#`).
       - Formatea viñetas y elementos de lista numerada.
       - Reconstruye párrafos uniendo líneas separadas por guiones al final de línea (dehyphenation).
  3. Une el texto de todas las páginas intercalando separadores de sección o comentarios semánticos de página (`<!-- page N -->`).
  4. Escribe el resultado en disco con codificación UTF-8.
  5. Cierra el documento PDF.
* **Salidas y Postcondiciones:**
  * Archivo `.md` editable y compatible con cualquier visor o editor Markdown (Obsidian, VS Code, Typora).

## 3. Manejo de Excepciones y Casos Borde
* **PDF escaneado sin texto vectorial (imágenes puras):** El motor detecta que el texto extraído es inferior a 20 caracteres y advierte al usuario: *"El PDF parece ser un escaneo sin capa de texto vectorial reconocible."*.
* **Caracteres ligaduras (ej. fi, fl, ffi):** Se normalizan automáticamente a caracteres estándar mediante NFKD de unicodedata.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Extracción de artículo académico estructurado):**
  * **GIVEN:** Un PDF con título principal, subtítulos y párrafos justificados.
  * **WHEN:** Se selecciona la conversión "PDF a Markdown".
  * **THEN:** Se genera un archivo `.md` donde los títulos principales comienzan con `# ` y los párrafos están separados por doble salto de línea.
* **Escenario 2 (Preservación de listas y negritas):**
  * **GIVEN:** Un pliego con especificaciones en negrita y viñetas con guiones.
  * **WHEN:** Se extrae el contenido a Markdown.
  * **THEN:** Las frases en negrita quedan delimitadas con `**texto**` y las viñetas se representan con `- elemento`.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.converter.pdf_to_md()`
* Archivos UI / Widgets: `ui.panels.convert_panel.ConvertPanel.btn_pdf_to_md`
