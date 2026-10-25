# ADR-013: Arquitectura RAG Local y Asistente Documental con Citas de Página

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-006`  
**Resolución:** Alternativa B (RAG extractivo BM25 con citas estrictas de página verificables)  
**Requisitos Vinculados:** `F20` (Asistente RAG / QA Local), `F11` (Memoria de Chat), `TEC02` (100% Offline), `TEC04` (Concurrencia)  
**Autor:** Especialista en Inteligencia Artificial y Búsqueda Semántica  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, el Asistente IA opera únicamente como un ejecutor de comandos operativos sobre archivos (unir, dividir, comprimir, etc.). No tiene capacidad para responder preguntas sobre el contenido textual de un PDF, resumir informes extensos, extraer compromisos o fechas clave, ni citar la página exacta donde se encuentra una respuesta.

Para la versión 1.1.0 se requiere dotar al asistente de una función de **Preguntas y Respuestas Documentales (QA / RAG Local)** con una restricción inquebrantable: debe operar **100% sin conexión a Internet (Air-Gapped)**, garantizar que **cada afirmación esté respaldada por una cita exacta de página**, declarar con honestidad si un dato no aparece en el texto para evitar alucinaciones, y no ralentizar la máquina del usuario.

---

### Alternativas Evaluadas

#### Alternativa A: Pipeline RAG con Embeddings Ligeros ONNX (`all-MiniLM-L6-v2`) + Búsqueda Vectorial Local + Generación Extractiva
1. **Descripción técnica:** Extracción y segmentación de párrafos indexados por número de página; cálculo de vectores de embedding densos mediante un modelo ligero ONNX (`all-MiniLM-L6-v2` cuantizado en INT8, ~23 MiB); indexación vectorial en memoria o SQLite con similitud coseno (dot product con NumPy); recuperación de los Top-K fragmentos más relevantes y generación de respuesta mediante un modelo extractivo de QA / resumen estructurado con citas de página garantizadas.
2. **Cómo funcionaría en la app:** Al adjuntar un PDF y hacer una pregunta en `AIChatPanel`, un worker `QThread` indexa los párrafos en segundo plano en < 800 ms. Al preguntar, busca los 3 fragmentos semánticamente más cercanos, sintetiza la respuesta y genera tarjetas interactivas: *"Página 14: [...]"*.
3. **Ventajas:** Búsqueda semántica real (encuentra conceptos aunque no coincidan las palabras exactas, ej. *"ganancias"* vs *"beneficio neto"*); citas de página matemáticamente respaldadas por la fuente original; modelo ONNX compacto (~23 MiB).
4. **Desventajas:** Requiere empaquetar el runtime ONNX y los pesos del modelo de embeddings en `assets/models/rag/`.
5. **Coste y esfuerzo:** Medio (M). El pipeline de chunking y cosine similarity es directo.
6. **Impacto en arquitectura:** Medio. Nuevo servicio `DocumentQAService` en `core/rag_engine.py`.
7. **Dependencias y licencias:** `onnxruntime` (MIT), `numpy` (BSD). Modelos MiniLM (Apache 2.0).
8. **Rendimiento:** Indexación inicial de un PDF de 50 páginas en ~1.2 s en CPU; respuesta a preguntas en < 300 ms.
9. **Impacto UX:** Sobresaliente. Respuestas inteligentes, rápidas y transparentes con citas clicables.
10. **Efecto en instalador:** Añade ~30 MiB al instalador empaquetado comprimido.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Documentos con tablas no estructuradas; requiere un extractor tabular limpio con PyMuPDF.
13. **Mantenibilidad:** Alta. Los embeddings ONNX son inmutables y no requieren fine-tuning.
14. **Pruebas necesarias:** Banco de preguntas y respuestas verificando que el 100% de las citas apunten a la página correcta.
15. **Documentación a actualizar:** SRS de RAG local y guía de comandos de análisis documental.
16. **Viabilidad v1.1.0:** Altamente viable y con un equilibrio técnico inmejorable.

#### Alternativa B: Motor de Búsqueda Léxica BM25 + Resumen Extractivo con Citas (Cero Modelos Neuronales)
1. **Descripción técnica:** Indexación de tokens y oraciones mediante el algoritmo probabilístico estándar de recuperación de información BM25 (Best Matching 25) con lematización y frecuencias TF-IDF, complementado con un extractor de oraciones clave basadas en centralidad de grafos (TextRank extractivo) para generar resúmenes con citas directas.
2. **Cómo funcionaría en la app:** Python puro analiza la frecuencia y relevancia de términos en cada página. Ante una pregunta, rankea los párrafos por BM25 y extrae las oraciones exactas que contienen los términos y sus sinónimos, citando la página.
3. **Ventajas:** Cero modelos de Machine Learning (0 MiB en el instalador), cero uso de GPU/ONNX, tiempo de respuesta instantáneo (< 50 ms), consumo de memoria RAM despreciable (< 15 MiB) y 0% de alucinaciones (las respuestas son fragmentos literales del documento).
4. **Desventajas:** No comprende paráfrasis complejas si el usuario usa sinónimos distantes no contemplados en el diccionario léxico; no redacta síntesis fluidas con voz propia, sino que presenta citas y extractos literales organizados.
5. **Coste y esfuerzo:** Bajo (S). Menos de 400 líneas de código en Python puro.
6. **Impacto en arquitectura:** Mínimo absoluto.
7. **Dependencias y licencias:** Código estándar Python y `PyMuPDF`.
8. **Rendimiento:** El más veloz posible en cualquier hardware.
9. **Impacto UX:** Muy claro y riguroso para analistas legales y auditores que exigen ver la cita literal exacta.
10. **Efecto en instalador:** Cero MiB adicionales.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Nulo.
13. **Mantenibilidad:** Máxima.
14. **Pruebas necesarias:** Pruebas de relevancia BM25 sobre textos jurídicos.
15. **Documentación a actualizar:** Manual del Asistente y explicación del algoritmo de búsqueda literal.
16. **Viabilidad v1.1.0:** Inmediata y con riesgo técnico cero.

#### Alternativa C: Small Language Model (SLM) Generativo Local (GGUF 1B-1.5B con `llama-cpp-python`)
1. **Descripción técnica:** Inferencia de un modelo de lenguaje generativo pequeño (como Qwen2.5-0.5B, Qwen2.5-1.5B o SmolLM2-1.7B cuantizado en 4 bits GGUF Q4_K_M) utilizando `llama-cpp-python` sobre CPU con multihilo AVX2.
2. **Cómo funcionaría en la app:** Se inyectan los fragmentos relevantes del PDF en el prompt del SLM y el modelo redacta respuestas fluidas en lenguaje natural citando las fuentes.
3. **Ventajas:** Capacidad de redacción humana fluida, síntesis creativa y conversación abierta.
4. **Desventajas:** Peso masivo: añade entre 400 MiB y 1.1 GiB al instalador; consumo de memoria RAM elevado (1.2 a 2.5 GiB); latencia alta en laptops de gama media/baja (generación de 8 a 15 tokens por segundo, tardando de 10 a 25 segundos en responder); y riesgo inherente de alucinaciones sutiles a pesar del contexto RAG.
5. **Coste y esfuerzo:** Muy Alto (XL). Empaquetar `llama-cpp-python` con binarios nativos para todas las CPUs Windows x64 es altamente complejo.
6. **Impacto en arquitectura:** Muy Alto. Sobrecarga la suite y rompe el objetivo de ligereza.
7. **Dependencias y licencias:** `llama-cpp-python` (MIT), pesos de modelos abiertos (Apache 2.0 / Qwen License).
8. **Rendimiento:** Lento y con alto consumo térmico y de batería en laptops.
9. **Impacto UX:** Tiempos de espera notables para el usuario.
10. **Efecto en instalador:** Inaceptable para la filosofía del proyecto (+500 MiB a +1 GiB).
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Falla en equipos antiguos sin extensiones AVX2.
13. **Mantenibilidad:** Compleja debido a la rápida evolución del ecosistema de cuantizaciones.
14. **Pruebas necesarias:** Benchmarks de latencia y pruebas de degradación de respuesta.
15. **Documentación a actualizar:** Guía de aceleración de hardware.
16. **Viabilidad v1.1.0:** No recomendada para el lanzamiento general de la v1.1.0.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (ONNX MiniLM + Cosine RAG) | Alternativa B (BM25 Léxico + TextRank Extractivo) | Alternativa C (SLM Generativo GGUF 1.5B) |
| :--- | :---: | :---: | :---: |
| **Calidad de Búsqueda Semántica** | **Alta (Comprende conceptos)** | Media-Alta (Palabras clave/lemas) | Muy Alta |
| **Garantía Anti-Alucinaciones** | **100% (Anclado a citas)** | **100% (Citas literales)** | 85-90% (Riesgo generativo) |
| **Tiempo de Respuesta** | **< 300 ms** | **< 50 ms** | 10 a 25 segundos |
| **Consumo de Memoria RAM** | ~60 MiB | **~15 MiB** | ~1.8 GiB |
| **Peso Añadido al Instalador** | ~30 MiB | **0 MiB** | +500 MiB a +1 GiB |
| **Complejidad de Empaquetado** | Media | **Mínima** | Muy Alta |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa B (RAG extractivo BM25 con citas estrictas de página verificables)**.  
*Justificación:* Se adopta la solución basada en BM25 léxico y extracción de oraciones con citas literales de página por su rapidez extrema (< 50 ms), consumo mínimo de RAM (~15 MiB), 0 MiB agregados al instalador y garantía absoluta del 100% contra alucinaciones sin depender de runtimes de machine learning pesados.

*Estado de la Decisión: Aceptado.*
