# RF-081: Búsqueda Reactiva, Filtrado por Herramientas y Purga de Historial

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-081-HISTORY-FILTERING-PURGE |
| **Módulo / Subsistema** | Panel 8 (History Panel) / Core History Repository |
| **Tipo de Requisito** | Funcional / UI |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/history_panel.py`, `core/history_repository.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios buscar y filtrar en tiempo real los registros históricos de operaciones por nombre de archivo o rango de fechas, filtrar por herramienta específica mediante un selector desplegable, y ofrecer una opción de purga segura que elimine de forma permanente el historial local previa confirmación explícita del operador.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Registros existentes en la base de datos local.
* **Entradas (Payload / Parámetros):**
  * `search_query: str`: Cadena de búsqueda ingresada en la barra de texto.
  * `tool_filter: str`: Filtro de módulo ("all", "merge", "split", "compress", "security", etc.).
  * Confirmación en diálogo modal para purga total.
* **Procesamiento Paso a Paso:**
  1. Cada cambio en el campo de búsqueda dispara un filtro debounce (150 ms) que actualiza la vista:
     - Realiza consulta SQL parametrizada:
       ```sql
       SELECT * FROM operations 
       WHERE (input_file LIKE ? OR output_file LIKE ?) 
         AND (? = 'all' OR tool = ?)
       ORDER BY timestamp DESC;
       ```
  2. Pobla el `QTableWidget` con formateo de fechas relativas ("Hace 5 minutos", "Ayer", etc.).
  3. Si el usuario pulsa "Limpiar Historial":
     - Muestra diálogo de advertencia `QMessageBox.warning`.
     - Si confirma, invoca `HistoryRepository.clear_all_history()`.
     - Ejecuta `DELETE FROM operations; VACUUM;`.
     - Limpia la tabla visual y muestra estado vacío ("No hay registros").
* **Salidas y Postcondiciones:**
  * Tabla filtrada dinámicamente o base de datos compactada tras la purga.

## 3. Manejo de Excepciones y Casos Borde
* **Búsqueda con caracteres comodín SQL (`%`, `_`):** Se escapan automáticamente en la consulta para evitar búsquedas accidentales.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Filtrado por herramienta Compresión):**
  * **GIVEN:** Un historial con 30 registros variados (uniones, compresiones y conversiones).
  * **WHEN:** Se selecciona el filtro "Comprimir".
  * **THEN:** La tabla muestra exclusivamente las operaciones de compresión.
* **Escenario 2 (Purga exitosa del historial):**
  * **GIVEN:** Un historial poblado con 50 registros.
  * **WHEN:** El usuario selecciona "Limpiar Historial" y confirma en el diálogo.
  * **THEN:** La base de datos queda con 0 registros y el tamaño del archivo se reduce tras el `VACUUM`.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.history_repository.HistoryRepository.get_filtered()`, `core.history_repository.HistoryRepository.clear_history()`
* Archivos UI / Widgets: `ui.panels.history_panel.HistoryPanel.txt_search`, `ui.panels.history_panel.HistoryPanel.btn_clear_history`
