# RF-042: Estampado Vectorial de Marcas de Agua Paramétricas

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-042-WATERMARK-OVERLAY |
| **Módulo / Subsistema** | Panel 4 (Security Panel) / Core Watermark Engine |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/security_panel.py`, `core/watermark_engine.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir estampar sellos de marca de agua textuales vectoriales sobre documentos PDF existentes, con control paramétrico sobre el texto, tipografía, tamaño en puntos, ángulo de rotación rotacional (-90° a +90°), nivel de opacidad alfa (0.05 a 1.0) y posición de capa (sobrepuesta por encima del contenido o subyacente de fondo).

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF cargado en el módulo de marcas de agua.
  * Cadena de texto no vacía (ej. "CONFIDENCIAL", "COPIA NO CONTROLADA").
* **Entradas (Payload / Parámetros):**
  * `watermark_text: str`: Texto a estampar.
  * `font_size: int`: Tamaño de letra [12 - 96 pt].
  * `rotation: float`: Ángulo de rotación en grados (predeterminado 45.0°).
  * `opacity: float`: Transparencia alfa [0.1 a 1.0] (predeterminado 0.3).
  * `color: tuple[float, float, float]`: Tupla RGB normalizada [0.0 - 1.0].
  * `overlay: bool`: `True` para capa frontal, `False` para fondo.
* **Procesamiento Paso a Paso:**
  1. `core.watermark_engine.apply_text_watermark()` abre `doc = fitz.open(input_path)`.
  2. Itera sobre cada página del documento:
     - Obtiene las dimensiones del rectángulo de la página: `rect = page.rect`.
     - Calcula el punto central: `center_point = fitz.Point(rect.width / 2, rect.height / 2)`.
     - Inserta el texto rotado utilizando primitivas vectoriales de PyMuPDF:
       `page.insert_text(center_point, watermark_text, fontsize=font_size, rotate=rotation, color=color, fill_opacity=opacity, overlay=overlay, align=fitz.TEXT_ALIGN_CENTER)`.
  3. Guarda el documento aplicando compactación: `doc.save(output_path, garbage=3, deflate=True)`.
  4. Cierra `doc`.
* **Salidas y Postcondiciones:**
  * Documento PDF con el sello estampado uniformemente en todas sus páginas.

## 3. Manejo de Excepciones y Casos Borde
* **Texto con saltos de línea múltiples:** El motor calcula el bounding box multi-línea para preservar el centrado exacto.
* **Páginas con rotación interna preexistente (/Rotate 90/180/270):** El motor compensa la rotación intrínseca de la página para que la marca de agua mantenga el ángulo visual relativo a la orientación de lectura.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Marca diagonal translúcida estándar):**
  * **GIVEN:** Un informe financiero de 8 páginas.
  * **WHEN:** Se configura el texto "BORRADOR" con ángulo de 45° y opacidad 0.25.
  * **THEN:** Todas las páginas muestran el texto centrado en diagonal, permitiendo leer el contenido subyacente sin obstrucción.
* **Escenario 2 (Marca opaca de advertencia):**
  * **GIVEN:** Una factura anulada.
  * **WHEN:** Se estampa "ANULADO" en color rojo con opacidad 0.8 en la capa superior (`overlay=True`).
  * **THEN:** El sello se renderiza de forma prominente por encima de las tablas y textos de la factura.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.watermark_engine.apply_text_watermark()`
* Archivos UI / Widgets: `ui.panels.security_panel.SecurityPanel.txt_watermark`, `ui.panels.security_panel.SecurityPanel.sld_opacity`
