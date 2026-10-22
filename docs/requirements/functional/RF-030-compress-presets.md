# RF-030: Optimización y Compresión de Archivos por Presets Calibrados

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-030-COMPRESS-PRESETS |
| **Módulo / Subsistema** | Panel 3 (Compress Panel) / Core Compressor |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/compress_panel.py`, `core/compressor.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE ofrecer al menos tres niveles de compresión preestablecidos (Presets: Extrema, Balanceada y Calidad Máxima) con parámetros óptimos precalculados de re-muestreo de imágenes (DPI) y compresión de flujos (Deflate/Flate), permitiendo al usuario equilibrar rápidamente fidelidad visual frente a reducción de peso en disco.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Archivo PDF cargado con peso en disco analizado.
* **Entradas (Payload / Parámetros):**
  * `preset: str`: Una de las opciones `["extreme", "balanced", "max_quality"]`.
* **Procesamiento Paso a Paso:**
  1. `CompressPanel` asigna los parámetros según el preset:
     - **Extrema (Máximo Ahorro):** Re-muestreo a 72 DPI, calidad JPEG 50%, descarte intensivo de metadatos no estándar.
     - **Balanceada (Recomendada):** Re-muestreo a 150 DPI, calidad JPEG 75%, compactación Flate óptima.
     - **Calidad Máxima (Ligera):** Re-muestreo a 220-300 DPI, calidad JPEG 90%, limpieza de objetos huérfanos sin degradación perceptible.
  2. Despacha la tarea al hilo `PDFWorker` invocando `core.compressor.compress_pdf()`.
  3. Procesa imágenes incrustadas en el árbol PDF:
     - Extrae pixmaps de páginas.
     - Aplica downsampling mediante Pillow si el DPI original supera el objetivo del preset.
     - Reemplaza el stream de la imagen en el documento.
  4. Ejecuta salvado con recolección de basura de objetos PDF huérfanos: `doc.save(out_path, garbage=4, deflate=True)`.
* **Salidas y Postcondiciones:**
  * Documento optimizado con tamaño en bytes significativamente menor.

## 3. Manejo de Excepciones y Casos Borde
* **El PDF no contiene imágenes (solo texto vectorial):** El motor descarta el re-muestreo de imágenes y aplica únicamente compactación Flate y limpieza de XRefs, informando que el documento ya se encontraba altamente optimizado.
* **El archivo procesado resulta más grande que el original:** El motor detecta la anomalía, conserva el archivo original y notifica al usuario con un mensaje de aviso.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Compresión balanceada de documento escaneado):**
  * **GIVEN:** Un PDF escaneado a 300 DPI con peso de 45 MB.
  * **WHEN:** Se aplica el preset "Balanceado (150 DPI)".
  * **THEN:** El documento resultante se genera con peso inferior a 15 MB manteniendo legibilidad nítida de los textos tipográficos.
* **Escenario 2 (Preset extremo para distribución por correo):**
  * **GIVEN:** Un documento pesado de 25 MB que supera el límite de adjuntos de correo electrónico.
  * **WHEN:** Se selecciona el preset "Extremo".
  * **THEN:** El peso final se reduce por debajo de 8 MB con aviso visual de ahorro exitoso.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.compressor.compress_pdf()`, `core.compressor.COMPRESS_PRESETS`
* Archivos UI / Widgets: `ui.panels.compress_panel.CompressPanel.cmb_presets`, `ui.panels.compress_panel.CompressCardWidget`
