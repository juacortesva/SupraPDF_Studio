# RF-100: Conmutación Reactiva de Idioma en Caliente (Hot Language Switching)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-100-HOT-LANGUAGE-SWITCHING |
| **Módulo / Subsistema** | Panel 10 (Settings Panel) / Core i18n |
| **Tipo de Requisito** | Funcional / Internacionalización |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/settings_panel.py`, `core/i18n.py`, `ui/main_window.py` |

## 1. Declaración del Requerimiento
El sistema DEBE permitir cambiar el idioma de la interfaz gráfica de usuario en tiempo real entre los 6 idiomas oficiales soportados (Español, Inglés, Francés, Portugués, Chino Simplificado y Ruso) de forma reactiva en caliente (`hot-reloading`), actualizando inmediatamente todas las etiquetas, botones, tooltips, diálogos modales y menús sin requerir reiniciar la aplicación ni perder el estado de documentos cargados en los paneles.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Archivos de catálogo `locales/{code}.json` presentes y válidos sintácticamente.
* **Entradas (Payload / Parámetros):**
  * `language_code: str`: Uno de `["es", "en", "fr", "pt", "zh", "ru"]`.
* **Procesamiento Paso a Paso:**
  1. En `SettingsPanel`, el usuario selecciona un nuevo idioma en el `QComboBox`.
  2. Invoca `core.i18n.set_locale(language_code)`:
     - Carga y valida el archivo JSON del idioma seleccionado.
     - Asigna el diccionario en memoria de `I18nManager`.
     - Actualiza la preferencia persistente en `SettingsManager.set("language", language_code)`.
     - Emite la señal Qt: `i18n.language_changed.emit(language_code)`.
  3. Todos los componentes registrados (`MainWindow`, `Sidebar`, todos los `Panels`, `DropZones`) capturan la señal y ejecutan sus respectivos métodos `retranslate_ui()`.
  4. Los métodos `retranslate_ui()` reasignan los textos visibles invocando `tr("seccion.clave")`.
* **Salidas y Postcondiciones:**
  * Toda la interfaz visible traducida instantáneamente al nuevo idioma seleccionado.

## 3. Manejo de Excepciones y Casos Borde
* **Clave de traducción faltante en un idioma secundario:** `core.i18n.tr()` implementa fallback recursivo: si una clave falta en Ruso o Chino, busca la cadena en Español; si tampoco existe, retorna el valor por defecto provisto o la propia clave.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Cambio de Español a Inglés en caliente):**
  * **GIVEN:** El usuario tiene un archivo cargado en el panel Unir y la suite en Español.
  * **WHEN:** Cambia el idioma a "English" en Ajustes.
  * **THEN:** La barra lateral cambia "Unir" a "Merge", el botón de acción cambia a "Merge PDFs" y el archivo cargado permanece intacto en la lista.
* **Escenario 2 (Persistencia entre sesiones):**
  * **GIVEN:** El usuario seleccionó idioma Francés (`fr`).
  * **WHEN:** Se cierra y vuelve a abrir SupraPDF Studio.
  * **THEN:** La suite inicia directamente en Francés leyendo la preferencia guardada en `user_settings.json`.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.i18n.set_locale()`, `core.i18n.tr()`, `core.i18n.I18nManager.language_changed`
* Archivos UI / Widgets: `ui.panels.settings_panel.SettingsPanel.cmb_language`, `ui.main_window.MainWindow.retranslate_ui()`
