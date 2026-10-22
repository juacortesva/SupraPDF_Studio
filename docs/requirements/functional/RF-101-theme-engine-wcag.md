# RF-101: Motor Dinámico de Temas con Cumplimiento de Contraste WCAG AA

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-101-THEME-ENGINE-WCAG |
| **Módulo / Subsistema** | Panel 10 (Settings Panel) / Utils Theme |
| **Tipo de Requisito** | Funcional / UI & Accesibilidad |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/settings_panel.py`, `utils/theme.py`, `ui/main_window.py` |

## 1. Declaración del Requerimiento
El sistema DEBE proveer un motor de temas visuales que admita conmutación en caliente entre Modo Oscuro (`#121215` / `#18181B`), Modo Claro (`#F8FAFC` / `#FFFFFF`) y Sincronización Automática con el Tema de Windows, garantizando que todos los textos, iconos, botones y estados interactivos cumplan con el ratio de contraste mínimo de 4.5:1 exigido por las pautas de accesibilidad WCAG 2.1 Nivel AA.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Estilos QSS definidos en `utils/theme.py`.
* **Entradas (Payload / Parámetros):**
  * `theme_mode: str`: Uno de `["dark", "light", "system"]`.
* **Procesamiento Paso a Paso:**
  1. Al cambiar la opción en `SettingsPanel`:
     - Invoca `utils.theme.set_theme(theme_mode)`.
     - Guarda la preferencia en `SettingsManager.set("theme", theme_mode)`.
  2. Si `theme_mode == "system"`:
     - Consulta el registro de Windows (`HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize\AppsUseLightTheme`) para resolver si el sistema está en modo claro u oscuro.
  3. Resuelve la paleta concreta (`resolved_theme = "dark"` o `"light"`).
  4. Genera la hoja de estilos global QSS inyectando colores de fondo, bordes (`#27272A` en oscuro / `#E2E8F0` en claro) y acento Verdant (`#22C55E`).
  5. Aplica la hoja de estilo a `QApplication.instance().setStyleSheet(...)`.
  6. Recorre la jerarquía de ventanas emitiendo eventos de actualización de tema para re-colorear iconos de `qtawesome`.
* **Salidas y Postcondiciones:**
  * Conmutación instantánea de la apariencia estética sin parpadeos ni elementos con bajo contraste.

## 3. Manejo de Excepciones y Casos Borde
* **Incompatibilidad de lectura en registro de Windows para tema de sistema:** Aplica fallback seguro a Modo Oscuro corporativo.
* **Elementos con fondos oscuros residuales tras pasar a tema claro:** `utils/theme.py` audita y sobreescribe selectores específicos de tablas, menús y desplegables.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Conmutación a Tema Claro):**
  * **GIVEN:** La aplicación se encuentra en Modo Oscuro.
  * **WHEN:** El usuario activa el Modo Claro.
  * **THEN:** Los fondos pasan a blancos y grises tenues, y los textos adoptan gris carbón `#0F172A` cumpliendo ratio WCAG > 7:1.
* **Escenario 2 (Iconos adaptativos):**
  * **GIVEN:** Botones con iconos FontAwesome en la barra de herramientas.
  * **WHEN:** Se cambia el tema.
  * **THEN:** Los iconos se repintan en el color contrastante apropiado inmediatamente.

## 5. Trazabilidad de Código
* Clases / Funciones core: `utils.theme.set_theme()`, `utils.theme.get_resolved_theme()`
* Archivos UI / Widgets: `ui.panels.settings_panel.SettingsPanel.cmb_theme`, `ui.main_window.MainWindow.update_theme()`
