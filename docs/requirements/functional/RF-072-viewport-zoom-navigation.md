# RF-072: Navegación por Lienzo con Zoom Suave y Exportación Aplanada

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-072-VIEWPORT-ZOOM-NAVIGATION |
| **Módulo / Subsistema** | Panel 7 (Editor & Visor) / Core Editor |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/editor_panel.py`, `core/editor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios navegar por el documento visualizado mediante controles de zoom suave con rango continuo de 25% a 400%, modos de ajuste automático a la ventana ("Ajustar al Ancho" y "Ajustar a Página Completa"), navegación fluida por paneo con rueda del ratón o tecla espacio, y exportar la composición aplanada (*flattening*) integrando las anotaciones sobre el PDF final.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento abierto en el visor del Editor.
* **Entradas (Payload / Parámetros):**
  * Evento de rueda con tecla Ctrl (`QWheelEvent.angleDelta()`).
  * Nivel de zoom porcentual [25% a 400%].
* **Procesamiento Paso a Paso:**
  1. `EditorPanel` intercepta la rueda del ratón con `Ctrl`:
     - Aplica matriz de transformación `scale(factor, factor)` sobre `QGraphicsView`.
     - Factor de escalado incremental de 1.15x (acercar) o 1/1.15x (alejar).
     - Centra el zoom sobre el punto actual del cursor para navegación ergonómica.
     - Actualiza la etiqueta de porcentaje de zoom en la barra inferior (ej. "150%").
  2. Modos de ajuste rápido:
     - **Ajustar al Ancho:** Calcula $	ext{scale} = rac{	ext{viewport.width} - 40}{	ext{page.width}}$.
     - **Ajustar a Página Completa:** Calcula $	ext{scale} = \min(rac{	ext{viewport.width}}{	ext{page.width}}, rac{	ext{viewport.height}}{	ext{page.height}})$.
  3. Proceso de Exportación Aplanada (*Flattening*):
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
  * **GIVEN:** Una ventana redimensionada a pantalla completa.
  * **WHEN:** El usuario presiona el botón "Ajustar al Ancho".
  * **THEN:** La página se escala de forma que sus márgenes laterales coincidan con los bordes visibles del visor sin barras de desplazamiento horizontal.
* **Escenario 2 (Exportación con dibujo incorporado):**
  * **GIVEN:** Una página con una firma manuscrita y una nota de texto dibujada.
  * **WHEN:** Se pulsa "Guardar copia aplanada".
  * **THEN:** Se genera un nuevo PDF que al abrirse en visores externos como Chrome o Acrobat muestra la firma y la nota como parte integral del pliego.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.editor.save_annotated_pdf()`, `core.editor.DrawingCanvas.set_zoom_level()`
* Archivos UI / Widgets: `ui.panels.editor_panel.EditorPanel.btn_zoom_in`, `ui.panels.editor_panel.EditorPanel.btn_fit_width`
