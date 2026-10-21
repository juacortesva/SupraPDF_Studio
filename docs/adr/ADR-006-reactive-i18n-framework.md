# ADR-006: Marco Reactivo de Internacionalización (i18n) en 6 Idiomas con Fallback Jerárquico

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Internacionalización (i18n), Localización (l10n) y Reactividad en la UI  

---

### Contexto y Problema
Para soportar despliegues en corporaciones multinacionales y organismos internacionales en Europa, América y Asia, SupraPDF Studio v1.0.0 "Verdant" requiere soporte permanente para 6 idiomas oficiales:
- 🇪🇸 **Español (es)** — Idioma base predeterminado
- 🇺🇸 **Inglés (en)**
- 🇫🇷 **Francés (fr)**
- 🇵🇹 **Portugués (pt)**
- 🇨🇳 **Chino Simplificado (zh)**
- 🇷🇺 **Ruso (ru)**

Las metodologías habituales de localización presentan serios compromisos en entornos Python/Qt:
1. **GNU gettext (`.po` / `.mo` binarios):** Requiere herramientas de compilación externas (`msgfmt`), dificulta la edición colaborativa en repositorios Git y no soporta actualización reactiva en caliente en PySide6 sin reiniciar por completo el proceso.
2. **Qt Linguist (`.ts` / `.qm`):** Formato XML propietario que exige compilar binarios con `lrelease` en cada ciclo de integración y genera sobrecarga para cadenas dinámicas anidadas.
3. **Diccionarios JSON Desacoplados con Gestor Reactivo Qt:** Archivos de texto plano en UTF-8 estructurados por secciones, interpretables directamente por Python y respaldados por el bus de señales de Qt.

---

### Decisión de Arquitectura
Implementar un gestor singleton reactivo **`core/i18n.py` (I18nManager)** basado en diccionarios JSON estructurados bajo el directorio `locales/`:
1. **Estructura Jerárquica en Notación de Puntos:**
   - Organización semántica por módulos (`app`, `header`, `sidebar`, `home`, `buttons`, `dialogs`, `settings`, `feedback`, `panels`).
   - Resolución de claves anidadas mediante notación de puntos (ej. `tr("sidebar.merge")`, `tr("home.cards.compress_title")`).
2. **Fallback Jerárquico Automático:**
   - Si una clave o traducción no existe en el idioma activo (`en`, `fr`, `pt`, `zh` o `ru`), el resolvedor consulta automáticamente el diccionario del idioma base (**Español `es`**).
   - Si la clave tampoco existiera en español, se retorna el valor por defecto provisto o la propia clave de búsqueda, evitando excepciones o roturas de interfaz en tiempo de ejecución.
3. **Interpolación Segura de Parámetros:**
   - La función `tr(key, default=None, **kwargs)` soporta interpolación segura de variables en plantilla (ej. `{name}`, `{version}`, `{user}`) mediante formateo defensivo tolerante a `KeyError`.
4. **Soporte para Listas y Cadenas Complejas:**
   - Se añadió `tr_list(key, default=None)` para soportar colecciones dinámicas de cadenas (como las frases splash aleatorias de inicio).
5. **Actualización Reactiva en Caliente (Hot-Reloading):**
   - Al invocar `set_language(lang_code)`, el gestor emite la señal Qt `language_changed(str)`.
   - `MainWindow` y sus componentes suscritos ejecutan en cascada sus métodos `retranslate_ui()`, actualizando textos, tooltips, placeholders y menús en menos de **2 milisegundos** sin parpadeos ni reinicio de la aplicación.
6. **Persistencia Desacoplada:**
   - La selección de idioma se almacena en `config/user_settings.json` mediante `SettingsManager`, persistiendo entre sesiones.

---

### Consecuencias

#### Positivas:
- **Actualización Instantánea sin Reiniciar:** El usuario cambia de idioma desde el panel de Configuración y la interfaz se adapta de inmediato en memoria.
- **Transparencia y Mantenibilidad:** Archivos JSON estándar legibles y editables por traductores o colaboradores sin necesidad de software especializado.
- **Robustez contra Claves Faltantes:** El fallback dual garantiza que nunca se muestren cadenas vacías ni se produzcan caídas por diferencias en traducciones parciales.

#### Negativas / Mitigaciones:
- **Disciplina de Implementación en Vistas:** Cada panel o widget compuesto debe implementar un método `retranslate_ui()` para actualizar sus controles estáticos.
- *Mitigación:* Se estandarizó la signatura `retranslate_ui(self, lang_code=None)` en toda la jerarquía de `MainWindow`, `Sidebar`, `AntigravityDualHeader`, `HomePanel` y los paneles de herramientas.
