# RF-092: Auditoría Forense Documental y Detección de Microtexto Oculto

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-092-PDF-FORENSIC-INSPECTOR |
| **Módulo / Subsistema** | Panel 9 (AI Assistant) / Core PDF Inspector |
| **Tipo de Requisito** | Funcional / Forense & Seguridad |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/ai_chat_panel.py`, `core/pdf_inspector.py` |

## 1. Declaración del Requerimiento
El sistema DEBE incluir un motor de auditoría e inspección forense documental que analice el documento PDF en busca de microtexto oculto (texto con tamaño de fuente menor a 2 pt o con color idéntico al fondo), texto fuera de los márgenes visibles de la página, diccionarios de metadatos ocultos con información sensible del autor o empresa, y redundancia de párrafos idénticos pegados sucesivamente.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Documento PDF accesible en el Asistente IA.
* **Entradas (Payload / Parámetros):**
  * Comando del usuario: *"analiza este documento"*, *"inspección forense"*, o botón de auditoría.
  * `input_path: str`: Ruta al PDF.
* **Procesamiento Paso a Paso:**
  1. `core.pdf_inspector.inspect_document(path)`:
     - Abre el documento con PyMuPDF.
     - Inspecciona metadatos `/Info` y `/Metadata`: extrae autor, creador, software productor y fechas.
     - Analiza cada página extrayendo spans de texto (`page.get_text("rawdict")`):
       - Detecta microtexto: si `span["size"] < 2.0` pt, marca hallazgo de riesgo.
       - Detecta texto oculto: si el color del texto coincide con el fondo o tiene opacidad 0.
       - Detecta coordenadas fuera de `page.rect` (texto invisible que no sale en impresión pero es indexable).
     - Evalúa hashes de párrafos consecutivos para detectar copiado y pegado masivo redundante.
  2. Compila un informe estructurado con nivel de riesgo (Bajo, Medio, Alto).
  3. Despliega en el chat un reporte visual con badges de alerta y recomendaciones de saneamiento.
* **Salidas y Postcondiciones:**
  * Diagnóstico forense detallado sin transmitir metadatos a servidores externos.

## 3. Manejo de Excepciones y Casos Borde
* **Documento protegido contra lectura:** Solicita la contraseña para realizar la inspección.
* **Documento de gran extensión (>1000 páginas):** Realiza muestreo estadístico o procesa con barra de progreso para evitar pausas en la UI.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Detección de microtexto sospechoso):**
  * **GIVEN:** Un documento que contiene un prompt oculto en fuente de 0.5 pt para saltar filtros.
  * **WHEN:** Se ejecuta la inspección forense.
  * **THEN:** El informe reporta una alerta de riesgo Alto señalando la página exacta y el texto oculto detectado.
* **Escenario 2 (Documento limpio de metadatos):**
  * **GIVEN:** Un documento saneado previamente.
  * **WHEN:** Se inspecciona.
  * **THEN:** El informe muestra riesgo Bajo con confirmación de ausencia de texto oculto.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.pdf_inspector.inspect_document()`, `core.pdf_inspector.ForensicReport`
* Archivos UI / Widgets: `ui.panels.ai_chat_panel.AIChatPanel._display_forensic_report()`
