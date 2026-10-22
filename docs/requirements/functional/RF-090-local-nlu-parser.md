# RF-090: Motor Determinista de Comprensión de Intenciones NLU 100% Offline

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-090-LOCAL-NLU-PARSER |
| **Módulo / Subsistema** | Panel 9 (AI Assistant) / Core NLU Engine |
| **Tipo de Requisito** | Funcional / Inteligencia Local |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/ai_chat_panel.py`, `core/nlu_engine.py`, `core/nlu_agent.py` |

## 1. Declaración del Requerimiento
El sistema DEBE procesar instrucciones en lenguaje natural en los 6 idiomas oficiales (Español, Inglés, Francés, Portugués, Chino y Ruso) de forma 100% desconectada y determinista, identificando la intención operativa canónica (`merge`, `split`, `compress`, `encrypt`, `decrypt`, `watermark`, `page_number`, `repair`, `convert`, `summarize`, `inspect`) y extrayendo los parámetros asociados con tolerancia a erratas ortográficas mediante distancia de edición Levenshtein.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Motor NLU inicializado con sus gramáticas y diccionarios léxicos cargados en memoria.
* **Entradas (Payload / Parámetros):**
  * `user_prompt: str`: Texto ingresado en la barra de chat.
  * `session_context: dict`: Archivos actualmente seleccionados en la sesión.
* **Procesamiento Paso a Paso:**
  1. `LocalNLUEngine.parse(prompt)`:
     - Normaliza el texto: minúsculas, eliminación de signos de puntuación no semánticos y reducción de espacios.
     - Tokeniza en palabras clave y n-gramas.
  2. Búsqueda de coincidencia de patrones y scoring semántico:
     - Compara contra los conjuntos léxicos de cada intención para los 6 idiomas.
     - Aplica distancia de Levenshtein para palabras con distancia de edición $\le 2$ (ej. "conprimir" -> "comprimir", "merg" -> "merge").
     - Asigna un puntaje de confianza $\in [0.0, 1.0]$ a cada intención candidata.
  3. Extracción de entidades y ranuras (*slot filling*):
     - Expresiones regulares para rangos de página (ej. `"de la 3 a la 8"`, `"páginas 1, 5, 9"`).
     - Extracción de contraseñas (ej. `"clave '1234'"`, `"password secret"`).
     - Extracción de textos de marca de agua entre comillas o tras preposiciones.
     - Parámetros de calidad o nivel de compresión (alta, media, extrema).
  4. Retorna un objeto estructurado `NLUIntent(intent_type, confidence, slots, requires_clarification)`.
* **Salidas y Postcondiciones:**
  * Plan de acción formal listo para ejecución o para disparo de diálogo clarificador.

## 3. Manejo de Excepciones y Casos Borde
* **Instrucción ambigua o no relacionada:** Si la confianza es menor a 0.40, el asistente responde con un mensaje cordial de ayuda sugiriendo comandos válidos.
* **Mezcla de idiomas (Spanglish/Code-switching):** Los diccionarios están integrados permitiendo detectar instrucciones híbridas como *"haz un merge de estos files"*.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Identificación con errata ortográfica):**
  * **GIVEN:** El usuario escribe "por favor conprime este reporte en calidá extrema".
  * **WHEN:** Se procesa la cadena con el motor NLU.
  * **THEN:** Se clasifica como `intent="compress"` con `slots={"preset": "extreme"}` y confianza > 0.85.
* **Escenario 2 (Extracción de parámetros de rango en español):**
  * **GIVEN:** El usuario escribe "separa de la página 5 a la 12".
  * **WHEN:** Se analiza la entrada.
  * **THEN:** Se detecta `intent="split"` con `slots={"range": "5-12"}`.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.nlu_engine.LocalNLUEngine.parse()`, `core.nlu_agent.NLUAgent.process_instruction()`
* Archivos UI / Widgets: `ui.panels.ai_chat_panel.AIChatPanel._on_send_message()`
