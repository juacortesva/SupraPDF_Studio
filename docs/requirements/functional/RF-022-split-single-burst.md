# RF-022: Extracción en Ráfaga de Páginas Individuales (Burst Split)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-022-SPLIT-SINGLE-BURST |
| **Módulo / Subsistema** | Panel 2 (Split Panel) / Core Splitter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/split_panel.py`, `core/splitter.py` |

## 1. Declaración del Requerimiento
El sistema DEBE proveer un modo de partición en ráfaga (*burst*) que descomponga automáticamente la totalidad del documento PDF de entrada en archivos autónomos de una única página cada uno, aplicando relleno de ceros (zero-padding) configurable en el nombre del archivo para garantizar el ordenamiento alfanumérico correcto en el Explorador de archivos de Windows.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF cargado con $N \ge 1$ páginas.
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al documento maestro.
  * `output_dir: str`: Directorio donde se escribirán las páginas.
* **Procesamiento Paso a Paso:**
  1. `core.splitter.split_pdf_burst(input_path, output_dir)` determina el número de dígitos para el zero-padding: `padding = len(str(total_pages))`.
  2. Abre `src_doc = fitz.open(input_path)`.
  3. Itera por cada página $i \in [0 \dots total\_pages - 1]$:
     - Crea documento de una página: `single_doc = fitz.open()`.
     - Copia la página: `single_doc.insert_pdf(src_doc, from_page=i, to_page=i)`.
     - Formatea el nombre: `{base_name}_page_{str(i+1).zfill(padding)}.pdf`.
     - Guarda el archivo: `single_doc.save(out_path, deflate=True)`.
     - Cierra `single_doc`.
     - Emite señal de progreso porcentual: `(i + 1) / total_pages * 100`.
  4. Cierra `src_doc`.
* **Salidas y Postcondiciones:**
  * $N$ archivos PDF de 1 página guardados en el directorio especificado.

## 3. Manejo de Excepciones y Casos Borde
* **Documento de gran volumen (>1000 páginas):** Se implementa recolección de basura periódica en el bucle para evitar saturación de la memoria RAM del proceso.
* **Colisión de nombres de archivo:** Si ya existe un archivo con el mismo nombre en la carpeta de destino, el sistema añade un sufijo de desambiguación temporal o sobrescribe según preferencia de usuario.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Ráfaga sobre documento de 50 páginas):**
  * **GIVEN:** Un documento "Plano_Maestro.pdf" de 50 páginas.
  * **WHEN:** Se activa el modo "Extraer todas las páginas" y se procesa.
  * **THEN:** Se generan 50 archivos con nombres desde `Plano_Maestro_page_01.pdf` hasta `Plano_Maestro_page_50.pdf`.
* **Escenario 2 (Documento de más de 100 páginas):**
  * **GIVEN:** Un documento de 120 páginas.
  * **WHEN:** Se ejecuta la extracción en ráfaga.
  * **THEN:** El zero-padding utiliza 3 dígitos (ej. `page_001.pdf`, `page_120.pdf`).

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.splitter.split_pdf_burst()`
* Archivos UI / Widgets: `ui.panels.split_panel.SplitPanel.rad_burst`
