# RF-052: Foliado y Numeración Paramétrica de Expedientes (Bates Numbering)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-052-PARAMETRIC-BATES-NUMBERING |
| **Módulo / Subsistema** | Panel 5 (Organize Panel) / Core Page Numberer |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/organize_panel.py`, `core/page_numberer.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir estampar números de página dinámicos y foliado institucional sobre documentos PDF existentes, con control paramétrico sobre 6 cuadrantes de ubicación (Superior/Inferior $	imes$ Izquierda/Centro/Derecha), selección de tipografía, tamaño en puntos, color hexadecimal, márgenes de sangrado y plantillas de formato dinámico (`"Página {n} de {total}"`, `"{n}/{total}"`, `"Folio: {n}"`), con opción de omitir la primera página de portada.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF válido cargado.
* **Entradas (Payload / Parámetros):**
  * `position: str`: Uno de `["bottom_right", "bottom_center", "bottom_left", "top_right", "top_center", "top_left"]`.
  * `template: str`: Cadena de plantilla que contenga `{n}` y opcionalmente `{total}`.
  * `font_name: str`: `helv`, `times`, o `couri`.
  * `font_size: int`: Tamaño [8 a 16 pt].
  * `color: tuple[float, float, float]`: Tupla RGB normalizada.
  * `margin: float`: Margen de separación desde el borde de página (predeterminado 36 pt / 0.5 pulgada).
  * `skip_first: bool`: Booleano para no foliar la carátula.
* **Procesamiento Paso a Paso:**
  1. `core.page_numberer.add_page_numbers()` abre el documento con PyMuPDF.
  2. Determina el total de páginas `total = len(doc)`.
  3. Itera para cada página $i \in [0 \dots total - 1]$:
     - Si $i == 0$ y `skip_first` es `True`, omite el estampado.
     - Calcula el número actual a imprimir: $n = i + 1$ (o $i$ si la primera fue omitida según configuración).
     - Resuelve la plantilla: `text = template.format(n=n, total=total)`.
     - Obtiene las dimensiones de la página actual: `rect = doc[i].rect`.
     - Calcula las coordenadas $(x, y)$ según el cuadrante seleccionado y el margen.
     - Inserta el texto con PyMuPDF:
       `doc[i].insert_text(point, text, fontsize=font_size, fontname=font_name, color=color)`.
  4. Guarda el documento con compactación de flujos.
* **Salidas y Postcondiciones:**
  * Documento PDF foliado con numeración uniforme de alta precisión tipográfica.

## 3. Manejo de Excepciones y Casos Borde
* **Plantilla malformada sin clave {n}:** El motor valida la plantilla; si no contiene `{n}`, concatena automáticamente el número al final de la cadena.
* **Páginas con dimensiones mixtas:** El cálculo de coordenadas se realiza página por página sobre el rectángulo real (`page.rect`), garantizando alineación consistente independientemente del tamaño del papel.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Foliado inferior derecho formal con omisión de portada):**
  * **GIVEN:** Un informe corporativo de 20 páginas con portada.
  * **WHEN:** Se selecciona la plantilla "Página {n} de {total}", cuadrante inferior derecho y "Omitir primera página".
  * **THEN:** La página 1 queda limpia sin foliado y las páginas 2 a 20 muestran "Página 2 de 20" hasta "Página 20 de 20" alineadas a 36 pt del borde.
* **Escenario 2 (Foliado judicial con prefijo Folio):**
  * **GIVEN:** Un expediente legal.
  * **WHEN:** Se usa la plantilla "Folio: {n}" en cuadrante superior derecho.
  * **THEN:** Cada página se marca en la esquina superior derecha con su número de folio correlativo.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.page_numberer.add_page_numbers()`
* Archivos UI / Widgets: `ui.panels.organize_panel.OrganizePanel._show_numbering_dialog()`, `ui.panels.organize_panel.PageNumberDialog`
