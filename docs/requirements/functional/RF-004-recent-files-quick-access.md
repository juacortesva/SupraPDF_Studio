# RF-004: Acceso Rápido al Historial de Archivos Recientes

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-004-RECENT-FILES-QUICK-ACCESS |
| **Módulo / Subsistema** | Panel 0 (Home Dashboard) / Persistencia Local |
| **Tipo de Requisito** | Funcional / Integración SO |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/home_panel.py`, `core/history_repository.py` |

## 1. Declaración del Requerimiento
El sistema DEBE consultar en la base de datos SQLite local (`history.db`) y renderizar en el panel de inicio una lista compacta con los 5 archivos procesados más recientemente, indicando nombre de archivo, herramienta empleada, tamaño y fecha relativa, permitiendo al usuario abrirlos en el visor predeterminado del sistema o revelar su ubicación en el Explorador de Windows mediante un menú contextual o acción directa.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * El repositorio `HistoryRepository` debe estar inicializado y accesible de forma concurrente.
* **Entradas (Payload / Parámetros):**
  * Consulta SQL: `SELECT * FROM operations ORDER BY timestamp DESC LIMIT 5`.
* **Procesamiento Paso a Paso:**
  1. Al cargar o refrescar `HomePanel`, se invoca `HistoryRepository.get_recent(limit=5)`.
  2. Si la lista está vacía, se despliega un mensaje informativo de estado ("Sin actividad reciente").
  3. Para cada registro retornado:
     - Valida la existencia física del archivo en disco (`os.path.exists(output_path)`).
     - Si existe, genera una fila con icono de formato, nombre truncado con elipsis, badge de herramienta y botón de acciones.
     - Al hacer clic en "Abrir", invoca `QDesktopServices.openUrl(QUrl.fromLocalFile(path))`.
     - Al hacer clic en "Revelar en Carpeta", ejecuta el comando Windows `explorer.exe /select,"<ruta>"`.
* **Salidas y Postcondiciones:**
  * Apertura del archivo en el lector predeterminado del usuario o foco en el Explorador de Windows.

## 3. Manejo de Excepciones y Casos Borde
* **El archivo fue eliminado o movido externamente:** El sistema deshabilita el botón de apertura directa, presenta el texto atenuado y muestra un tooltip indicando "El archivo ya no existe en la ruta original".
* **Base de datos bloqueada por otra operación (lock contention):** `HistoryRepository` utiliza timeout de 10.0s y modo WAL, evitando bloqueos de la UI.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Apertura de documento reciente existente):**
  * **GIVEN:** Un archivo "Reporte_Trimestral.pdf" fue generado hace 10 minutos y existe en `Downloads/`.
  * **WHEN:** El usuario pulsa el botón "Abrir" en la tarjeta de recientes.
  * **THEN:** El sistema lanza el visor PDF predeterminado de Windows mostrando el archivo.
* **Escenario 2 (Revelar en el Explorador de Windows):**
  * **GIVEN:** El usuario necesita encontrar la carpeta donde se guardó el archivo procesado.
  * **WHEN:** Hace clic derecho y selecciona "Mostrar en carpeta".
  * **THEN:** Se abre el Explorador de Windows con el archivo seleccionado y resaltado.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.history_repository.HistoryRepository.get_recent()`
* Archivos UI / Widgets: `ui.panels.home_panel.HomePanel._load_recent_activity()`, `ui.panels.home_panel.RecentItemRow`
