# RF-064: Exportación de PDF a Formatos Editables (DOCX, XLSX e Imágenes)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-064-PDF-TO-EDITABLES |
| **Módulo / Subsistema** | Panel 6 (Convert Panel) / Core Converter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/convert_panel.py`, `core/converter.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir exportar el contenido de documentos PDF hacia formatos editables de usuario, incluyendo documentos de Microsoft Word (`.docx`), libros tabulados de Microsoft Excel (`.xlsx`) y secuencias de imágenes rasterizadas de alta fidelidad (PNG/JPG a 150-300 DPI), ejecutando la reconstrucción íntegramente en la CPU local.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF de origen cargado.
* **Entradas (Payload / Parámetros):**
  * `target_format: str`: Uno de `["docx", "xlsx", "png", "jpg"]`.
  * `dpi: int`: Resolución para exportación de imágenes (ej. 150 o 300).
* **Procesamiento Paso a Paso:**
  1. Si `target_format == "docx"`:
     - `core.converter.pdf_to_docx()` extrae bloques de texto y formato por página.
     - Utiliza `docx.Document()` creando párrafos y tablas con alineación coincidente.
     - Guarda el archivo `.docx` en la ruta de salida.
  2. Si `target_format == "xlsx"`:
     - `core.converter.pdf_to_xlsx()` analiza tablas tabuladas en el PDF mediante detección geométrica de líneas y coordenadas de texto de PyMuPDF.
     - Instancia un libro `openpyxl.Workbook()`.
     - Vuelca cada fila y celda detectada en la hoja de cálculo.
     - Guarda el archivo `.xlsx`.
  3. Si `target_format in ["png", "jpg"]`:
     - `core.converter.pdf_to_images()` renderiza cada página en una matriz de píxeles (`page.get_pixmap(dpi=dpi)`).
     - Guarda cada imagen nombrada secuencialmente en la carpeta de destino.
* **Salidas y Postcondiciones:**
  * Archivo `.docx`, `.xlsx` o colección de imágenes generado en el almacenamiento local.

## 3. Manejo de Excepciones y Casos Borde
* **PDF sin tablas bien definidas al exportar a Excel:** El sistema vuelca los bloques de texto en celdas secuenciales y notifica que algunas tablas podrían requerir alineación manual.
* **Exportación masiva de imágenes en documentos muy extensos (>500 págs):** Se procesa página por página liberando la memoria del pixmap inmediatamente para evitar fugas de memoria.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Exportación de PDF a documento Word editable):**
  * **GIVEN:** Un PDF de texto de 5 páginas.
  * **WHEN:** Se selecciona exportar a DOCX.
  * **THEN:** Se genera un archivo `.docx` que se abre directamente en Word permitiendo modificar el texto.
* **Escenario 2 (Exportación a imágenes de 300 DPI):**
  * **GIVEN:** Un folleto de 2 páginas.
  * **WHEN:** Se exporta a PNG con resolución de 300 DPI.
  * **THEN:** Se generan 2 imágenes de alta definición ideales para impresión o diseño.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.converter.pdf_to_docx()`, `core.converter.pdf_to_xlsx()`, `core.converter.pdf_to_images()`
* Archivos UI / Widgets: `ui.panels.convert_panel.ConvertPanel.cmb_target_format`
