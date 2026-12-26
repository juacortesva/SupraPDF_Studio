# ADR-033: Arquitectura de Internacionalización Hexagonal y Reactividad en Caliente

> **Nota de trazabilidad:** Renumerado desde `ADR-009` a `ADR-033` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** 2026-10-28  
**Decisión Atómica Asociada:** `DEC-020` (Evolución de `DEC-002` / Consolidación de `ADR-006`)  
**Requisitos Vinculados:** `UX04` (Soporte Oficial en 6 Idiomas), `CAL03` (Cero Cadenas Residuales Hardcodeadas), `TEC04` (Reactividad Instantánea < 5 ms)  
**Autor:** Juan David Cortés (`juacortesva`) / Comité de Arquitectura  

---

### Contexto y Problema

Una de las metas fundamentales de SupraPDF Studio 1.1.0 "Onyx" fue erradicar cualquier atisbo de texto plano o cadenas en crudo ("hardcodeadas") dentro del código fuente de la interfaz gráfica y asegurar una experiencia localizada de primer nivel para usuarios globales en 6 idiomas oficiales:
- Español (`es`) — Idioma base canónico
- Inglés (`en`)
- Francés (`fr`)
- Portugués (`pt`)
- Ruso (`ru`)
- Chino Simplificado (`zh`)

Los riesgos técnicos identificados tras auditorías preliminares fueron:
1. **Asimetría de Claves JSON:**
   Divergencias en el árbol de claves entre diccionarios de idioma generaban que ciertas secciones cayeran en fallbacks silenciosos o mostraran cadenas descontextualizadas.
2. **Cadenas Huérfanas y Texto en Crudo en Componentes Dinámicos:**
   Componentes como `DropZone`, `VisualEditorPanel`, `AICapabilitiesDialog`, hilos de conversación del chat en base de datos SQLite y barras de progreso contenían textos en español quemados en el código Python.
3. **Falta de Selector en el Primer Inicio:**
   Los usuarios en regiones no hispanohablantes recibían la interfaz inicial en español sin la oportunidad de definir su idioma preferente de forma previa al despliegue del escritorio principal.

---

### Decisión de Arquitectura

1. **Paridad Estricta y Simétrica en los 6 Idiomas (100% Cobertura):**
   - Estandarización de los diccionarios `locales/{es,en,fr,pt,ru,zh}.json` con validación automatizada mediante tests unitarios en pytest (`test_json_keys_symmetric_parity_across_all_6_languages` y `test_no_empty_strings_or_untranslated_empty_values`).
   - Cero valores vacíos, cero cadenas truncadas y congruencia morfológica total en términos técnicos.
2. **Barrido Global de Texto Plano y Ciclo de Vida `retranslate_ui()`:**
   - Erradicación sistemática de cualquier texto estático en archivos `.py` de la capa `ui/`.
   - Cada widget y panel implementa defensivamente su método `retranslate_ui()`, conectado a la señal Qt `i18n.language_changed`.
   - Soporte para componentes dinámicos: reconexión de chips de sugerencias del Asistente IA (`nlu_engine.py`), placeholders de búsqueda, tooltips descriptivos, títulos dinámicos en base de datos SQLite (`chat_repository.py`) y avisos legales en `AboutDialog`.
3. **Selector de Idioma Reactivo en Primer Inicio (`FirstRunDialog`):**
   - Rediseño del diálogo inicial de bienvenida con arquitectura frameless moderna, paleta Onyx y un selector desplegable de idiomas con banderas y nombres nativos.
   - La selección aplica inmediatamente el idioma en la sesión activa y lo persiste en `config/user_settings.json` sin requerir reinicio del sistema.

---

### Consecuencias

#### Positivas:
- **Experiencia de Usuario Nativa y Profesional:** Los usuarios disfrutan de una suite 100% traducida en su idioma de elección con reactividad instantánea en caliente (< 3 ms para actualizar toda la UI).
- **Garantía de Calidad Continua (CI/CD Gates):** Cualquier commit que introduzca una nueva clave en español sin su correlato exacto en los otros 5 idiomas falla de inmediato en el suite de pruebas de regresión.
- **Base de Código Limpia y Desacoplada:** Cero mezcla entre lógica de presentación y contenido textual.

#### Negativas / Mitigaciones:
- Añade rigor en la incorporación de nuevas funciones (toda nueva etiqueta requiere 6 entradas en los archivos de traducción).
- *Mitigación:* Se cuenta con tests de introspección automatizados que señalan con precisión quirúrgica el nombre y ruta de cualquier clave faltante.
