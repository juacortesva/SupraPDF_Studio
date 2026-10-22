# RF-012: Flujo de Transferencia y Continuidad Documental (Handover Flow)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-012-MERGE-HANDOVER-FLOW |
| **Módulo / Subsistema** | Panel 1 (Merge Panel) / Core Pipeline Manager |
| **Tipo de Requisito** | Funcional / Integración de Flujo |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/merge_panel.py`, `core/pipeline_manager.py`, `ui/progress_panel.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir que, una vez culminada con éxito la unión de documentos, el archivo resultante sea transferido de forma inmediata y sin fricción hacia otros paneles de la suite (Comprimir, Proteger con Cifrado, Foliar o Editar) sin requerir que el usuario lo busque o cargue manualmente desde el Explorador de Windows.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * La tarea de fusión debe haber culminado con código de salida exitoso y archivo confirmado en disco.
* **Entradas (Payload / Parámetros):**
  * `output_path: str`: Ruta física del documento generado.
  * Selección de acción en la barra de progreso: `[Comprimir]`, `[Proteger]`, `[Foliar]`, `[Editar]`.
* **Procesamiento Paso a Paso:**
  1. Al finalizar el worker, `ProgressPanel` despliega botones de acción rápida de continuidad.
  2. Si el usuario pulsa, por ejemplo, "Comprimir":
     - Invoca `PipelineManager.transfer_file(output_path, target_tool="compress")`.
     - `MainWindow` conmuta la vista activa hacia el panel correspondiente (`CompressPanel`).
     - El panel receptor recibe la ruta, ejecuta `load_file(output_path)` y actualiza su interfaz inmediatamente.
* **Salidas y Postcondiciones:**
  * Transición de panel con el documento pre-cargado listo para la siguiente operación en cadena.

## 3. Manejo de Excepciones y Casos Borde
* **El archivo de salida fue borrado antes del handover:** Se verifica `os.path.exists()`; si no se encuentra, se informa al usuario y se cancela la transferencia sin error fatal.
* **Panel destino ocupado con un proceso en curso:** El sistema solicita confirmación antes de sobrescribir la cola de trabajo del panel destino.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Transferencia directa a compresión):**
  * **GIVEN:** Una tarea de unión finalizó exitosamente produciendo `C:\Downloads\Merged.pdf`.
  * **WHEN:** El usuario hace clic en el botón de acción rápida "Comprimir ahora".
  * **THEN:** La aplicación navega al panel Comprimir con `Merged.pdf` cargado y analizado en sus estadísticas de peso.
* **Escenario 2 (Transferencia a Editor Visual):**
  * **GIVEN:** Documento unificado listo.
  * **WHEN:** Se selecciona la acción "Abrir en Editor".
  * **THEN:** Se despliega el panel 7 (EditorPanel) renderizando la primera página en el lienzo de trabajo.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.pipeline_manager.PipelineManager.transfer_document()`
* Archivos UI / Widgets: `ui.progress_panel.ProgressPanel.action_requested`, `ui.main_window.MainWindow._handle_handover()`
