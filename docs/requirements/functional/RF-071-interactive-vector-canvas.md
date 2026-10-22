# RF-071: Lienzo Gráfico Interactivo de Anotación Vectorial

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-071-INTERACTIVE-VECTOR-CANVAS |
| **Módulo / Subsistema** | Panel 7 (Editor & Visor) / Core Editor |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/editor_panel.py`, `core/editor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE proveer en el editor visual un lienzo interactivo basado en `QGraphicsScene` y `QGraphicsView` que permita a los usuarios dibujar trazos libres con suavizado de curvas, insertar formas geométricas vectoriales (rectángulos, círculos, líneas y flechas), agregar cajas de texto con selección tipográfica y utilizar una herramienta de borrado interactivo sobre la página visualizada.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento cargado con al menos una página renderizada como fondo en la escena.
* **Entradas (Payload / Parámetros):**
  * Herramienta activa: `["select", "pen", "rect", "circle", "arrow", "text", "eraser"]`.
  * Parámetros de trazo: `color: QColor`, `stroke_width: int` [1 a 20 px], `fill_color: QColor`.
* **Procesamiento Paso a Paso:**
  1. `DrawingScene` captura eventos de ratón (`mousePressEvent`, `mouseMoveEvent`, `mouseReleaseEvent`).
  2. Si la herramienta es "pen" (lápiz):
     - Construye un `QPainterPath` con suavizado Bézier cuadrático mientras el usuario arrastra el cursor.
     - Instancia un `QGraphicsPathItem` con `QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)`.
  3. Si la herramienta es "rect" o "circle":
     - Muestra un rectángulo elástico durante el arrastre y consolida el objeto `QGraphicsRectItem` o `QGraphicsEllipseItem` al soltar el clic.
  4. Si la herramienta es "text":
     - Crea un `QGraphicsTextItem` editable en el punto del clic permitiendo escribir y formatear texto.
  5. Si la herramienta es "eraser":
     - Detecta colisiones mediante `items(event.scenePos())` y elimina los elementos vectoriales tocados.
* **Salidas y Postcondiciones:**
  * Capa de anotaciones vectoriales superpuesta con fidelidad milimétrica sobre la página del PDF.

## 3. Manejo de Excepciones y Casos Borde
* **Acciones de Deshacer/Rehacer (Undo/Redo):** El lienzo implementa una pila de comandos (`QUndoStack`) permitiendo revertir trazos o eliminaciones accidentales con `Ctrl+Z`.
* **Arrastrar fuera del límite de la página:** La escena confina las coordenadas a los límites del rectángulo de la página activa.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Dibujo de anotación de resaltado):**
  * **GIVEN:** La herramienta de rectángulo con color amarillo semitransparente seleccionada.
  * **WHEN:** El usuario hace clic y arrastra sobre un párrafo del PDF.
  * **THEN:** Se dibuja un rectángulo perfecto que resalta el párrafo sin tapar el texto subyacente.
* **Escenario 2 (Inserción de nota textual):**
  * **GIVEN:** Se pulsa la herramienta de texto y se hace clic en el margen superior.
  * **WHEN:** Se escribe "Revisado por Auditoría" y se pierde el foco.
  * **THEN:** La nota queda incrustada como elemento vectorial movible e interactivo.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.editor.DrawingCanvas`, `core.editor.PDFEditor`
* Archivos UI / Widgets: `ui.panels.editor_panel.EditorPanel.canvas_view`, `ui.panels.editor_panel.EditorToolBar`
