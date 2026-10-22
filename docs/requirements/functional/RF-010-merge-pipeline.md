# RF-010: Fusión Secuencial de Documentos PDF con Normalización de Esquemas (Merge Pipeline)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-010-MERGE-PIPELINE |
| **Módulo / Subsistema** | Panel 1 (Merge Panel) / Core Merger |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/merge_panel.py`, `core/merger.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE fusionar dos o más documentos PDF en un único documento de salida conservando la integridad de las fuentes incrustadas, normalizando y agregando los esquemas jerárquicos de marcadores (Outlines / Bookmarks) con desfase de páginas correcto, e higienizando el diccionario de páginas sin generar duplicación de objetos de catálogo.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Al menos 2 archivos PDF válidos cargados en la lista de trabajo.
  * Permiso de lectura en los archivos de origen y permiso de escritura en la carpeta de destino.
* **Entradas (Payload / Parámetros):**
  * `input_paths: list[str]`: Lista ordenada de rutas absolutas de los archivos a unir.
  * `output_path: str`: Ruta absoluta de salida del archivo consolidado.
  * `preserve_bookmarks: bool`: Indicador para transferir la tabla de contenido.
* **Procesamiento Paso a Paso:**
  1. `MergePanel` valida la lista de entrada y prepara el hilo de trabajo `PDFWorker`.
  2. En `core.merger.merge_pdfs()`:
     - Se instancia un documento maestro vacío: `doc_out = fitz.open()`.
     - Se inicializa el rastreador de desfase de páginas `page_offset = 0` y la lista acumulada de marcadores `toc_accumulated = []`.
     - Para cada archivo $i \in \{1 \dots N\}$:
       - Abre el archivo secundario `doc_in = fitz.open(path)`.
       - Si está cifrado con clave vacía o abierta, verifica su descifrado; de lo contrario aborta con error.
       - Extrae la tabla de contenido existente `toc = doc_in.get_toc(simple=False)`.
       - Desplaza el número de página de cada marcador sumando `page_offset`.
       - Inserta el rango completo de páginas mediante `doc_out.insert_pdf(doc_in)`.
       - Incrementa `page_offset += len(doc_in)`.
       - Cierra `doc_in` liberando descriptores de archivo.
     - Si `preserve_bookmarks` está activo, asigna `doc_out.set_toc(toc_accumulated)`.
     - Guarda el documento consolidado aplicando compactación y recolección de basura: `doc_out.save(output_path, garbage=3, deflate=True)`.
     - Cierra `doc_out`.
  3. Emite señal `finished(True, output_path)` y registra la transacción en `HistoryRepository`.
* **Salidas y Postcondiciones:**
  * Archivo `.pdf` unificado y accesible en disco.
  * Emisión de señales `progress(int)` para seguimiento en barra de progreso.

## 3. Manejo de Excepciones y Casos Borde
* **Documento protegido con contraseña de usuario:** Se detecta `doc.needs_pass`; el proceso se cancela emitiendo mensaje descriptivo solicitando descifrar previamente el archivo.
* **Archivo corrupto o truncado:** PyMuPDF lanza `fitz.FileDataError`; el motor captura la excepción, cierra los punteros abiertos y notifica al usuario qué archivo específico está dañado.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Fusión exitosa de tres archivos con marcadores):**
  * **GIVEN:** Tres archivos PDF ("A.pdf" de 5 págs con 2 bookmarks, "B.pdf" de 10 págs con 3 bookmarks y "C.pdf" de 2 págs).
  * **WHEN:** Se ejecuta la acción de unir documentos.
  * **THEN:** Se genera un archivo de 17 páginas cuyos marcadores apuntan a las posiciones exactas (los bookmarks de B inician en pág 6, y C en pág 16).
* **Escenario 2 (Intento de unión con un solo archivo):**
  * **GIVEN:** La lista de entrada contiene solo 1 archivo PDF.
  * **WHEN:** El usuario hace clic en "Unir PDFs".
  * **THEN:** El sistema bloquea la acción y muestra un toast de advertencia indicando que se requieren mínimo 2 archivos.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.merger.merge_pdfs()`, `core.worker.PDFWorker`
* Archivos UI / Widgets: `ui.panels.merge_panel.MergePanel._start_merge()`, `ui.progress_panel.ProgressPanel`
