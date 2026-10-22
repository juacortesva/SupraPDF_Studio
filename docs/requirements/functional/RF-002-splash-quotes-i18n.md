# RF-002: Rotación de Frases Inspiradoras Localizadas (Splash Quotes)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-002-SPLASH-QUOTES-I18N |
| **Módulo / Subsistema** | Panel 0 (Home Dashboard) / Internacionalización |
| **Tipo de Requisito** | Funcional |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/home_panel.py`, `locales/*.json`, `core/i18n.py` |

## 1. Declaración del Requerimiento
El sistema DEBE presentar en el banner de bienvenida del panel de inicio una frase inspiradora rotativa seleccionada determinísticamente o pseudoaleatoriamente a partir de un catálogo multi-idioma (en los 6 idiomas oficiales), formateada limpiamente sin comillas tipográficas redundantes y manteniendo contraste visual sobre fondos claros y oscuros.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Los catálogos `locales/{lang}.json` deben incluir la clave `home.quotes` con una lista de al menos 8 citas célebres por idioma.
* **Entradas (Payload / Parámetros):**
  * Código de idioma activo (`es`, `en`, `fr`, `pt`, `zh`, `ru`).
  * Semilla pseudoaleatoria basada en fecha actual o índice cíclico.
* **Procesamiento Paso a Paso:**
  1. `HomePanel._get_random_quote()` solicita la lista de frases al motor `core.i18n.tr("home.quotes")`.
  2. Si el retorno es una lista de cadenas, selecciona un elemento mediante `random.choice(quotes)`.
  3. Sanitiza la cadena resultante eliminando comillas dobles o comillas curvas en los extremos que causen duplicación visual.
  4. Asigna el texto a `lbl_quote` con estilo cursiva (`font-style: italic; color: #71717A;`).
  5. Al recibir la señal `i18n.language_changed`, el método `retranslate_ui()` refresca la cita en el nuevo idioma de forma inmediata.
* **Salidas y Postcondiciones:**
  * Widget `lbl_quote` actualizado visualmente con la cita en el idioma seleccionado.

## 3. Manejo de Excepciones y Casos Borde
* **Catálogo de frases ausente o no es tipo lista:** Se utiliza una frase estática de contingencia: `"La privacidad no es negociable; es un derecho fundamental."`.
* **Frase excesivamente larga en idiomas de gran expansión léxica (ej. Ruso o Francés):** El contenedor activa `setWordWrap(True)` impidiendo el desbordamiento horizontal de la tarjeta.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Rotación de cita en arranque en Español):**
  * **GIVEN:** La aplicación inicia con el idioma Español seleccionado.
  * **WHEN:** Se renderiza el `HomePanel`.
  * **THEN:** Se visualiza una frase inspiradora válida del array `home.quotes` en español sin caracteres de escape ni comillas dobles periféricas.
* **Escenario 2 (Conmutación en caliente a Chino Simplificado):**
  * **GIVEN:** El usuario cambia el idioma a `zh` desde el panel de Ajustes.
  * **WHEN:** Se emite la señal `language_changed`.
  * **THEN:** La frase de la pantalla de inicio se traduce dinámicamente al mandarín simplificado correspondiente.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.i18n.tr()`, `core.i18n.I18nManager`
* Archivos UI / Widgets: `ui.panels.home_panel.HomePanel._get_random_quote()`, `ui.panels.home_panel.HomePanel.retranslate_ui()`
