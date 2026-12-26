# ADR-032: Promoción de «Reparar PDF» a Módulo Oficial de Primer Nivel

> **Nota de trazabilidad:** Renumerado desde `ADR-008` a `ADR-032` durante la normalización documental de `v1.1.2 Onyx` para resolver colisión de numeración (ver [`README.md`](README.md)).

**Estado:** Aceptado  
**Fecha:** 2026-10-28  
**Decisión Atómica Asociada:** `DEC-019` (Evolución de Ergonomía y Taxonomía de Módulos)  
**Requisitos Vinculados:** `F10` (Sanación Estructural PDF), `UX01` (Jerarquía Visual Coherente), `TEC01` (Motor QPDF / Pikepdf)  
**Autor:** Juan David Cortés (`juacortesva`) / Comité de Arquitectura  

---

### Contexto y Problema

En las versiones iniciales de la aplicación (v1.0.x y primeros borradores de v1.1.0), la funcionalidad de sanación de documentos PDF dañados se encontraba agrupada de forma anómala:
1. **Acoplamiento Conceptual Erróneo con Criptografía:**
   La acción de "Reparar PDF" estaba subordinada dentro del módulo de "Seguridad", o bien delegada a diálogos emergentes secundarios o ítems flotantes desalineados en el menú superior `Tools` y en la barra lateral.
   Desde el punto de vista conceptual y taxonómico de la ingeniería de software, la criptografía documental (cifrado simétrico AES-256, descifrado con clave de usuario y permisos documentales) responde a objetivos de protección y control de acceso, mientras que la reparación atiende a la integridad estructural de bajo nivel del archivo (reconstrucción de flujos binarios, reconstrucción de tablas de referencias cruzadas `xref` corruptas y saneamiento de diccionarios de páginas rotos).
2. **Inconsistencias Visuales en la UI:**
   La presencia de botones de reparación aislados con colores chillones o separadores huérfanos al pie de menús y barras laterales rompía la ergonomía visual estandarizada de la interfaz Fluent/Onyx de PySide6.

---

### Decisión de Arquitectura

1. **Promoción a Módulo Oficial de Primer Nivel (`ui/panels/repair_panel.py`):**
   - Se crea el panel dedicado de primer nivel `RepairPanel` con su propia vista en el `QStackedWidget` principal, ubicado taxonómicamente de forma lógica inmediatamente después de **Seguridad** y antes de **Organizar**.
   - Identificador canónico en la barra de navegación: `sidebar.repair`, iconografía oficial `fa5s.wrench` / `fa5s.tools` y acento corporativo esmeralda.
2. **Desacoplamiento Estricto del Motor Criptográfico:**
   - Se depura `SecurityPanel`, confinándolo exclusivamente a: Cifrado AES-256, Descifrado y Protección Documental mediante Marca de Agua morfológica.
   - El motor `core/pdf_repair.py` pasa a ser invocado de forma autónoma por `RepairPanel` y por los comandos correspondientes del Asistente IA / NLU.
3. **Estandarización de la Experiencia de Reparación:**
   - La nueva interfaz ofrece:
     * Zona drag-and-drop estilizada (`DropZone`).
     * Selector de nivel de inspección y saneamiento: reconstrucción de tabla xref, recuperación de flujos no comprimidos y normalización de catálogo de páginas.
     * Barra de progreso sincronizada con `PDFWorker`, bitácora detallada de errores subsanados y selector de carpeta de salida determinista.
4. **Armonización del Menú Superior `Tools` y Atajos:**
   - Eliminación de ítems anómalos en el `QMenu` superior, integrando "Reparar PDF..." como una acción estándar con estilo idéntico al resto de módulos y navegación directa fluida.

---

### Consecuencias

#### Positivas:
- **Claridad Taxonómica para el Usuario:** Cada panel cumple con el principio de responsabilidad única (*Single Responsibility Principle* a nivel de UI). Seguridad protege; Reparar sanea.
- **Homogeneidad Estética Absoluta:** Menús, barras laterales, tarjetas de Home y diálogos mantienen una coherencia visual pulcra en modo oscuro y claro.
- **Mantenibilidad y Pruebas Desacopladas:** Facilita la creación de tests unitarios y de interfaz dedicados (`test_repair_panel_runtime_retranslation`, `test_repair_tool_navigation_and_lazy_instantiation`).

#### Negativas / Mitigaciones:
- Añade un elemento más a la lista de módulos en la barra lateral.
- *Mitigación:* Se implementó un contenedor scrollable sutil (`QScrollArea` con barra estilizada y oculta cuando no es necesaria) en la barra lateral, garantizando perfecta visualización incluso en pantallas de baja resolución (720p/768p).
