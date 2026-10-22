# RF-061: Ensamblado y Empaquetado de Imágenes a Documento PDF

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-061-IMAGES-TO-PDF |
| **Módulo / Subsistema** | Panel 6 (Convert Panel) / Core Converter |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/convert_panel.py`, `core/converter.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir a los usuarios agrupar y convertir múltiples archivos de imagen rasterizada en formatos PNG, JPG, JPEG, BMP y WebP en un único documento PDF multipágina o en PDFs independientes de una página, ajustando automáticamente la escala al formato de papel estándar (Carta o A4) o respetando la resolución nativa de cada imagen.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Uno o más archivos de imagen válidos cargados en la cola de conversión.
* **Entradas (Payload / Parámetros):**
  * `image_paths: list[str]`: Lista de rutas a las imágenes.
  * `fit_to_page: bool`: Ajustar al tamaño de página estándar (Letter/A4).
  * `page_orientation: str`: "auto" (detecta según aspecto ancho/alto), "portrait" o "landscape".
* **Procesamiento Paso a Paso:**
  1. `core.converter.images_to_pdf()` instancia un documento nuevo: `doc = fitz.open()`.
  2. Para cada ruta de imagen:
     - Abre la imagen con Pillow o `fitz.Pixmap` para determinar dimensiones en píxeles y espacio de color.
     - Si `fit_to_page` está activo:
       - Define rectángulo estándar (ej. Carta: 612 $	imes$ 792 pt).
       - Si el ancho es mayor que el alto y `orientation == "auto"`, rota el rectángulo a 792 $	imes$ 612 pt.
       - Crea una página nueva: `page = doc.new_page(width=rect.width, height=rect.height)`.
       - Inserta la imagen escalada preservando la relación de aspecto: `page.insert_image(rect, filename=img_path, keep_proportion=True)`.
     - Si `fit_to_page` es `False`:
       - Convierte píxeles a puntos tipográficos ($pt = px 	imes rac{72}{	ext{DPI}}$).
       - Crea una página a medida exacta del lienzo de la imagen.
  3. Guarda con compresión Deflate: `doc.save(output_path, garbage=3, deflate=True)`.
  4. Cierra `doc`.
* **Salidas y Postcondiciones:**
  * Documento PDF multipágina donde cada página contiene una de las imágenes procesadas.

## 3. Manejo de Excepciones y Casos Borde
* **Imagen con canal alfa transparente (PNG):** Se preserva el canal alfa o se aplana contra un fondo blanco limpio para evitar artefactos oscuros.
* **Imagen corrupta o con formato no reconocido:** Se omite el archivo inválido, se procesan los restantes y se notifica la omisión al usuario.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Conversión de 10 fotos de recibos a PDF Carta):**
  * **GIVEN:** Diez archivos JPG de diferentes resoluciones.
  * **WHEN:** Se ensamblan a PDF con ajuste a tamaño Carta.
  * **THEN:** Se genera un único archivo PDF de 10 páginas uniformes donde cada imagen queda centrada y ajustada a los márgenes.
* **Escenario 2 (Imagen panorámica con orientación automática):**
  * **GIVEN:** Una imagen de resolución 4000x2000 (apaisada).
  * **WHEN:** Se convierte con orientación automática.
  * **THEN:** La página correspondiente en el PDF se crea con orientación horizontal (Landscape) evitando recortes.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.converter.images_to_pdf()`
* Archivos UI / Widgets: `ui.panels.convert_panel.ConvertPanel._convert_images()`
