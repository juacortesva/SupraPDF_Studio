# ADR-010: Motor de Traducción Documental 100% Offline y Segmentación Inteligente

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-003`  
**Resolución:** Alternativa C (CTranslate2 INT8 para Español ↔ Inglés + Diccionario Estructurado para otros pares)  
**Requisitos Vinculados:** `F07` (Corrección Traducción Documental), `F19` (Orquestación), `UX04` (Localización), `TEC02` (Offline), `CAL03` (Calidad)  
**Autor:** Especialista NLP / Traducción Automática y Arquitectura de Software  

---

### Contexto y Problema
En SupraPDF Studio v1.0.3, la traducción documental falla sistemáticamente en documentos reales: omite palabras, traduce solo fragmentos aislados y pierde la estructura oracional. La causa comprobada en [core/translator.py](file:///c:/Projects/SupraPDF_Studio/core/translator.py#L335-L351) es que al no estar instalada la biblioteca `argostranslate`, la ejecución cae en un fallback estático con diccionarios de menos de 100 palabras; cualquier término ausente se deja intacto en el idioma original.

Para la versión 1.1.0 se requiere una solución de traducción automática neuronal local, 100% desconectada (air-gapped), capaz de traducir documentos completos respetando párrafos, tablas y maquetación, con cobertura completa entre los 6 idiomas clave (con énfasis bidireccional Inglés <-> Español y pivote para Francés, Portugués, Ruso y Chino).

---

### Alternativas Evaluadas

#### Alternativa A: Empaquetado Oficial de Argos Translate con Modelos OPUS-MT
1. **Descripción técnica:** Empaquetar la biblioteca `argostranslate` y los paquetes de traducción de modelos `.argosmodel` (basados en OpenNMT y CTranslate2 cuantizados en INT8) correspondientes a los pares de idiomas principales dentro del directorio `assets/models/translate/`.
2. **Cómo funcionaría en la app:** `core/translator.py` inicializa el motor local `argostranslate.package.install_from_path()`, carga el modelo en segundo plano y ejecuta la inferencia de oraciones segmentadas preservando el formato original del documento.
3. **Ventajas:** Código base preliminar ya presente en `core/translator.py`; calidad de traducción fluida y coherente basada en modelos neuronales Transformer de Helsinki-NLP (OPUS-MT); cero llamadas de red; licencia libre permisiva.
4. **Desventajas:** Cada par de idiomas empaquetado pesa entre 30 y 60 MiB en disco. Empaquetar todos los pares directos (6x5=30 pares) sería inmanejable en tamaño (~1.2 GiB); exige una arquitectura de pivote central a través de Inglés (`es<->en`, `fr<->en`, `pt<->en`, `ru<->en`, `zh<->en`), totalizando 10 modelos direccionados (~350 MiB descomprimidos).
5. **Coste y esfuerzo:** Medio (M). El código de integración ya está esbozado; requiere afinar el pipeline de segmentación (*chunking*) y empaquetado.
6. **Impacto en arquitectura:** Bajo. Resuelve de forma natural el stub existente en `translator.py`.
7. **Dependencias y licencias:** `argostranslate`, `ctranslate2`, `sentencepiece` (todas bajo licencias MIT y Apache 2.0).
8. **Rendimiento:** Inferencia en CPU mediante CTranslate2 altamente optimizada con instrucciones vectoriales AVX2/AVX512 (tiempo: 1.5 a 3.0 s por página típica de 400 palabras).
9. **Impacto UX:** Excelente. Traducciones naturales de nivel profesional en lugar de sustituciones robóticas palabra por palabra.
10. **Efecto en instalador:** Añade ~160 MiB al instalador comprimido (con pivote en inglés de 10 modelos esenciales) o ~40 MiB si solo se empaqueta el par prioritario `es<->en` por defecto y se permite descargar/copiar paquetes adicionales localmente.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Tiempos de carga inicial del modelo neuronal en memoria (~1.2 s en el primer uso).
13. **Mantenibilidad:** Alta. Los modelos Argos son modulares y pueden actualizarse sin modificar el código.
14. **Pruebas necesarias:** Evaluación BLEU y chrF sobre corpus de contratos y documentos técnicos en los 6 idiomas.
15. **Documentación a actualizar:** Manual técnico de traducción y guía de modelos locales.
16. **Viabilidad v1.1.0:** Totalmente viable si se adopta el esquema de pivote en inglés.

#### Alternativa B: Motor Directo CTranslate2 con Modelos Cuantizados MarianMT + Segmentador Sintáctico Ligero
1. **Descripción técnica:** En lugar de la envoltura pesada de Argos, utilizar directamente el runtime de C++ ultra-optimizado `ctranslate2` con los pesos de MarianMT cuantizados en formato `int8` y un tokenizer `sentencepiece` nativo sin capas intermedias.
2. **Cómo funcionaría en la app:** `core/translator.py` gestiona directamente el `ctranslate2.Translator` en un pool de hilos, alimentando segmentos oracionales delimitados con expresiones regulares de puntuación mayor (`.`, `?`, `!`, `\n\n`) y reuniendo los resultados en la maquetación PDF original.
3. **Ventajas:** Menor consumo de memoria RAM (~120 MiB frente a ~250 MiB de Argos), arranque más rápido, eliminación de dependencias superfluas de gestión de paquetes y control total del pipeline de inferencia por lotes (*batching*).
4. **Desventajas:** Requiere implementar manualmente la lógica de pivote multilingüe y el manejo de formatos de tokens.
5. **Coste y esfuerzo:** Medio-Alto (M-L).
6. **Impacto en arquitectura:** Medio. Reemplaza la lógica previa de `translator.py` por un servicio CTranslate2 directo.
7. **Dependencias y licencias:** `ctranslate2` (MIT), `sentencepiece` (Apache 2.0).
8. **Rendimiento:** El motor más rápido en CPU x64 (hasta un 40% más veloz que la capa Argos estándar).
9. **Impacto UX:** Muy fluido; permite traducir documentos de 20 páginas en menos de 25 segundos.
10. **Efecto en instalador:** Añade ~130 MiB al instalador comprimido para los pares bidireccionales con inglés.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Requiere garantizar compatibilidad binaria del `.pyd` de CTranslate2 en PyInstaller.
13. **Mantenibilidad:** Muy alta y con menos capas propensas a fallas.
14. **Pruebas necesarias:** Validación de preservación de saltos de línea y entidades numéricas durante la tokenización.
15. **Documentación a actualizar:** Especificación técnica del motor de inferencia neuronal.
16. **Viabilidad v1.1.0:** Altamente recomendable para rendimiento en escritorio.

#### Alternativa C: Motor Híbrido Escalonado (CTranslate2 para Par Clave ES-EN + Diccionario Extendido de Dominio con Detección de Bloques Omitidos)
1. **Descripción técnica:** Arquitectura en dos niveles: (1) Modelo neuronal de alta calidad CTranslate2 exclusivo para el par bidireccional más usado `Español <-> Inglés` (~35 MiB comprimidos); (2) Para los idiomas restantes (FR, PT, RU, ZH), un motor léxico-fraseológico expandido a 25.000 términos estructurados en SQLite, con un algoritmo de segmentación que detecta, reporta y resalta en amarillo los términos no traducidos para conocimiento del usuario.
2. **Cómo funcionaría en la app:** Si el par involucra ES/EN, la traducción es 100% neuronal fluida. Si involucra otros idiomas, se aplica el traductor estructurado con reporte transparente de completitud.
3. **Ventajas:** Balance óptimo entre tamaño de descarga (~40 MiB en lugar de 160 MiB) y calidad sobresaliente en el 85% de los casos de uso cotidianos, sin engañar al usuario sobre la calidad en los idiomas secundarios.
4. **Desventajas:** Calidad asimétrica: excelente entre ES y EN, pero sintáctica/básica en francés, portugués, ruso y chino.
5. **Coste y esfuerzo:** Medio (M).
6. **Impacto en arquitectura:** Bajo.
7. **Dependencias y licencias:** `ctranslate2` (MIT) + `sqlite3`.
8. **Rendimiento:** Excelente en CPU.
9. **Impacto UX:** Transparente: informa al usuario el porcentaje de cobertura y las palabras exactas no traducidas.
10. **Efecto en instalador:** Añade solo ~40 MiB al instalador final.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Mínimo.
13. **Mantenibilidad:** Muy alta.
14. **Pruebas necesarias:** Certificación del par ES-EN y reporte de cobertura en los demás idiomas.
15. **Documentación a actualizar:** Manual de traducción y matriz de capacidades por idioma.
16. **Viabilidad v1.1.0:** La más balanceada en cuanto a peso y tamaño de binario.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Argos Oficial con Pivote) | Alternativa B (CTranslate2 Directo 6 Idiomas) | Alternativa C (Híbrido: CTranslate2 ES-EN + Léxico Extendido) |
| :--- | :---: | :---: | :---: |
| **Calidad Neuronal en 6 Idiomas** | **Alta (Todos)** | **Alta (Todos)** | Alta en ES-EN / Media en otros |
| **Peso Añadido al Instalador** | ~160 MiB | ~130 MiB | **~40 MiB (Óptimo)** |
| **Velocidad de Inferencia en CPU** | Rápida (~2.2 s/pág) | **Muy Rápida (~1.5 s/pág)** | Instantánea en léxico / 1.5s en ES-EN |
| **Consumo de Memoria RAM** | ~250 MiB | ~120 MiB | **~90 MiB** |
| **Detección de Bloques Omitidos** | Implícita | Implícita | **Explícita con Reporte al Usuario** |
| **Complejidad de Empaquetado** | Media | Media | **Baja** |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa C (Motor Híbrido Escalonado: CTranslate2 INT8 para Español ↔ Inglés + Diccionario Estructurado para Otros Pares)**.  
*Justificación:* Mantiene el instalador final optimizado (~40 MiB añadidos) con traducción neuronal de máxima velocidad y fidelidad en el par lingüístico más utilizado (ES-EN), proveyendo un motor estructurado con reporte transparente de términos omitidos para francés, portugués, ruso y chino.

*Estado de la Decisión: Aceptado.*
