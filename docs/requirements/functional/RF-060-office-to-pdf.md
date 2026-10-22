# RF-060: Conversión Local de Formatos Microsoft Office a PDF

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-060-OFFICE-TO-PDF |
| **Módulo / Subsistema** | Panel 6 (Convert Panel) / Core Converter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/convert_panel.py`, `core/converter.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE procesar y convertir documentos ofimáticos de Microsoft Office (`.docx`, `.xlsx`, `.pptx`) en archivos PDF vectoriales equivalentes utilizando motores locales (automatización COM nativa de Office en Windows o parsers desacoplados `python-docx` / `openpyxl` / `python-pptx`), garantizando cero exfiltración de contenido a APIs en la nube.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Archivo ofimático accesible y legible por el proceso.
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al documento `.docx`, `.xlsx` o `.pptx`.
  * `output_path: str`: Ruta del archivo PDF a generar.
* **Procesamiento Paso a Paso:**
  1. `ConvertPanel` detecta la extensión del archivo y selecciona la estrategia:
     - Estrategia A: Si Microsoft Office está instalado en Windows, utiliza COM Automation (`win32com.client.DispatchEx`) invocando el método nativo `ExportAsFixedFormat` de Word/Excel/PowerPoint para máxima fidelidad tipográfica.
     - Estrategia B (Fallback autónomo): Si no existe Office, procesa mediante librerías de extracción (`python-docx`, `openpyxl`, `reportlab`) reconstruyendo encabezados, párrafos y tablas en un lienzo PDF.
  2. Valida que el archivo PDF resultante no esté vacío y contenga flujos válidos.
  3. Cierra handles y procesos COM en segundo plano asegurando que no queden procesos huérfanos (`WINWORD.EXE`, `EXCEL.EXE`).
* **Salidas y Postcondiciones:**
  * Documento PDF estructurado de alta fidelidad guardado en el destino.

## 3. Manejo de Excepciones y Casos Borde
* **Documento de Office protegido con clave de apertura:** Se captura la excepción y se solicita al usuario que desbloquee el archivo previamente.
* **Fallo en interfaz COM:** El sistema conmuta automáticamente a la estrategia B de extracción sin abortar el flujo.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Conversión de informe DOCX a PDF):**
  * **GIVEN:** Un archivo "Propuesta_Comercial.docx" con estilos y tablas.
  * **WHEN:** Se selecciona en el panel de conversión y se pulsa "Convertir a PDF".
  * **THEN:** Se genera un archivo PDF conservando tipografías, alineaciones de tabla y saltos de página originales.
* **Escenario 2 (Conversión de hoja de cálculo XLSX):**
  * **GIVEN:** Un libro de Excel con 2 pestañas con datos.
  * **WHEN:** Se procesa a PDF.
  * **THEN:** Se genera un PDF donde cada hoja de trabajo corresponde a páginas del documento.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.converter.docx_to_pdf()`, `core.converter.xlsx_to_pdf()`, `core.converter.pptx_to_pdf()`
* Archivos UI / Widgets: `ui.panels.convert_panel.ConvertPanel._start_conversion()`
