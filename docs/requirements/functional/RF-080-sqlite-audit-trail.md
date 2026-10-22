# RF-080: Registro de Auditoría Transaccional en Base de Datos Local SQLite

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-080-SQLITE-AUDIT-TRAIL |
| **Módulo / Subsistema** | Panel 8 (History Panel) / Core History Repository |
| **Tipo de Requisito** | Funcional / Persistencia |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/history_panel.py`, `core/history_repository.py` |

## 1. Declaración del Requerimiento
El sistema DEBE registrar de forma persistente, local y thread-safe cada operación ejecutada por cualquier módulo de la suite en una base de datos SQLite embebida (`%APPDATA%/SupraPDF_Studio/history.db`), capturando la marca temporal ISO 8601, la herramienta empleada, nombres de archivos de entrada y salida, número de páginas, tamaño en bytes, tiempo de procesamiento y estado de finalización, garantizando cero retención de contraseñas o contenido confidencial.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Base de datos SQLite creada e inicializada con el esquema de tabla `operations`.
* **Entradas (Payload / Parámetros):**
  * `tool: str`: Identificador de la herramienta (ej. "merge", "split", "compress", "security", "ai").
  * `input_file: str`: Nombre o ruta del archivo procesado.
  * `output_file: str`: Ruta del archivo resultante.
  * `pages_count: int`: Páginas afectadas.
  * `input_size: int`, `output_size: int`: Tamaños en bytes.
  * `status: str`: "SUCCESS", "FAILED", o "CANCELLED".
  * `duration_ms: int`: Tiempo de cómputo en milisegundos.
* **Procesamiento Paso a Paso:**
  1. `HistoryRepository` opera como Singleton protegido por `threading.Lock()`.
  2. Al conectarse, activa el modo WAL (Write-Ahead Logging): `PRAGMA journal_mode=WAL;`.
  3. Ejecuta `log_operation(...)`:
     ```sql
     INSERT INTO operations (timestamp, tool, input_file, output_file, pages_count, input_size, output_size, status, duration_ms)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
     ```
  4. Realiza commit inmediato y cierra la conexión local del hilo de trabajo.
  5. Emite la señal `operation_logged` para que las vistas abiertas (Home y History) actualicen sus tablas reactivamente.
* **Salidas y Postcondiciones:**
  * Registro inmutable asentado en la base de datos local.

## 3. Manejo de Excepciones y Casos Borde
* **Bloqueo concurrente entre hilos (database is locked):** Se establece `timeout=10.0` segundos en la conexión `sqlite3.connect()`, resolviendo la contención transparentemente.
* **Corrupción del archivo de base de datos:** Si SQLite reporta error de integridad, el sistema crea un backup de contingencia (`history.db.corrupt`) y regenera una base limpia sin detener la aplicación.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Registro de unión exitosa):**
  * **GIVEN:** Se unen dos archivos generando `Resultado.pdf`.
  * **WHEN:** Finaliza el worker de fusión.
  * **THEN:** La base de datos contiene una nueva fila con `tool="merge"`, `status="SUCCESS"` y la fecha actual.
* **Escenario 2 (Cero almacenamiento de secretos):**
  * **GIVEN:** Se cifra un documento con contraseña "ClaveSecreta99".
  * **WHEN:** Se asienta el registro en `history.db`.
  * **THEN:** La base de datos no contiene ninguna columna ni texto con la contraseña empleada.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.history_repository.HistoryRepository.log_operation()`
* Archivos UI / Widgets: `ui.panels.history_panel.HistoryPanel._load_history_data()`
