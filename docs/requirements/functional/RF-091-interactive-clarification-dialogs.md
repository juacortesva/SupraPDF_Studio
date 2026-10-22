# RF-091: Detección de Parámetros Faltantes y Diálogos Clarificadores Interactivos

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-091-INTERACTIVE-CLARIFICATION-DIALOGS |
| **Módulo / Subsistema** | Panel 9 (AI Assistant) / Core NLU Agent |
| **Tipo de Requisito** | Funcional / Diálogo Conversacional |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/ai_chat_panel.py`, `core/nlu_agent.py`, `core/nlu_engine.py` |

## 1. Declaración del Requerimiento
El sistema DEBE detectar de forma proactiva cuándo una instrucción de usuario requiere parámetros indispensables para su ejecución (por ejemplo, contraseña en cifrado, texto en marca de agua o rangos en división) y, en lugar de fallar o emitir errores técnicos, formular preguntas clarificadoras dentro de la conversación y almacenar el estado conversacional en memoria para completar la tarea una vez provisto el dato.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Conversación activa en el panel del Asistente IA.
* **Entradas (Payload / Parámetros):**
  * Respuesta del usuario al mensaje de clarificación.
  * Contexto de sesión volátil: `session_state.pending_action`.
* **Procesamiento Paso a Paso:**
  1. El usuario envía: *"Ponle contraseña al documento"*.
  2. NLU clasifica `intent="encrypt"`, pero detecta que falta el parámetro obligatorio `password`.
  3. `NLUAgent` activa el estado de espera: `self.pending_intent = {"intent": "encrypt", "waiting_for": "password"}`.
  4. Envía un mensaje interactivo al chat: *"Con gusto protegeré tu documento. Por favor, escribe la contraseña que deseas asignar."*.
  5. En el siguiente turno, el usuario responde: *"MiClave2026"*.
  6. `NLUAgent` comprueba `self.pending_intent`:
     - Asigna el texto a la ranura `password`.
     - Despacha la tarea de cifrado con todos los parámetros completos.
     - Limpia el estado pendiente `pending_intent = None`.
  7. Reporta el éxito de la operación en el chat con tarjeta de descarga del archivo generado.
* **Salidas y Postcondiciones:**
  * Ejecución exitosa de operaciones complejas sin fricción ni necesidad de reiniciar el comando.

## 3. Manejo de Excepciones y Casos Borde
* **El usuario cancela la operación pendiente:** Si el usuario responde *"cancelar"*, *"olvídalo"* o cambia de tema con otra instrucción, el agente aborta la acción pendiente y procesa la nueva solicitud.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Clarificación de texto de marca de agua):**
  * **GIVEN:** El usuario solicita "Añade una marca de agua".
  * **WHEN:** El agente evalúa la solicitud sin texto especificado.
  * **THEN:** El asistente responde preguntando qué texto desea imprimir sobre el documento.
* **Escenario 2 (Resolución del parámetro y ejecución):**
  * **GIVEN:** El asistente está esperando el texto de la marca de agua.
  * **WHEN:** El usuario escribe "CONFIDENCIAL".
  * **THEN:** El sistema procede a estampar "CONFIDENCIAL" en el documento y notifica la finalización.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.nlu_agent.NLUAgent.handle_clarification()`, `core.nlu_agent.SessionContext`
* Archivos UI / Widgets: `ui.panels.ai_chat_panel.AIChatPanel._render_agent_message()`
