# RF-043: Reconstrucción Profunda de Tablas XRef y Rescate de PDFs Corruptos

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-043-XREF-STRUCTURAL-REPAIR |
| **Módulo / Subsistema** | Panel 4 (Security Panel) / Core PDF Repair |
| **Tipo de Requisito** | Funcional / Resiliencia |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/security_panel.py`, `core/pdf_repair.py`, `core/worker.py` |

## 1. Declaración del Requerimiento
El sistema DEBE diagnosticar, sanear y reconstruir documentos PDF que presenten corrupción estructural, tablas de referencias cruzadas (XRef) incompletas o corruptas, streams de compresión mal cerrados o punteros de catálogo rotos, utilizando algoritmos de rescate en dos etapas (`pikepdf/qpdf` y fallback a `PyMuPDF recovery mode`), permitiendo recuperar la legibilidad de documentos dañados.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Archivo en disco con bytes de encabezado PDF presentes (`%PDF-`).
* **Entradas (Payload / Parámetros):**
  * `input_path: str`: Ruta al archivo corrupto.
  * `output_path: str`: Ruta de destino para el archivo saneado.
* **Procesamiento Paso a Paso:**
  1. `core.pdf_repair.repair_pdf()` inicia la **Etapa 1 (pikepdf / QPDF Low-Level Rebuild)**:
     - Intenta abrir el archivo mediante `pikepdf.Pdf.open(input_path, recover_mode=True)`.
     - Reconstruye la jerarquía de páginas `/Pages` y regenera la tabla `/XRef`.
     - Guarda el archivo forzando reconstrucción física de offsets: `pdf.save(output_path, fix_metadata_version=True)`.
     - Si la etapa 1 tiene éxito, valida el archivo resultante y retorna éxito.
  2. Si la Etapa 1 falla con excepción estructural, inicia la **Etapa 2 (PyMuPDF Scavenger Recovery)**:
     - Abre el documento con bandera de recuperación de flujos: `doc = fitz.open(input_path)`.
     - Crea un documento nuevo y transfiere todas las páginas legibles no dañadas.
     - Guarda con recolección profunda: `doc.save(output_path, garbage=4, clean=True, deflate=True)`.
     - Cierra handles.
  3. Genera un reporte forense indicando el número de páginas rescatadas y los problemas subsanados.
* **Salidas y Postcondiciones:**
  * Documento PDF funcional que cumple con la especificación ISO 32000.

## 3. Manejo de Excepciones y Casos Borde
* **El archivo está completamente destruido (0 bytes o sin cabecera PDF):** El motor reporta con código de error descriptivo indicando que el archivo no contiene datos estructurados recuperables.
* **PDF protegido con contraseña cuyo encabezado está corrupto:** El sistema solicita la clave antes de intentar el rescate de streams.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Reparación de PDF con tabla XRef truncada):**
  * **GIVEN:** Un documento PDF descargado parcialmente que falla al abrirse en Adobe Acrobat con error 14.
  * **WHEN:** Se procesa con la herramienta de Reparación.
  * **THEN:** La tabla XRef es reconstruida íntegramente y el archivo se abre normalmente en cualquier visor.
* **Escenario 2 (Fallback a recuperación scavenger):**
  * **GIVEN:** Un documento con un stream corrupto en la página 3 que detiene a pikepdf.
  * **WHEN:** Falla la Etapa 1 y se activa la Etapa 2.
  * **THEN:** PyMuPDF sanea el stream defectuoso, rescata las páginas restantes y guarda un archivo estable.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.pdf_repair.repair_pdf()`
* Archivos UI / Widgets: `ui.panels.security_panel.SecurityPanel._start_repair()`
