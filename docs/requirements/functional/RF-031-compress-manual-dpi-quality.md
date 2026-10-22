# RF-031: Control Manual Avanzado de DPI y Calidad de Flujos JPEG

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-031-COMPRESS-MANUAL-DPI-QUALITY |
| **Módulo / Subsistema** | Panel 3 (Compress Panel) / Core Compressor |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Could Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/compress_panel.py`, `core/compressor.py` |

## 1. Declaración del Requerimiento
El sistema DEBE proveer una modalidad de compresión personalizada donde usuarios avanzados puedan controlar de forma granular y paramétrica la resolución máxima de imágenes (DPI entre 72 y 300), el factor de calidad de cuantización JPEG (10% a 100%) y la opción de descartar o preservar metadatos de cámara/dispositivo EXIF.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Modo de ajuste manual seleccionado en el panel.
* **Entradas (Payload / Parámetros):**
  * `target_dpi: int`: Rango [72, 300] controlado por `QSlider` y `QSpinBox`.
  * `jpeg_quality: int`: Rango [10, 100] controlado por `QSlider`.
  * `strip_metadata: bool`: Checkbox para sanitizar diccionarios XMP.
* **Procesamiento Paso a Paso:**
  1. El usuario ajusta los deslizadores; la interfaz actualiza etiquetas dinámicas de estimación.
  2. Al ordenar la compresión:
     - `core.compressor.compress_custom(input_path, output_path, dpi=target_dpi, quality=jpeg_quality, strip_meta=strip_metadata)`.
     - PyMuPDF identifica cada objeto de tipo `/XObject` con `/Subtype /Image`.
     - Calcula resolución actual: $	ext{DPI} = rac{	ext{width\_px}}{	ext{width\_pt}} 	imes 72$.
     - Si $	ext{DPI} > target\_dpi$, reescala la imagen usando interpolación bicúbica de Pillow.
     - Recomprime el buffer en formato JPEG con el parámetro de calidad seleccionado.
     - Si `strip_meta` está activo, elimina `/Metadata` del stream del objeto.
     - Escribe el nuevo stream reemplazando el objeto en el documento destino.
* **Salidas y Postcondiciones:**
  * Archivo PDF comprimido con parámetros calibrados exactamente a la preferencia del operador.

## 3. Manejo de Excepciones y Casos Borde
* **Imágenes en espacio de color CMYK o escala de grises:** Pillow y PyMuPDF preservan el modo de color o realizan conversión adecuada a RGB/L evitando inversiones de color.
* **Imágenes con máscaras alfa o canal transparente:** Se preserva el diccionario `/SMask` para evitar fondos negros indeseados en logotipos y firmas.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Re-muestreo a 96 DPI para visualización en pantalla):**
  * **GIVEN:** Un manual técnico con diagramas a 300 DPI.
  * **WHEN:** El usuario establece el slider de DPI en 96 y calidad en 70%.
  * **THEN:** Las imágenes del PDF resultante son re-muestreadas a un máximo de 96 DPI sin alterar las dimensiones físicas del layout.
* **Escenario 2 (Sincronización bidireccional Slider y SpinBox):**
  * **GIVEN:** El usuario edita el valor numérico en el SpinBox a "120".
  * **WHEN:** Se emite la señal `valueChanged`.
  * **THEN:** El Slider correspondiente se mueve a la posición 120 instantáneamente.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.compressor.compress_custom()`
* Archivos UI / Widgets: `ui.panels.compress_panel.CompressPanel.sld_dpi`, `ui.panels.compress_panel.CompressPanel.sld_quality`
