# RF-032: Telemetría y Métricas Locales de Ahorro de Disco (Delta Telemetry)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-032-COMPRESS-DELTA-TELEMETRY |
| **Módulo / Subsistema** | Panel 3 (Compress Panel) / Persistencia & Feedback |
| **Tipo de Requisito** | Funcional / Métricas Locales |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/compress_panel.py`, `core/history_repository.py` |

## 1. Declaración del Requerimiento
El sistema DEBE calcular localmente e informar al usuario en tiempo real la diferencia absoluta en bytes y el porcentaje relativo de reducción de peso obtenido tras la compresión, registrando dicha métrica de eficiencia en la base de datos de auditoría local sin enviar ningún dato al exterior.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Compresión completada y archivo resultante escrito en almacenamiento secundario.
* **Entradas (Payload / Parámetros):**
  * `orig_size: int`: Tamaño en bytes del archivo original (`os.path.getsize(input_path)`).
  * `new_size: int`: Tamaño en bytes del archivo optimizado (`os.path.getsize(output_path)`).
* **Procesamiento Paso a Paso:**
  1. Calcula la reducción absoluta: $\Delta_{	ext{bytes}} = orig\_size - new\_size$.
  2. Calcula el porcentaje de optimización:
     $$\%_{	ext{ahorro}} = rac{\Delta_{	ext{bytes}}}{orig\_size} 	imes 100$$
  3. Formatea ambos valores para lectura humana (KB, MB, GB).
  4. Despliega un panel de resultado con badge de éxito verde si $\%_{	ext{ahorro}} > 0$.
  5. Envía a `HistoryRepository.log_operation()` el registro estructurado:
     - `tool_name = "compress"`
     - `input_size = orig_size`
     - `output_size = new_size`
     - `savings_ratio = %_ahorro`
* **Salidas y Postcondiciones:**
  * Tarjeta de resumen de ahorro visible en la interfaz con animación de métrica.
  * Registro persistido en la tabla `history` para estadísticas acumuladas en el Home.

## 3. Manejo de Excepciones y Casos Borde
* **Archivo de tamaño 0 bytes o fallo de I/O en lectura de peso:** Se captura excepción y se reporta "Tamaño no medible" sin causar división por cero.
* **Ahorro negativo (documento original altamente comprimido):** El sistema reporta amigablemente: *"0% de reducción (el documento ya estaba óptimamente comprimido)"*.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Ahorro notable del 60%):**
  * **GIVEN:** Archivo de entrada de 10.0 MB y archivo de salida de 4.0 MB.
  * **WHEN:** Finaliza la compresión.
  * **THEN:** Se despliega un banner de éxito indicando: *"¡Ahorro de 6.0 MB (60.0%)!"* con acento verde Verdant.
* **Escenario 2 (Persistencia local en el historial):**
  * **GIVEN:** Una compresión completada con 45% de ahorro.
  * **WHEN:** El usuario consulta el panel de Historial.
  * **THEN:** La transacción muestra la columna de reducción indicando "-45%".

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.history_repository.HistoryRepository.log_operation()`
* Archivos UI / Widgets: `ui.panels.compress_panel.CompressPanel._show_compression_results()`
