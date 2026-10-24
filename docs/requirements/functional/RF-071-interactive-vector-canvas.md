# RF-071: Lienzo Gráfico Interactivo de Anotación Vectorial y Layout Responsivo

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-071-INTERACTIVE-VECTOR-CANVAS |
| **Módulo / Subsistema** | Panel 7 (Editor & Visor) / Core Editor |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado (v1.0.3 Verdant) |
| **Componentes Relacionados** | `ui/panels/editor_panel.py`, `core/editor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE proveer en el editor visual un lienzo interactivo basado en `QGraphicsScene` y `QGraphicsView` que permita a los usuarios dibujar trazos libres con suavizado de curvas, insertar formas geométricas vectoriales (rectángulos, círculos, líneas y flechas), agregar cajas de texto con selección tipográfica y utilizar una herramienta de borrado interactivo sobre la página visualizada, estructurado sobre una arquitectura desacoplada y responsiva (`ResponsiveStackedWidget`) que garantice su visualización sin desbordes horizontales ni recortes en pantallas de portátiles (1024x600, 1280x720, 1366x768 a 100%, 125% y 150% DPI).

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento cargado con al menos una página renderizada como fondo en la escena.
* **Entradas (Payload / Parámetros):**
  * Herramienta activa: `["select", "pen", "rect", "circle", "arrow", "text", "eraser"]`.
  * Parámetros de trazo: `color: QColor`, `stroke_width: int` [1 a 20 px], `fill_color: QColor`.
* **Procesamiento Paso a Paso:**
  1. `ResponsiveStackedWidget` conmuta dinámicamente entre `empty_view` y `editor_view`:
     - Sobrescribe `minimumSizeHint()` y `sizeHint()` para aislar los límites de cada vista: la vista de bienvenida reporta su propio ancho elástico (~105 px) sin heredar el ancho de la vista de edición.
     - En la vista de edición activa, distribuye el espacio horizontal en tres columnas elásticas: barra de herramientas izquierda compactada (mínimo 130 px), panel de propiedades derecho (mínimo 235 px) y canvas central adaptable (mínimo 340 px), totalizando un ancho mínimo contenido de 709 px.
  2. `DrawingScene` captura eventos de ratón (`mousePressEvent`, `mouseMoveEvent`, `mouseReleaseEvent`).
  3. Si la herramienta es "pen" (lápiz):
     - Construye un `QPainterPath` con suavizado Bézier cuadrático mientras el usuario arrastra el cursor.
     - Instancia un `QGraphicsPathItem` con `QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)`.
  4. Si la herramienta es "rect" o "circle":
     - Muestra un rectángulo elástico durante el arrastre y consolida el objeto `QGraphicsRectItem` o `QGraphicsEllipseItem` al soltar el clic.
  5. Si la herramienta es "text":
     - Crea un `QGraphicsTextItem` editable en el punto del clic permitiendo escribir y formatear texto.
  6. Si la herramienta es "eraser":
     - Detecta colisiones mediante `items(event.scenePos())` y elimina los elementos vectoriales tocados.
* **Salidas y Postcondiciones:**
  * Capa de anotaciones vectoriales superpuesta con fidelidad milimétrica sobre la página del PDF, adaptada fluidamente al ancho útil del monitor.

## 3. Manejo de Excepciones y Casos Borde
* **Pantallas de Portátil y Ventanas Compactas (Resolución útil &lt; 1280 px):** La arquitectura de columnas y `ResponsiveStackedWidget` previene desbordes horizontales o botones truncados en la cabecera.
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
* **Escenario 3 (Adaptabilidad en resoluciones compactas de portátil):**
  * **GIVEN:** La aplicación se ejecuta en una resolución útil de 1024 a 1280 px de ancho.
  * **WHEN:** El usuario carga un PDF y activa el Editor Visual.
  * **THEN:** Todos los controles de la barra de herramientas, panel de propiedades, botones de acción superior y barra inferior se muestran íntegramente visibles con 0 píxeles de desborde horizontal.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.editor.DrawingCanvas`, `core.editor.PDFEditor`
* Archivos UI / Widgets: `ui.panels.editor_panel.ResponsiveStackedWidget`, `ui.panels.editor_panel.EditorPanel`, `ui.panels.editor_panel.EditorToolBar`
