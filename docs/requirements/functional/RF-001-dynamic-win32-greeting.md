# RF-001: Saludo Dinámico Horario con Extracción Nativa Win32

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | RF-001-DYNAMIC-WIN32-GREETING |
| **Módulo / Subsistema** | Panel 0 (Home Dashboard) / Core Config |
| **Tipo de Requisito** | Funcional / Integración SO |
| **Prioridad (MoSCoW)** | Must Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `ui/panels/home_panel.py`, `core/config.py`, `core/settings_manager.py` |

## 1. Declaración del Requerimiento
El sistema DEBE presentar en la cabecera del panel principal de inicio (Home Dashboard) un saludo contextual dinámico basado en la hora local del sistema operativo (mañana, tarde, noche) acoplado con el nombre de pila extraído nativamente de la cuenta del usuario de Windows mediante llamadas a la API `Secur32.dll` (`GetUserNameExW`), ofreciendo un fallback configurable por el usuario (`user_nickname`) y un valor por defecto localizado.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * La aplicación debe inicializarse en un entorno de usuario interactivo de Windows.
  * La configuración local `config/user_settings.json` debe estar cargada en `SettingsManager`.
* **Entradas (Payload / Parámetros):**
  * `datetime.now().hour`: Entero [0-23] que determina el franja horaria.
  * `first_names_only: bool = True`: Bandera para filtrar exclusivamente los nombres de pila.
  * `settings.get("user_nickname", "")`: Cadena opcional definida por el usuario en preferencias.
* **Procesamiento Paso a Paso:**
  1. El widget `HomePanel` evalúa la hora local:
     - 05:00 a 11:59: Franja matutina (`home.greeting_morning`).
     - 12:00 a 18:59: Franja vespertina (`home.greeting_afternoon`).
     - 19:00 a 04:59: Franja nocturna (`home.greeting_evening`).
  2. Comprueba si existe un apodo personalizado en `SettingsManager.get("user_nickname")`.
  3. Si no existe apodo, invoca `core.config.get_windows_display_name(first_names_only=True)`:
     - En plataformas Win32, realiza la carga dinámica de `Secur32.dll`.
     - Invoca `GetUserNameExW(NameDisplay=3)` mediante `ctypes`.
     - Si la cadena tiene 4 palabras (ej. "Juan David Cortés Vaca"), extrae las dos primeras ("Juan David").
     - Si tiene 2 o 3 palabras, extrae la primera palabra.
  4. Si falla la API Win32, recupera la variable de entorno `%USERNAME%`.
  5. Formatea la cadena final mediante el motor de localización `tr("home.welcome_user", name=display_name)`.
* **Salidas y Postcondiciones:**
  * Etiqueta `QLabel` principal (`lbl_greeting`) renderizada en el DOM de la UI con tipografía de 24pt bold y color del tema activo.

## 3. Manejo de Excepciones y Casos Borde
* **Fallo en llamada a Secur32.dll (permisos o máquina no unida a dominio):** La excepción se captura silenciosamente en `core/config.py` y se conmuta a `os.environ.get("USERNAME", "Usuario")`.
* **Usuario sin nombres configurados o cadena vacía:** Se utiliza el fallback predeterminado traducido `tr("home.default_user", "Usuario")`.
* **Cambio de hora durante la sesión:** El saludo se recalcula reactivamente al volver a mostrar o actualizar el panel `home_panel.py`.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Resolución de nombre de cuenta Microsoft en la tarde):**
  * **GIVEN:** La hora del sistema es 15:30 y el usuario está autenticado con la cuenta "Juan David Cortés Vaca".
  * **WHEN:** Se inicializa o visualiza el `HomePanel`.
  * **THEN:** La etiqueta `lbl_greeting` muestra "Buenas tardes, Juan David" en español.
* **Escenario 2 (Fallback con apodo manual personalizado):**
  * **GIVEN:** El usuario configuró el apodo "Ingeniero" en el panel de Ajustes.
  * **WHEN:** El `HomePanel` construye el encabezado de bienvenida.
  * **THEN:** El sistema prioriza el apodo manual y renderiza "Buenas tardes, Ingeniero", ignorando la API Win32.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.config.get_windows_display_name()`, `core.settings_manager.SettingsManager.get()`
* Archivos UI / Widgets: `ui.panels.home_panel.HomePanel._build_header_section()`
