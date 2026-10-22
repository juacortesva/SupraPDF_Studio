# SYS-002: Integración Nativa con la Barra de Tareas de Windows (COM JumpList)

| Metadato | Especificación |
| :--- | :--- |
| **Identificador** | SYS-002-WINDOWS-JUMPLIST-COM |
| **Módulo / Subsistema** | Subsistema Shell / Core JumpList |
| **Tipo de Requisito** | Integración SO / Sistema |
| **Prioridad (MoSCoW)** | Should Have |
| **Estado** | Implementado / Verificado |
| **Componentes Relacionados** | `core/jumplist.py`, `core/config.py`, `main.py` |

## 1. Declaración del Requerimiento
El sistema DEBE registrar formalmente ante el Shell de Windows un Identificador de Modelo de Usuario de Aplicación (`AppUserModelID = "SupraPDFStudio.App.1.0"`) y construir mediante la interfaz COM `ICustomDestinationList` una lista de tareas frecuentes (JumpList) en el menú contextual del icono anclado en la barra de tareas, permitiendo lanzar directamente los módulos de Unir, Dividir, Comprimir y Asistente IA con argumentos de línea de comandos dedicados.

## 2. Lógica de Negocio y Flujo Técnico
* **Precondiciones:**
  * Sistema operativo Windows con soporte COM y shell de barra de tareas.
  * Iconos nativos individuales `.ico` presentes en `assets/icons/`.
* **Entradas (Payload / Parámetros):**
  * Constante de identidad: `APP_USER_MODEL_ID = "SupraPDFStudio.App.1.0"`.
  * Colección de accesos rápidos: títulos, argumentos CLI (`--panel=merge`, `--panel=split`, etc.) e iconos.
* **Procesamiento Paso a Paso:**
  1. En `main.py`, antes de instanciar `QApplication`:
     - Invoca `ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)`.
  2. `JumpListManager.setup_jumplist()`:
     - Inicializa la biblioteca COM del hilo: `pythoncom.CoInitialize()`.
     - Instancia el objeto `ICustomDestinationList` mediante `win32com.client.Dispatch`.
     - Llama a `SetAppID(APP_USER_MODEL_ID)`.
     - Inicia la lista de destinos personalizada: `BeginList()`.
     - Crea una colección de objetos `IShellLink`:
       - Título: *"Unir PDFs"*, Argumentos: `"--panel=merge"`, Icono: `assets/icons/merge.ico`.
       - Título: *"Dividir PDF"*, Argumentos: `"--panel=split"`, Icono: `assets/icons/split.ico`.
       - Título: *"Comprimir PDF"*, Argumentos: `"--panel=compress"`, Icono: `assets/icons/compress.ico`.
       - Título: *"Asistente IA"*, Argumentos: `"--panel=ai"`, Icono: `assets/icons/ai.ico`.
     - Asocia la categoría de tareas con `AddUserTasks()`.
     - Compromete la lista con `CommitList()`.
  3. Al arrancar `main.py`, si detecta el argumento `--panel=<nombre>`, selecciona automáticamente el panel correspondiente tras inicializar la ventana.
* **Salidas y Postcondiciones:**
  * Menú contextual de la barra de tareas enriquecido con accesos directos de un clic.

## 3. Manejo de Excepciones y Casos Borde
* **Entorno sin permisos COM o librerías Win32 no registradas:** Las llamadas capturan excepciones de forma transparente (`try...except`) permitiendo que la aplicación funcione normalmente sin abortar el inicio.

## 4. Criterios de Aceptación (Formato BDD)
* **Escenario 1 (Lanzamiento directo de Comprimir desde JumpList):**
  * **GIVEN:** La aplicación anclada a la barra de tareas de Windows.
  * **WHEN:** El usuario hace clic derecho sobre el icono y selecciona "Comprimir PDF".
  * **THEN:** La aplicación se abre directamente en el panel de Compresión (Panel 3).
* **Escenario 2 (Iconos nativos nítidos):**
  * **GIVEN:** El menú contextual desplegado en la barra de tareas.
  * **WHEN:** Se visualizan las tareas.
  * **THEN:** Cada tarea cuenta con su icono `.ico` vectorial independiente sin pixelación.

## 5. Trazabilidad de Código
* Clases / Funciones core: `core.jumplist.JumpListManager.setup_jumplist()`
* Archivos UI / Widgets: `main.py`, `ui.main_window.MainWindow`
