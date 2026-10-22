# RF-020: Extracción y Particionado de Páginas por Rangos Arbitrarios

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-020-SPLIT-ARBITRARY-RANGES |
| **Módulo / Subsistema** | Panel 2 (Split Panel) / Core Splitter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/split_panel.py`, `core/splitter.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios extraer subconjuntos específicos de páginas de un documento PDF mediante la especificación sintáctica de rangos continuos y discretos separados por comas y guiones (ej. `1-3, 5, 8-12`), validando la sintaxis en tiempo real y generando archivos válidos con preservación de metadatos estructurales.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Un archivo PDF de entrada válido cargado y analizado en `SplitPanel`.
  * Cadena de rango no vacía introducida en el campo de texto.
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta física del documento de origen.
  * `range_str: str`: Cadena con la especificación de páginas (base 1 para el usuario).
  * `output_dir: str`: Directorio de destino para los archivos generados.
* **Procesamiento Paso a Paso:**
  1. `SplitPanel` evalúa la expresión regular de validación sintáctica: `^([0-9]+(-[0-9]+)?)(,\s*[0-9]+(-[0-9]+)?)*$`.
  2. En `core.splitter.parse_page_ranges(range_str, max_pages)`:
     - Divide la cadena por comas y procesa cada fragmento.
     - Si es un número único $P$, valida $1 \le P \le max\_pages$ y añade $P-1$ a la lista de índices (base 0).
     - Si es un rango $A-B$, valida $A \le B \le max\_pages$ y añade el intervalo $[A-1, B-1]$.
     - Desduplica y ordena los índices manteniendo la secuencia solicitada según configuración.
  3. Ejecuta `core.splitter.split_by_ranges(input_path, page_indices, output_path)`:
     - Abre `doc = fitz.open(input_path)`.
     - Crea `out_doc = fitz.open()`.
     - Inserta las páginas seleccionadas: `out_doc.insert_pdf(doc, from_page=p, to_page=p)`.
     - Guarda el resultado con compactación: `out_doc.save(output_path, garbage=3, deflate=True)`.
     - Libera y cierra ambos documentos.
  4. Emite señales de progreso y evento de finalización.
* **Salidas y Postcondiciones:**
  * Archivo PDF particionado guardado en disco conteniendo exclusivamente las páginas solicitadas.

## 3. Manejo de Excepciones y Casos Borde
* **Número de página fuera de límites (ej. pág 99 en documento de 10 páginas):** El validador marca el campo en rojo, bloquea la ejecución y muestra tooltip: *"El rango excede el número total de páginas (10)"*.
* **Sintaxis malformada (ej. "1-", "abc", "5--8"):** Retroalimentación visual inmediata con cambio de borde del `QLineEdit` a color ámbar/rojo.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Extracción mixta de páginas nominal):**
  * **GIVEN:** Un documento de 20 páginas cargado en el panel Dividir.
  * **WHEN:** El usuario ingresa la cadena "1-3, 7, 15-18" y presiona "Dividir".
  * **THEN:** Se genera un nuevo archivo PDF conteniendo exactamente 8 páginas correspondientes a los folios 1, 2, 3, 7, 15, 16, 17 y 18.
* **Escenario 2 (Intento de extracción con rango invertido):**
  * **GIVEN:** El usuario introduce "10-5" por error.
  * **WHEN:** Se procesa la validación del rango.
  * **THEN:** El sistema reporta que el inicio del rango no puede ser mayor que el final y desactiva el botón de procesar.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.splitter.parse_page_ranges()`, `core.splitter.split_pdf_by_ranges()`
* Archivos UI / Widgets: `ui.panels.split_panel.SplitPanel._validate_range_input()`, `ui.panels.split_panel.SplitPanel._execute_split()`
