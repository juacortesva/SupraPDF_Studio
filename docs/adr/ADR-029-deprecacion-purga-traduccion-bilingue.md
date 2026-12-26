# ADR-029: Deprecación y Purga Estructural del Módulo de Traducción y Lector Bilingüe

> **Nota de trazabilidad:** Renumerado desde `ADR-005` a `ADR-029` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** 2026-10-26  
**Decisión Atómica Asociada:** `DEC-016` (Superación de `DEC-003` / ADR-010)  
**Requisitos Vinculados:** `TEC02` (100% Offline / Air-Gapped), `TEC04` (Consumo Ligero en CPU y RAM), `UX01` (Rigor Tipográfico y Vectorial), `CAL02` (Integridad Documental)  
**Autor:** Juan David Cortés (`juacortesva`) / Comité de Arquitectura  

---

### Contexto y Problema

Durante el diseño inicial de SupraPDF Studio v1.1.0 (reflejado en el plan original bajo ADR-010 y `DEC-003`), se proyectó la incorporación de un motor de traducción automática neuronal offline (CTranslate2 INT8 / Argos Translate / MarianMT) junto con una interfaz de visualización bilingüe o reemplazo de texto *in-place*.

Sin embargo, tras las pruebas de integración en laboratorio con documentos PDF reales de alta complejidad (memorandos con maquetación en múltiples columnas, tablas corporativas, contratos con firmas vectoriales, tipografías incrustadas no estándar y fichas técnicas densas), emergieron barreras arquitectónicas insalvables:
1. **Pérdida Crítica de Geometría y Estilos Tipográficos:**
   Al sustituir cadenas de texto directamente dentro del flujo de contenido del PDF (*in-place substitution*), las longitudes oracionales varían de manera impredecible entre idiomas (ej. la expansión morfológica de ~25-35% de inglés a español/alemán o la contracción en caracteres chinos). Esto genera desbordes de cajas de texto (*text clipping*), solapamientos con gráficos vectoriales y saltos erráticos de línea. Reconstruir fielmente el layout vectorial requeriría re-renderizar la página con un motor completo de autoedición tipográfica (DTP), lo que desvirtúa la estructura interna del estándar PDF.
2. **Incompatibilidad con la Promesa 100% Offline Ligera:**
   Para obtener una traducción documental con fidelidad gramatical aceptable entre los 6 idiomas clave del sistema sin alucinaciones, se requerían modelos de pesos cuantizados masivos (~350 MiB a 1.2 GiB de modelos en disco y más de 400 MiB de huella en RAM durante la inferencia en CPU). Esto violaba flagrantemente los límites fijados para SupraPDF Studio: un instalador ligero (~100-150 MB), consumo contenido de RAM (< 150 MiB en reposo) y arranque instantáneo.
3. **Pivote Insatisfactorio y Deuda Técnica:**
   La implementación intermedia (`BilingualReader` y exportación textual simple) reducía el producto a un visor de texto plano empobrecido, disonante con el estándar de acabado y la experiencia de usuario de la suite Onyx.

---

### Decisión de Arquitectura

1. **Deprecación y Purga Total del Subsistema de Traducción:**
   - Erradicar completamente el módulo `core/translator.py`, el panel experimental `ui/panels/translator_panel.py` y cualquier dependencia de librerías asociadas (`argostranslate`, `ctranslate2`, stubs de traducción).
   - Eliminar las referencias huérfanas en el orquestador NLU determinista (`core/nlu_engine.py` y `core/nlu_agent.py`), reasignando las intenciones de usuario a capacidades nativas y deterministas de manipulación y análisis.
2. **Sustitución en Diálogos Informativos e Interfaz:**
   - Purgar del modal de Capacidades IA (`ui/ai_capabilities_dialog.py`) la tarjeta obsoleta *"Traducción Estructurada Multilingüe"*, sustituyéndola formalmente por la tarjeta *"Extracción Nativa de Recursos"* (imágenes sin pérdida y assets vectoriales).
   - Eliminar del catálogo de herramientas y menús contextuales cualquier llamada a traducción documental.

---

### Consecuencias

#### Positivas:
- **Preservación Inquebrantable de la Huella Ligera:** Se evita inflar el instalador en cientos de megabytes y se garantiza el arranque en frío en < 1.5 segundos.
- **Cero Corrupción Documental:** Se previene la generación de PDFs defectuosos con textos desalineados o superpuestos.
- **Claridad de Alcance del Producto:** SupraPDF Studio se enfoca con excelencia en lo que hace de forma inigualable: manipulación estructural, compresión inteligente, edición visual, extracción, seguridad y orquestación local determinista.

#### Negativas / Mitigaciones:
- **Ausencia de Traducción Automática Nativa:** Los usuarios que requieran traducir documentos no contarán con un motor de traducción dentro de la app.
- *Mitigación:* Se optimizó el visor nativo (`ViewerPanel`) y el editor para permitir la copia precisa de texto y tablas al portapapeles con codificación UTF-8 intacta, facilitando la exportación limpia a herramientas especializadas de traducción externa o flujos locales de trabajo.
