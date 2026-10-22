# RF-051: Supresión No Destructiva de Páginas Seleccionadas

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-051-PAGE-DELETION |
| **Módulo / Subsistema** | Panel 5 (Organize Panel) / Core Organizer |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/organize_panel.py`, `core/organizer.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios marcar y suprimir páginas no deseadas de un documento PDF mediante selección visual en cuadrícula o atajos de teclado (`Supr`), actualizando dinámicamente la vista previa y generando un archivo nuevo sin alterar el documento original en disco.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento con al menos 2 páginas cargado (un documento no puede quedar con 0 páginas).
* **Entradas (Payload / Parámetros):**
  * `pages_to_delete: list[int]`: Lista de índices base 0 de páginas a descartar.
* **Procesamiento Paso a Paso:**
  1. El usuario selecciona una o varias miniaturas y presiona el icono de papelera.
  2. `OrganizePanel` marca visualmente las páginas con un overlay rojo semitransparente o las retira de la lista visual tras confirmación.
  3. En `core.organizer.delete_pages(input_path, output_path, pages_to_delete)`:
     - Abre `doc = fitz.open(input_path)`.
     - Ordena los índices a eliminar de forma descendente para evitar desplazamiento de índices:
       `for p in sorted(pages_to_delete, reverse=True): doc.delete_page(p)`.
     - Guarda el documento: `doc.save(output_path, garbage=3, deflate=True)`.
     - Cierra `doc`.
* **Salidas y Postcondiciones:**
  * Nuevo archivo PDF en la ruta de salida con las páginas seleccionadas purgadas.

## 3. Manejo de Excepciones y Casos Borde
* **Intento de eliminar todas las páginas del documento:** El sistema bloquea la acción notificando: *"Un documento PDF debe conservar al menos una página válida."*.
* **Documento protegido contra modificaciones:** Se notifica la restricción de permisos antes de iniciar la eliminación.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Eliminación de página en blanco intermedia):**
  * **GIVEN:** Un documento de 5 páginas donde la página 3 está en blanco.
  * **WHEN:** Se selecciona la página 3 y se ejecuta "Guardar cambios".
  * **THEN:** El archivo resultante tiene exactamente 4 páginas, correspondiendo a las originales 1, 2, 4 y 5.
* **Escenario 2 (Eliminación múltiple de primera y última página):**
  * **GIVEN:** Un documento de 10 páginas.
  * **WHEN:** Se marcan las páginas 1 y 10 para eliminación.
  * **THEN:** Se eliminan en orden descendente generando un documento de 8 páginas correctamente indexado.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.organizer.delete_pages()`
* Archivos UI / Widgets: `ui.panels.organize_panel.OrganizePanel._delete_selected_pages()`
