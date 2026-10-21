# ADR-005: Integración Nativa con Windows JumpList mediante Interfaces COM y ShellLink

**Estado:** Aceptado  
**Fecha:** 2026-10-20  
**Autor:** Juan Cortés  
**Contexto Técnico:** Integración con el Sistema Operativo Windows (Shell & Taskbar)  

---

### Contexto y Problema
En entornos corporativos y estaciones de trabajo Windows, los profesionales que procesan decenas de documentos diarios requieren acceso instantáneo a las herramientas principales sin tener que navegar por menús interactivos o esperar la apertura completa de la ventana principal.

La barra de tareas de Windows ofrece la funcionalidad de **JumpList** (menú contextual al hacer clic derecho en el icono de la aplicación). Las opciones de implementación consideradas fueron:
1. **Bibliotecas de Terceros Pesadas (C++ Extensions / Win32 Wrappers externos):** Acarrean dependencias binarias voluminosas, incompatibilidades de compilador y problemas de distribución con PyInstaller.
2. **Tareas Estáticas en el Registro de Windows:** Rígidas, difíciles de limpiar en la desinstalación y sin soporte para iconos de tareas dedicados.
3. **Integración Directa con la API COM de Windows Shell (`ICustomDestinationList`, `IShellLinkW`):** Uso de la infraestructura COM nativa de Windows mediante `ctypes` y `comtypes` para construir dinámicamente la lista de tareas en tiempo de arranque.

---

### Decisión de Arquitectura
Implementar un módulo desacoplado **`core/jumplist.py`** que interactúe directamente con el subsistema Shell de Windows mediante COM:
1. **Registro Explícito del Identificador de Aplicación (`AppUserModelID`):**
   - Configuración de `AppUserModelID = "SupraPDFStudio.App.1.0"` mediante la invocación a `shell32.SetCurrentProcessExplicitAppUserModelID` durante el inicio del proceso en `main.py` y `MainWindow`. Esto asegura que las ventanas de la aplicación se agrupen de forma coherente y no como un script genérico de Python.
2. **Construcción de Tareas de Usuario (`IObjectCollection` / `IShellLinkW`):**
   - Inicialización de `CLSID_DestinationList` y obtención de la interfaz `ICustomDestinationList`.
   - Creación de tareas directas para los 6 flujos de trabajo más frecuentes:
     * Unir PDFs (`--panel=merge`) con icono `assets/icons/merge.ico`.
     * Comprimir PDF (`--panel=compress`) con icono `assets/icons/compress.ico`.
     * Convertir PDF (`--panel=convert`) con icono `assets/icons/convert.ico`.
     * Organizar Páginas (`--panel=organize`) con icono `assets/icons/organize.ico`.
     * Dividir PDF (`--panel=split`) con icono `assets/icons/split.ico`.
     * Seguridad AES (`--panel=security`) con icono `assets/icons/security.ico`.
3. **Enrutamiento por Argumentos de Línea de Comandos:**
   - `MainWindow._handle_cli_args()` intercepta argumentos `--panel=<nombre>` emitidos por Windows al invocar una tarea de la JumpList, mapeándolos dinámicamente a través de `TOOL_INDEX_MAP` y activando la herramienta solicitada en el arranque.
4. **Tolerancia a Fallos y Aislamiento:**
   - La ejecución está condicionada a `sys.platform == "win32"` y encapsulada en bloques `try...except`, permitiendo que la aplicación continúe funcionando normalmente si el entorno de escritorio no soporta JumpLists o en pruebas automatizadas headless.

---

### Consecuencias

#### Positivas:
- **Productividad Corporativa Inmediata:** Los analistas y operadores pueden iniciar directamente operaciones de fusión, compresión o seguridad desde la barra de tareas en 1 clic.
- **Fidelidad Estética Total:** Cada tarea cuenta con su propio icono `.ico` vectorial de alta resolución, manteniendo la identidad visual Verdant.
- **Cero Dependencias Externas:** Se apoya exclusivamente en subsistemas nativos de Windows 10/11 sin librerías pesadas en C++.

#### Negativas / Mitigaciones:
- **Complejidad de Tipado COM:** Manejo manual de GUIDs, punteros de interfaz (`POINTER(IUnknown)`) y estructuras de memoria Win32 en Python.
- *Mitigación:* Se centralizó y tipó la lógica en `core/jumplist.py` con logging silencioso en caso de excepciones.
