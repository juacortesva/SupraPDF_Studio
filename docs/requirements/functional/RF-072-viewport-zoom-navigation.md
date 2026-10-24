# RF-072: Navegación por Lienzo con Zoom Suave y Exportación Aplanada

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-072-VIEWPORT-ZOOM-NAVIGATION |
| **Módulo / Subsistema** | Panel 7 (Editor & Visor) / Core Editor |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado (v1.0.3 Verdant) |
| **Componentes Relacionados** | `ui/panels/editor_panel.py`, `core/editor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios navegar por el documento visualizado mediante controles de zoom suave con rango continuo de 25% a 400%, modos de ajuste automático a la ventana ("Ajustar al Ancho" y "Ajustar a Página Completa"), navegación fluida por paneo con rueda del ratón o tecla espacio, y exportar la composición aplanada (*flattening*) integrando las anotaciones sobre el PDF final, alojando los controles de zoom de forma ergonómica en la barra inferior de previsualización para optimizar el espacio horizontal útil en pantallas compactas.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento abierto en el visor del Editor.
* **Entradas (Payload / Parámetros):**
  * Evento de rueda con tecla Ctrl (`QWheelEvent.angleDelta()`).
  * Nivel de zoom porcentual [25% a 400%].
  * Clic en controles de zoom en `preview_bar`.
* **Procesamiento Paso a Paso:**
  1. Los controles de zoom (-/+, porcentaje, reset, ajustar ancho, ajustar página) se encuentran ubicados en la barra inferior de previsualización (`preview_bar`) en la base del canvas central:
     - Esta disposición reduce el ancho mínimo de la columna central a 340 px (frente a 589 px de la versión previa), despejando la cabecera superior y previniendo colisiones de diseño.
  2. `EditorPanel` intercepta la rueda del ratón con `Ctrl` o clics en los botones de zoom:
     - Aplica matriz de transformación `scale(factor, factor)` sobre `QGraphicsView`.
     - Factor de escalado incremental de 1.15x (acercar) o 1/1.15x (alejar).
     - Centra el zoom sobre el punto actual del cursor para navegación ergonómica.
     - Actualiza la etiqueta de porcentaje de zoom en la barra inferior (ej. "150%").
  3. Modos de ajuste rápido:
     - **Ajustar al Ancho:** Calcula $\text{scale} = \frac{\text{viewport.width} - 40}{\text{page.width}}$.
     - **Ajustar a Página Completa:** Calcula $\text{scale} = \min(\frac{\text{viewport.width}}{\text{page.width}}, \frac{\text{viewport.height}}{\text{page.height}})$.
  4. Proceso de Exportación Aplanada (*Flattening*):
     - `core.editor.save_annotated_pdf()`:
     - Renderiza las anotaciones vectoriales de la escena en un layer PyMuPDF o pixmap transparente.
     - Incrusta las líneas y textos vectoriales directamente en el flujo de contenido de la página `/Contents`.
     - Guarda el documento resultante sin dependencias de fuentes externas.
* **Salidas y Postcondiciones:**
  * Navegación de ultra alta fidelidad visual en pantalla y PDF guardado con anotaciones consolidadas.

## 3. Manejo de Excepciones y Casos Borde
* **Llegada a los límites de zoom (25% o 400%):** Se bloquea la escala adicional y se retroalimenta al usuario impidiendo zooms descontrolados.
* **Pantallas táctiles o touchpads de Windows:** Soporte para gestos de pinza (*pinch-to-zoom*) mediante eventos nativos de gestos Qt.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Ajuste automático al ancho de la ventana):**
  * **GIVEN:** Una ventana redimensionada en cualquier resolución (desde 1024x600).
  * **WHEN:** El usuario presiona el botón "Ajustar al Ancho" en la barra inferior de previsualización.
  * **THEN:** La página se escala de forma que sus márgenes laterales coincidan con los bordes visibles del visor sin barras de desplazamiento horizontal.
* **Escenario 2 (Exportación con dibujo incorporado):**
  * **GIVEN:** Una página con una firma manuscrita y una nota de texto dibujada.
  * **WHEN:** Se pulsa "Guardar copia plana" en la cabecera superior.
  * **THEN:** Se genera un nuevo PDF que al abrirse en visores externos muestra la firma y la nota como parte integral del documento.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.editor.save_annotated_pdf()`, `core.editor.DrawingCanvas.set_zoom_level()`
* Archivos UI / Widgets: `ui.panels.editor_panel.EditorPanel.preview_bar`, `ui.panels.editor_panel.EditorPanel.btn_zoom_in`, `ui.panels.editor_panel.EditorPanel.btn_fit_width`
