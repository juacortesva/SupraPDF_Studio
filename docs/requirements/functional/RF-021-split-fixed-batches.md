# RF-021: Partición Automatizada en Lotes Fijos de Páginas

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-021-SPLIT-FIXED-BATCHES |
| **Módulo / Subsistema** | Panel 2 (Split Panel) / Core Splitter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/split_panel.py`, `core/splitter.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir seccionar un documento PDF de gran extensión en múltiples archivos independientes de tamaño uniforme, conteniendo cada uno un número fijo $N$ de páginas consecutivas configurado por el usuario, manejando adecuadamente el remanente en el último lote.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF con al menos 2 páginas cargado en el panel.
  * Tamaño de lote $N \ge 1$ y $N < 	ext{total\_páginas}$.
* **Entradas (Payload / Parámetros):**
  * `batch_size: int`: Cantidad de páginas por archivo (control `QSpinBox`).
  * `naming_pattern: str`: Plantilla de nombre (ej. `{base_name}_part_{part_num}.pdf`).
* **Procesamiento Paso a Paso:**
  1. `SplitPanel` calcula el número total de lotes: `total_batches = math.ceil(total_pages / batch_size)`.
  2. En `core.splitter.split_pdf_by_batches(input_path, batch_size, output_dir)`:
     - Abre `doc = fitz.open(input_path)`.
     - Itera desde `start = 0` con paso `batch_size`:
       - `end = min(start + batch_size, total_pages)`.
       - Crea `sub_doc = fitz.open()`.
       - Inserta rango `sub_doc.insert_pdf(doc, from_page=start, to_page=end - 1)`.
       - Construye ruta formateada con índice de lote.
       - Guarda con compresión: `sub_doc.save(out_file, garbage=3, deflate=True)`.
       - Cierra `sub_doc`.
     - Cierra `doc`.
  3. Reporta el progreso proporcionalmente por cada archivo completado.
* **Salidas y Postcondiciones:**
  * Colección de archivos PDF numerados secuencialmente en el directorio de salida.

## 3. Manejo de Excepciones y Casos Borde
* **Lote igual o mayor al número total de páginas:** La interfaz deshabilita la opción notificando que el lote debe ser menor a la longitud del documento.
* **Espacio insuficiente en disco:** El worker captura `OSError` / `IOError` y realiza rollback de los archivos parciales incompletos.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Partición exacta en lotes):**
  * **GIVEN:** Un documento de 100 páginas.
  * **WHEN:** Se selecciona el modo de partición por lotes con $N = 25$.
  * **THEN:** Se generan 4 archivos de exactamente 25 páginas cada uno (`Parte_1.pdf` a `Parte_4.pdf`).
* **Escenario 2 (Partición con remanente final):**
  * **GIVEN:** Un archivo de 10 páginas con tamaño de lote $N = 4$.
  * **WHEN:** Se ejecuta la partición.
  * **THEN:** Se generan 3 archivos: Parte 1 (págs 1-4), Parte 2 (págs 5-8) y Parte 3 (págs 9-10).

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.splitter.split_pdf_by_batches()`
* Archivos UI / Widgets: `ui.panels.split_panel.SplitPanel.spn_batch_size`, `ui.panels.split_panel.SplitPanel._on_mode_changed()`
