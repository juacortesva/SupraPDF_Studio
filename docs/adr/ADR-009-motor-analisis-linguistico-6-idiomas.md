# ADR-009: Motor de Análisis Morfosintáctico y Clasificación Gramatical en 6 Idiomas

**Estado:** Aceptado *(Superado parcialmente por [ADR-023](ADR-023-migracion-licencia-agpl-3.0-y-telemetria-instalador.md) en lo relativo a compatibilidad con EULA cerrada)*  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-002`  
**Resolución:** Alternativa C (Léxico Estructurado SQLite + Trigram Tagger por Reglas)  
**Requisitos Vinculados:** `F01` (Análisis Lingüístico 6 Idiomas), `F10` (Operaciones Nativas de Contenido), `UX04` (Localización), `TEC02` (Offline), `CAL03` (Métricas)  
**Autor:** Especialista NLP y Arquitectura de Software  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, las operaciones del asistente sobre partes de la oración (como resaltar o tachar categorías gramaticales) están restringidas a un regex que busca palabras con inicial mayúscula bajo la etiqueta errónea de "sustantivos" en español (`[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}`).

Para la versión 1.1.0, el usuario requiere analizar y categorizar con rigor lingüístico 11 clases de palabras (sustantivos, verbos, adjetivos, adverbios, preposiciones, pronombres, determinantes/artículos, conjunciones, interjecciones, números y signos de puntuación) en 6 idiomas soportados por la suite: Español (`es`), Inglés (`en`), Francés (`fr`), Portugués (`pt`), Ruso (`ru`) y Chino Simplificado (`zh`), de forma 100% desconectada de Internet y sin sobrecargar el arranque ni el tamaño del instalador.

---

### Alternativas Evaluadas

#### Alternativa A: Modelos spaCy Ligeros Empaquetados (`floret` / `sm` en CPU)
1. **Descripción técnica:** Integración de la biblioteca `spacy` con pipelines ligeros preentrenados para cada idioma (`es_core_news_sm`, `en_core_web_sm`, `fr_core_news_sm`, `pt_core_news_sm`, `ru_core_news_sm`, `zh_core_web_sm`).
2. **Cómo funcionaría en la app:** `core/nlp_tagger.py` carga de forma perezosa (*lazy load*) el modelo correspondiente al idioma del documento activo y procesa los bloques de texto extrayendo lemas, categorías gramaticales (Universal POS Tags) y coordenadas de tokens.
3. **Ventajas:** Máxima precisión lingüística de la industria (> 94% F1-Score en POS tagging), desambiguación contextual real (diferencia *"el sobre"* de *"sobre la mesa"*), soporte maduro para chino mediante jieba/spacy-pkuseg.
4. **Desventajas:** Peso considerable en disco (~15-20 MiB por idioma, totalizando ~100 MiB adicionales para los 6 modelos), tiempo de importación inicial apreciable (800-1200 ms por modelo) y consumo de memoria RAM de ~150 MiB por pipeline cargado.
5. **Coste y esfuerzo:** Medio (M). spaCy tiene una API estándar y muy consistente.
6. **Impacto en arquitectura:** Medio. Requiere implementar carga perezosa estricta para no penalizar el arranque general de la suite.
7. **Dependencias y licencias:** `spacy` (MIT License) y modelos oficiales de spaCy (MIT). Plenamente compatible con distribución comercial/EULA.
8. **Rendimiento:** Inferencia en CPU de ~10.000 palabras por segundo; tiempo imperceptible en páginas individuales.
9. **Impacto UX:** Excelente. Respuestas gramaticales inteligentes y libres de falsos positivos burdos.
10. **Efecto en instalador:** Incrementa el instalador comprimido en ~45 MiB; descomprimido en ~110 MiB.
11. **Privacidad y Offline:** 100% Offline una vez empaquetados los modelos dentro de `assets/models/nlp/`.
12. **Riesgos y regresión:** Empaquetado complejo con PyInstaller debido a dependencias C de Thinc/Blis/Cymem; requiere hooks específicos de PyInstaller.
13. **Mantenibilidad:** Alta. spaCy es mantenido activamente por Explosion AI.
14. **Pruebas necesarias:** Banco de pruebas sintácticas con frases complejas y homógrafos en los 6 idiomas.
15. **Documentación a actualizar:** Especificación técnica del pipeline NLU y manual de dependencias.
16. **Viabilidad v1.1.0:** Viable si se adoptan hooks de empaquetado probados y lazy loading.

#### Alternativa B: Motor Híbrido con NLTK + Diccionarios Morfológicos Léxicos Precompilados
1. **Descripción técnica:** Uso de la biblioteca `nltk` o un etiquetador perceptrón promediado ligero (`AveragedPerceptron`), complementado con tablas léxicas compactadas de desinencias flexivas y diccionarios de lemas estructurados para los idiomas románicos y germánicos, con segmentador simple para chino.
2. **Cómo funcionaría en la app:** Se analiza la morfología de cada palabra mediante reglas de afijos y consulta rápida en tablas de dispersión en memoria, infiriendo la categoría gramatical con un árbol de decisión sintáctico determinista.
3. **Ventajas:** Peso extremadamente reducido (~12 MiB en total para los 6 idiomas), arranque casi instantáneo (< 80 ms), bajísimo consumo de memoria RAM (< 35 MiB) y empaquetado trivial con PyInstaller sin extensiones compiladas complejas.
4. **Desventajas:** Precisión moderada (~82-87% F1-Score), mayor dificultad para resolver homografías contextuales sutiles sin un contexto de atención amplio, y soporte elemental para chino simplificado.
5. **Coste y esfuerzo:** Medio-Alto (M-L). Exige depurar tablas léxicas y reglas de concordancia para 6 morfologías diferentes.
6. **Impacto en arquitectura:** Mínimo. Código Python puro sin librerías externas pesadas.
7. **Dependencias y licencias:** NLTK (Apache 2.0) o código propietario embebido en Python puro.
8. **Rendimiento:** Velocidad extrema: más de 50.000 palabras por segundo en un solo hilo de CPU.
9. **Impacto UX:** Muy rápido, aunque ocasionalmente puede clasificar erróneamente términos técnicos infrecuentes.
10. **Efecto en instalador:** Añade menos de 8 MiB al instalador comprimido.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Riesgo de reportes de usuarios por clasificaciones gramaticales rígidas en oraciones atípicas.
13. **Mantenibilidad:** Media. Mantener reglas lingüísticas artesanales para 6 idiomas exige conocimientos filológicos.
14. **Pruebas necesarias:** Validación cuantitativa frente a corpus etiquetados para certificar que el F1 supere el 80%.
15. **Documentación a actualizar:** Documentación de reglas gramaticales y tablas de equivalencias POS.
16. **Viabilidad v1.1.0:** Muy viable y ligero.

#### Alternativa C: Motor Basado en Diccionarios de Lemas SQLite Compactos + Reglas Flexivas Multilingües
1. **Descripción técnica:** Base de datos relacional local compactada (`pos_lexicon.db`) con índices B-Tree sobre palabras normalizadas y lemas para los 6 idiomas, derivada de Wiktionary / FreeLing / WordNet, combinada con un desambiguador sintáctico de ventana de 3 tokens (Trigram Tagger determinista).
2. **Cómo funcionaría en la app:** `core/nlp_tagger.py` consulta en SQLite en memoria o disco la lista de posibles etiquetas de cada palabra en la oración y resuelve la ambigüedad aplicando reglas gramaticales universales de secuencia (ej. determinante + X -> sustantivo/adjetivo).
3. **Ventajas:** Cero dependencias binarias externas (usa `sqlite3` nativo de Python), determinismo 100% predecible, facilidad de auditoría e inclusión de excepciones por parte del equipo de desarrollo, peso de instalador intermedio (~22 MiB).
4. **Desventajas:** Precisión menor que una red neuronal moderna en oraciones de estructura compleja o jerga coloquial.
5. **Coste y esfuerzo:** Medio (M). Generar y compactar la base de datos léxica antes de empaquetar.
6. **Impacto en arquitectura:** Nulo. Se integra de forma limpia con los repositorios SQLite ya existentes en SupraPDF Studio (`history_repository.py`).
7. **Dependencias y licencias:** `sqlite3` (dominio público) y datos léxicos derivados bajo licencias libres CC-BY-SA / MIT.
8. **Rendimiento:** Excelente: búsquedas indexadas en B-Tree en < 0.1 ms por token.
9. **Impacto UX:** Respuestas fluidas y consistentes.
10. **Efecto en instalador:** Añade ~10 MiB al instalador comprimido (con SQLite comprimido LZMA2).
11. **Privacidad y Offline:** 100% Offline y auditable.
12. **Riesgos y regresión:** Muy bajo. No hay incompatibilidades binarias con futuras versiones de Python o Windows.
13. **Mantenibilidad:** Muy alta. Añadir palabras o tecnicismos es tan simple como insertar registros en la tabla SQLite.
14. **Pruebas necesarias:** Verificación de cobertura de los 50.000 términos más frecuentes en cada uno de los 6 idiomas.
15. **Documentación a actualizar:** Esquema de la base de datos léxica y especificación del tagger.
16. **Viabilidad v1.1.0:** Muy alta y estable para producción.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (spaCy Ligeros) | Alternativa B (NLTK + Reglas) | Alternativa C (SQLite Léxico + Trigram) |
| :--- | :---: | :---: | :---: |
| **Precisión F1-Score Promedio** | **94%** (Excelente) | 84% (Aceptable) | 89% (Notable) |
| **Consumo de Memoria RAM** | ~150 MiB / idioma | ~35 MiB global | ~40 MiB global |
| **Tiempo de Inferencia (1000 palabras)** | ~90 ms | **~20 ms** | ~45 ms |
| **Peso Añadido al Instalador** | ~45 MiB | **~8 MiB** | ~10 MiB |
| **Complejidad de Empaquetado** | Alta (Hooks C++) | Baja | **Mínima (Python puro)** |
| **Desambiguación Contextual** | **Red Neuronal** | Reglas Fijas | Reglas de Secuencia |
| **Mantenibilidad / Extensibilidad** | Dependiente de spaCy | Media | **Muy Alta (SQL directo)** |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa C (Léxico Estructurado SQLite + Trigram Tagger por Reglas)**.  
*Justificación:* Prioriza una arquitectura ultra-ligera y predecible (~10 MiB, CPU puro), sin dependencias binarias C++ pesadas, con arranque instantáneo y cero riesgo de incompatibilidad en PyInstaller. La base léxica indexada en SQLite cubre las 11 categorías gramaticales en los 6 idiomas con precisión F1-Score ~89%.

*Estado de la Decisión: Aceptado.*
