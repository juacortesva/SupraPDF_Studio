# RF-062: Conversión Vectorial de Markdown (.md) a PDF Estilizado con Paleta Verdant

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-062-MARKDOWN-TO-PDF |
| **Módulo / Subsistema** | Panel 6 (Convert Panel) / Core Converter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/convert_panel.py`, `core/converter.py` |

## 1. Declaración del Requerimiento
El sistema DEBE convertir archivos de texto estructurado en sintaxis Markdown (`.md`) a documentos PDF vectoriales profesionales de alta calidad tipográfica mediante el motor de maquetación `fitz.Story` de PyMuPDF, incorporando estilos CSS corporativos con acentos en la paleta Verdant (`#22C55E`), formateo de bloques de código monoespaciados, tablas estilizadas, listas y márgenes de 36 pt.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Archivo `.md` codificado en UTF-8 válido.
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al archivo Markdown.
  * `output_path: str`: Ruta del PDF resultante.
* **Procesamiento Paso a Paso:**
  1. Lee el contenido del archivo `.md` con manejo de codificación UTF-8.
  2. Transforma el texto Markdown a HTML estructurado utilizando la librería `markdown` con extensiones de tablas (`tables`), bloques de código cercados (`fenced_code`) y listas limpias (`sane_lists`).
  3. Prepara una hoja de estilo CSS interna optimizada para documentos impresos:
     - Tipografía moderna `Segoe UI`, `Inter`, `Helvetica`.
     - Encabezados `h1`, `h2` con acento en color verde Verdant (`#22C55E`) y líneas separadoras inferiores sutiles.
     - Bloques `<pre><code>` con fondo oscuro suave (`#18181B`), borde redondeado y tipografía `Consolas`/`Courier New`.
     - Tablas con bordes colapsados, cabecera resaltada y filas alternadas.
  4. En `core.converter.md_to_pdf()`:
     - Utiliza `fitz.Story(html=html_content, user_css=verdant_css)`.
     - Define la geometría de página Carta: `rect = fitz.Rect(0, 0, 612, 792)`.
     - Establece el área de texto útil con márgenes de 36 pt: `where = rect + (36, 36, -36, -36)`.
     - Ejecuta la maquetación paginada iterativa:
       ```python
       doc = fitz.open()
       while True:
           device = doc.new_page(width=rect.width, height=rect.height)
           more = story.place(where)
           story.draw(device)
           if not more:
               break
       ```
     - Guarda el documento con compactación y cierra handles.
* **Salidas y Postcondiciones:**
  * Archivo PDF vectorial con paginación fluida, listo para lectura o impresión.

## 3. Manejo de Excepciones y Casos Borde
* **Markdown con tablas complejas de gran anchura:** El CSS aplica auto-ajuste de columnas y tamaño de letra adaptativo para evitar el truncamiento horizontal.
* **Caracteres tipográficos o emojis en el texto:** PyMuPDF aplica fuentes con cobertura Unicode extendida evitando cuadros vacíos (tofu glyphs).

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Conversión de especificación técnica en Markdown):**
  * **GIVEN:** Un archivo `README.md` con encabezados, listas y un bloque de código Python.
  * **WHEN:** Se procesa mediante la herramienta "Markdown a PDF".
  * **THEN:** Se genera un documento PDF donde los encabezados muestran el color Verdant `#22C55E` y el código aparece dentro de una caja estilizada monoespaciada.
* **Escenario 2 (Documento extenso de múltiples páginas):**
  * **GIVEN:** Un archivo `.md` con más de 200 párrafos.
  * **WHEN:** Se ejecuta la conversión con `fitz.Story`.
  * **THEN:** El contenido fluye naturalmente a través de tantas páginas como sea necesario sin solapamiento de líneas.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.converter.md_to_pdf()`
* Archivos UI / Widgets: `ui.panels.convert_panel.ConvertPanel.btn_convert_md`
