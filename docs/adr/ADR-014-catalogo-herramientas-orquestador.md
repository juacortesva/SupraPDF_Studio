# ADR-014: Arquitectura del Catálogo Unificado de Herramientas (`ToolRegistry`) y Orquestador Multitarea (`ExecutionPlan`)

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-007`  
**Resolución:** Alternativa A (ToolRegistry fuertemente tipado + ExecutionPlan para pipelines multitarea)  
**Requisitos Vinculados:** `F09` (Editor en Asistente), `F12` (Desambiguación), `F13` (ToolRegistry), `F19` (Orquestación), `TEC01` (Arquitectura)  
**Autor:** Arquitecto de Software y Líder Técnico  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, la invocación de herramientas desde el Asistente IA está centralizada en un único bloque monolítico procedural `execute_nlu_action` en [core/nlu_engine.py](file:///c:/Projects/SupraPDF_Studio/core/nlu_engine.py#L1713) de más de 450 líneas. Dicho esquema no valida esquemas tipados de parámetros, acopla la lógica de negocio al retorno de mensajes de chat, dificulta la ejecución automatizada de pruebas unitarias y carece de un mecanismo para encadenar múltiples herramientas en pipelines compuestos (la orquestación actual es un caso específico y rígido para traducción y montaje en hoja carta).

Para la versión 1.1.0 se requiere: (1) Un catálogo central desacoplado de herramientas (`ToolRegistry`) donde cada capacidad del sistema (unir, dividir, comprimir, OCR, traducir, comparar, editar metadatos, etc.) esté formalmente registrada con su esquema de parámetros, tipos de entrada/salida y validación estricta; (2) Un motor de orquestación multitarea que descomponga instrucciones complejas del usuario en un grafo o secuencia de pasos atómicos (`ExecutionPlan`), gestionando archivos temporales intermedios con limpieza garantizada y manejo de fallos parciales con *rollback*.

---

### Alternativas Evaluadas

#### Alternativa A: `ToolRegistry` Tipado con Decorador `@register_tool` + Orquestador de Grafo Acíclico (`ExecutionPlan` DAG)
1. **Descripción técnica:** Creación de `core/tool_registry.py` con una clase singleton `ToolRegistry`. Cada herramienta se define como una función o clase de comando decorada con `@register_tool(id="tool_name", name="...", params_schema={...})`. El orquestador `PipelineOrchestrator` analiza la instrucción compleja, genera un grafo dirigido acíclico (`ExecutionPlan`) con validación de tipos entre la salida del paso $N$ y la entrada del paso $N+1$, reportando progreso paso a paso.
2. **Cómo funcionaría en la app:** Tanto la interfaz gráfica tradicional (botones de paneles) como el Asistente NLU ejecutan exactamente la misma función registrada a través de `tool_registry.execute("merge_pdfs", params)`. Si falla el paso 2 de 4, el orquestador aborta, ejecuta la rutina de limpieza de temporales registrados y emite un `ToolExecutionResult` estructurado.
3. **Ventajas:** Desacoplamiento total; cero duplicación de lógica entre paneles y asistente; validación formal de esquemas (prohíbe alucinaciones o ejecuciones de herramientas con argumentos incompletos); alta testabilidad unitaria de cada herramienta en aislamiento; extensibilidad limpia para futuras versiones.
4. **Desventajas:** Requiere refactorizar las llamadas actuales de `execute_nlu_action` hacia el nuevo registro tipado.
5. **Coste y esfuerzo:** Medio (M). La refactorización es ordenada y no altera la lógica algorítmica de los motores de `core/`.
6. **Impacto en arquitectura:** Muy positivo. Sanea el diseño y profesionaliza la base de código bajo estándares empresariales.
7. **Dependencias y licencias:** Python puro estándar (`dataclasses`, `typing`, `enum`).
8. **Rendimiento:** Ultrarrápido: la resolución en el registro tiene coste $O(1)$ en diccionarios en memoria.
9. **Impacto UX:** El usuario ve en el chat tarjetas de progreso por pasos (*"Paso 1/3: Convirtiendo imágenes... Completado" -> "Paso 2/3: Uniendo con documento X... En progreso"*).
10. **Efecto en instalador:** Cero MiB (código Python puro).
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Bajo, si se acompañan las herramientas refactorizadas de pruebas unitarias completas.
13. **Mantenibilidad:** Máxima. Añadir una nueva herramienta en v1.2.0 solo requerirá registrar una nueva función decorada sin tocar el código del asistente.
14. **Pruebas necesarias:** Pruebas unitarias de validación de esquemas y pruebas de integración de DAGs multietapa con inyección de errores simulados.
15. **Documentación a actualizar:** `docs/architecture/c4_model.md` y nuevo catálogo formal de herramientas en `docs/`.
16. **Viabilidad v1.1.0:** Indispensable y altamente estructurada.

#### Alternativa B: Extensión Lineal del `PipelineManager` Existente con Cola de Tareas
1. **Descripción técnica:** En lugar de crear un subsistema nuevo, expandir la clase `PipelineManager` en `core/pipeline_manager.py` para añadir una cola de ejecución lineal FIFO (`self._task_queue = []`) y un diccionario de funciones de despacho.
2. **Cómo funcionaría en la app:** La instrucción compuesta se descompone en una lista plana de strings y se ejecuta secuencialmente pasando el `active_file_path` de una herramienta a la siguiente.
3. **Ventajas:** Menor esfuerzo de refactorización inicial; reutiliza la señal `file_transferred` existente.
4. **Desventajas:** No soporta ramificaciones (DAG), no valida esquemas de parámetros antes de iniciar, carece de rollback estructurado y perpetúa el acoplamiento procedural.
5. **Coste y esfuerzo:** Bajo (S).
6. **Impacto en arquitectura:** Pobre. Incrementa la deuda técnica al sobrecargar una clase pensada para transferencias de GUI con responsabilidades de orquestación compleja.
7. **Dependencias y licencias:** Python estándar.
8. **Rendimiento:** Similar a la Alternativa A.
9. **Impacto UX:** Menos informativo para el usuario en caso de error a mitad de camino.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Riesgo de estados inconsistentes y archivos temporales huérfanos si una etapa intermedia lanza una excepción no capturada.
13. **Mantenibilidad:** Baja a largo plazo.
14. **Pruebas necesarias:** Pruebas de cola secuencial.
15. **Documentación a actualizar:** `core/pipeline_manager.py`.
16. **Viabilidad v1.1.0:** Rápida, pero técnicamente subóptima.

#### Alternativa C: Patrón Command con Integración Profunda de Señales y Slots Qt (`QActionCommand`)
1. **Descripción técnica:** Implementación del patrón Command de la banda de los cuatro (GoF) donde cada herramienta es una subclase de `QObject` que encapsula `execute()` y `undo()`, comunicándose exclusivamente mediante señales y slots de Qt.
2. **Cómo funcionaría en la app:** Cada comando emite señales `started`, `progress(int)`, `succeeded(dict)` y `failed(str)`, coordinadas por un `MacroCommandInvoker`.
3. **Ventajas:** Integración idiomática con el ecosistema de eventos de Qt6; soporte nativo para deshacer (*Undo/Redo*) en memoria.
4. **Desventajas:** Acopla fuertemente el dominio de negocio (`core/`) a bibliotecas de la interfaz gráfica (`PySide6.QtCore.QObject`), violando la separación estricta de capas impuesta en el requisito `TEC01`; sobrecarga de boilerplate en cada herramienta.
5. **Coste y esfuerzo:** Alto (L).
6. **Impacto en arquitectura:** Negativo respecto a la pureza del dominio (acopla `core/` a Qt).
7. **Dependencias y licencias:** `PySide6`.
8. **Rendimiento:** Ligera sobrecarga de eventos en el bucle de Qt.
9. **Impacto UX:** Muy reactivo.
10. **Efecto en instalador:** Cero MiB.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Dificultad para ejecutar pruebas del core en modo headless sin inicializar `QCoreApplication`.
13. **Mantenibilidad:** Media.
14. **Pruebas necesarias:** Pruebas con `QSignalSpy` y fixtures de Qt.
15. **Documentación a actualizar:** Diagramas de secuencia y especificación de comandos.
16. **Viabilidad v1.1.0:** No recomendada por romper la separación de capas UI/Core.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (`ToolRegistry` Tipado + DAG) | Alternativa B (Extensión Lineal `PipelineManager`) | Alternativa C (Command Qt Signals) |
| :--- | :---: | :---: | :---: |
| **Desacoplamiento UI / Core** | **100% Puro (Python estándar)** | Alto | Pobre (Acoplado a Qt) |
| **Validación de Parámetros** | **Estricta por Contrato/Schema** | Inexistente (Manual) | Media |
| **Orquestación Multitarea** | **Grafo Acíclico Completo (DAG)** | Solo Cola Lineal Plana | Secuencial Macro |
| **Gestión de Temporales y Rollback** | **Garantizada y Centralizada** | Manual propensa a fugas | Manual |
| **Facilidad de Pruebas Unitarias** | **Excelente (Sin GUI ni Qt)** | Regular | Compleja (Requiere Qt) |
| **Extensibilidad a Futuro** | **Máxima (@register_tool)** | Baja | Media |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa A (ToolRegistry fuertemente tipado + ExecutionPlan para pipelines multitarea)**.  
*Justificación:* Elimina el acoplamiento procedimental en `nlu_engine.py`, garantiza un catálogo desacoplado y estrictamente tipado sin dependencias de GUI, proporciona validación robusta de parámetros y permite la orquestación segura de pasos con gestión de temporales y rollback ante fallos.

*Estado de la Decisión: Aceptado.*
