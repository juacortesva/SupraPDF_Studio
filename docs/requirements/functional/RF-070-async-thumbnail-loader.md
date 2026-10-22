# RF-070: Renderizado Asíncrono de Miniaturas en Hilo Secundario (ThumbnailLoaderThread)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-070-ASYNC-THUMBNAIL-LOADER |
| **Módulo / Subsistema** | Panel 7 (Editor & Visor) / Core Editor |
| **Tipo de Requisito** | Funcional / Rendimiento UI |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/editor_panel.py`, `core/editor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE generar y renderizar las miniaturas (*thumbnails*) de todas las páginas de un documento PDF de forma completamente asíncrona mediante un hilo secundario dedicado (`ThumbnailLoaderThread` derivado de `QThread`), emitiendo señales progresivas conforme cada miniatura esté disponible para no bloquear el bucle de eventos principal de la interfaz gráfica durante la carga de documentos pesados.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF cargado en el Editor o en el Organizador.
* **Entradas (Payload / Parámetros):**
  * `pdf_path: str`: Ruta al documento.
  * `target_width: int`: Ancho objetivo de la miniatura en píxeles (predeterminado 160 px).
* **Procesamiento Paso a Paso:**
  1. `EditorPanel` instancia `thread = ThumbnailLoaderThread(pdf_path, width=160)`.
  2. Conecta la señal `thread.thumbnail_ready.connect(self._on_thumbnail_received)`.
  3. En `ThumbnailLoaderThread.run()`:
     - Abre una instancia aislada del documento: `doc = fitz.open(pdf_path)`.
     - Itera sobre cada página $i \in [0 \dots len(doc) - 1]$:
       - Si se solicita interrupción (`self.isInterruptionRequested()`), aborta de inmediato.
       - Calcula la matriz de escala según el ancho deseado: `scale = target_width / page.rect.width`.
       - Renderiza el pixmap ligero: `pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)`.
       - Transforma el buffer en `QImage` y posteriormente en `QPixmap`.
       - Emite la señal: `self.thumbnail_ready.emit(i, pixmap)`.
     - Cierra `doc` y emite `finished`.
  4. La UI inserta la miniatura en el panel lateral de navegación conforme llega cada señal.
* **Salidas y Postcondiciones:**
  * Barra lateral de miniaturas poblada progresivamente sin congelamiento visual ni caídas de fotogramas.

## 3. Manejo de Excepciones y Casos Borde
* **El usuario cambia de documento o cierra el panel mientras el hilo está renderizando:** La UI llama a `thread.requestInterruption()` y espera su terminación (`wait()`), liberando los recursos de inmediato.
* **Documento con cientos de páginas:** El hilo procesa secuencialmente sin saturar la cola de eventos de Qt.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Carga fluida de documento de 80 páginas):**
  * **GIVEN:** El usuario abre un PDF de 80 páginas en el Editor.
  * **WHEN:** Se inicia el renderizado de miniaturas.
  * **THEN:** La interfaz principal responde inmediatamente al ratón mientras las miniaturas van apareciendo progresivamente de arriba a abajo.
* **Escenario 2 (Cancelación limpia al cerrar):**
  * **GIVEN:** El hilo se encuentra en la página 15 de 200.
  * **WHEN:** El usuario cambia de panel.
  * **THEN:** El hilo se detiene limpiamente en menos de 100 ms sin emitir excepciones de memoria.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.editor.ThumbnailLoaderThread`
* Archivos UI / Widgets: `ui.panels.editor_panel.EditorPanel._start_thumbnail_loading()`
