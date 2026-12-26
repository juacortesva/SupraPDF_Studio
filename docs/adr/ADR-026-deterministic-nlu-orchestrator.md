# ADR-026: Orquestador NLU Simbólico y Determinista Local vs. Modelos LLM Cloud

> **Nota de trazabilidad:** Renumerado desde `ADR-002` a `ADR-026` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** Octubre 2026  
**Autor:** SupraPDF Studio Core Team (`juacortesva@unal.edu.co`)  
**Contexto Técnico:** Módulo de Asistente IA (`core/nlu_engine.py` y `core/nlu_agent.py`)  

---

## Contexto

El diseño del Asistente IA de SupraPDF Studio requería proveer una experiencia conversacional e intuitiva para que los usuarios manipulen documentos mediante lenguaje natural (ej. *"une estos tres informes"*, *"extrae de la página 2 a la 5"*, *"ponle contraseña 'Confidencial2026'"*, *"traduce el texto a inglés"*).

Existen dos aproximaciones arquitectónicas para resolver este problema:
1. **Enfoque Basado en LLMs Cloud (OpenAI GPT-4, Anthropic Claude, etc.):** Enviar el prompt del usuario y fragmentos del documento a una API remota para extraer la intención y los parámetros de ejecución en formato JSON.
2. **Enfoque Simbólico y Determinista Local:** Desarrollar un motor de análisis de intención (NLU) basado en gramáticas sintácticas, correspondencia de patrones difusos (fuzzy matching/Levenshtein), expresiones regulares semánticas y traducción neuronal local ejecutada directamente en el host.

---

## Decisión

Hemos decidido implementar un **Motor NLU Simbólico, Determinista y 100% Local**, complementado por un servicio de traducción neuronal local:

1. **Rechazo Categórico de APIs de LLM Remotas:**
   - La inclusión de llamadas a APIs de LLM comerciales quebrantaría directamente la garantía de Privacidad 100% Offline (ADR-025, antes ADR-001). Los documentos o intenciones no pueden enviarse a la nube bajo ninguna circunstancia.
   - Elimina la dependencia de llaves de API (`API Keys`), costes variables por token y problemas de cuotas o caídas de servicio externo.
2. **Análisis de Intenciones Semánticas y Tolerancia Léxica:**
   - El motor NLU (`core/nlu_engine.py`) clasifica la intención en intenciones canónicas (`merge`, `split`, `compress`, `encrypt`, `decrypt`, `organize`, `convert`, `page_number`, `watermark`, `repair`, `translate`, `summarize`) mediante normalización léxica, stemming y cálculo de distancia de edición para tolerar erratas tipográficas comunes.
3. **Flujo de Diálogo Clarificador:**
   - Cuando una instrucción del usuario carece de parámetros indispensables (por ejemplo, cifrar sin indicar contraseña, o marca de agua sin especificar texto), el agente no falla ni alucina: formula un diálogo clarificador directo para solicitar el valor faltante de forma interactiva.
4. **Memoria Conversacional de Sesión:**
   - El agente mantiene un historial de contexto volátil que recuerda los últimos archivos manipulados y la última herramienta ejecutada, permitiendo instrucciones contextuales sucesivas (ej. *"ahora compresión alta"* o *"añade marca de agua BORRADOR"*).

---

## Consecuencias

### Positivas
- **Latencia Sub-milisegundo:** El análisis de intención toma típicamente menos de 5 milisegundos en CPU, frente a los 800-2500 ms de una llamada HTTP a un LLM cloud.
- **Determinismo y Repetibilidad Total:** La misma instrucción produce exactamente el mismo resultado y mapeo de parámetros, eliminando las alucinaciones probabilísticas.
- **Cero Costes Operativos:** El usuario no paga suscripciones adicionales ni tokens para interactuar con el asistente.
- **Conformidad Absoluta con ADR-025 (antes ADR-001):** No se transmite ningún dato a servidores externos.

### Desafíos y Mitigaciones
- **Variabilidad Lingüística:** A diferencia de un LLM masivo, un motor simbólico requiere diccionarios de patrones y sinónimos bien calibrados.
  - *Mitigación:* Se implementó un exhaustivo catálogo de expresiones regulares, sinónimos y lematizadores multilingües, enriquecido con diálogo interactivo clarificador en caso de ambigüedad.
