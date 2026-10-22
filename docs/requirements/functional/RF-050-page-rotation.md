# RF-050: Rotación Angular Selectiva y Global de Páginas

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-050-PAGE-ROTATION |
| **Módulo / Subsistema** | Panel 5 (Organize Panel) / Core Organizer |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/organize_panel.py`, `core/organizer.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir rotar la orientación de páginas de un documento PDF en incrementos ortogonales de 90° (90°, 180°, 270°), ya sea aplicando la rotación a una página individual seleccionada en la cuadrícula visual, a un subconjunto de páginas pares/impares, o de forma global a la totalidad del pliego documental.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento cargado con miniaturas renderizadas en `OrganizePanel`.
* **Entradas (Payload / Parámetros):**
  * `page_indices: list[int]`: Índices de las páginas a rotar.
  * `angle_delta: int`: Valor de rotación en grados (+90 para horario, -90 para antihorario, o 180).
* **Procesamiento Paso a Paso:**
  1. En la UI, el usuario pulsa el botón de rotar en la tarjeta de miniatura o usa la barra superior ("Rotar Todo").
  2. La miniatura en pantalla rota inmediatamente aplicando transformación de rotación en `QPixmap` para feedback en tiempo real.
  3. En `core.organizer.rotate_pages(input_path, output_path, rotations_dict)`:
     - Abre `doc = fitz.open(input_path)`.
     - Para cada índice de página $i$:
       - Consulta la rotación actual: `current_rot = doc[i].rotation`.
       - Calcula la nueva rotación normalizada: `new_rot = (current_rot + delta) % 360`.
       - Aplica el atributo al diccionario de la página: `doc[i].set_rotation(new_rot)`.
     - Guarda el documento: `doc.save(output_path, deflate=True)`.
     - Cierra `doc`.
* **Salidas y Postcondiciones:**
  * Archivo PDF actualizado donde el visor reconoce la nueva orientación sin rasterización.

## 3. Manejo de Excepciones y Casos Borde
* **Páginas con dimensiones no homogéneas (mezcla de A4 vertical y A3 apaisado):** La rotación respeta los MediaBox y CropBox individuales sin alterar la escala del contenido vectorial.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Rotación de página individual a la derecha):**
  * **GIVEN:** La página 2 de un documento está orientada verticalmente (0°).
  * **WHEN:** El usuario hace clic en el botón de giro horario (+90°).
  * **THEN:** La página 2 adquiere `/Rotate 90` y se visualiza apaisada en el lector.
* **Escenario 2 (Rotación global completa de 180°):**
  * **GIVEN:** Un documento de 10 páginas escaneado al revés.
  * **WHEN:** Se selecciona "Girar Todo 180°" y se guarda.
  * **THEN:** Todas las 10 páginas se enderezan 180° en una sola operación.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.organizer.rotate_pages()`
* Archivos UI / Widgets: `ui.panels.organize_panel.OrganizePanel._rotate_selected()`, `ui.panels.organize_panel.PageThumbnailCard`
