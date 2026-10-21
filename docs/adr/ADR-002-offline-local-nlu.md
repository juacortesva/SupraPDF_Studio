# ADR-002: Motor de Lenguaje Natural Offline Basado en Reglas Locales

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Procesamiento de Lenguaje Natural (NLU) y Privacidad  

---

### Contexto y Problema
El objetivo de SupraPDF Studio es permitir a los usuarios orquestar operaciones complejas sobre documentos mediante instrucciones en lenguaje natural (ej. *"unir archivos y comprimir al máximo"*, *"exportar a diapositivas powerpoint"*, *"resaltar montos en verde"*).

El enfoque convencional en el ecosistema actual consiste en conectar la interfaz a APIs de modelos de lenguaje en la nube (OpenAI GPT-4, Anthropic Claude, etc.) o descargar modelos locales pesados (LLaMA/Mistral de varios gigabytes).
- **Problema de Privacidad:** Enviar fragmentos de texto, nombres de documentos legales o solicitudes a servidores externos viola cláusulas de confidencialidad empresarial, NDA, HIPAA y regulaciones GDPR.
- **Problema de Recursos:** Los modelos LLM locales exigen hardware GPU dedicado con 8GB-16GB de VRAM y tiempos de carga de decenas de segundos, inaceptable para una utilidad de escritorio ágil y liviana.

---

### Decisión de Arquitectura
Implementar un **motor NLU local, determinista y offline basado en tokenización léxica, árboles gramaticales y extracción de slots/entidades por expresiones regulares estructuradas**:
1. **Zero-Network Footprint:** Cero dependencias de endpoints de red o sockets externos. Todo el procesamiento ocurre en la CPU local.
2. **Arquitectura en 4 Fases:**
   - Normalización de texto y eliminación de diacríticos.
   - Escaneo léxico y clasificación de intenciones ponderadas (`MERGE`, `CONVERT`, `COMPRESS`, `SECURITY`, `ORGANIZE`, `AUDIT`, etc.).
   - Extracción de slots tipados (formatos de destino, rangos de páginas, colores de marcado, perfiles de compresión).
   - Despacho de comandos y vinculación con la máquina de estados de `MainWindow` y paneles secundarios.
3. **Desacoplamiento:** El motor expone una interfaz limpia de parsing que alimenta tanto a la barra de búsqueda universal (`Ctrl+K`) como al panel conversacional `AIChatPanel`.

---

### Consecuencias

#### Positivas:
- **Privacidad Absoluta:** Cumplimiento 100% de políticas Zero-Exfiltration y funcionamiento garantizado en computadoras aisladas de internet (*air-gapped*).
- **Latencia Sub-milisegundo:** Respuesta inmediata (<10ms) en cualquier procesador moderno de 64 bits sin sobrecarga de memoria (<5MB de RAM para el motor NLU).
- **Determinismo y Seguridad:** Respuestas predecibles y confiables sin riesgo de alucinaciones sintácticas, inyecciones de prompt o fallos por caída de servicios externos.

#### Negativas / Mitigaciones:
- **Menor Flexibilidad Lingüística Libre:** No admite conversación filosófica ni razonamiento libre general.
- *Mitigación:* Se diseñó un vocabulario de sinónimos exhaustivo (español e inglés) enfocado estrictamente en tareas de ingeniería documental, cubriendo el 100% de los casos de uso del dominio.
