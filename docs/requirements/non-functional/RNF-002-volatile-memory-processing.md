# RNF-002: Procesamiento en Memoria Volátil y Saneamiento Inmediato de Recursos

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RNF-002-VOLATILE-MEMORY-PROCESSING |
| **Módulo / Subsistema** | Núcleo de Procesamiento / Gestión de Memoria |
| **Tipo de Requisito** | No Funcional / Seguridad & Concurrencia |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `core/worker.py`, `core/security.py`, `core/editor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE procesar los documentos y datos confidenciales exclusivamente en la memoria RAM volátil asignada al proceso, destruyendo y saneando inmediatamente los buffers de páginas, pixmaps, contraseñas y descriptores de archivo abiertos al culminar cada tarea o al destruir los hilos de trabajo (`PDFWorker`), sin dejar volcados de datos temporales (*dumps*) desprotegidos en el almacenamiento secundario.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Tarea documental despachada en un hilo `QThread`.
* **Restricciones Técnicas de Arquitectura:**
  1. **Gestión de Descriptores C++:** Todos los objetos `fitz.Document` y `pikepdf.Pdf` deben estar envueltos en bloques `try...finally` o gestores de contexto que garanticen la invocación de `.close()` para cerrar punteros de archivo de bajo nivel.
  2. **Limpieza de Secretos:** Las contraseñas utilizadas para cifrado o descifrado se retienen únicamente durante la llamada a la función criptográfica y se sobrescriben en memoria volátil tan pronto como el hilo finaliza.
  3. **Archivos Temporales Higienizados:** Cuando se requiera un archivo temporal intermedio (ej. conversión por etapas), debe crearse mediante `tempfile.NamedTemporaryFile` y eliminarse de forma síncrona en el bloque `finally`.
  4. **Recolección de Basura Explícita:** En operaciones sobre documentos de gran volumen (>50 MB), el worker invoca explícitamente `gc.collect()` para desasignar memoria de heap no utilizada y evitar fugas de memoria (*memory leaks*).
* **Salidas y Postcondiciones:**
  * Huella de memoria RAM contenida que regresa a valores de reposo tras la finalización de tareas intensivas.

## 3. Manejo de Excepciones y Casos Borde
* **Terminación abrupta del hilo por excepción no controlada:** El bloque `finally` del método `run()` del worker garantiza la liberación de punteros impidiendo el bloqueo del archivo en disco.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Liberación de descriptor de archivo):**
  * **GIVEN:** Un documento abierto y comprimido por el worker.
  * **WHEN:** Finaliza la operación.
  * **THEN:** El archivo original no queda bloqueado por Windows y puede ser renombrado o movido inmediatamente en el Explorador.
* **Escenario 2 (Saneamiento de contraseñas):**
  * **GIVEN:** Se introduce una contraseña en el panel de seguridad.
  * **WHEN:** Culmina el proceso de cifrado.
  * **THEN:** La variable que almacenaba la clave en la UI es limpiada y el hilo de trabajo queda recolectado por el recolector de basura.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.worker.PDFWorker.run()`, `core.security.PDFSecurity`
* Archivos UI / Widgets: `ui.progress_panel.ProgressPanel`
