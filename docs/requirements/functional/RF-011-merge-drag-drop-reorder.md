# RF-011: Tabla Interactiva de Entrada con Reordenamiento Manual y Drag & Drop

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-011-MERGE-DRAG-DROP-REORDER |
| **Módulo / Subsistema** | Panel 1 (Merge Panel) / Componentes UI |
| **Tipo de Requisito** | Funcional / UI |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/merge_panel.py`, `ui/drop_zone.py` |

## 1. Declaración del Requerimiento
El sistema DEBE proveer en el panel de unión una tabla interactiva con soporte de arrastrar y soltar (Drag & Drop) desde el Explorador de Windows, permitiendo a los usuarios reordenar las filas interactivamente mediante botones dedicados (Subir / Bajar), arrastre directo entre filas, o eliminación selectiva de elementos antes de iniciar el procesamiento.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * El usuario tiene acceso a archivos PDF en el almacenamiento local o unidades de red accesibles.
* **Entradas (Payload / Parámetros):**
  * Lista de URIs provenientes del evento `QDropEvent` de Windows o del selector de archivos `QFileDialog`.
* **Procesamiento Paso a Paso:**
  1. `MergePanel` integra un `QTableWidget` configurado con `setDragDropMode(InternalMove)`.
  2. Al soltar archivos sobre la zona `DropZone` o tabla:
     - Filtra únicamente archivos con extensión `.pdf` (insensible a mayúsculas).
     - Descarta archivos duplicados que ya se encuentren en la lista.
     - Lee metadatos ligeros de cada archivo: número total de páginas (`len(fitz.open(path))`) y tamaño formateado (KB/MB).
     - Añade una fila a la tabla con columnas: `#`, `Nombre`, `Páginas`, `Tamaño`, `Acciones`.
  3. Controles de fila:
     - Botón "Subir" (`▲`): Intercambia la fila $k$ con la fila $k-1$.
     - Botón "Bajar" (`▼`): Intercambia la fila $k$ con la fila $k+1$.
     - Botón "Eliminar" (`✕`): Quita el archivo de la cola.
  4. Recalcula automáticamente la numeración secuencial de la columna `#`.
* **Salidas y Postcondiciones:**
  * Lista sincronizada de rutas en memoria `self.file_items` lista para ser despachada al worker.

## 3. Manejo de Excepciones y Casos Borde
* **Arrastrar archivos no soportados (ej. .exe, .zip):** El widget ignora los archivos inválidos y muestra una notificación indicando el número de archivos omitidos.
* **Archivos con nombres largos o caracteres Unicode especiales:** Se aplica renderizado con elipsis central y soporte UTF-8 completo en la tabla.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Reordenamiento manual hacia arriba):**
  * **GIVEN:** Una lista con ["A.pdf", "B.pdf", "C.pdf"].
  * **WHEN:** El usuario pulsa el botón "Subir" en la fila correspondiente a "C.pdf".
  * **THEN:** La tabla actualiza el orden visual a ["A.pdf", "C.pdf", "B.pdf"] y la lista interna refleja el mismo orden.
* **Escenario 2 (Eliminación de elemento de la cola):**
  * **GIVEN:** Una lista con 3 archivos cargados.
  * **WHEN:** Se presiona el botón eliminar en el segundo elemento.
  * **THEN:** La fila se remueve, el contador de páginas totales se decrementa inmediatamente y los índices restantes se renumeran.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.merger.merge_pdfs()`
* Archivos UI / Widgets: `ui.panels.merge_panel.MergePanel._move_row()`, `ui.panels.merge_panel.MergePanel._remove_row()`, `ui.drop_zone.DropZone`
