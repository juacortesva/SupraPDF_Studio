# ADR-022: Gestión Estratégica del Alcance, Integración y Lanzamiento Unificado de la Versión 1.1.0

**Estado:** Aceptado  
**Fecha:** 2026-10-25  
**Decisión Atómica Asociada:** `DEC-015`  
**Resolución:** Alternativa C (Enfoque Core-First e integración continua en ramas temáticas hacia el release integral v1.1.0)  
**Requisitos Vinculados:** `REL04` (Lanzamiento Integral Único v1.1.0), `CAL01` (Plan de Pruebas), `DOC04` (Bitácora de Release)  
**Autor:** Comité de Arquitectura, Líder Técnico y Gestor de Riesgos  

---

### Contexto y Problema
El plan de evolución hacia SupraPDF Studio 1.1.0 abarca 21 áreas funcionales complejas (`F01` a `F21`) y decenas de requerimientos transversales de ingeniería (OCR multilingüe, análisis morfosintáctico en 6 idiomas, traducción neuronal offline, visor nativo, comparación visual de PDFs, RAG local, orquestador multitarea, editor visual ampliado, etc.).

La restricción inquebrantable impuesta por la dirección del proyecto es: **PROHIBIDO FRAGMENTAR EL LANZAMIENTO PÚBLICO EN ENTREGAS MENORES (v1.0.4, v1.0.5...)**. La meta obligatoria es un **único lanzamiento público e integral: SupraPDF Studio 1.1.0**.

Se requiere definir la estrategia de desarrollo, integración y control de riesgos para construir semejante volumen de capacidades de forma segura, sin romper el código funcional existente de la v1.0.3 y garantizando la máxima estabilidad antes de publicar el release oficial.

---

### Alternativas Evaluadas

#### Alternativa A: Integración Continua por Fases en Ramas Temáticas con Pasarelas de Calidad (*Feature Branches + QA Gateways*) hacia la Rama de Integración `release/v1.1.0`
1. **Descripción técnica:** El desarrollo técnico de la v1.1.0 se estructura rigurosamente en las 13 fases lógicas del roadmap. Cada fase o bloque temático (ej. `feat/ocr-engine`, `feat/viewer-panel`, `feat/nlp-6-languages`) se desarrolla en una rama atómica derivada de `release/v1.1.0`. Cada rama temática debe superar una pasarela formal de calidad (*QA Gateway*: 100% de pruebas unitarias superadas, cero regresiones, cero alertas de red y documentación técnica al día) antes de fusionarse en `release/v1.1.0`. Una vez completadas y certificadas las 13 fases, se genera el commit de release, se compila el instalador final y se fusiona mediante *Fast-Forward* / PR auditada en `master`, publicando la versión canónica unificada `v1.1.0`.
2. **Cómo funcionaría en el proyecto:** Mantiene el repositorio completamente ordenado, permite aislar bugs durante el desarrollo de módulos complejos sin contaminar el código que ya funciona, y asegura que la rama principal `master` permanezca en un estado de producción inviolable hasta el momento exacto del lanzamiento público unificado.
3. **Ventajas:** Máxima seguridad y aislamiento de riesgos; control granular de dependencias; trazabilidad bidireccional exacta entre cada commit y los requerimientos del SRS; previene colisiones masivas de código; garantiza que la publicación pública sea exactamente una sola: `SupraPDF Studio 1.1.0`.
4. **Desventajas:** Exige disciplina estricta de Git y gestión rigurosa de ramas temáticas.
5. **Coste y esfuerzo:** Medio (M). Es el estándar de oro en ingeniería de software profesional.
6. **Impacto en arquitectura:** Óptimo. Permite refactorizar y añadir subsistemas de forma progresiva y verificada.
7. **Dependencias y licencias:** Git estándar y GitHub.
8. **Rendimiento:** Cero impacto negativo.
9. **Impacto UX:** El usuario final recibe una suite madura, robusta y libre de fallos de integración.
10. **Efecto en instalador:** Garantiza que el instalador final contenga todas las capacidades ensambladas armónicamente.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Mínimo absoluto: cada fase cuenta con criterios formales de entrada y salida (*Definition of Done*).
13. **Mantenibilidad:** Máxima. Historial de commits semántico, limpio y trazable.
14. **Pruebas necesarias:** Pruebas automatizadas en cada pasarela de fase (Unitarias -> Integración -> E2E -> Smoke Tests de Instalador).
15. **Documentación a actualizar:** Plan de ramas, matriz de trazabilidad y bitácora de sprint.
16. **Viabilidad v1.1.0:** La estrategia más segura, profesional y garantizada para alcanzar el objetivo.

#### Alternativa B: Desarrollo Monolítico Directo en una Sola Rama de Planificación/Desarrollo
1. **Descripción técnica:** Realizar todos los cambios de código, nuevos paneles, modelos de IA y empaquetado directamente en una única rama de desarrollo (como `plan/v1.1.0-architecture` o `dev-v1.1.0`), acumulando cientos de commits durante semanas hasta probar todo al final antes de pasar a `master`.
2. **Cómo funcionaría en el proyecto:** Un único flujo de trabajo donde todo se escribe en la misma rama.
3. **Ventajas:** Aparentemente menor sobrecarga en comandos de cambio de rama en Git.
4. **Desventajas:** Altísimo riesgo de acumulación de deuda técnica oculta; si un bug bloqueante se introduce en la Fase 4 (ej. OCR), contamina todo el desarrollo posterior de las Fases 5 a 13; la resolución de regresiones se vuelve caótica al no existir fronteras claras de integración; dificulta enormemente el rollback quirúrgico de una funcionalidad defectuosa.
5. **Coste y esfuerzo:** Alto (L) debido al tiempo perdido en depuración de errores cruzados masivos al final del proyecto.
6. **Impacto en arquitectura:** Riesgo de acoplamiento indeseado entre módulos nuevos y antiguos.
7. **Dependencias y licencias:** Estándar.
8. **Rendimiento:** Difícil de aislar cuellos de botella.
9. **Impacto UX:** Alto riesgo de lanzar binarios inestables.
10. **Efecto en instalador:** Complejidad para auditar qué librerías inflaron el instalador.
11. **Privacidad y Offline:** Offline.
12. **Riesgos y regresión:** Crítico (Muy Alto).
13. **Mantenibilidad:** Baja.
14. **Pruebas necesarias:** Solo pruebas globales al final.
15. **Documentación a actualizar:** Resumen final.
16. **Viabilidad v1.1.0:** No recomendada por imprudencia operativa frente a un proyecto de 21 áreas funcionales.

#### Alternativa C: Estrategia Core-First (Arquitectura de Dominio Primero, Interfaz Después)
1. **Descripción técnica:** Dividir el desarrollo en dos macro-etapas: (Macro-Etapa 1) Construcción y certificación exclusiva de todos los motores de lógica de negocio y servicios en `core/` (OCR, NLP 6 idiomas, traducción, RAG, comparador, metadata, herramientas tipadas) con pruebas unitarias en modo consola/headless; (Macro-Etapa 2) Construcción de todos los paneles gráficos en `ui/` e integración en `MainWindow` y `Sidebar`.
2. **Cómo funcionaría en el proyecto:** No se toca ninguna interfaz hasta que el 100% del núcleo de `core/` esté certificado.
3. **Ventajas:** Garantiza una pureza total de la lógica de dominio sin distracciones visuales; alta velocidad inicial de desarrollo en pruebas unitarias puras de Python.
4. **Desventajas:** Retrasa la retroalimentación visual de experiencia de usuario (UX) hasta el final del roadmap; si se descubren limitaciones ergonómicas en la UI en la Macro-Etapa 2, puede exigir refactorizar contratos de `core/` ya terminados; genera una sensación prolongada de "nada visible" durante semanas.
5. **Coste y esfuerzo:** Medio-Alto (M-L).
6. **Impacto en arquitectura:** Bueno para el core, pero rígido para el diseño iterativo de interfaces.
7. **Dependencias y licencias:** Estándar.
8. **Rendimiento:** Bueno en core.
9. **Impacto UX:** El diseño visual no se valida hasta muy tarde.
10. **Efecto en instalador:** Mismo impacto.
11. **Privacidad y Offline:** 100% Offline.
12. **Riesgos y regresión:** Medio.
13. **Mantenibilidad:** Alta en backend, incierta en frontend.
14. **Pruebas necesarias:** Bloques masivos de pruebas separadas.
15. **Documentación a actualizar:** Especificación en 2 macro-bloques.
16. **Viabilidad v1.1.0:** Viable, pero menos ágil y con retroalimentación visual tardía.

---

### Tabla Comparativa Multicriterio

| Criterio de Evaluación | Alternativa A (Fases Temáticas + QA Gateways) | Alternativa B (Monolítico en Rama Única) | Alternativa C (Core-First Macro-Etapas) |
| :--- | :---: | :---: | :---: |
| **Aislamiento de Riesgos Técnicos** | **Máximo (Por Módulo y Fase)** | Mínimo (Efecto dominó de bugs) | Alto en Core / Bajo en UI |
| **Facilidad de Reversión (Rollback)** | **Quirúrgica e Inmediata** | Caótica y Traumática | Media |
| **Cumplimiento de Lanzamiento Único 1.1.0** | **100% Garantizado en `master`** | 100% | 100% |
| **Trazabilidad Requisitos <-> Commits** | **Extremo a Extremo (ISO 29148)** | Difusa y Mezclada | Media |
| **Detección Temprana de Regresiones** | **En Cada Pasarela de Fase** | Al final (Tarde) | Tardía en UI |
| **Disciplina y Control del Repositorio** | **Estándar Empresarial Sénior** | Informal | Rígida |

---

### Decisión Adoptada y Dictamen Técnico
**Decisión Aprobada:** **Alternativa C (Enfoque Core-First e integración continua en ramas temáticas hacia el release integral v1.1.0)**.  
*Justificación:* Se adopta la estrategia Core-First construyendo e independizando primero la base lógica de dominio, persistencia, contratos y herramientas con cobertura exhaustiva de pruebas unitarias antes de acoplar capas de presentación o UI, avanzando ordenadamente en ramas temáticas hacia el lanzamiento público e integral de SupraPDF Studio 1.1.0 en `master`.

*Estado de la Decisión: Aceptado.*
